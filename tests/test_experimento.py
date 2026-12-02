"""Pruebas del análisis del experimento con corridas simuladas (MockClient)."""

import pandas as pd
import pytest

from analysis.experimento import buscar, hoja_etiquetas, kappa, reporte, validar
from test_simulation import correr

RUMOR = "Se robaron la caja de la panadería y dicen que fue alguien del pueblo."


@pytest.fixture(scope="module")
def corridas(pueblo, tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("runs")
    ids = {
        cond: correr(pueblo, carpeta, agentes=None, rumor=RUMOR, plantar=cond, max_intercambios=1)[0].run_id
        for cond in ("tomas", "chuy")
    }
    ids["control"] = correr(pueblo, carpeta, agentes=None, max_intercambios=1)[0].run_id
    return carpeta, ids


def manifiesto(ids=None):
    vacio = {"marisol": None, "tomas": None, "lupita": None, "chuy": None, "control": None}
    return {"rumor": RUMOR, "proveedor": "mock", "semilla": 42, "intercambios": 1, "corridas": {**vacio, **(ids or {})}}


def test_buscar_encuentra_cada_condicion(corridas):
    carpeta, ids = corridas
    encontrado = buscar(manifiesto(), carpeta)["corridas"]
    assert encontrado == {"marisol": None, "lupita": None, **ids}
    # Lo que ya estaba anotado no se cambia.
    assert buscar(manifiesto({"tomas": "fija"}), carpeta)["corridas"]["tomas"] == "fija"


def test_reporte_genera_tablas_y_graficas(corridas, tmp_path):
    carpeta, ids = corridas
    texto = reporte(manifiesto(ids), carpeta, tmp_path)
    for nombre in ("condiciones.csv", "por_generacion.csv", "por_agente.csv", "curvas.png", "rasgos.png", "tablas.md"):
        assert (tmp_path / nombre).stat().st_size > 0, nombre
    tabla = pd.read_csv(tmp_path / "condiciones.csv", encoding="utf-8-sig")
    assert list(tabla["Plantado en"]) == ["Tomás", "Don Chuy", "(control, sin rumor)"]
    assert (tabla["Alcance (de 8)"].dropna() >= 1).all()
    assert "Faltan condiciones:** marisol, lupita" in texto


def test_hoja_y_validacion(corridas, tmp_path):
    carpeta, ids = corridas
    ruta = hoja_etiquetas(manifiesto(ids), carpeta, tmp_path, cantidad=10)
    hoja = pd.read_csv(ruta, encoding="utf-8-sig")
    assert 0 < len(hoja) <= 10 and "juez" not in hoja.columns  # quien etiqueta no ve al juez
    juez = pd.read_csv(tmp_path / "etiquetar_juez.csv")
    hoja["habla_del_rumor (si/no)"] = juez["juez"].map({True: "sí", False: "no"})
    hoja.to_csv(ruta, index=False, encoding="utf-8-sig")
    assert "Acuerdo: 100 %" in validar(ruta, tmp_path / "etiquetar_juez.csv")


def test_kappa():
    assert kappa([True, False, True, False], [True, False, True, False]) == 1
    assert kappa([True, True, False, False], [True, False, True, False]) == 0
