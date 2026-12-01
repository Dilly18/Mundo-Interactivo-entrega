"""Escritura y lectura de las corridas en data/runs/<run_id>/."""

import json
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from backend.schemas import ADAPTADOR_EVENTO


class RegistroCorrida:
    """Crea la carpeta de una corrida y guarda config.json y events.jsonl."""

    def __init__(self, carpeta_base: Path, etiqueta: str, config: dict):
        marca = datetime.now().strftime("%Y%m%d-%H%M%S")
        base = f"{marca}-{etiqueta}"
        carpeta_base = Path(carpeta_base)
        carpeta_base.mkdir(parents=True, exist_ok=True)
        intento = 1
        while True:
            self.run_id = base if intento == 1 else f"{base}-{intento}"
            self.carpeta = carpeta_base / self.run_id
            try:
                self.carpeta.mkdir()
                break
            except FileExistsError:
                intento += 1
        self.ruta_eventos = self.carpeta / "events.jsonl"
        self._config = {"run_id": self.run_id, "creado": datetime.now().isoformat(timespec="seconds"), **config}
        self._guardar_config(estado="en_curso")
        self._archivo = self.ruta_eventos.open("w", encoding="utf-8", newline="\n")

    def registrar(self, evento) -> None:
        self._archivo.write(evento.model_dump_json() + "\n")
        self._archivo.flush()  # si la corrida se interrumpe, lo escrito se conserva

    def cerrar(self, estado: str, estadisticas: dict) -> None:
        self._archivo.close()
        self._guardar_config(estado=estado, estadisticas=estadisticas)

    def _guardar_config(self, **extra) -> None:
        self._config.update(extra)
        texto = json.dumps(self._config, ensure_ascii=False, indent=2)
        (self.carpeta / "config.json").write_text(texto + "\n", encoding="utf-8")


def leer_eventos(ruta: Path) -> list:
    """Lee un events.jsonl validando cada línea; falla indicando la línea defectuosa."""
    eventos = []
    with Path(ruta).open(encoding="utf-8") as archivo:
        for numero, linea in enumerate(archivo, start=1):
            try:
                eventos.append(ADAPTADOR_EVENTO.validate_json(linea))
            except ValidationError as error:
                raise ValueError(f"{ruta}, línea {numero}: {error}") from error
    return eventos
