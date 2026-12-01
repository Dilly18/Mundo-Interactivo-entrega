"""Pruebas de la memoria y su recuperación."""

import pytest

from backend.memory import Memoria, palabras_clave


def textos(recuerdos):
    return [r.texto for r in recuerdos]


def test_palabras_clave_ignora_acentos_mayusculas_y_palabras_vacias():
    assert palabras_clave("¡La PANADERÍA de Doña Rosa, pero que bien!") == {"panaderia", "dona", "rosa"}


def test_memoria_vacia():
    assert Memoria().recuperar("plaza") == []


def test_con_pocos_recuerdos_los_devuelve_todos_en_orden():
    m = Memoria()
    for i in range(4):
        m.agregar(i, f"recuerdo {i}", 3)
    assert textos(m.recuperar("nada")) == [f"recuerdo {i}" for i in range(4)]


def test_conserva_lo_reciente_y_rescata_lo_importante_y_lo_relacionado():
    m = Memoria()
    m.agregar(0, "Robaron la caja de la panadería", 9)
    m.agregar(1, "Beto arregló un tractor", 2)
    for i in range(2, 12):
        m.agregar(i, f"charla trivial {i}", 3)
    elegidos = textos(m.recuperar("Estoy con Beto", recientes=3, relevantes=2))
    assert elegidos == [
        "Robaron la caja de la panadería",  # importancia alta
        "Beto arregló un tractor",          # comparte una palabra con la situación
        "charla trivial 9", "charla trivial 10", "charla trivial 11",  # recientes
    ]


def test_no_duplica_recuerdos():
    m = Memoria()
    for i in range(8):
        m.agregar(i, f"nota {i}", 5)
    elegidos = textos(m.recuperar("nota", recientes=5, relevantes=5))
    assert len(elegidos) == len(set(elegidos)) == 8


@pytest.mark.parametrize("importancia", [0, 11])
def test_importancia_fuera_de_rango(importancia):
    with pytest.raises(ValueError):
        Memoria().agregar(0, "x", importancia)
