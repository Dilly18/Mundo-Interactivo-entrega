"""Proveedores de LLM intercambiables."""

from backend.config import Config
from backend.llm.base import ErrorLLM, ErrorTransitorio, LLMClient, TopeAlcanzado
from backend.llm.mock import MockClient

__all__ = ["ErrorLLM", "ErrorTransitorio", "LLMClient", "MockClient", "TopeAlcanzado", "crear_cliente"]


def crear_cliente(config: Config) -> LLMClient:
    """Construye el cliente que indica la configuración."""
    if config.proveedor == "mock":
        # Sin caché ni límite de tasa: es local, gratuito y determinista.
        return MockClient(
            semilla=config.semilla,
            concurrencia=config.concurrencia,
            max_llamadas=config.max_llamadas,
            max_reintentos=config.max_reintentos,
        )
    raise ValueError(f"El proveedor '{config.proveedor}' todavía no está implementado (llega en una fase posterior).")
