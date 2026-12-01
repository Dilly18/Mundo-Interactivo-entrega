"""Pruebas de la lógica común de LLMClient: caché, tope, reintentos y límite de tasa."""

import asyncio

import pytest

from backend.llm import ErrorLLM, ErrorTransitorio, LLMClient, TopeAlcanzado
from backend.llm.base import LimitadorTasa
from backend.schemas import Respuesta

VALIDA = '{"mensaje": "Hola"}'


class Guionado(LLMClient):
    """Devuelve (o lanza) en orden lo que se le indique."""

    proveedor = "guion"

    def __init__(self, *guion, **opciones):
        self.guion = list(guion)
        self.prompts = []
        self.esperas = []

        async def dormir(segundos):
            self.esperas.append(segundos)

        super().__init__(modelo="m", dormir=dormir, **opciones)

    async def _llamar(self, sistema, prompt, esquema, contexto):
        self.prompts.append(prompt)
        siguiente = self.guion.pop(0)
        if isinstance(siguiente, Exception):
            raise siguiente
        return siguiente


def pedir(cliente, prompt="p"):
    return asyncio.run(cliente.generar_json("s", prompt, Respuesta))


def test_reintenta_si_el_json_es_invalido_y_explica_el_error():
    cliente = Guionado("esto no es json", VALIDA)
    assert pedir(cliente).mensaje == "Hola"
    assert cliente.llamadas == 2
    assert cliente.respuestas_invalidas == 1
    assert "no fue válida" in cliente.prompts[1]


def test_se_rinde_tras_agotar_reintentos():
    cliente = Guionado("{}", "{}", "{}", max_reintentos=2)
    with pytest.raises(ErrorLLM):
        pedir(cliente)
    assert cliente.llamadas == 3


def test_backoff_exponencial_y_espera_sugerida():
    cliente = Guionado(
        ErrorTransitorio("429"), ErrorTransitorio("429"), ErrorTransitorio("429", esperar=30), VALIDA,
        espera_base=2,
    )
    assert pedir(cliente).mensaje == "Hola"
    assert cliente.esperas == [2, 4, 30]
    assert cliente.errores_transitorios == 3


def test_error_transitorio_persistente():
    cliente = Guionado(*[ErrorTransitorio("503")] * 2, max_reintentos=1)
    with pytest.raises(ErrorLLM, match="503"):
        pedir(cliente)


def test_tope_de_llamadas():
    cliente = Guionado(VALIDA, VALIDA, max_llamadas=1)
    pedir(cliente, "a")
    with pytest.raises(TopeAlcanzado):
        pedir(cliente, "b")
    assert cliente.llamadas == 1


def test_cache_evita_repetir_llamadas_entre_corridas(tmp_path):
    primero = Guionado("basura", VALIDA, carpeta_cache=tmp_path)
    pedir(primero)
    segundo = Guionado(carpeta_cache=tmp_path, max_llamadas=1)
    assert pedir(segundo).mensaje == "Hola"
    assert (segundo.llamadas, segundo.aciertos_cache) == (0, 2)


def test_cache_distingue_semillas(tmp_path):
    pedir(Guionado(VALIDA, carpeta_cache=tmp_path, semilla=1))
    otro = Guionado(VALIDA, carpeta_cache=tmp_path, semilla=2)
    pedir(otro)
    assert otro.llamadas == 1


def test_cache_danada_se_vuelve_a_pedir(tmp_path):
    pedir(Guionado(VALIDA, carpeta_cache=tmp_path))
    next(tmp_path.glob("*.json")).write_text("roto", encoding="utf-8")
    cliente = Guionado(VALIDA, carpeta_cache=tmp_path)
    pedir(cliente)
    assert cliente.llamadas == 1


def test_limitador_no_supera_las_llamadas_por_minuto():
    reloj = [0.0]
    salidas = []

    async def dormir(segundos):
        reloj[0] += segundos

    async def principal():
        limitador = LimitadorTasa(2, reloj=lambda: reloj[0], dormir=dormir)
        for _ in range(5):
            await limitador.esperar_turno()
            salidas.append(reloj[0])

    asyncio.run(principal())
    assert salidas == [0, 0, 60, 60, 120]
