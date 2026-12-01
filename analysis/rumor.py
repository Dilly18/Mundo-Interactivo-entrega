"""Propagación, grafo y deformación del rumor plantado en una corrida.

Uso: python -m analysis.rumor [carpeta de la corrida]   (por defecto, la más reciente)
Deja en la carpeta: rumor_mensajes.csv, rumor_propagacion.csv y rumor_grafo.png.
"""

import argparse
import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo guarda la imagen
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import pandas as pd  # noqa: E402

from backend.config import CARPETA_CORRIDAS  # noqa: E402
from backend.logger import leer_eventos  # noqa: E402

# Paleta validada (skill dataviz): categóricos 1 y 2, gris neutro y tintas de texto.
COLOR_PLANTADO = "#f47230"
COLOR_EXPUESTO = "#257de0"
COLOR_NO_EXPUESTO = "#d9d9d9"
TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"


def _palabras(texto: str) -> list[str]:
    sin_acentos = unicodedata.normalize("NFKD", texto.casefold()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", sin_acentos)


def similitud(original: str, version: str) -> float:
    """Parecido palabra por palabra entre 0 (nada) y 1 (igual); medida objetiva, sin LLM."""
    return round(SequenceMatcher(None, _palabras(original), _palabras(version)).ratio(), 3)


def cargar(carpeta: Path) -> tuple[dict, list]:
    """config.json y eventos validados de una corrida."""
    config = json.loads((carpeta / "config.json").read_text(encoding="utf-8"))
    return config, leer_eventos(carpeta / "events.jsonl")


def analizar(eventos: list) -> dict:
    """Tablas de mensajes y de propagación, más el grafo de quién se lo contó a quién."""
    inicio = next(e for e in eventos if e.tipo == "inicio")
    plantado = next((e for e in eventos if e.tipo == "rumor"), None)
    if plantado is None:
        raise ValueError("esta corrida no tiene rumor plantado (¿se corrió con --sin-rumor o antes de la Fase 3?)")
    nombres = {a.id: a.nombre for a in inicio.agentes}
    rumor = plantado.texto

    # agente -> (tick, hora, de quién, generación); generación 0 = donde se plantó.
    llegada = {plantado.agente: (0, plantado.hora, None, 0)}
    filas, sin_juicio = [], 0
    grafo = nx.DiGraph()
    grafo.add_nodes_from(nombres)
    for e in eventos:
        if e.tipo != "conversacion":
            continue
        if e.sobre_rumor is None:
            sin_juicio += 1
        if not e.sobre_rumor:
            continue
        generacion = llegada[e.emisor][3] if e.emisor in llegada else None
        if e.emisor not in llegada:
            llegada[e.emisor] = (e.tick, e.hora, None, None)  # lo comentó sin que conste quién se lo dijo
        if e.receptor not in llegada:
            siguiente = None if generacion is None else generacion + 1
            llegada[e.receptor] = (e.tick, e.hora, e.emisor, siguiente)
        version = e.version_rumor or e.texto
        filas.append({
            "tick": e.tick, "hora": e.hora, "lugar": e.lugar, "emisor": nombres[e.emisor],
            "receptor": nombres[e.receptor], "generacion_emisor": generacion, "texto": e.texto,
            "version": version, "deformacion_juez": e.deformacion, "similitud": similitud(rumor, version),
            "cambios": e.cambios,
        })
        if grafo.has_edge(e.emisor, e.receptor):
            grafo[e.emisor][e.receptor]["mensajes"] += 1
        else:
            grafo.add_edge(e.emisor, e.receptor, mensajes=1, primera_hora=e.hora)

    mensajes = pd.DataFrame(filas, columns=[
        "tick", "hora", "lugar", "emisor", "receptor", "generacion_emisor", "texto", "version",
        "deformacion_juez", "similitud", "cambios",
    ])
    propagacion = pd.DataFrame([
        {
            "agente": nombre,
            "lo_supo": i in llegada,
            "hora": llegada[i][1] if i in llegada else None,
            "se_lo_dijo": nombres.get(llegada[i][2], "(plantado)" if i == plantado.agente else None)
            if i in llegada else None,
            "generacion": llegada[i][3] if i in llegada else None,
            "veces_que_lo_conto": int((mensajes["emisor"] == nombre).sum()),
            "deformacion_media": mensajes.loc[mensajes["emisor"] == nombre, "deformacion_juez"].mean(),
        }
        for i, nombre in nombres.items()
    ])
    propagacion["generacion"] = propagacion["generacion"].astype("Int64")
    mensajes["generacion_emisor"] = mensajes["generacion_emisor"].astype("Int64")
    return {
        "rumor": rumor, "plantado": plantado.agente, "nombres": nombres, "llegada": llegada,
        "mensajes": mensajes, "propagacion": propagacion, "grafo": grafo, "sin_juicio": sin_juicio,
    }


def resumen(a: dict) -> str:
    """Texto breve con los números principales."""
    m, nombres, llegada = a["mensajes"], a["nombres"], a["llegada"]
    total = len(nombres)
    lineas = [
        f"Rumor: «{a['rumor']}»",
        f"Plantado en: {nombres[a['plantado']]}",
        f"Alcance: {len(llegada)} de {total} agentes ({100 * len(llegada) / total:.0f} %)",
        f"Mensajes sobre el rumor: {len(m)}",
    ]
    if len(llegada) > 1:
        ultimo = max((v for k, v in llegada.items() if k != a["plantado"]), key=lambda v: v[0])
        lineas.append(f"Último en enterarse: a las {ultimo[1]}")
    if len(m):
        lineas.append(
            f"Deformación del juez (0-10): media {m['deformacion_juez'].mean():.1f} | "
            f"similitud con el original (0-1): media {m['similitud'].mean():.2f}"
        )
        por_gen = m.groupby("generacion_emisor", dropna=True).agg(
            mensajes=("texto", "size"), deformacion=("deformacion_juez", "mean"), similitud=("similitud", "mean"),
        )
        if len(por_gen):
            lineas.append("Por generación de quien lo cuenta (0 = quien lo recibió plantado):")
            lineas += [
                f"  {int(g)}: {int(f.mensajes)} mensajes, deformación {f.deformacion:.1f}, similitud {f.similitud:.2f}"
                for g, f in por_gen.iterrows()
            ]
    if a["sin_juicio"]:
        lineas.append(f"Aviso: {a['sin_juicio']} mensajes quedaron sin clasificar (el juez no respondió).")
    return "\n".join(lineas)


def dibujar(a: dict, ruta: Path) -> None:
    """Grafo dirigido: quién le contó el rumor a quién; el grosor es la cantidad de mensajes."""
    grafo, nombres, llegada = a["grafo"], a["nombres"], a["llegada"]
    posiciones = nx.circular_layout(sorted(grafo.nodes))
    colores = [
        COLOR_PLANTADO if n == a["plantado"] else COLOR_EXPUESTO if n in llegada else COLOR_NO_EXPUESTO
        for n in grafo.nodes
    ]
    figura, eje = plt.subplots(figsize=(8, 7), dpi=150)
    nx.draw_networkx_nodes(
        grafo, posiciones, node_color=colores, node_size=1300, edgecolors="#ffffff", linewidths=2, ax=eje
    )
    anchos = [1 + 1.2 * d["mensajes"] for _, _, d in grafo.edges(data=True)]
    nx.draw_networkx_edges(
        grafo, posiciones, width=anchos, edge_color=TEXTO_SECUNDARIO, arrowsize=16, node_size=1300,
        connectionstyle="arc3,rad=0.12", ax=eje,
    )
    etiquetas = {n: nombres[n] + (f"\n{llegada[n][1]}" if n in llegada else "") for n in grafo.nodes}
    for nodo, (x, y) in posiciones.items():
        # Afuera del círculo, para que las flechas (que van por dentro) no tapen el nombre.
        eje.text(1.32 * x, 1.32 * y, etiquetas[nodo], ha="center", va="center", fontsize=9, color=TEXTO)
    leyenda = [
        plt.Line2D([], [], marker="o", ls="", markersize=11, markerfacecolor=c, markeredgecolor="#ffffff", label=t)
        for c, t in [(COLOR_PLANTADO, "Recibió el rumor plantado"), (COLOR_EXPUESTO, "Lo oyó de alguien"),
                     (COLOR_NO_EXPUESTO, "No se enteró")]
    ]
    eje.legend(handles=leyenda, loc="upper left", bbox_to_anchor=(0, 1.08), ncol=3, frameon=False, fontsize=9)
    eje.set_title("¿Quién le contó el rumor a quién?", loc="left", fontsize=13, color=TEXTO, pad=34)
    eje.text(0, -0.04, "Flecha: de quien cuenta a quien escucha; más gruesa = más mensajes. "
             "Junto a cada nombre, la hora en que se enteró.", transform=eje.transAxes, fontsize=8,
             color=TEXTO_SECUNDARIO)
    eje.margins(0.18)
    eje.set_axis_off()
    figura.tight_layout()
    figura.savefig(ruta, facecolor="#ffffff")
    plt.close(figura)


def guardar(a: dict, carpeta: Path) -> list[Path]:
    """Escribe las tablas (CSV legible en Excel) y la imagen del grafo."""
    rutas = [carpeta / "rumor_mensajes.csv", carpeta / "rumor_propagacion.csv", carpeta / "rumor_grafo.png"]
    a["mensajes"].to_csv(rutas[0], index=False, encoding="utf-8-sig")
    a["propagacion"].to_csv(rutas[1], index=False, encoding="utf-8-sig", float_format="%.1f")
    dibujar(a, rutas[2])
    return rutas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analiza el rumor de una corrida.")
    parser.add_argument("carpeta", nargs="?", type=Path, help="por defecto, la corrida más reciente")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    carpeta = args.carpeta
    if carpeta is None:
        corridas = sorted(p for p in CARPETA_CORRIDAS.glob("*") if (p / "events.jsonl").exists())
        if not corridas:
            print("No hay corridas en data/runs.", file=sys.stderr)
            return 2
        carpeta = corridas[-1]
    try:
        _, eventos = cargar(carpeta)
        analisis = analizar(eventos)
    except (OSError, ValueError) as error:
        print(f"No se pudo analizar {carpeta}: {error}", file=sys.stderr)
        return 2
    print(f"Corrida: {carpeta.name}\n{resumen(analisis)}\n")
    tabla = analisis["propagacion"].round(1).astype(object)
    print(tabla.where(tabla.notna(), "-").to_string(index=False))
    print("\nArchivos:\n" + "\n".join(f"  {r}" for r in guardar(analisis, carpeta)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
