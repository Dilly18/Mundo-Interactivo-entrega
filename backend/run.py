"""Corre un día del pueblo desde la consola: python -m backend.run"""

import argparse
import asyncio
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from backend.config import CARPETA_CORRIDAS, RAIZ, RUTA_PUEBLO, Config, cargar_config
from backend.llm import LLMClient, crear_cliente
from backend.logger import RegistroCorrida, leer_eventos
from backend.simulation import Simulacion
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
            "duracion_segundos": round(time.monotonic() - inicio, 2),
        })
    return registro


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
        elif e.tipo == "decision" and ver_pensamientos:
            print(f"  ({personas[e.agente]} piensa: {e.pensamiento})")
        elif e.tipo == "conversacion":
            marca = " [RUMOR]" if e.contiene_rumor else ""
            print(f"  {lugares[e.lugar]} | {personas[e.emisor]} -> {personas[e.receptor]}: {e.texto}{marca}")
        elif e.tipo == "movimiento":
            print(f"  * {personas[e.agente]}: {lugares[e.origen]} -> {lugares[e.destino]}")
        elif e.tipo == "error":
            print(f"  ! Error de {personas[e.agente]}: {e.detalle}")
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
    parser.add_argument("--salida", type=Path, default=CARPETA_CORRIDAS)
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(RAIZ / ".env")
    try:
        config = cargar_config(
            proveedor=args.provider, semilla=args.semilla, max_intercambios=args.intercambios,
            max_llamadas=args.max_llamadas,
        )
        pueblo = cargar_pueblo(RUTA_PUEBLO)
        personajes = pueblo.elegir_personajes(args.agentes)
        llm = crear_cliente(config)
    except ValueError as error:
        print(f"Error de configuración: {error}", file=sys.stderr)
        return 2

    registro = asyncio.run(ejecutar_corrida(
        config, pueblo, personajes, args.salida, impresor(pueblo, args.pensamientos), llm
    ))
    eventos = leer_eventos(registro.ruta_eventos)
    conteo = Counter(e.tipo for e in eventos)
    print(f"\nCorrida guardada en: {registro.carpeta}")
    print(f"events.jsonl válido: {len(eventos)} eventos ({', '.join(f'{k}={v}' for k, v in sorted(conteo.items()))})")
    print(f"Llamadas al LLM: {llm.llamadas} | aciertos de caché: {llm.aciertos_cache}")
    return 0 if eventos[-1].tipo == "fin" and not conteo["error"] else 1


if __name__ == "__main__":
    sys.exit(main())
