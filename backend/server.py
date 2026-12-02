"""Servidor de la página: mapa en vivo y replay. python -m backend.server"""

import argparse
import asyncio
import json
import re
import sys
import threading
import traceback
import webbrowser
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from backend.config import CARPETA_CORRIDAS, RAIZ, RUTA_PUEBLO
from backend.llm import ErrorFatal
from backend.run import ejecutar_corrida, preparar_corrida
from backend.world import cargar_pueblo

CARPETA_FRONTEND = RAIZ / "frontend"
PATRON_RUN_ID = re.compile(r"^[\w.-]{1,80}$")


class PedidoCorrida(BaseModel):
    """Lo que la página manda para empezar una corrida en vivo."""

    proveedor: Literal["mock", "gemini"] = "mock"
    rumor: str | None = Field(None, max_length=200)
    plantar: str | None = None
    sin_rumor: bool = False
    agentes: str | None = None
    intercambios: int = Field(1, ge=1, le=3)


class Transmision:
    """La corrida en vivo: guarda lo emitido para que quien se conecte tarde lo reciba completo."""

    def __init__(self):
        self.eventos: list[str] = []
        self.oyentes: set[asyncio.Queue] = set()
        self.activa = False
        self.run_id: str | None = None

    def emitir(self, mensaje: dict) -> None:
        texto = json.dumps(mensaje, ensure_ascii=False)
        self.eventos.append(texto)
        for cola in self.oyentes:
            cola.put_nowait(texto)

    def suscribir(self) -> asyncio.Queue:
        cola: asyncio.Queue = asyncio.Queue()
        for texto in self.eventos:
            cola.put_nowait(texto)
        self.oyentes.add(cola)
        return cola


def crear_app(carpeta_corridas: Path = CARPETA_CORRIDAS) -> FastAPI:
    """Arma la aplicación; las pruebas pasan otra carpeta de corridas."""
    app = FastAPI(title="Mundo Interactivo")
    vivo = Transmision()
    app.state.vivo = vivo

    @app.get("/")
    def inicio():
        return FileResponse(CARPETA_FRONTEND / "index.html")

    @app.get("/api/pueblo")
    def pueblo():
        p = cargar_pueblo(RUTA_PUEBLO)
        return {
            "nombre": p.nombre,
            "rumor_prueba": p.rumor_prueba,
            "lugares": [l.model_dump() for l in p.lugares],
            "personajes": [
                {"id": x.id, "nombre": x.nombre, "oficio": x.oficio, "lugar_inicial": x.lugar_segun_horario(p.hora_inicio)}
                for x in p.personajes
            ],
        }

    @app.get("/api/corridas")
    def corridas():
        lista = []
        for carpeta in sorted(Path(carpeta_corridas).glob("*"), reverse=True):
            if not (carpeta / "events.jsonl").exists() or not (carpeta / "config.json").exists():
                continue
            try:
                config = json.loads((carpeta / "config.json").read_text(encoding="utf-8"))
            except ValueError:
                continue
            lista.append({
                "run_id": carpeta.name,
                "estado": config.get("estado"),
                "proveedor": config.get("proveedor"),
                "agentes": len(config.get("personalidades", [])),
                "rumor": (config.get("parametros") or {}).get("rumor"),
            })
        return lista

    @app.get("/api/corridas/{run_id}/eventos")
    def eventos(run_id: str):
        ruta = Path(carpeta_corridas) / run_id / "events.jsonl"
        if not PATRON_RUN_ID.match(run_id) or run_id in (".", "..") or not ruta.is_file():
            raise HTTPException(404, "corrida no encontrada")
        return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]

    @app.get("/api/vivo")
    def estado_vivo():
        return {"activa": vivo.activa, "run_id": vivo.run_id, "eventos": len(vivo.eventos)}

    async def correr(pedido: PedidoCorrida) -> None:
        try:
            config, pueblo_, personajes, llm = preparar_corrida(
                proveedor=pedido.proveedor, agentes=pedido.agentes, intercambios=pedido.intercambios,
                rumor=pedido.rumor, plantar=pedido.plantar, sin_rumor=pedido.sin_rumor,
            )
        except ValueError as error:
            vivo.emitir({"tipo": "aviso", "nivel": "error", "texto": str(error)})
            vivo.activa = False
            return
        try:
            registro = await ejecutar_corrida(
                config, pueblo_, personajes, carpeta_corridas,
                al_evento=lambda e: vivo.emitir(e.model_dump(mode="json")), llm=llm,
            )
            vivo.run_id = registro.run_id
            vivo.emitir({"tipo": "aviso", "nivel": "ok", "texto": f"Corrida guardada: {registro.run_id}",
                         "run_id": registro.run_id})
        except ErrorFatal as error:
            vivo.emitir({"tipo": "aviso", "nivel": "error", "texto": f"La API rechazó la petición: {error}"})
        except Exception as error:  # la demo no debe quedarse colgada sin explicar qué pasó
            vivo.emitir({"tipo": "aviso", "nivel": "error", "texto": f"La corrida falló: {type(error).__name__}"})
            traceback.print_exc()
        finally:
            vivo.activa = False

    @app.websocket("/ws/vivo")
    async def ws_vivo(socket: WebSocket):
        """Primero se escucha (con lo ya emitido); un mensaje {"iniciar": {...}} arranca una corrida."""
        await socket.accept()
        cola = vivo.suscribir()

        async def enviar():
            while True:
                await socket.send_text(await cola.get())

        envio = asyncio.create_task(enviar())
        try:
            while True:
                mensaje = await socket.receive_json()
                if "iniciar" not in mensaje:
                    continue
                if vivo.activa:
                    await socket.send_json({"tipo": "aviso", "nivel": "error", "texto": "Ya hay una corrida en curso."})
                    continue
                try:
                    pedido = PedidoCorrida.model_validate(mensaje["iniciar"])
                except ValidationError as error:
                    detalle = "; ".join(e["msg"] for e in error.errors())
                    await socket.send_json({"tipo": "aviso", "nivel": "error", "texto": f"Datos no válidos: {detalle}"})
                    continue
                # Nueva corrida: los que escuchan reciben un reinicio y luego los eventos nuevos.
                vivo.eventos.clear()
                vivo.activa, vivo.run_id = True, None
                vivo.emitir({"tipo": "reinicio"})
                app.state.tarea = asyncio.create_task(correr(pedido))
        except (WebSocketDisconnect, ValueError):
            pass  # la corrida sigue aunque se cierre la página; al volver se reanuda
        finally:
            envio.cancel()
            vivo.oyentes.discard(cola)

    app.mount("/static", StaticFiles(directory=CARPETA_FRONTEND), name="static")
    return app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Abre la página de Mundo Interactivo.")
    parser.add_argument("--puerto", type=int, default=8000)
    parser.add_argument("--no-abrir", action="store_true", help="no abre el navegador")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(RAIZ / ".env")

    import uvicorn

    url = f"http://127.0.0.1:{args.puerto}"
    print(f"Mundo Interactivo en {url}  (Ctrl+C para cerrar)")
    if not args.no_abrir:
        threading.Timer(1.5, webbrowser.open, [url]).start()  # cuando el servidor ya escucha
    # Solo en esta computadora (127.0.0.1): la página puede gastar cuota de la API.
    uvicorn.run(crear_app(), host="127.0.0.1", port=args.puerto, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
