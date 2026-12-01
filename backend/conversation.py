"""Conversación entre dos agentes dentro de un tick."""

from dataclasses import dataclass

from backend.agent import Agente
from backend.llm import LLMClient
from backend.schemas import Decision, Respuesta

IMPORTANCIA_DICHO = 4
IMPORTANCIA_ESCUCHADO = 5
IMPORTANCIA_RUMOR = 8


@dataclass(frozen=True)
class Turno:
    emisor: str
    receptor: str
    texto: str
    contiene_rumor: bool
    version_rumor: str | None
    # Las llena el juez del rumor plantado (backend/rumor.py) al terminar el tick.
    sobre_rumor: bool | None = None
    deformacion: int | None = None
    cambios: str | None = None


async def conversar(
    llm: LLMClient,
    iniciador: Agente,
    receptor: Agente,
    apertura: Decision,
    nombres: dict[str, str],
    tick: int,
    hora: str,
    lugar: str,
    max_intercambios: int,
    turnos: list[Turno],
) -> None:
    """Intercambia hasta `max_intercambios` pares de mensajes y los anota en `turnos`.

    `turnos` se llena sobre la marcha para no perder lo ya dicho si una llamada falla.
    """
    dialogo: list[str] = []

    def decir(emisor: Agente, oyente: Agente, texto: str, contiene: bool, version: str | None) -> None:
        turnos.append(Turno(emisor.id, oyente.id, texto, contiene, version))
        dialogo.append(f"{emisor.nombre}: «{texto}»")
        emisor.memoria.agregar(
            tick, f"[{hora}, {lugar}] Le dije a {oyente.nombre}: «{texto}»",
            IMPORTANCIA_RUMOR if contiene else IMPORTANCIA_DICHO,
        )
        oyente.memoria.agregar(
            tick, f"[{hora}, {lugar}] {emisor.nombre} me dijo: «{texto}»",
            IMPORTANCIA_RUMOR if contiene else IMPORTANCIA_ESCUCHADO,
        )

    decir(iniciador, receptor, apertura.mensaje, apertura.contiene_rumor, apertura.version_rumor)
    hablante, oyente = receptor, iniciador
    # La apertura ya es el primer mensaje del primer intercambio.
    for _ in range(2 * max_intercambios - 1):
        respuesta = await llm.generar_json(
            hablante.perfil(nombres),
            hablante.prompt_respuesta(hora, lugar, oyente.nombre, dialogo),
            Respuesta,
            {"agente": hablante.id, "interlocutor": oyente.nombre},
        )
        decir(hablante, oyente, respuesta.mensaje, respuesta.contiene_rumor, respuesta.version_rumor)
        if respuesta.terminar:
            break
        hablante, oyente = oyente, hablante
