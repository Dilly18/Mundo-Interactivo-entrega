"""Pruebas del esquema JSON: pueblo, respuestas del LLM y eventos."""

import json

import pytest
from pydantic import ValidationError

from backend.config import RUTA_PUEBLO
from backend.logger import leer_eventos
from backend.schemas import ADAPTADOR_EVENTO, Decision, Respuesta
from backend.world import Pueblo

CONTEXTO = {"presentes": {"rosa": "Doña Rosa"}, "destinos": {"plaza": "Plaza", "cantina": "Cantina"}}


def decidir(**datos):
    return Decision.model_validate_json(json.dumps(datos), context=CONTEXTO)


def test_pueblo_tiene_8_lugares_y_8_personajes_con_relaciones_completas(pueblo):
    assert len(pueblo.lugares) == 8
    assert len(pueblo.personajes) == 8
    ids = {p.id for p in pueblo.personajes}
    for personaje in pueblo.personajes:
        assert set(personaje.relaciones) == ids - {personaje.id}
        assert personaje.horario[0].desde == pueblo.hora_inicio


def test_pueblo_rechaza_lugar_desconocido():
    datos = json.loads(RUTA_PUEBLO.read_text(encoding="utf-8"))
    datos["personajes"][0]["horario"][0]["lugar"] = "luna"
    with pytest.raises(ValidationError, match="luna"):
        Pueblo.model_validate(datos)


def test_horario_devuelve_el_bloque_vigente(pueblo):
    rosa = pueblo.personajes[0]
    assert rosa.lugar_segun_horario(8) == "panaderia"
    assert rosa.lugar_segun_horario(12) == "mercado"


@pytest.mark.parametrize("seleccion", ["0", "9", "nadie", "rosa,rosa"])
def test_seleccion_de_agentes_invalida(pueblo, seleccion):
    with pytest.raises(ValueError):
        pueblo.elegir_personajes(seleccion)


def test_decision_hablar_acepta_nombre_y_lo_convierte_en_id():
    d = decidir(accion="hablar", hablar_con="doña rosa", mensaje="Hola", pensamiento="x")
    assert d.hablar_con == "rosa"


@pytest.mark.parametrize("datos", [
    {"accion": "volar", "pensamiento": "x"},
    {"accion": "hablar", "hablar_con": "rosa", "pensamiento": "x"},
    {"accion": "hablar", "hablar_con": "beto", "mensaje": "Hola", "pensamiento": "x"},
    {"accion": "moverse", "destino": "luna", "pensamiento": "x"},
    {"accion": "esperar"},
    {"accion": "hablar", "hablar_con": "rosa", "mensaje": "Oye", "pensamiento": "x", "contiene_rumor": True},
])
def test_decision_invalida(datos):
    with pytest.raises(ValidationError):
        decidir(**datos)


def test_decision_descarta_campos_que_no_corresponden():
    d = decidir(accion="esperar", destino="luna", mensaje="Hola", contiene_rumor=True, pensamiento="x")
    assert (d.destino, d.mensaje, d.contiene_rumor) == (None, None, False)


def test_respuesta_vacia_es_invalida():
    with pytest.raises(ValidationError):
        Respuesta(mensaje="")


def test_respuesta_sin_rumor_borra_la_version():
    assert Respuesta(mensaje="Hola", version_rumor="algo").version_rumor is None


def test_evento_de_conversacion_exige_version_si_hay_rumor():
    evento = {
        "tipo": "conversacion", "tick": 0, "hora": "08:00", "lugar": "plaza", "conversacion_id": "t00-c1",
        "turno": 1, "emisor": "rosa", "receptor": "chuy", "texto": "Oiga", "contiene_rumor": True,
        "version_rumor": None,
    }
    with pytest.raises(ValidationError):
        ADAPTADOR_EVENTO.validate_python(evento)
    evento["version_rumor"] = "Robaron la caja"
    assert ADAPTADOR_EVENTO.validate_python(evento).contiene_rumor


def test_leer_eventos_indica_la_linea_defectuosa(tmp_path):
    ruta = tmp_path / "events.jsonl"
    ruta.write_text('{"tipo":"fin","tick":0,"hora":"08:00","estado":"completada"}\nbasura\n', encoding="utf-8")
    with pytest.raises(ValueError, match="línea 2"):
        leer_eventos(ruta)
