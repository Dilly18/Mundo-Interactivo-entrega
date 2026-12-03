"""Filtro básico del rumor que escribe el público: sin groserías ni personas reales."""

import json
import re
import unicodedata
from pathlib import Path

from backend.config import RAIZ

RUTA_FILTRO = RAIZ / "data" / "filtro.json"
# Nombres de personas del salón (profesor, compañeros): solo en esta computadora, git lo ignora.
RUTA_FILTRO_LOCAL = RAIZ / "data" / "filtro_local.json"
# Sustituciones típicas para esquivar filtros (p3nd3jo, put@).
LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def normalizar(texto: str) -> str:
    """Minúsculas, sin acentos (conserva la ñ), sin leet, sin letras repetidas ni letras sueltas espaciadas."""
    texto = texto.casefold().translate(LEET).replace("ñ", "\0")
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().replace("\0", "ñ")
    texto = re.sub(r"[^a-zñ]+", " ", texto)
    texto = re.sub(r"(.)\1{2,}", r"\1", texto)  # "pendejoooo" -> "pendejo"
    # "p e n d e j o" -> "pendejo": junta tres o más letras sueltas seguidas
    texto = re.sub(r"\b(?:[a-zñ] ){2,}[a-zñ]\b", lambda m: m.group(0).replace(" ", ""), texto)
    return " ".join(texto.split())


def _patron(entrada: str) -> str:
    """Raíz -> bloquea la palabra que empiece así; con $ final -> solo la palabra exacta."""
    exacta = entrada.endswith("$")
    raiz = entrada.rstrip("$")
    return rf"\b{raiz}\b" if exacta else rf"\b{raiz}\w*"


class Filtro:
    """Revisa un texto contra las listas de data/filtro.json."""

    def __init__(self, ruta: Path = RUTA_FILTRO, ruta_local: Path | None = RUTA_FILTRO_LOCAL):
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        personas = list(datos["personas_reales"])
        if ruta_local and Path(ruta_local).exists():
            personas += json.loads(Path(ruta_local).read_text(encoding="utf-8")).get("personas_reales", [])
        self._groserias = re.compile("|".join(_patron(g) for g in datos["groserias"]))
        self._personas = re.compile("|".join(rf"\b{re.escape(normalizar(n))}\b" for n in personas))

    def problema(self, texto: str) -> str | None:
        """Devuelve por qué no se acepta el texto, o None si pasa."""
        limpio = normalizar(texto)
        if self._groserias.search(limpio):
            return "El rumor tiene palabras ofensivas. Escríbelo de otra forma."
        if self._personas.search(limpio):
            return "El rumor menciona a una persona real. El pueblo es ficticio: usa personajes o personas inventadas."
        return None


def revisar_rumor(texto: str, filtro: Filtro | None = None) -> None:
    """Lanza ValueError con un mensaje para el público si el rumor no pasa el filtro."""
    motivo = (filtro or Filtro()).problema(texto)
    if motivo:
        raise ValueError(motivo)
