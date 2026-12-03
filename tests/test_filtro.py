"""Pruebas del filtro del rumor (groserías y personas reales)."""

import pytest
from fastapi.testclient import TestClient

from backend.filtro import Filtro, normalizar, revisar_rumor
from backend.run import main
from backend.server import crear_app


@pytest.fixture(scope="module")
def filtro(tmp_path_factory):
    """Filtro con una lista local de prueba (la real, data/filtro_local.json, no está en git)."""
    local = tmp_path_factory.mktemp("filtro") / "filtro_local.json"
    local.write_text('{"personas_reales": ["profe Juana Pérez"]}', encoding="utf-8")
    return Filtro(ruta_local=local)


@pytest.mark.parametrize("texto", [
    "El alcalde es un pendejo", "PENDEJOOOO el de la tienda", "dicen que es un p3nd3j0", "es un p e n d e j o",
    "la muy put@ se robó todo", "qué cabrón", "Chingadera de pueblo", "el Imbécil del taller",
])
def test_bloquea_groserias_y_disfraces(filtro, texto):
    assert "ofensivas" in filtro.problema(texto)


@pytest.mark.parametrize("texto", [
    "Dicen que Sheinbaum visitó el pueblo", "la PROFE JUANA PEREZ reprobó a todos", "AMLO va a cerrar la escuela",
])
def test_bloquea_personas_reales(filtro, texto):
    assert "persona real" in filtro.problema(texto)


@pytest.mark.parametrize("texto", [
    "Se robaron la caja de la panadería y dicen que fue alguien del pueblo.",
    "Álvaro dice que la computadora de la escuela desapareció",  # 'alv' y 'put' no aplican aquí
    "Maricarmen vio una perrita en la plaza", "La disputa por la jota del dominó", "Van a cerrar la escuela",
])
def test_deja_pasar_rumores_normales(filtro, texto):
    assert filtro.problema(texto) is None


def test_normalizar():
    assert normalizar("¡Pééérrooo!") == "perro"  # solo se colapsan 3 o más repeticiones
    assert normalizar("p e n d e j o, ya") == "pendejo ya"


def test_revisar_rumor_lanza_error_claro():
    with pytest.raises(ValueError, match="ofensivas"):
        revisar_rumor("qué pinche rumor")


def test_consola_y_pagina_rechazan_el_rumor(tmp_path, capsys):
    assert main(["--provider", "mock", "--rumor", "el alcalde es un idiota", "--salida", str(tmp_path)]) == 2
    assert "ofensivas" in capsys.readouterr().err
    cliente = TestClient(crear_app(tmp_path))
    with cliente.websocket_connect("/ws/vivo") as socket:
        socket.send_json({"iniciar": {"proveedor": "mock", "rumor": "Trump compró la panadería"}})
        mensajes = []
        while not mensajes or mensajes[-1]["tipo"] != "aviso":
            mensajes.append(socket.receive_json())
    assert mensajes[-1]["nivel"] == "error" and "persona real" in mensajes[-1]["texto"]
    assert not any(tmp_path.iterdir())  # no se creó ninguna corrida


def test_sin_lista_local_sigue_funcionando():
    assert Filtro(ruta_local=None).problema("Dicen que Trump llegó") is not None
