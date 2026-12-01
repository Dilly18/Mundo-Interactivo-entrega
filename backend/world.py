"""El pueblo: lugares, personajes y su carga desde data/town.json."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Lugar(BaseModel):
    """Un lugar del mapa; x/y sirven para dibujarlo (lienzo de 1000 x 640)."""

    model_config = ConfigDict(extra="forbid")
    id: str
    nombre: str
    descripcion: str
    x: int = Field(ge=0, le=1000)
    y: int = Field(ge=0, le=640)


class Bloque(BaseModel):
    """Tramo del horario base: desde esa hora, el personaje suele estar en ese lugar."""

    model_config = ConfigDict(extra="forbid")
    desde: int = Field(ge=0, le=23)
    lugar: str


class Personaje(BaseModel):
    """Perfil fijo de un habitante."""

    model_config = ConfigDict(extra="forbid")
    id: str
    nombre: str
    oficio: str
    personalidad: str
    meta: str
    credulidad: int = Field(ge=0, le=10)
    gusto_chisme: int = Field(ge=0, le=10)
    distorsion: int = Field(ge=0, le=10)  # cuánto cambia una historia al contarla
    relaciones: dict[str, str]
    horario: list[Bloque] = Field(min_length=1)

    def lugar_segun_horario(self, hora: int) -> str:
        """Lugar que marca la rutina a esa hora."""
        bloques = sorted(self.horario, key=lambda b: b.desde)
        vigentes = [b for b in bloques if b.desde <= hora]
        return (vigentes[-1] if vigentes else bloques[0]).lugar


class Pueblo(BaseModel):
    """Contenido completo de town.json, con las referencias cruzadas verificadas."""

    model_config = ConfigDict(extra="forbid")
    nombre: str
    hora_inicio: int = Field(ge=0, le=23)
    hora_fin: int = Field(ge=1, le=24)
    rumor_prueba: str = Field(max_length=200)
    lugares: list[Lugar] = Field(min_length=1)
    personajes: list[Personaje] = Field(min_length=1)

    @model_validator(mode="after")
    def _referencias_validas(self):
        lugares = [l.id for l in self.lugares]
        personas = [p.id for p in self.personajes]
        errores = []
        if len(set(lugares)) != len(lugares):
            errores.append("hay lugares con id repetido")
        if len(set(personas)) != len(personas):
            errores.append("hay personajes con id repetido")
        if self.hora_fin <= self.hora_inicio:
            errores.append("hora_fin debe ser mayor que hora_inicio")
        for p in self.personajes:
            errores += [f"{p.id}: lugar desconocido '{b.lugar}'" for b in p.horario if b.lugar not in lugares]
            errores += [f"{p.id}: relación con '{o}' no válida" for o in p.relaciones if o not in personas or o == p.id]
        if errores:
            raise ValueError("; ".join(errores))
        return self

    def lugar(self, id_lugar: str) -> Lugar:
        return next(l for l in self.lugares if l.id == id_lugar)

    def elegir_personajes(self, seleccion: str | None) -> list[Personaje]:
        """Acepta una cantidad ('3'), una lista de ids ('rosa,beto') o None (todos)."""
        if not seleccion:
            return list(self.personajes)
        if seleccion.isdigit():
            cantidad = int(seleccion)
            if not 1 <= cantidad <= len(self.personajes):
                raise ValueError(f"la cantidad de agentes debe estar entre 1 y {len(self.personajes)}")
            return self.personajes[:cantidad]
        pedidos = [s.strip() for s in seleccion.split(",")]
        conocidos = {p.id: p for p in self.personajes}
        desconocidos = [i for i in pedidos if i not in conocidos]
        if desconocidos or len(set(pedidos)) != len(pedidos):
            raise ValueError(f"ids de agente no válidos o repetidos: {seleccion}. Disponibles: {', '.join(conocidos)}")
        return [conocidos[i] for i in pedidos]


def cargar_pueblo(ruta: Path) -> Pueblo:
    """Lee y valida town.json."""
    return Pueblo.model_validate_json(Path(ruta).read_text(encoding="utf-8"))
