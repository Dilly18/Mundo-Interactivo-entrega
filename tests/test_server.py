"""Pruebas del servidor de la página (sin navegador ni internet)."""

import pytest
from fastapi.testclient import TestClient

from backend.server import crear_app
from test_simulation import correr

RUMOR = "Dicen que van a cerrar la escuela"


@pytest.fixture
def cliente(tmp_path):
    return TestClient(crear_app(tmp_path))


def test_pagina_y_archivos(cliente):
    assert "Mundo Interactivo" in cliente.get("/").text
    for ruta in ("/static/app.js", "/static/mapa.js", "/static/estilo.css",
                 "/static/assets/tiny-town/tilemap.png", "/static/assets/tiny-dungeon/tilemap.png"):
        assert cliente.get(ruta).status_code == 200, ruta


def test_pueblo(cliente):
    datos = cliente.get("/api/pueblo").json()
    assert len(datos["personajes"]) == 8 and len(datos["lugares"]) == 8
    assert {"id": "rosa", "nombre": "Doña Rosa", "oficio": "panadera", "lugar_inicial": "panaderia"} in datos["personajes"]


def test_lista_y_eventos_de_corridas(pueblo, tmp_path, cliente):
    registro, eventos, _ = correr(pueblo, tmp_path, rumor=RUMOR, plantar="lupita")
    (tmp_path / "carpeta-sin-eventos").mkdir()
    lista = cliente.get("/api/corridas").json()
    assert [c["run_id"] for c in lista] == [registro.run_id]
    assert lista[0]["rumor"] == RUMOR and lista[0]["agentes"] == 3
    recibidos = cliente.get(f"/api/corridas/{registro.run_id}/eventos").json()
    assert len(recibidos) == len(eventos) and recibidos[1] == {**recibidos[1], "tipo": "rumor", "agente": "lupita"}


@pytest.mark.parametrize("run_id", ["no-existe", "..", "..%2F..%2Fdata", "%2E%2E"])
def test_eventos_de_corrida_inexistente_o_fuera_de_la_carpeta(cliente, run_id):
    assert cliente.get(f"/api/corridas/{run_id}/eventos").status_code == 404


def recibir_hasta_aviso(socket):
    mensajes = []
    while True:
        m = socket.receive_json()
        mensajes.append(m)
        if m["tipo"] == "aviso":
            return mensajes


def test_corrida_en_vivo_por_websocket(cliente, tmp_path):
    with cliente.websocket_connect("/ws/vivo") as socket:
        socket.send_json({"iniciar": {"proveedor": "mock", "rumor": RUMOR, "plantar": "beto", "agentes": "4"}})
        mensajes = recibir_hasta_aviso(socket)
    tipos = [m["tipo"] for m in mensajes]
    assert tipos[:3] == ["reinicio", "inicio", "rumor"] and "fin" in tipos
    assert mensajes[-1]["nivel"] == "ok"
    run_id = mensajes[-1]["run_id"]
    assert (tmp_path / run_id / "events.jsonl").exists()
    assert cliente.get("/api/vivo").json() == {"activa": False, "run_id": run_id, "eventos": len(mensajes)}

    # Quien se conecta después (p. ej. al recargar la página) recibe la corrida completa.
    with cliente.websocket_connect("/ws/vivo") as socket:
        assert [socket.receive_json()["tipo"] for _ in range(3)] == ["reinicio", "inicio", "rumor"]


def test_pedido_no_valido_avisa_sin_romper(cliente):
    with cliente.websocket_connect("/ws/vivo") as socket:
        socket.send_json({"iniciar": {"proveedor": "mock", "plantar": "nadie"}})
        mensajes = recibir_hasta_aviso(socket)
        assert mensajes[-1]["nivel"] == "error" and "no se puede plantar" in mensajes[-1]["texto"]
        socket.send_json({"iniciar": {"proveedor": "openai"}})
        assert socket.receive_json()["nivel"] == "error"
    assert cliente.get("/api/vivo").json()["activa"] is False
