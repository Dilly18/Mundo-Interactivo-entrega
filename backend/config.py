"""Configuración de una corrida, tomada de variables de entorno y argumentos."""

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

RAIZ = Path(__file__).resolve().parents[1]
RUTA_PUEBLO = RAIZ / "data" / "town.json"
CARPETA_CORRIDAS = RAIZ / "data" / "runs"
CARPETA_CACHE = RAIZ / "data" / "cache"

MODELOS_POR_DEFECTO = {"mock": "mock", "gemini": "gemini-3.5-flash-lite", "anthropic": ""}

# Las API keys no forman parte de Config a propósito: así nunca acaban en config.json.
VARIABLES = {
    "proveedor": "LLM_PROVIDER",
    "modelo": "LLM_MODEL",
    "rpm": "LLM_RPM",
    "concurrencia": "LLM_CONCURRENCIA",
    "max_llamadas": "LLM_MAX_LLAMADAS",
    "max_intercambios": "MAX_INTERCAMBIOS",
}


class Config(BaseModel):
    """Parámetros de una corrida."""

    proveedor: Literal["mock", "gemini", "anthropic"] = "mock"
    modelo: str = ""
    semilla: int = 42
    temperatura: float | None = Field(None, ge=0, le=2)  # None = la del proveedor (recomendada en Gemini 3)
    rpm: int = Field(10, ge=0)  # 0 = sin límite
    concurrencia: int = Field(4, ge=1)
    max_llamadas: int = Field(450, ge=1)
    max_reintentos: int = Field(3, ge=0)
    max_intercambios: int = Field(3, ge=1, le=3)
    rumor: str | None = Field(None, min_length=1, max_length=200)  # None = día sin rumor (control)
    plantar: str | None = None  # id del agente; None = lo elige la semilla

    @model_validator(mode="after")
    def _ajustar_al_proveedor(self):
        if self.proveedor == "mock":
            self.rpm = 0  # es local: así config.json refleja lo que de verdad se aplicó
        if self.proveedor == "mock" or not self.modelo:
            self.modelo = MODELOS_POR_DEFECTO[self.proveedor]
        return self


def cargar_config(**argumentos) -> Config:
    """Une .env y argumentos; los argumentos que no son None tienen prioridad."""
    valores = {campo: os.environ[var] for campo, var in VARIABLES.items() if os.environ.get(var)}
    valores.update({campo: v for campo, v in argumentos.items() if v is not None})
    return Config(**valores)
