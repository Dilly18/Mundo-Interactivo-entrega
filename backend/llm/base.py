"""Interfaz común: caché, límite de tasa, tope de llamadas, reintentos y validación."""

import asyncio
import hashlib
import json
import time
from abc import ABC, abstractmethod
from collections import deque
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

Modelo = TypeVar("Modelo", bound=BaseModel)


class ErrorLLM(Exception):
    """No se pudo obtener una respuesta válida."""


class ErrorTransitorio(Exception):
    """Fallo que vale la pena reintentar (límite de tasa, error 5xx, red)."""

    def __init__(self, mensaje: str, esperar: float | None = None):
        super().__init__(mensaje)
        self.esperar = esperar


class ErrorFatal(Exception):
    """La API rechaza la petición (key, modelo, permisos): reintentar no sirve."""


class CorteDeCorrida(Exception):
    """La corrida debe terminar antes de tiempo, guardando lo hecho."""

    estado: str


class TopeAlcanzado(CorteDeCorrida):
    """Se llegó al máximo de llamadas a la API de la corrida."""

    estado = "tope_alcanzado"


class CuotaAgotada(CorteDeCorrida):
    """El proveedor ya no acepta más llamadas hoy."""

    estado = "cuota_agotada"


class SinRespuesta(CorteDeCorrida):
    """Ningún agente obtuvo respuesta en un tick: seguir solo gastaría cuota."""

    estado = "sin_respuesta"


class LimitadorTasa:
    """Permite como máximo `rpm` llamadas en cualquier ventana de 60 segundos."""

    def __init__(self, rpm: int, reloj=time.monotonic, dormir=asyncio.sleep):
        self.rpm = rpm
        self._reloj = reloj
        self._dormir = dormir
        self._marcas: deque[float] = deque()
        self._candado = asyncio.Lock()

    async def esperar_turno(self) -> None:
        if self.rpm <= 0:
            return
        async with self._candado:
            while True:
                ahora = self._reloj()
                while self._marcas and ahora - self._marcas[0] >= 60:
                    self._marcas.popleft()
                if len(self._marcas) < self.rpm:
                    self._marcas.append(ahora)
                    return
                await self._dormir(60 - (ahora - self._marcas[0]))


class LLMClient(ABC):
    """Cada proveedor implementa solo `_llamar`; todo lo demás vive aquí."""

    proveedor = "base"

    def __init__(
        self,
        modelo: str,
        semilla: int = 42,
        temperatura: float | None = None,
        carpeta_cache: Path | None = None,
        rpm: int = 0,
        concurrencia: int = 4,
        max_llamadas: int = 450,
        max_reintentos: int = 3,
        espera_base: float = 2.0,
        tiempo_limite: float = 60.0,
        dormir=asyncio.sleep,
    ):
        self.modelo = modelo
        self.semilla = semilla
        self.temperatura = temperatura
        self.carpeta_cache = Path(carpeta_cache) if carpeta_cache else None
        self.max_llamadas = max_llamadas
        self.max_reintentos = max_reintentos
        self.espera_base = espera_base
        self.tiempo_limite = tiempo_limite
        self._dormir = dormir
        self._limitador = LimitadorTasa(rpm, dormir=dormir)
        self._semaforo = asyncio.Semaphore(concurrencia)
        self.llamadas = 0
        self.aciertos_cache = 0
        self.respuestas_invalidas = 0
        self.errores_transitorios = 0
        self.tokens_entrada = 0
        self.tokens_salida = 0
        self._bloqueo: Exception | None = None  # fallo que afecta a todas las llamadas siguientes

    @abstractmethod
    async def _llamar(self, sistema: str, prompt: str, esquema: type[BaseModel], contexto: dict) -> str:
        """Hace una llamada y devuelve el texto crudo (se espera JSON)."""

    async def generar_json(
        self, sistema: str, prompt: str, esquema: type[Modelo], contexto: dict | None = None
    ) -> Modelo:
        """Devuelve una instancia validada de `esquema`; reintenta si la respuesta es inválida."""
        contexto = contexto or {}
        prompt_actual = prompt
        for intento in range(self.max_reintentos + 1):
            ruta = self._ruta_cache(sistema, prompt_actual, esquema, intento)
            texto = self._leer_cache(ruta)
            if texto is None:
                texto = await self._llamar_con_limites(sistema, prompt_actual, esquema, contexto)
                # También se guardan las inválidas: así repetir una corrida sigue el mismo camino.
                self._guardar_cache(ruta, texto)
            else:
                self.aciertos_cache += 1
            try:
                return esquema.model_validate_json(texto, context=contexto)
            except ValidationError as error:
                self.respuestas_invalidas += 1
                detalle = "; ".join(e["msg"] for e in error.errors())
                prompt_actual = (
                    f"{prompt}\n\nTu respuesta anterior no fue válida: {detalle}. "
                    "Responde solo con el JSON corregido."
                )
        raise ErrorLLM(f"respuesta inválida tras {self.max_reintentos + 1} intentos: {detalle}")

    async def _llamar_con_limites(self, sistema, prompt, esquema, contexto) -> str:
        for intento in range(self.max_reintentos + 1):
            async with self._semaforo:
                if self._bloqueo:
                    raise self._bloqueo
                if self.llamadas >= self.max_llamadas:
                    raise TopeAlcanzado(f"se alcanzó el tope de {self.max_llamadas} llamadas")
                self.llamadas += 1  # los intentos fallidos también gastan cuota
                await self._limitador.esperar_turno()
                try:
                    return await asyncio.wait_for(
                        self._llamar(sistema, prompt, esquema, contexto), self.tiempo_limite
                    )
                except (ErrorTransitorio, TimeoutError) as error:
                    self.errores_transitorios += 1
                    fallo = error
                except (CuotaAgotada, ErrorFatal) as error:
                    self._bloqueo = error
                    raise
            if intento < self.max_reintentos:
                sugerida = getattr(fallo, "esperar", None)
                await self._dormir(sugerida or self.espera_base * 2**intento)
        raise ErrorLLM(f"la API falló {self.max_reintentos + 1} veces: {str(fallo) or type(fallo).__name__}")

    def _ruta_cache(self, sistema, prompt, esquema, intento) -> Path | None:
        if not self.carpeta_cache:
            return None
        clave = json.dumps(
            [self.proveedor, self.modelo, self.temperatura, self.semilla, intento,
             esquema.model_json_schema(), sistema, prompt],
            ensure_ascii=False, sort_keys=True,
        )
        return self.carpeta_cache / f"{hashlib.sha256(clave.encode('utf-8')).hexdigest()}.json"

    @staticmethod
    def _leer_cache(ruta: Path | None) -> str | None:
        if not ruta or not ruta.exists():
            return None
        try:
            return json.loads(ruta.read_text(encoding="utf-8"))["respuesta"]
        except (ValueError, KeyError):
            return None  # entrada dañada: se vuelve a pedir

    @staticmethod
    def _guardar_cache(ruta: Path | None, texto: str) -> None:
        if not ruta:
            return
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        temporal.write_text(json.dumps({"respuesta": texto}, ensure_ascii=False), encoding="utf-8")
        temporal.replace(ruta)
