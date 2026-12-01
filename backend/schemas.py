"""Esquemas de las respuestas del LLM y de los eventos de events.jsonl."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel, BeforeValidator, ConfigDict, Field, TypeAdapter, ValidationInfo, model_validator,
)

from backend.world import Lugar

Accion = Literal["hablar", "moverse", "esperar"]


def _resolver(valor: str, opciones: dict[str, str], campo: str) -> str:
    """Convierte un id o nombre escrito por el modelo en un id permitido."""
    buscado = valor.strip().casefold()
    for identificador, nombre in opciones.items():
        if buscado in (identificador.casefold(), nombre.casefold()):
            return identificador
    permitidos = ", ".join(opciones) or "ninguno"
    raise ValueError(f"{campo} '{valor}' no es válido; opciones: {permitidos}")


VersionRumor = Annotated[str | None, Field(max_length=300)]
# Un pensamiento largo no afecta a la simulación: se recorta en vez de gastar un reintento.
Pensamiento = Annotated[str, BeforeValidator(lambda v: v[:500] if isinstance(v, str) else v)]


class _ConRumor(BaseModel):
    """Coherencia de `contiene_rumor` y `version_rumor`.

    Cada subclase declara los campos: su orden es el orden en que el modelo los genera.
    """

    @model_validator(mode="after")
    def _rumor_coherente(self):
        if self.contiene_rumor and not (self.version_rumor or "").strip():
            raise ValueError("si contiene_rumor es true, version_rumor es obligatorio")
        if not self.contiene_rumor:
            self.version_rumor = None
        return self


class Decision(_ConRumor):
    """Lo que un agente decide hacer en un tick."""

    pensamiento: Pensamiento  # primero: razona antes de elegir
    accion: Accion
    destino: str | None = None
    hablar_con: str | None = None
    mensaje: str | None = Field(None, max_length=500)
    contiene_rumor: bool = False
    version_rumor: VersionRumor = None

    @model_validator(mode="before")
    @classmethod
    def _descartar_sobrantes(cls, datos):
        # Los campos que no corresponden a la acción se ignoran en vez de forzar un reintento.
        if isinstance(datos, dict):
            datos = dict(datos)
            if datos.get("accion") != "hablar":
                for campo in ("hablar_con", "mensaje", "contiene_rumor", "version_rumor"):
                    datos.pop(campo, None)
            if datos.get("accion") != "moverse":
                datos.pop("destino", None)
        return datos

    @model_validator(mode="after")
    def _accion_completa(self, info: ValidationInfo):
        contexto = info.context or {}
        if self.accion == "hablar":
            if not (self.hablar_con or "").strip() or not (self.mensaje or "").strip():
                raise ValueError("para hablar se necesitan hablar_con y mensaje")
            if "presentes" in contexto:
                self.hablar_con = _resolver(self.hablar_con, contexto["presentes"], "hablar_con")
        elif self.accion == "moverse":
            if not (self.destino or "").strip():
                raise ValueError("para moverse se necesita destino")
            if "destinos" in contexto:
                self.destino = _resolver(self.destino, contexto["destinos"], "destino")
        return self


class Respuesta(_ConRumor):
    """Réplica de un agente dentro de una conversación."""

    mensaje: str = Field(min_length=1, max_length=500)
    contiene_rumor: bool = False
    version_rumor: VersionRumor = None
    terminar: bool = False


class _Evento(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tick: int = Field(ge=0)
    hora: str = Field(pattern=r"^\d{2}:00$")


class AgenteInicial(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    nombre: str
    lugar: str


class EventoInicio(_Evento):
    """Incluye mapa y agentes para que el replay no dependa de town.json."""

    tipo: Literal["inicio"] = "inicio"
    lugares: list[Lugar]
    agentes: list[AgenteInicial]


class EventoDecision(_Evento):
    tipo: Literal["decision"] = "decision"
    agente: str
    lugar: str
    accion: Accion
    destino: str | None
    hablar_con: str | None
    mensaje: str | None
    pensamiento: str


class EventoMovimiento(_Evento):
    tipo: Literal["movimiento"] = "movimiento"
    agente: str
    origen: str
    destino: str


class EventoConversacion(_Evento):
    """Un mensaje efectivamente dicho y escuchado."""

    tipo: Literal["conversacion"] = "conversacion"
    lugar: str
    conversacion_id: str
    turno: int = Field(ge=1)
    emisor: str
    receptor: str
    texto: str = Field(min_length=1)
    contiene_rumor: bool
    version_rumor: str | None

    @model_validator(mode="after")
    def _rumor_coherente(self):
        if self.contiene_rumor != bool(self.version_rumor):
            raise ValueError("version_rumor debe existir si y solo si contiene_rumor es true")
        return self


class EventoError(_Evento):
    tipo: Literal["error"] = "error"
    agente: str
    detalle: str


class EventoFin(_Evento):
    tipo: Literal["fin"] = "fin"
    estado: Literal["completada", "tope_alcanzado", "cuota_agotada", "sin_respuesta"]


Evento = Annotated[
    EventoInicio | EventoDecision | EventoMovimiento | EventoConversacion | EventoError | EventoFin,
    Field(discriminator="tipo"),
]
ADAPTADOR_EVENTO = TypeAdapter(Evento)
