"""Comprueba la key y el modelo de Gemini con dos llamadas: python -m backend.probar"""

import asyncio
import sys
import time

from dotenv import load_dotenv

from backend.agent import Agente
from backend.config import RAIZ, RUTA_PUEBLO, cargar_config
from backend.llm import CorteDeCorrida, ErrorFatal, ErrorLLM, LLMClient, crear_cliente
from backend.schemas import Decision, Respuesta
from backend.world import Pueblo, cargar_pueblo


async def probar(llm: LLMClient, pueblo: Pueblo) -> None:
    """Pide una decisión y una réplica con los mismos prompts y esquemas de la simulación."""
    rosa, chuy = (Agente(p, "panaderia") for p in pueblo.elegir_personajes("rosa,chuy"))
    nombres = {a.id: a.nombre for a in (rosa, chuy)}
    destinos = {l.id: l.nombre for l in pueblo.lugares}
    decision = await llm.generar_json(
        rosa.perfil(nombres),
        rosa.prompt_decision("08:00", destinos["panaderia"], {chuy.id: chuy.nombre}, destinos, "panaderia"),
        Decision,
        {"presentes": {chuy.id: chuy.nombre}, "destinos": destinos},
    )
    print(f"1) Decisión de {rosa.nombre}: {decision.model_dump_json()}")
    saludo = decision.mensaje or "Buenos días, Don Chuy."
    respuesta = await llm.generar_json(
        chuy.perfil(nombres),
        chuy.prompt_respuesta("08:00", destinos["panaderia"], rosa.nombre, [f"{rosa.nombre}: «{saludo}»"]),
        Respuesta,
    )
    print(f"2) Réplica de {chuy.nombre}: {respuesta.model_dump_json()}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(RAIZ / ".env")
    try:
        config = cargar_config(proveedor="gemini", max_reintentos=1, max_llamadas=6)
        llm = crear_cliente(config)
    except ValueError as error:
        print(f"Error de configuración: {error}", file=sys.stderr)
        return 2
    llm.carpeta_cache = None  # la prueba debe llegar de verdad a la API

    print(f"Probando {config.modelo}...")
    inicio = time.monotonic()
    try:
        asyncio.run(probar(llm, cargar_pueblo(RUTA_PUEBLO)))
    except (ErrorFatal, ErrorLLM, CorteDeCorrida) as error:
        print(f"La prueba falló: {error}\nRevisa docs/tutorial_gemini.md.", file=sys.stderr)
        return 1
    print(f"Todo bien: {llm.llamadas} llamadas en {time.monotonic() - inicio:.1f} s, "
          f"{llm.tokens_entrada} tokens de entrada y {llm.tokens_salida} de salida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
