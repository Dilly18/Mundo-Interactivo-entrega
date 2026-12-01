"""Pruebas de la simulación completa con MockClient."""

import asyncio
import json
from collections import Counter

from backend.config import Config
from backend.llm import ErrorLLM, MockClient
from backend.logger import leer_eventos
from backend.run import ejecutar_corrida, main
from backend.schemas import Respuesta


def correr(pueblo, carpeta, agentes="3", llm=None, **parametros):
    config = Config(**parametros)
    registro = asyncio.run(ejecutar_corrida(
        config, pueblo, pueblo.elegir_personajes(agentes), carpeta, llm=llm
    ))
    ajustes = json.loads((registro.carpeta / "config.json").read_text(encoding="utf-8"))
    return registro, leer_eventos(registro.ruta_eventos), ajustes


def test_dia_completo_produce_eventos_validos_y_config(pueblo, tmp_path):
    _, eventos, ajustes = correr(pueblo, tmp_path)
    assert eventos[0].tipo == "inicio" and eventos[-1].tipo == "fin"
    assert eventos[-1].estado == "completada"
    assert {e.tick for e in eventos} == set(range(14))
    conteo = Counter(e.tipo for e in eventos)
    assert conteo["decision"] == 3 * 14
    assert conteo["conversacion"] > 0 and conteo["movimiento"] > 0 and conteo["error"] == 0
    assert (ajustes["semilla"], ajustes["proveedor"], ajustes["modelo"]) == (42, "mock", "mock")
    assert [p["id"] for p in ajustes["personalidades"]] == ["rosa", "chuy", "lupita"]
    assert ajustes["estado"] == "completada" and ajustes["estadisticas"]["llamadas"] > 0


def test_misma_semilla_mismos_eventos(pueblo, tmp_path):
    uno, _, _ = correr(pueblo, tmp_path, semilla=7)
    dos, _, _ = correr(pueblo, tmp_path, semilla=7)
    tres, _, _ = correr(pueblo, tmp_path, semilla=8)
    assert uno.carpeta != dos.carpeta
    assert uno.ruta_eventos.read_bytes() == dos.ruta_eventos.read_bytes()
    assert uno.ruta_eventos.read_bytes() != tres.ruta_eventos.read_bytes()


def test_reglas_de_conversacion(pueblo, tmp_path):
    _, eventos, _ = correr(pueblo, tmp_path, agentes=None, max_intercambios=2)
    ubicacion = {a.id: a.lugar for a in eventos[0].agentes}
    por_tick: dict[int, list] = {}
    conversaciones: dict[str, list] = {}
    for e in eventos:
        if e.tipo == "conversacion":
            assert ubicacion[e.emisor] == ubicacion[e.receptor] == e.lugar
            conversaciones.setdefault(e.conversacion_id, []).append(e)
        elif e.tipo == "movimiento":
            assert ubicacion[e.agente] == e.origen
            ubicacion[e.agente] = e.destino
    assert conversaciones
    for turnos in conversaciones.values():
        assert [t.turno for t in turnos] == list(range(1, len(turnos) + 1))
        assert len(turnos) <= 4
        por_tick.setdefault(turnos[0].tick, []).extend([turnos[0].emisor, turnos[0].receptor])
    for participantes in por_tick.values():
        assert len(participantes) == len(set(participantes))


def test_tope_de_llamadas_cierra_la_corrida_limpiamente(pueblo, tmp_path):
    _, eventos, ajustes = correr(pueblo, tmp_path, llm=MockClient(max_llamadas=8))
    assert eventos[-1].tipo == "fin" and eventos[-1].estado == "tope_alcanzado"
    assert ajustes["estado"] == "tope_alcanzado"
    assert ajustes["estadisticas"]["llamadas"] == 8


def test_un_fallo_del_llm_no_tumba_la_corrida(pueblo, tmp_path):
    class Fragil(MockClient):
        async def _llamar(self, sistema, prompt, esquema, contexto):
            if contexto["agente"] == "chuy" or esquema is Respuesta:
                raise ErrorLLM("caído")
            return await super()._llamar(sistema, prompt, esquema, contexto)

    _, eventos, _ = correr(pueblo, tmp_path, llm=Fragil())
    assert eventos[-1].estado == "completada"
    errores = [e for e in eventos if e.tipo == "error"]
    assert any(e.agente == "chuy" for e in errores)
    # La apertura ya dicha se conserva aunque falle la réplica.
    assert any(e.tipo == "conversacion" for e in eventos)


def test_comando_de_consola(tmp_path, capsys):
    codigo = main(["--provider", "mock", "--agentes", "3", "--salida", str(tmp_path)])
    assert codigo == 0
    assert "events.jsonl válido" in capsys.readouterr().out


def test_comando_rechaza_proveedor_no_implementado(tmp_path, capsys):
    assert main(["--provider", "anthropic", "--salida", str(tmp_path)]) == 2
    assert "todavía no está implementado" in capsys.readouterr().err


def test_gemini_sin_key_explica_que_falta(tmp_path, capsys):
    assert main(["--provider", "gemini", "--salida", str(tmp_path)]) == 2
    assert "GEMINI_API_KEY" in capsys.readouterr().err


def test_si_nadie_responde_la_corrida_se_corta(pueblo, tmp_path):
    class Caido(MockClient):
        async def _llamar(self, *argumentos):
            raise ErrorLLM("sin conexión")

    _, eventos, ajustes = correr(pueblo, tmp_path, llm=Caido())
    assert eventos[-1].estado == ajustes["estado"] == "sin_respuesta"
    assert ajustes["estadisticas"]["llamadas"] == 3
