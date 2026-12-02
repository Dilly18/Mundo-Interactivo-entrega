"""Experimento de la Fase 5: ¿importa quién oye primero el rumor?

Uso:
  python -m analysis.experimento buscar      # anota en experimento.json las corridas que falten
  python -m analysis.experimento             # tablas, gráficas y resumen en docs/resultados/
  python -m analysis.experimento hoja        # hoja para que el equipo etiquete ~30 mensajes a mano
  python -m analysis.experimento validar ARCHIVO.csv   # acuerdo entre el juez y las etiquetas humanas
"""

import argparse
import json
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from analysis.rumor import TEXTO, TEXTO_SECUNDARIO, analizar, cargar  # noqa: E402
from backend.config import CARPETA_CORRIDAS, RAIZ  # noqa: E402

MANIFIESTO = RAIZ / "analysis" / "experimento.json"
SALIDA = RAIZ / "docs" / "resultados"
HORA_INICIO = 8
# Paleta categórica validada (skill dataviz), en orden fijo por condición.
COLOR = {"marisol": "#257de0", "tomas": "#f47230", "lupita": "#00b894", "chuy": "#f2a600"}
REJILLA = "#e6e6e6"


def leer_manifiesto(ruta: Path = MANIFIESTO) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def condicion_de(carpeta: Path) -> str | None:
    """Agente donde se plantó el rumor, o 'control' si no hubo rumor."""
    with (carpeta / "events.jsonl").open(encoding="utf-8") as archivo:
        for linea in archivo:
            evento = json.loads(linea)
            if evento["tipo"] == "rumor":
                return evento["agente"]
            if evento["tipo"] not in ("inicio", "rumor"):
                return "control"
    return None


def buscar(manifiesto: dict, carpeta_corridas: Path = CARPETA_CORRIDAS) -> dict:
    """Completa las condiciones vacías con la corrida completada más reciente que coincida."""
    for carpeta in sorted(Path(carpeta_corridas).glob("*"), reverse=True):
        try:
            config = json.loads((carpeta / "config.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        p = config.get("parametros", {})
        coincide = (
            config.get("estado") == "completada" and config.get("proveedor") == manifiesto.get("proveedor", "gemini")
            and config.get("semilla") == manifiesto["semilla"] and len(config.get("personalidades", [])) == 8
            and p.get("max_intercambios") == manifiesto["intercambios"]
            and p.get("rumor") in (manifiesto["rumor"], None)
        )
        if not coincide:
            continue
        condicion = condicion_de(carpeta)
        if condicion in manifiesto["corridas"] and manifiesto["corridas"][condicion] is None:
            manifiesto["corridas"][condicion] = carpeta.name
    return manifiesto


def _horas(hora: str) -> int:
    return int(hora[:2]) - HORA_INICIO


def medir(carpeta: Path) -> dict:
    """Métricas de una corrida con rumor, más tablas por agente."""
    config, eventos = cargar(carpeta)
    a = analizar(eventos)
    rasgos = {p["id"]: p for p in config["personalidades"]}
    charla = [e for e in eventos if e.tipo == "conversacion"]
    llegada = sorted(_horas(v[1]) for v in a["llegada"].values())
    curva = [sum(1 for h in llegada if h <= t) for t in range(0, 14)]
    m = a["mensajes"]
    plantado = a["plantado"]
    por_agente = a["propagacion"].copy()
    id_de = {v: k for k, v in a["nombres"].items()}
    por_agente["id"] = por_agente["agente"].map(id_de)
    for rasgo in ("credulidad", "gusto_chisme", "distorsion"):
        por_agente[rasgo] = por_agente["id"].map(lambda i: rasgos[i][rasgo])
    return {
        "plantado": plantado,
        "plantado_nombre": a["nombres"][plantado],
        "rasgos_plantado": {k: rasgos[plantado][k] for k in ("credulidad", "gusto_chisme", "distorsion")},
        "alcance": len(a["llegada"]),
        "horas_a_la_mitad": next((t for t, n in enumerate(curva) if n >= 4), None),
        "hora_ultimo": max(llegada) if len(llegada) > 1 else None,
        "mensajes_rumor": len(m),
        "mensajes_total": len(charla),
        "otros_chismes": sum(1 for e in charla if e.contiene_rumor and not e.sobre_rumor),
        "veces_que_lo_conto_el_plantado": int((m["emisor"] == a["nombres"][plantado]).sum()),
        "deformacion_media": m["deformacion_juez"].mean(),
        "similitud_media": m["similitud"].mean(),
        "generacion_max": m["generacion_emisor"].max() if len(m) else 0,
        "sin_juicio": a["sin_juicio"],
        "curva": curva,
        "mensajes": m,
        "por_agente": por_agente,
    }


def medir_control(carpeta: Path) -> dict:
    _, eventos = cargar(carpeta)
    charla = [e for e in eventos if e.tipo == "conversacion"]
    return {"mensajes_total": len(charla), "otros_chismes": sum(1 for e in charla if e.contiene_rumor)}


def tabla_condiciones(resultados: dict, control: dict | None) -> pd.DataFrame:
    filas = []
    for cond, r in resultados.items():
        filas.append({
            "Plantado en": r["plantado_nombre"],
            "Gusto por el chisme": r["rasgos_plantado"]["gusto_chisme"],
            "Distorsión": r["rasgos_plantado"]["distorsion"],
            "Alcance (de 8)": r["alcance"],
            "Horas hasta 4 de 8": r["horas_a_la_mitad"],
            "Mensajes sobre el rumor": r["mensajes_rumor"],
            "Mensajes del día": r["mensajes_total"],
            "Veces que lo contó el plantado": r["veces_que_lo_conto_el_plantado"],
            "Deformación media (juez, 0-10)": round(r["deformacion_media"], 1) if pd.notna(r["deformacion_media"]) else None,
            "Similitud media (0-1)": round(r["similitud_media"], 2) if pd.notna(r["similitud_media"]) else None,
            "Otros chismes": r["otros_chismes"],
        })
    if control:
        filas.append({"Plantado en": "(control, sin rumor)", "Mensajes del día": control["mensajes_total"],
                      "Otros chismes": control["otros_chismes"]})
    return pd.DataFrame(filas)


def _ejes(eje):
    eje.spines[["top", "right"]].set_visible(False)
    eje.spines[["left", "bottom"]].set_color(REJILLA)
    eje.tick_params(colors=TEXTO_SECUNDARIO, labelsize=9)
    eje.grid(axis="y", color=REJILLA, linewidth=0.8)
    eje.set_axisbelow(True)


def grafica_curvas(resultados: dict, ruta: Path) -> None:
    """Cuántos conocen el rumor a cada hora, una línea por condición."""
    figura, eje = plt.subplots(figsize=(9, 4.6), dpi=150)
    horas = list(range(14))
    finales: dict[int, list[str]] = {}
    for cond, r in resultados.items():
        eje.plot(horas, r["curva"], drawstyle="steps-post", color=COLOR.get(cond, TEXTO_SECUNDARIO), linewidth=2,
                 label=f"Plantado en {r['plantado_nombre']}")
        finales.setdefault(r["curva"][-1], []).append(r["plantado_nombre"])
    # Las líneas que terminan en el mismo valor comparten una sola etiqueta.
    for valor, nombres in finales.items():
        eje.text(13.15, valor, ", ".join(nombres), va="center", fontsize=9, color=TEXTO)
    _ejes(eje)
    eje.set_xticks(horas, [f"{HORA_INICIO + h:02d}" for h in horas])
    eje.set_yticks(range(0, 9))
    eje.set_ylim(0, 8.4)
    eje.set_xlim(0, 16.6)
    eje.set_xlabel("Hora del día", color=TEXTO_SECUNDARIO, fontsize=9)
    eje.set_ylabel("Personajes que lo conocen", color=TEXTO_SECUNDARIO, fontsize=9)
    eje.set_title("¿Qué tan rápido se extiende el rumor según quién lo oye primero?", loc="left", fontsize=12, color=TEXTO)
    eje.legend(frameon=False, fontsize=9, loc="upper left", ncol=2)
    figura.tight_layout()
    figura.savefig(ruta, facecolor="#ffffff")
    plt.close(figura)


def grafica_rasgos(por_agente: pd.DataFrame, ruta: Path) -> dict:
    """Rasgos del personaje contra lo que hizo con el rumor (promedio de las corridas en que lo supo)."""
    supo = por_agente[por_agente["lo_supo"]]
    medias = supo.groupby("agente").agg(
        gusto_chisme=("gusto_chisme", "first"), distorsion=("distorsion", "first"),
        veces=("veces_que_lo_conto", "mean"), deformacion=("deformacion_media", "mean"),
    ).reset_index()
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10, 4.2), dpi=150)
    paneles = [
        (izq, "gusto_chisme", "veces", "Gusto por el chisme (0-10)", "Veces que lo contó (promedio)"),
        (der, "distorsion", "deformacion", "Distorsión (0-10)", "Deformación de sus mensajes (juez)"),
    ]
    correlaciones = {}
    for eje, x, y, etiqueta_x, etiqueta_y in paneles:
        datos = medias.dropna(subset=[y])
        eje.scatter(datos[x], datos[y], s=64, color=COLOR["marisol"], edgecolors="#ffffff", linewidths=2, zorder=3)
        alto = 10.5 if y == "deformacion" else max(datos[y].max() * 1.15, 1)
        puestos = []
        for _, f in datos.sort_values([x, y]).iterrows():
            # Si otro punto quedó muy cerca, la etiqueta va debajo para no encimarse.
            cerca = any(abs(f[x] - px) < 1.6 and abs(f[y] - py) < alto * 0.06 for px, py in puestos)
            eje.annotate(f["agente"].replace("Alcalde ", ""), (f[x], f[y]), xytext=(6, -12 if cerca else 4),
                         textcoords="offset points", fontsize=8.5, color=TEXTO)
            puestos.append((f[x], f[y]))
        eje.set_ylim(0, alto)  # el eje empieza en 0 para no exagerar diferencias pequeñas
        # Spearman = Pearson sobre los rangos (empates promediados); así no hace falta scipy.
        rho = datos[x].rank().corr(datos[y].rank()) if len(datos) >= 3 else float("nan")
        correlaciones[f"{x}~{y}"] = (rho, len(datos))
        _ejes(eje)
        eje.set_xlim(-0.5, 10.5)
        eje.set_xlabel(etiqueta_x, color=TEXTO_SECUNDARIO, fontsize=9)
        eje.set_ylabel(etiqueta_y, color=TEXTO_SECUNDARIO, fontsize=9)
        eje.set_title(f"Spearman ρ = {rho:.2f} (n = {len(datos)})", loc="left", fontsize=10, color=TEXTO)
    figura.suptitle("¿Los rasgos de cada personaje se notan en cómo trata el rumor?", x=0.01, ha="left",
                    fontsize=12, color=TEXTO)
    figura.tight_layout()
    figura.savefig(ruta, facecolor="#ffffff")
    plt.close(figura)
    return correlaciones


def por_generacion(resultados: dict) -> pd.DataFrame:
    todos = pd.concat([r["mensajes"] for r in resultados.values()], ignore_index=True)
    return todos.groupby("generacion_emisor", dropna=True).agg(
        mensajes=("texto", "size"), deformacion_media=("deformacion_juez", "mean"),
        similitud_media=("similitud", "mean"),
    ).round(2).reset_index().rename(columns={"generacion_emisor": "generación de quien lo cuenta"})


def a_markdown(tabla: pd.DataFrame) -> str:
    """Tabla en Markdown sin depender de tabulate; los vacíos se muestran como guion."""
    def celda(v):
        if pd.isna(v):
            return "–"
        return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)

    filas = [list(tabla.columns), ["---"] * len(tabla.columns)] + [[celda(v) for v in f] for f in tabla.itertuples(index=False)]
    return "\n".join("| " + " | ".join(map(str, f)) + " |" for f in filas)


def reporte(manifiesto: dict, carpeta_corridas: Path, salida: Path) -> str:
    """Calcula todo, guarda tablas y gráficas en `salida` y devuelve un resumen en Markdown."""
    salida.mkdir(parents=True, exist_ok=True)
    resultados, control, faltan = {}, None, []
    for cond, run_id in manifiesto["corridas"].items():
        if not run_id:
            faltan.append(cond)
        elif cond == "control":
            control = medir_control(Path(carpeta_corridas) / run_id)
        else:
            resultados[cond] = medir(Path(carpeta_corridas) / run_id)
    if not resultados:
        raise ValueError("no hay corridas con rumor en el manifiesto")

    tabla = tabla_condiciones(resultados, control)
    tabla.to_csv(salida / "condiciones.csv", index=False, encoding="utf-8-sig")
    generaciones = por_generacion(resultados)
    generaciones.to_csv(salida / "por_generacion.csv", index=False, encoding="utf-8-sig")
    por_agente = pd.concat([r["por_agente"].assign(condicion=c) for c, r in resultados.items()], ignore_index=True)
    por_agente.to_csv(salida / "por_agente.csv", index=False, encoding="utf-8-sig", float_format="%.2f")
    grafica_curvas(resultados, salida / "curvas.png")
    correlaciones = grafica_rasgos(por_agente, salida / "rasgos.png")

    lineas = [
        "### Tabla 1. Resultados por condición", "", a_markdown(tabla), "",
        "### Tabla 2. Deformación según la generación de quien lo cuenta", "",
        a_markdown(generaciones), "",
        "### Correlaciones (Spearman, promedio por personaje)", "",
        *[f"- `{k}`: ρ = {rho:.2f} con n = {n}" for k, (rho, n) in correlaciones.items()], "",
        "Corridas: " + ", ".join(f"{c} = `{r}`" for c, r in manifiesto["corridas"].items() if r),
    ]
    if faltan:
        lineas.append(f"\n**Faltan condiciones:** {', '.join(faltan)}")
    texto = "\n".join(lineas)
    (salida / "tablas.md").write_text(texto + "\n", encoding="utf-8")
    return texto


def hoja_etiquetas(manifiesto: dict, carpeta_corridas: Path, salida: Path, cantidad: int = 30) -> Path:
    """Muestra al azar (fija) de mensajes revisados por el juez, sin mostrar su veredicto.

    Mitad que el juez marcó como rumor y mitad que no, de conversaciones donde alguien ya lo conocía.
    """
    candidatos = []
    for cond, run_id in manifiesto["corridas"].items():
        if not run_id or cond == "control":
            continue
        _, eventos = cargar(Path(carpeta_corridas) / run_id)
        nombres = {a.id: a.nombre for a in eventos[0].agentes}
        conocen = set()
        for e in eventos:
            if e.tipo == "rumor":
                conocen.add(e.agente)
            if e.tipo != "conversacion":
                continue
            if e.emisor in conocen or e.receptor in conocen:
                candidatos.append({
                    "run_id": run_id, "conversacion": e.conversacion_id, "turno": e.turno, "hora": e.hora,
                    "emisor": nombres[e.emisor], "receptor": nombres[e.receptor], "texto": e.texto,
                    "_juez": bool(e.sobre_rumor), "_deformacion": e.deformacion,
                })
            if e.sobre_rumor:
                conocen.update((e.emisor, e.receptor))
    azar = random.Random(2026)
    si = [c for c in candidatos if c["_juez"]]
    no = [c for c in candidatos if not c["_juez"]]
    muestra = azar.sample(si, min(cantidad // 2, len(si))) + azar.sample(no, min(cantidad - cantidad // 2, len(no)))
    azar.shuffle(muestra)
    filas = [{"id": i, **{k: v for k, v in c.items() if not k.startswith("_")},
              "habla_del_rumor (si/no)": "", "deformacion (0-10, vacío si solo comenta)": ""}
             for i, c in enumerate(muestra, start=1)]
    salida.mkdir(parents=True, exist_ok=True)
    ruta = salida / "etiquetar.csv"
    pd.DataFrame(filas).to_csv(ruta, index=False, encoding="utf-8-sig")
    # El veredicto del juez va aparte para no influir en quien etiqueta.
    pd.DataFrame([{"id": i, "juez": c["_juez"], "juez_deformacion": c["_deformacion"]}
                  for i, c in enumerate(muestra, start=1)]).to_csv(salida / "etiquetar_juez.csv", index=False)
    return ruta


def kappa(a: list[bool], b: list[bool]) -> float:
    """Kappa de Cohen para dos etiquetadores binarios."""
    n = len(a)
    observado = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    esperado = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if esperado == 1 else (observado - esperado) / (1 - esperado)


def validar(ruta_humanos: Path, ruta_juez: Path) -> str:
    humanos = pd.read_csv(ruta_humanos, encoding="utf-8-sig")
    juez = pd.read_csv(ruta_juez)
    columna = next(c for c in humanos.columns if c.startswith("habla_del_rumor"))
    datos = humanos.merge(juez, on="id")
    datos["humano"] = datos[columna].astype(str).str.strip().str.lower().map(
        {"si": True, "sí": True, "s": True, "no": False, "n": False})
    datos = datos.dropna(subset=["humano"])
    if datos.empty:
        raise ValueError("la hoja no tiene etiquetas 'si'/'no' todavía")
    h, j = datos["humano"].astype(bool).tolist(), datos["juez"].astype(bool).tolist()
    acuerdo = sum(x == y for x, y in zip(h, j)) / len(h)
    tabla = pd.crosstab(pd.Series(h, name="humano"), pd.Series(j, name="juez"))
    texto = [f"Mensajes etiquetados: {len(h)}", f"Acuerdo: {100 * acuerdo:.0f} %", f"Kappa de Cohen: {kappa(h, j):.2f}",
             "", tabla.to_string()]
    col_def = next((c for c in humanos.columns if c.startswith("deformacion")), None)
    if col_def:
        ambos = datos[pd.to_numeric(datos[col_def], errors="coerce").notna() & datos["juez_deformacion"].notna()]
        if len(ambos):
            error = (pd.to_numeric(ambos[col_def]) - ambos["juez_deformacion"]).abs().mean()
            texto.append(f"\nDeformación: diferencia media absoluta {error:.1f} puntos en {len(ambos)} mensajes")
    return "\n".join(texto)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Experimento: ¿importa quién oye primero el rumor?")
    parser.add_argument("accion", nargs="?", default="reporte", choices=["reporte", "buscar", "hoja", "validar"])
    parser.add_argument("archivo", nargs="?", type=Path, help="para validar: la hoja etiquetada")
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    manifiesto = leer_manifiesto()
    try:
        if args.accion == "buscar":
            manifiesto = buscar(manifiesto)
            MANIFIESTO.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(manifiesto["corridas"], ensure_ascii=False, indent=2))
        elif args.accion == "hoja":
            print(f"Hoja para etiquetar: {hoja_etiquetas(manifiesto, CARPETA_CORRIDAS, args.salida)}")
        elif args.accion == "validar":
            if not args.archivo:
                parser.error("indica la hoja etiquetada")
            print(validar(args.archivo, args.salida / "etiquetar_juez.csv"))
        else:
            print(reporte(manifiesto, CARPETA_CORRIDAS, args.salida))
            print(f"\nArchivos en {args.salida}")
    except (OSError, ValueError, StopIteration) as error:
        print(f"No se pudo completar: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
