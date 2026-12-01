"""Proveedores de LLM intercambiables."""

import os

from backend.config import CARPETA_CACHE, Config
from backend.llm.base import (
    CorteDeCorrida, CuotaAgotada, ErrorFatal, ErrorLLM, ErrorTransitorio, LLMClient, SinRespuesta,
    TopeAlcanzado,
)
from backend.llm.mock import MockClient

__all__ = [
    "CorteDeCorrida", "CuotaAgotada", "ErrorFatal", "ErrorLLM", "ErrorTransitorio", "LLMClient",
    "MockClient", "SinRespuesta", "TopeAlcanzado", "crear_cliente",
]


def crear_cliente(config: Config) -> LLMClient:
    """Construye el cliente que indica la configuración."""
    comunes = dict(
        semilla=config.semilla,
        temperatura=config.temperatura,
        concurrencia=config.concurrencia,
        max_llamadas=config.max_llamadas,
        max_reintentos=config.max_reintentos,
    )
    if config.proveedor == "mock":
        # Sin caché ni límite de tasa: es local, gratuito y determinista.
        return MockClient(**comunes)
    if config.proveedor == "gemini":
        clave = os.environ.get("GEMINI_API_KEY", "").strip()
        if not clave:
            raise ValueError("falta GEMINI_API_KEY en el archivo .env (ver docs/tutorial_gemini.md)")
        from backend.llm.gemini import GeminiClient  # el SDK solo se carga si se usa

        return GeminiClient(
            modelo=config.modelo, api_key=clave, rpm=config.rpm, carpeta_cache=CARPETA_CACHE, **comunes
        )
    raise ValueError(f"El proveedor '{config.proveedor}' todavía no está implementado (llega en la Fase 5).")
