"""Pruebas del rumor plantado, el juez y el análisis de propagación (con MockClient)."""

import asyncio

import pytest
from pydantic import ValidationError

from analysis.rumor import analizar, guardar, main as analizar_main, similitud
from backend.agent import Agente
from backend.conversation import Turno
from backend.llm import ErrorLLM, MockClient
from backend.rumor import Rastreador
from backend.run import main
from backend.schemas import Juicio
from test_simulation import correr

RUMOR = "Se robaron la caja de la panadería y dicen que fue alguien del pueblo."


def test_rumor_plantado_se_propaga_y_se_clasifica(pueblo, tmp_path):
    _, eventos, ajustes = correr(pueblo, tmp_path, agentes="4", rumor=RUMOR, plantar="beto")
    assert eventos[1].tipo == "rumor" and (eventos[1].agente, eventos[1].texto) == ("beto", RUMOR)
    assert ajustes["parametros"]["rumor"] == RUMOR and ajustes["parametros"]["plantar"] == "beto"
    charla = [e for e in eventos if e.tipo == "conversacion"]
    assert all(e.sobre_rumor is not None for e in charla)  # con rumor, todo mensaje queda clasificado
    sobre = [e for e in charla if e.sobre_rumor]
    assert sobre and sobre[0].emisor == "beto"  # nadie más podía contarlo antes
    assert any(e.emisor != "beto" for e in sobre)  # y se propagó


def test_sin_rumor_no_hay_juez_ni_etiquetas(pueblo, tmp_path):
    _, eventos, _ = correr(pueblo, tmp_path)
    assert not any(e.tipo == "rumor" for e in eventos)
    assert all(e.sobre_rumor is None for e in eventos if e.tipo == "conversacion")


def test_plantado_por_semilla_es_reproducible(pueblo, tmp_path):
    uno, _, _ = correr(pueblo, tmp_path, rumor=RUMOR, semilla=3)
    dos, _, _ = correr(pueblo, tmp_path, rumor=RUMOR, semilla=3)
    assert uno.ruta_eventos.read_bytes() == dos.ruta_eventos.read_bytes()


def test_si_el_juez_falla_la_corrida_sigue(pueblo, tmp_path):
    class JuezCaido(MockClient):
        async def _llamar(self, sistema, prompt, esquema, contexto):
            if esquema is Juicio:
                raise ErrorLLM("caído")
            return await super()._llamar(sistema, prompt, esquema, contexto)

    _, eventos, _ = correr(pueblo, tmp_path, agentes="4", llm=JuezCaido(), rumor=RUMOR, plantar="beto")
    assert eventos[-1].estado == "completada"
    assert any(e.tipo == "error" and e.agente == "juez" for e in eventos)
    assert any(e.tipo == "conversacion" and e.sobre_rumor is None for e in eventos)


def test_solo_se_consulta_al_juez_si_alguien_conoce_el_rumor():
    class Contador(MockClient):
        juicios = 0

        async def _llamar(self, sistema, prompt, esquema, contexto):
            Contador.juicios += esquema is Juicio
            return await super()._llamar(sistema, prompt, esquema, contexto)

    rastreador = Rastreador(RUMOR, "beto")
    ajena = [[Turno("rosa", "chuy", "Buenos días", False, None)]]
    nombres = {"rosa": "Doña Rosa", "chuy": "Don Chuy", "beto": "Beto"}
    [[turno]] = asyncio.run(rastreador.clasificar(Contador(), ajena, nombres))
    assert turno.sobre_rumor is False and Contador.juicios == 0

    contada = [[Turno("beto", "rosa", f"Oiga, {RUMOR}", True, RUMOR)]]
    [[turno]] = asyncio.run(rastreador.clasificar(Contador(), contada, nombres))
    assert turno.sobre_rumor and turno.deformacion == 0 and Contador.juicios == 1
    assert rastreador.conoce("rosa") and not rastreador.conoce("chuy")


def test_juicio_exige_una_clasificacion_por_mensaje():
    uno = {"n": 1, "sobre_rumor": True, "deformacion": 3, "cambios": "agrega culpable"}
    with pytest.raises(ValidationError):
        Juicio.model_validate({"mensajes": [uno]}, context={"total": 2})
    falso = {"n": 1, "sobre_rumor": False, "deformacion": 5, "cambios": "x"}
    juicio = Juicio.model_validate({"mensajes": [falso]}, context={"total": 1})
    assert juicio.mensajes[0].deformacion is None  # sin rumor no hay deformación


def test_perfil_limita_las_personas_del_pueblo(pueblo):
    rosa = Agente(pueblo.personajes[0], "panaderia")
    perfil = rosa.perfil({"rosa": "Doña Rosa", "lupita": "Lupita"})
    assert "En el pueblo viven: Doña Rosa, Lupita." in perfil


def test_analisis_de_propagacion(pueblo, tmp_path):
    registro, eventos, _ = correr(pueblo, tmp_path, agentes="4", rumor=RUMOR, plantar="beto")
    a = analizar(eventos)
    prop = a["propagacion"].set_index("agente")
    assert prop.loc["Beto", "generacion"] == 0 and prop.loc["Beto", "se_lo_dijo"] == "(plantado)"
    supieron = prop[prop["lo_supo"] & (prop.index != "Beto")]
    assert len(supieron) >= 1 and (supieron["generacion"] >= 1).all()
    assert a["grafo"].number_of_edges() >= 1 and len(a["mensajes"]) == sum(
        1 for e in eventos if e.tipo == "conversacion" and e.sobre_rumor
    )
    for ruta in guardar(a, registro.carpeta):
        assert ruta.stat().st_size > 0


def test_analisis_rechaza_corrida_sin_rumor(pueblo, tmp_path, capsys):
    registro, _, _ = correr(pueblo, tmp_path)
    assert analizar_main([str(registro.carpeta)]) == 2
    assert "no tiene rumor plantado" in capsys.readouterr().err


def test_similitud():
    assert similitud(RUMOR, RUMOR.upper()) == 1.0
    assert 0 < similitud(RUMOR, "Se robaron la caja y fue el alcalde") < 1
    assert similitud(RUMOR, "Hoy llueve") == 0


def test_comando_con_rumor_y_errores_de_uso(tmp_path, capsys):
    assert main(["--provider", "mock", "--agentes", "3", "--rumor", "Hay un tesoro en la iglesia",
                 "--plantar", "lupita", "--salida", str(tmp_path)]) == 0
    assert "Rumor plantado en Lupita: «Hay un tesoro en la iglesia»" in capsys.readouterr().out
    assert main(["--provider", "mock", "--agentes", "3", "--plantar", "beto", "--salida", str(tmp_path)]) == 2
    assert "no se puede plantar" in capsys.readouterr().err
    assert main(["--provider", "mock", "--sin-rumor", "--plantar", "rosa", "--salida", str(tmp_path)]) == 2
