"""Proveedor Gemini (API de Google AI Studio)."""

import importlib
import json
import re

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from backend.llm.base import CuotaAgotada, ErrorFatal, ErrorLLM, ErrorTransitorio, LLMClient

MAX_TOKENS_SALIDA = 2048
# Palabras de JSON Schema que Gemini no usa o no hace cumplir; pydantic las valida después.
CLAVES_SOBRANTES = {"title", "default", "minLength", "maxLength"}


def _errores_de_red() -> tuple[type[BaseException], ...]:
    # Según su versión, el SDK usa httpx o httpx2.
    tipos: list[type[BaseException]] = [OSError]
    for nombre in ("httpx", "httpx2"):
        try:
            tipos.append(importlib.import_module(nombre).TransportError)
        except ImportError:
            pass
    return tuple(tipos)


ERRORES_DE_RED = _errores_de_red()


def esquema_para_gemini(esquema: type[BaseModel]) -> dict:
    """JSON Schema limpio y con todos los campos obligatorios, para que el modelo no omita ninguno."""

    def limpiar(nodo):
        if isinstance(nodo, dict):
            return {k: limpiar(v) for k, v in nodo.items() if k not in CLAVES_SOBRANTES}
        if isinstance(nodo, list):
            return [limpiar(v) for v in nodo]
        return nodo

    limpio = limpiar(esquema.model_json_schema())
    limpio["required"] = list(limpio["properties"])
    return limpio


class GeminiClient(LLMClient):
    """Llama a generate_content pidiendo JSON con esquema."""

    proveedor = "gemini"

    def __init__(self, modelo: str, api_key: str, cliente=None, **opciones):
        super().__init__(modelo=modelo, **opciones)
        self._api_key = api_key
        # attempts=1: los reintentos los hace LLMClient, que sí respeta el tope y la tasa.
        self._cliente = cliente or genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
        )

    def _configuracion(self, sistema: str, esquema: type[BaseModel]) -> types.GenerateContentConfig:
        opciones = {
            "system_instruction": sistema,
            "response_mime_type": "application/json",
            "response_json_schema": esquema_para_gemini(esquema),
            "max_output_tokens": MAX_TOKENS_SALIDA,
        }
        if self.temperatura is not None:
            opciones["temperature"] = self.temperatura
        if self.modelo.startswith("gemini-3"):
            # Razonamiento mínimo: menos espera y menos tokens facturados.
            opciones["thinking_config"] = types.ThinkingConfig(thinking_level="minimal")
        return types.GenerateContentConfig(**opciones)

    async def _llamar(self, sistema, prompt, esquema, contexto) -> str:
        try:
            respuesta = await self._cliente.aio.models.generate_content(
                model=self.modelo, contents=prompt, config=self._configuracion(sistema, esquema)
            )
        except errors.APIError as error:
            # `from None`: el error original no debe acabar impreso con datos de la petición.
            raise self._traducir(error) from None
        except ERRORES_DE_RED as error:
            raise ErrorTransitorio(f"error de red ({type(error).__name__})") from None

        uso = respuesta.usage_metadata
        if uso:
            self.tokens_entrada += uso.prompt_token_count or 0
            self.tokens_salida += (uso.candidates_token_count or 0) + (uso.thoughts_token_count or 0)
        if not respuesta.text:
            candidatos = respuesta.candidates or []
            motivo = candidatos[0].finish_reason if candidatos else respuesta.prompt_feedback
            raise ErrorLLM(f"Gemini no devolvió texto (motivo: {motivo})")
        return respuesta.text

    def _traducir(self, error: errors.APIError) -> Exception:
        mensaje = f"{error.code} {error.status}: {error.message}".replace(self._api_key, "***")
        detalles = json.dumps(error.details, default=str)
        if error.code == 429:
            if "PerDay" in detalles:
                return CuotaAgotada(f"se agotó la cuota diaria de Gemini. {mensaje}")
            espera = re.search(r'"retryDelay":\s*"([\d.]+)s"', detalles)
            return ErrorTransitorio(mensaje, esperar=float(espera.group(1)) if espera else None)
        if error.code == 408 or error.code >= 500:
            return ErrorTransitorio(mensaje)
        return ErrorFatal(mensaje)
