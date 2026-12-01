"""Pruebas de GeminiClient con un SDK simulado: no usan red ni key real."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from google.genai import errors

from backend.config import Config
from backend.llm import CuotaAgotada, ErrorFatal, ErrorLLM
from backend.llm.gemini import GeminiClient, esquema_para_gemini
from backend.logger import leer_eventos
from backend.run import ejecutar_corrida, estimar_llamadas
from backend.schemas import Decision, Respuesta

CLAVE = "clave-de-mentira-123"
VALIDA = '{"mensaje": "Hola", "contiene_rumor": false, "version_rumor": null, "terminar": true}'


def respuesta(texto):
    uso = SimpleNamespace(prompt_token_count=100, candidates_token_count=20, thoughts_token_count=5)
    return SimpleNamespace(text=texto, usage_metadata=uso, candidates=[], prompt_feedback="bloqueado")


def error_api(codigo, mensaje="fallo", detalles=()):
    return errors.APIError(codigo, {"error": {
        "code": codigo, "status": "X", "message": mensaje, "details": list(detalles),
    }})


class SDKFalso:
    """Imita client.aio.models.generate_content."""

    def __init__(self, generar):
        self.generar = generar
        self.peticiones = []
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._generar))

    async def _generar(self, **peticion):
        self.peticiones.append(peticion)
        resultado = self.generar(peticion)
        if isinstance(resultado, Exception):
            raise resultado
        return resultado


def cliente(*guion, modelo="gemini-3.5-flash-lite", **opciones):
    pendientes = list(guion)
    sdk = SDKFalso(lambda peticion: pendientes.pop(0))
    esperas = []

    async def dormir(segundos):
        esperas.append(segundos)

    llm = GeminiClient(modelo=modelo, api_key=CLAVE, cliente=sdk, dormir=dormir, **opciones)
    return llm, sdk, esperas


def pedir(llm):
    return asyncio.run(llm.generar_json("sistema", "prompt", Respuesta))


def test_peticion_pide_json_con_esquema_y_cuenta_tokens():
    llm, sdk, _ = cliente(respuesta(VALIDA))
    assert pedir(llm).mensaje == "Hola"
    config = sdk.peticiones[0]["config"]
    assert config.system_instruction == "sistema"
    assert config.response_mime_type == "application/json"
    assert config.temperature is None
    assert config.thinking_config.thinking_level.value == "MINIMAL"
    assert (llm.tokens_entrada, llm.tokens_salida) == (100, 25)


def test_modelos_anteriores_no_reciben_nivel_de_razonamiento():
    llm, sdk, _ = cliente(respuesta(VALIDA), modelo="gemini-2.5-flash-lite")
    pedir(llm)
    assert sdk.peticiones[0]["config"].thinking_config is None


def test_esquema_exige_todos_los_campos_y_conserva_el_orden():
    esquema = esquema_para_gemini(Decision)
    orden = ["pensamiento", "accion", "destino", "hablar_con", "mensaje", "contiene_rumor", "version_rumor"]
    assert list(esquema["properties"]) == esquema["required"] == orden
    assert not any(clave in json.dumps(esquema) for clave in ('"maxLength"', '"default"', '"title"'))


def test_limite_por_minuto_espera_lo_que_pide_la_api():
    aviso = error_api(429, detalles=[{"@type": "RetryInfo", "retryDelay": "37s"}])
    llm, _, esperas = cliente(aviso, respuesta(VALIDA))
    assert pedir(llm).mensaje == "Hola"
    assert esperas == [37.0]


@pytest.mark.parametrize("codigo", [500, 503])
def test_errores_del_servidor_se_reintentan(codigo):
    llm, _, esperas = cliente(error_api(codigo), respuesta(VALIDA))
    pedir(llm)
    assert len(esperas) == 1


def test_error_de_red_se_reintenta():
    llm, _, _ = cliente(ConnectionError("sin red"), respuesta(VALIDA))
    assert pedir(llm).mensaje == "Hola"


def test_cuota_diaria_corta_sin_reintentar_ni_volver_a_llamar():
    cuota = error_api(429, detalles=[{"violations": [{"quotaId": "GenerateRequestsPerDayPerProject-FreeTier"}]}])
    llm, sdk, esperas = cliente(cuota)
    for _ in range(2):
        with pytest.raises(CuotaAgotada):
            pedir(llm)
    assert len(sdk.peticiones) == 1 and esperas == []


@pytest.mark.parametrize("codigo", [400, 403, 404])
def test_errores_de_configuracion_son_fatales_y_no_muestran_la_key(codigo):
    llm, sdk, _ = cliente(error_api(codigo, mensaje=f"key {CLAVE} rechazada"))
    with pytest.raises(ErrorFatal) as capturado:
        pedir(llm)
    assert CLAVE not in str(capturado.value) and "***" in str(capturado.value)
    assert len(sdk.peticiones) == 1


def test_respuesta_vacia_es_error_y_no_se_guarda_en_cache(tmp_path):
    llm, _, _ = cliente(respuesta(None), carpeta_cache=tmp_path)
    with pytest.raises(ErrorLLM, match="bloqueado"):
        pedir(llm)
    assert not list(tmp_path.glob("*.json"))


def test_la_key_no_queda_en_cache_ni_en_la_corrida(pueblo, tmp_path):
    _correr(pueblo, tmp_path, max_llamadas=100)
    archivos = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert archivos
    assert not any(CLAVE in p.read_text(encoding="utf-8") for p in archivos)


def _decide_esperar(peticion):
    return respuesta(json.dumps({
        "pensamiento": "Nada nuevo.", "accion": "esperar", "destino": None, "hablar_con": None,
        "mensaje": None, "contiene_rumor": False, "version_rumor": None,
    }))


def _correr(pueblo, carpeta, max_llamadas):
    config = Config(proveedor="gemini", rpm=0, max_llamadas=max_llamadas)
    llm = GeminiClient(
        modelo=config.modelo, api_key=CLAVE, cliente=SDKFalso(_decide_esperar),
        carpeta_cache=carpeta / "cache", max_llamadas=max_llamadas,
    )
    registro = asyncio.run(ejecutar_corrida(
        config, pueblo, pueblo.elegir_personajes("3"), carpeta / "runs", llm=llm
    ))
    return llm, leer_eventos(registro.ruta_eventos), registro


def test_repetir_la_corrida_continua_desde_la_cache(pueblo, tmp_path):
    _, cortada, _ = _correr(pueblo, tmp_path, max_llamadas=10)
    assert cortada[-1].estado == "tope_alcanzado"
    segunda, completa, uno = _correr(pueblo, tmp_path, max_llamadas=100)
    assert completa[-1].estado == "completada"
    assert (segunda.aciertos_cache, segunda.llamadas) == (10, 32)
    tercera, _, dos = _correr(pueblo, tmp_path, max_llamadas=1)
    assert (tercera.aciertos_cache, tercera.llamadas) == (42, 0)
    assert uno.ruta_eventos.read_bytes() == dos.ruta_eventos.read_bytes()


def test_estimacion_de_llamadas():
    assert estimar_llamadas(14, 8, 1) == 168
    assert estimar_llamadas(14, 8, 3) == 392
