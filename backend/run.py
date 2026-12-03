"""Corre un día del pueblo desde la consola: python -m backend.run"""

import argparse
import asyncio
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from backend.config import CARPETA_CORRIDAS, RAIZ, RUTA_PUEBLO, Config, cargar_config
from backend.filtro import revisar_rumor
from backend.llm import ErrorFatal, LLMClient, crear_cliente
from backend.logger import RegistroCorrida, leer_eventos
from backend.simulation import Simulacion, elegir_plantado
from backend.world import Personaje, Pueblo, cargar_pueblo


async def ejecutar_corrida(
    config: Config, pueblo: Pueblo, personajes: list[Personaje], carpeta: Path = CARPETA_CORRIDAS,
    al_evento=None, llm: LLMClient | None = None,
) -> RegistroCorrida:
    """Ejecuta una corrida completa y la deja guardada en disco."""
    llm = llm or crear_cliente(config)
    registro = RegistroCorrida(carpeta, f"{config.proveedor}-s{config.semilla}", {
        "semilla": config.semilla,
        "proveedor": config.proveedor,
        "modelo": config.modelo,
        "parametros": config.model_dump(exclude={"semilla", "proveedor", "modelo"}),
        "personalidades": [p.model_dump(exclude={"horario", "relaciones"}) for p in personajes],
    })

    def emitir(evento):
        registro.registrar(evento)
        if al_evento:
            al_evento(evento)

    inicio = time.monotonic()
    estado = "interrumpida"
    try:
        estado = await Simulacion(pueblo, personajes, llm, config, emitir).correr()
    finally:
        registro.cerrar(estado, {
            "llamadas": llm.llamadas,
            "aciertos_cache": llm.aciertos_cache,
            "respuestas_invalidas": llm.respuestas_invalidas,
            "errores_transitorios": llm.errores_transitorios,
            "tokens_entrada": llm.tokens_entrada,
            "tokens_salida": llm.tokens_salida,
            "duracion_segundos": round(time.monotonic() - inicio, 2),
        })
    return registro


def preparar_corrida(
    proveedor: str | None = None, agentes: str | None = None, semilla: int | None = None,
    intercambios: int | None = None, max_llamadas: int | None = None, rumor: str | None = None,
    plantar: str | None = None, sin_rumor: bool = False,
) -> tuple[Config, Pueblo, list[Personaje], LLMClient]:
    """Valida los parámetros (consola o página) y arma config, pueblo, personajes y cliente.

    Lanza ValueError con un mensaje para el usuario si algo no es válido.
    """
    pueblo = cargar_pueblo(RUTA_PUEBLO)
    if sin_rumor and (rumor or plantar):
        raise ValueError("--sin-rumor no se combina con --rumor ni --plantar")
    config = cargar_config(
        proveedor=proveedor, semilla=semilla, max_intercambios=intercambios, max_llamadas=max_llamadas,
        plantar=plantar or None, rumor=None if sin_rumor else ((rumor or "").strip() or pueblo.rumor_prueba),
    )
    personajes = pueblo.elegir_personajes(agentes)
    if config.rumor:
        revisar_rumor(config.rumor)
        elegir_plantado(config, [p.id for p in personajes])
    return config, pueblo, personajes, crear_cliente(config)


def estimar_llamadas(ticks: int, agentes: int, intercambios: int, con_rumor: bool = False) -> int:
    """Máximo de llamadas sin reintentos: decisiones, réplicas con todos en parejas y un juicio por tick."""
    return ticks * (agentes + agentes // 2 * (2 * intercambios - 1) + con_rumor)


def impresor(pueblo: Pueblo, ver_pensamientos: bool):
    """Devuelve una función que escribe cada evento en la consola de forma legible."""
    personas = {p.id: p.nombre for p in pueblo.personajes}
    lugares = {l.id: l.nombre for l in pueblo.lugares}
    hora_actual = [None]

    def imprimir(e):
        if e.tipo != "inicio" and e.hora != hora_actual[0]:
            hora_actual[0] = e.hora
            print(f"\n===== {e.hora} =====")
        if e.tipo == "inicio":
            print("Inicio: " + ", ".join(f"{a.nombre} en {lugares[a.lugar]}" for a in e.agentes))
        elif e.tipo == "rumor":
            print(f"Rumor plantado en {personas[e.agente]}: «{e.texto}»")
        elif e.tipo == "decision" and ver_pensamientos:
            print(f"  ({personas[e.agente]} piensa: {e.pensamiento})")
        elif e.tipo == "conversacion":
            marca = ""
            if e.sobre_rumor:
                marca = " [RUMOR" + (f", deformación {e.deformacion}/10" if e.deformacion is not None else "") + "]"
            elif e.contiene_rumor:
                marca = " [otro chisme]"
            print(f"  {lugares[e.lugar]} | {personas[e.emisor]} -> {personas[e.receptor]}: {e.texto}{marca}")
        elif e.tipo == "movimiento":
            print(f"  * {personas[e.agente]}: {lugares[e.origen]} -> {lugares[e.destino]}")
        elif e.tipo == "error":
            print(f"  ! Error de {personas.get(e.agente, e.agente)}: {e.detalle}")
        elif e.tipo == "fin":
            print(f"\nFin: {e.estado}")

    return imprimir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Corre un día de Mundo Interactivo.")
    parser.add_argument("--provider", choices=["mock", "gemini", "anthropic"], help="por defecto: LLM_PROVIDER o mock")
    parser.add_argument("--agentes", help="cantidad (3) o ids separados por comas; por defecto todos")
    parser.add_argument("--semilla", type=int)
    parser.add_argument("--intercambios", type=int, choices=[1, 2, 3])
    parser.add_argument("--max-llamadas", type=int)
    parser.add_argument("--pensamientos", action="store_true", help="muestra lo que piensa cada agente")
    parser.add_argument("--rumor", help="texto libre de hasta 200 caracteres; por defecto el rumor de prueba")
    parser.add_argument("--plantar", help="id del agente que oye el rumor; por defecto lo elige la semilla")
    parser.add_argument("--sin-rumor", action="store_true", help="día de control, sin rumor plantado")
    parser.add_argument("--salida", type=Path, default=CARPETA_CORRIDAS)
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(RAIZ / ".env")
    try:
        config, pueblo, personajes, llm = preparar_corrida(
            proveedor=args.provider, agentes=args.agentes, semilla=args.semilla, intercambios=args.intercambios,
            max_llamadas=args.max_llamadas, rumor=args.rumor, plantar=args.plantar, sin_rumor=args.sin_rumor,
        )
    except ValueError as error:
        print(f"Error de configuración: {error}", file=sys.stderr)
        return 2

    if config.proveedor != "mock":
        maximo = estimar_llamadas(
            pueblo.hora_fin - pueblo.hora_inicio, len(personajes), config.max_intercambios, bool(config.rumor)
        )
        ritmo = f"; a {config.rpm} por minuto, hasta {maximo / config.rpm:.0f} min" if config.rpm else ""
        print(f"{config.proveedor} ({config.modelo}): hasta {maximo} llamadas{ritmo}. Tope: {config.max_llamadas}.")
        if maximo > config.max_llamadas:
            print("Aviso: el tope puede cortar la corrida antes de terminar el día.")

    try:
        registro = asyncio.run(ejecutar_corrida(
            config, pueblo, personajes, args.salida, impresor(pueblo, args.pensamientos), llm
        ))
    except ErrorFatal as error:
        print(f"\nLa API rechazó la petición: {error}\nRevisa tu key y el modelo (docs/tutorial_gemini.md).",
              file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print("\nCorrida interrumpida; lo registrado quedó en disco.", file=sys.stderr)
        return 130

    eventos = leer_eventos(registro.ruta_eventos)
    conteo = Counter(e.tipo for e in eventos)
    completada = eventos[-1].tipo == "fin" and eventos[-1].estado == "completada"
    print(f"\nCorrida guardada en: {registro.carpeta}")
    print(f"events.jsonl válido: {len(eventos)} eventos ({', '.join(f'{k}={v}' for k, v in sorted(conteo.items()))})")
    print(f"Llamadas al LLM: {llm.llamadas} | aciertos de caché: {llm.aciertos_cache}")
    if config.proveedor != "mock":
        print(f"Tokens: {llm.tokens_entrada} de entrada, {llm.tokens_salida} de salida | "
              f"respuestas inválidas: {llm.respuestas_invalidas} | errores transitorios: {llm.errores_transitorios}")
        if not completada:
            print("Para continuar, repite el mismo comando: lo ya respondido sale de la caché sin gastar cuota.")
    return 0 if completada and not conteo["error"] else 1


if __name__ == "__main__":
    sys.exit(main())
