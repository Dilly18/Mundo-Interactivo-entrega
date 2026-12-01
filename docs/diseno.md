# Diseño

## Un tick
1 tick = 1 hora del pueblo. Hay 14 ticks por día (08:00 a 21:00); el día cierra a las 22:00.

1. Todos los agentes deciden en paralelo sobre la misma foto del pueblo.
2. Conversan quienes están en el mismo lugar. Cada agente participa como máximo en una conversación por tick; si dos quieren hablar con la misma persona, la semilla decide.
3. Se aplican los movimientos. Quien decidió moverse y recibió conversación, conversa primero y se va después.

Un intercambio es un mensaje más su respuesta. `MAX_INTERCAMBIOS` va de 1 a 3.

## El rumor
Quien presenta escribe la problemática (máximo 200 caracteres) y elige a quién plantarla. El pueblo no simula el suceso: solo existe como algo que alguien oyó. `rumor_prueba` es un ejemplo para pruebas. La simulación y el análisis deben funcionar con cualquier texto (se implementa en la Fase 3).

## Llamadas al LLM
Por día: una decisión por agente y tick (8 × 14 = 112) más las réplicas.
Con 8 agentes el máximo ronda 390 llamadas con 3 intercambios y 170 con 1.

`LLMClient` (en `backend/llm/base.py`) se encarga de caché, límite por minuto, concurrencia, tope por corrida, reintentos con backoff y validación con pydantic. Cada proveedor solo implementa `_llamar`.

Si un agente no obtiene respuesta válida, ese tick espera y se registra un evento `error`. La corrida termina antes, guardando lo hecho, con estado:
- `tope_alcanzado`: se llegó a `LLM_MAX_LLAMADAS`.
- `cuota_agotada`: el proveedor ya no acepta llamadas hoy.
- `sin_respuesta`: ningún agente obtuvo respuesta en un tick (por ejemplo, sin internet).

Una key o un modelo rechazados detienen la corrida de inmediato (estado `interrumpida` en `config.json`).

## Gemini
`generate_content` con JSON y esquema, todos los campos obligatorios y razonamiento mínimo en modelos 3.x. No se envía temperatura: Google recomienda dejar la predeterminada en Gemini 3. Los reintentos del SDK están desactivados para que todos cuenten contra el tope.

## Caché
Una entrada por combinación de proveedor, modelo, temperatura, semilla, intento, esquema y prompts. Repetir una corrida con la misma configuración reutiliza las respuestas sin gastar cuota; cambiar `town.json` o un prompt genera llamadas nuevas.

## Memoria
Cada recuerdo tiene tick, texto e importancia (1-10), asignada por reglas: llegar a un lugar 2, decir algo 4, escucharlo 5, mensaje con rumor 8.
Se recuperan los 6 más recientes más los 6 de mayor puntaje (importancia + 3 por cada palabra en común con la situación, hasta 3).

## Rasgos
`credulidad`, `gusto_chisme` y `distorsion` se describen en el prompt como inclinaciones (tramos 0-3, 4-6 y 7-10), junto con personalidad, meta y relaciones. El código no decide por el agente; en las Fases 2 y 5 hay que comprobar que los rasgos se noten en los datos.
El `MockClient` solo usa `gusto_chisme` (frecuencia con que inicia conversación). Sus frases son de relleno.
Como la distorsión se le pide al modelo, su efecto en el análisis es esperable por diseño: se mide cuánto lo refleja y cómo se acumula.

## Datos de una corrida
`config.json`: `run_id`, fecha, semilla, proveedor, modelo, parámetros, personalidades, estado y estadísticas (llamadas, caché, errores, tokens y duración).

`events.jsonl`: un evento por línea. Todos llevan `tipo`, `tick` y `hora`.

| tipo | campos propios |
|---|---|
| `inicio` | `lugares`, `agentes` (id, nombre, lugar) |
| `decision` | `agente`, `lugar`, `accion`, `destino`, `hablar_con`, `mensaje`, `pensamiento` |
| `conversacion` | `lugar`, `conversacion_id`, `turno`, `emisor`, `receptor`, `texto`, `contiene_rumor`, `version_rumor` |
| `movimiento` | `agente`, `origen`, `destino` |
| `error` | `agente`, `detalle` |
| `fin` | `estado` |

Para analizar lo que se dijo usa solo `conversacion`: el `mensaje` de una `decision` es una intención que puede no haberse entregado.

La Fase 3 añade `rumor_plantado` y `enterado`.

Con el mock, la misma semilla y el mismo `town.json` producen un `events.jsonl` idéntico.
