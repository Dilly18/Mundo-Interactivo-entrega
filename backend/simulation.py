"""Bucle de ticks: decidir, conversar y moverse."""

import asyncio
import random
from collections.abc import Callable

from backend.agent import Agente
from backend.config import Config
from backend.conversation import IMPORTANCIA_RUMOR, Turno, conversar
from backend.llm import CorteDeCorrida, ErrorLLM, LLMClient, SinRespuesta
from backend.rumor import Rastreador
from backend.schemas import (
    AgenteInicial, Decision, EventoConversacion, EventoDecision, EventoError, EventoFin,
    EventoInicio, EventoMovimiento, EventoRumor,
)
from backend.world import Personaje, Pueblo

IMPORTANCIA_LLEGADA = 2


def elegir_plantado(config: Config, ids: list[str]) -> str:
    """Agente que recibe el rumor: el pedido o uno elegido por la semilla."""
    if config.plantar:
        if config.plantar not in ids:
            raise ValueError(f"no se puede plantar el rumor en '{config.plantar}'; agentes: {', '.join(ids)}")
        return config.plantar
    return random.Random(f"{config.semilla}-plantar").choice(sorted(ids))


class Simulacion:
    """Un día del pueblo. Cada evento se entrega a `emitir` en orden."""

    def __init__(
        self, pueblo: Pueblo, personajes: list[Personaje], llm: LLMClient, config: Config,
        emitir: Callable[[object], None],
    ):
        self.pueblo = pueblo
        self.llm = llm
        self.config = config
        self.emitir = emitir
        self.agentes = {
            p.id: Agente(p, p.lugar_segun_horario(pueblo.hora_inicio)) for p in personajes
        }
        self.nombres = {a.id: a.nombre for a in self.agentes.values()}
        self.destinos = {l.id: l.nombre for l in pueblo.lugares}
        self.total_ticks = pueblo.hora_fin - pueblo.hora_inicio
        self.plantado = elegir_plantado(config, list(self.agentes)) if config.rumor else None
        self.rastreador = Rastreador(config.rumor, self.plantado) if config.rumor else None

    def _hora(self, tick: int) -> str:
        return f"{self.pueblo.hora_inicio + tick:02d}:00"

    async def correr(self) -> str:
        """Corre el día completo y devuelve el estado final."""
        self.emitir(EventoInicio(
            tick=0,
            hora=self._hora(0),
            lugares=self.pueblo.lugares,
            agentes=[AgenteInicial(id=a.id, nombre=a.nombre, lugar=a.lugar) for a in self.agentes.values()],
        ))
        if self.rastreador:
            self.emitir(EventoRumor(tick=0, hora=self._hora(0), agente=self.plantado, texto=self.config.rumor))
            # Le llega como algo que oyó; el pueblo no simula el suceso.
            self.agentes[self.plantado].memoria.agregar(
                0, f"[antes de las {self._hora(0)}] Oí decir: «{self.config.rumor}»", IMPORTANCIA_RUMOR
            )
        estado = "completada"
        for tick in range(self.total_ticks):
            try:
                await self.paso(tick)
            except CorteDeCorrida as corte:
                estado = corte.estado
                break
        self.emitir(EventoFin(tick=tick, hora=self._hora(tick), estado=estado))
        return estado

    async def paso(self, tick: int) -> None:
        """Un tick: decisiones simultáneas, conversaciones donde están y luego movimientos."""
        hora = self._hora(tick)
        decisiones = await self._decidir(tick, hora)
        await self._conversaciones(tick, hora, decisiones)
        self._mover(tick, hora, decisiones)

    async def _decidir(self, tick: int, hora: str) -> dict[str, Decision]:
        peticiones = []
        for agente in self.agentes.values():
            presentes = {
                o.id: o.nombre for o in self.agentes.values() if o.lugar == agente.lugar and o.id != agente.id
            }
            rutina = agente.personaje.lugar_segun_horario(self.pueblo.hora_inicio + tick)
            peticiones.append(self.llm.generar_json(
                agente.perfil(self.nombres),
                agente.prompt_decision(hora, self.destinos[agente.lugar], presentes, self.destinos, rutina),
                Decision,
                {
                    "agente": agente.id,
                    "lugar": agente.lugar,
                    "presentes": presentes,
                    "destinos": self.destinos,
                    "rutina": rutina,
                    "gusto_chisme": agente.personaje.gusto_chisme,
                    # Solo lo usa MockClient para poder repetir el rumor sin internet.
                    "rumor": self.rastreador.version_oida.get(agente.id) if self.rastreador else None,
                },
            ))
        resultados = await asyncio.gather(*peticiones, return_exceptions=True)

        decisiones = {}
        corte = None
        fallos = 0
        for agente, resultado in zip(self.agentes.values(), resultados):
            if isinstance(resultado, CorteDeCorrida):
                corte = resultado
                continue
            if isinstance(resultado, ErrorLLM):
                fallos += 1
                self.emitir(EventoError(tick=tick, hora=hora, agente=agente.id, detalle=str(resultado)))
                resultado = Decision(accion="esperar", pensamiento="(sin respuesta)")
            elif isinstance(resultado, BaseException):
                raise resultado  # un error de programación no se disimula
            decisiones[agente.id] = resultado
            self.emitir(EventoDecision(
                tick=tick, hora=hora, agente=agente.id, lugar=agente.lugar,
                **resultado.model_dump(include={"accion", "destino", "hablar_con", "mensaje", "pensamiento"}),
            ))
        if corte:
            raise corte
        if fallos == len(self.agentes):
            raise SinRespuesta("ningún agente obtuvo respuesta")
        return decisiones

    def _formar_parejas(self, tick: int, decisiones: dict[str, Decision]) -> list[tuple[Agente, Agente]]:
        """Cada agente participa como máximo en una conversación; el desempate depende de la semilla."""
        orden = list(decisiones)
        random.Random(f"{self.config.semilla}-{tick}").shuffle(orden)
        ocupados: set[str] = set()
        parejas = []
        for id_agente in orden:
            decision = decisiones[id_agente]
            otro = decision.hablar_con
            if decision.accion != "hablar" or id_agente in ocupados or otro in ocupados:
                continue
            a, b = self.agentes[id_agente], self.agentes.get(otro)
            if b is None or b is a or a.lugar != b.lugar:
                continue
            ocupados.update((a.id, b.id))
            parejas.append((a, b))
        return parejas

    async def _conversaciones(self, tick: int, hora: str, decisiones: dict[str, Decision]) -> None:
        parejas = self._formar_parejas(tick, decisiones)
        registros: list[list[Turno]] = [[] for _ in parejas]
        resultados = await asyncio.gather(
            *(
                conversar(
                    self.llm, a, b, decisiones[a.id], self.nombres, tick, hora, self.destinos[a.lugar],
                    self.config.max_intercambios, turnos,
                )
                for (a, b), turnos in zip(parejas, registros)
            ),
            return_exceptions=True,
        )
        corte = next((r for r in resultados if isinstance(r, CorteDeCorrida)), None)
        if self.rastreador and not corte:
            try:
                registros = await self.rastreador.clasificar(self.llm, registros, self.nombres)
            except CorteDeCorrida as error:
                corte = error  # lo ya dicho se registra sin etiqueta antes de cortar
            except ErrorLLM as error:
                self.emitir(EventoError(tick=tick, hora=hora, agente="juez", detalle=str(error)))
        for numero, ((a, b), turnos, resultado) in enumerate(zip(parejas, registros, resultados), start=1):
            for indice, turno in enumerate(turnos, start=1):
                self.emitir(EventoConversacion(
                    tick=tick, hora=hora, lugar=a.lugar, conversacion_id=f"t{tick:02d}-c{numero}",
                    turno=indice, **vars(turno),
                ))
            if isinstance(resultado, ErrorLLM):
                # Le tocaba hablar a quien no dijo el último turno anotado.
                fallo = a.id if turnos[-1].emisor == b.id else b.id
                self.emitir(EventoError(tick=tick, hora=hora, agente=fallo, detalle=str(resultado)))
            elif isinstance(resultado, BaseException):
                raise resultado
        if corte:
            raise corte

    def _mover(self, tick: int, hora: str, decisiones: dict[str, Decision]) -> None:
        llegaron = []
        for id_agente, decision in decisiones.items():
            agente = self.agentes[id_agente]
            if decision.accion == "moverse" and decision.destino != agente.lugar:
                self.emitir(EventoMovimiento(
                    tick=tick, hora=hora, agente=agente.id, origen=agente.lugar, destino=decision.destino,
                ))
                agente.lugar = decision.destino
                llegaron.append(agente)
        for agente in llegaron:
            vistos = [o.nombre for o in self.agentes.values() if o.lugar == agente.lugar and o is not agente]
            compania = f"vi a {', '.join(vistos)}" if vistos else "no había nadie más"
            agente.memoria.agregar(
                tick, f"[{hora}] Llegué a {self.destinos[agente.lugar]} y {compania}.", IMPORTANCIA_LLEGADA
            )
