"""Proveedor falso: respuestas válidas y deterministas, sin internet ni costo."""

import hashlib
import json
import random

from backend.llm.base import LLMClient
from backend.memory import palabras_clave
from backend.schemas import Decision, Juicio, Respuesta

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
        elif esquema is Juicio:
            datos = {"mensajes": [
                self._juzgar(contexto["rumor"], texto, n) for n, texto in enumerate(contexto["mensajes"], start=1)
            ]}
        else:
            raise NotImplementedError(f"MockClient no sabe responder {esquema.__name__}")
        return json.dumps(datos, ensure_ascii=False)

    @staticmethod
    def _juzgar(rumor: str, texto: str, n: int) -> dict:
        """Juez falso: trata del rumor si comparte la mayoría de sus palabras clave."""
        claves = palabras_clave(rumor)
        comunes = len(claves & palabras_clave(texto)) / max(len(claves), 1)
        if comunes < 0.5:
            return {"n": n, "sobre_rumor": False, "deformacion": None, "cambios": None}
        deformacion = 0 if rumor in texto else round(10 * (1 - comunes))
        return {"n": n, "sobre_rumor": True, "deformacion": deformacion, "cambios": None}

    @staticmethod
    def _decidir(azar: random.Random, contexto: dict) -> dict:
        presentes = contexto["presentes"]
        rumor = contexto.get("rumor")
        # Solo con rumor se hace este sorteo extra, para no alterar las corridas sin rumor.
        if presentes and rumor and azar.random() < contexto["gusto_chisme"] / 10:
            otro = azar.choice(sorted(presentes))
            return {
                "accion": "hablar",
                "hablar_con": otro,
                "mensaje": f"{presentes[otro]}, no le digas a nadie, pero {rumor}",
                "contiene_rumor": True,
                "version_rumor": rumor,
                "pensamiento": "Tengo que contar lo que oí.",
            }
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
