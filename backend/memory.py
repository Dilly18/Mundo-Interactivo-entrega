"""Memoria de un agente y recuperación de recuerdos relevantes."""

import re
import unicodedata
from dataclasses import dataclass

PALABRAS_VACIAS = frozenset(
    "que con los las una uno unos unas por para pero como mas muy del este esta esto ese esa eso "
    "aqui alli sus mis tus hay fue son ser esta estas estoy dijo dije algo alguien todo todos "
    "porque cuando donde quien sin sobre entre desde hasta tambien solo bien dicen".split()
)
PESO_PALABRA = 3
MAX_COINCIDENCIAS = 3


def palabras_clave(texto: str) -> set[str]:
    """Palabras significativas en minúsculas y sin acentos."""
    sin_acentos = unicodedata.normalize("NFKD", texto.casefold()).encode("ascii", "ignore").decode()
    return {p for p in re.findall(r"[a-z]+", sin_acentos) if len(p) >= 3 and p not in PALABRAS_VACIAS}


@dataclass(frozen=True)
class Recuerdo:
    tick: int
    texto: str
    importancia: int


class Memoria:
    """Lista cronológica de observaciones."""

    def __init__(self):
        self.recuerdos: list[Recuerdo] = []

    def agregar(self, tick: int, texto: str, importancia: int) -> None:
        if not 1 <= importancia <= 10:
            raise ValueError("la importancia va de 1 a 10")
        self.recuerdos.append(Recuerdo(tick, texto, importancia))

    def recuperar(self, situacion: str, recientes: int = 6, relevantes: int = 6) -> list[Recuerdo]:
        """Los más recientes más los de mayor puntaje (importancia + palabras en común)."""
        corte = max(len(self.recuerdos) - recientes, 0)
        claves = palabras_clave(situacion)

        def puntaje(indice: int) -> tuple[int, int]:
            recuerdo = self.recuerdos[indice]
            comunes = len(claves & palabras_clave(recuerdo.texto))
            return recuerdo.importancia + PESO_PALABRA * min(comunes, MAX_COINCIDENCIAS), indice

        antiguos = sorted(range(corte), key=puntaje, reverse=True)[:relevantes]
        return [self.recuerdos[i] for i in sorted(antiguos) + list(range(corte, len(self.recuerdos)))]
