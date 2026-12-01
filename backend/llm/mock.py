"""Proveedor falso: respuestas válidas y deterministas, sin internet ni costo."""

import hashlib
import json
import random

from backend.llm.base import LLMClient
from backend.schemas import Decision, Respuesta

APERTURAS = [
    "Hola, {nombre}. ¿Cómo va el día?",
    "{nombre}, qué gusto verte por aquí.",
    "Oye, {nombre}, ¿tienes un momento?",
    "{nombre}, ¿qué novedades hay en el pueblo?",
]
REPLICAS = [
    "Todo tranquilo, {nombre}, con mucho trabajo.",
    "Pues aquí andamos, {nombre}. ¿Y tú?",
    "No me quejo. Hoy ha estado movido el pueblo.",
    "Luego te cuento con más calma, {nombre}.",
]


class MockClient(LLMClient):
    """La respuesta depende solo de la semilla y del prompt."""

    proveedor = "mock"

    def __init__(self, semilla: int = 42, **opciones):
        super().__init__(modelo="mock", semilla=semilla, **opciones)

    async def _llamar(self, sistema, prompt, esquema, contexto) -> str:
        huella = hashlib.sha256(f"{self.semilla}|{sistema}|{prompt}".encode("utf-8")).digest()
        azar = random.Random(huella)
        if esquema is Decision:
            datos = self._decidir(azar, contexto)
        elif esquema is Respuesta:
            nombre = contexto["interlocutor"]
            datos = {"mensaje": azar.choice(REPLICAS).format(nombre=nombre), "terminar": azar.random() < 0.35}
        else:
            raise NotImplementedError(f"MockClient no sabe responder {esquema.__name__}")
        return json.dumps(datos, ensure_ascii=False)

    @staticmethod
    def _decidir(azar: random.Random, contexto: dict) -> dict:
        presentes = contexto["presentes"]
        if presentes and azar.random() < 0.35 + contexto["gusto_chisme"] / 20:
            otro = azar.choice(sorted(presentes))
            return {
                "accion": "hablar",
                "hablar_con": otro,
                "mensaje": azar.choice(APERTURAS).format(nombre=presentes[otro]),
                "pensamiento": f"Quiero platicar con {presentes[otro]}.",
            }
        rutina = contexto["rutina"]
        if rutina != contexto["lugar"] and azar.random() < 0.85:
            return {"accion": "moverse", "destino": rutina, "pensamiento": "Toca seguir mi rutina."}
        if azar.random() < 0.1:
            destino = azar.choice(sorted(d for d in contexto["destinos"] if d != contexto["lugar"]))
            return {"accion": "moverse", "destino": destino, "pensamiento": "Voy a dar una vuelta."}
        return {"accion": "esperar", "pensamiento": "Me quedo aquí un rato."}
