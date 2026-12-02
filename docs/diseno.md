# Diseño

## Un tick
1 tick = 1 hora del pueblo. Hay 14 ticks por día (08:00 a 21:00); el día cierra a las 22:00.

1. Todos los agentes deciden en paralelo sobre la misma foto del pueblo.
2. Conversan quienes están en el mismo lugar. Cada agente participa como máximo en una conversación por tick; si dos quieren hablar con la misma persona, la semilla decide.
3. Se aplican los movimientos. Quien decidió moverse y recibió conversación, conversa primero y se va después.

Un intercambio es un mensaje más su respuesta. `MAX_INTERCAMBIOS` va de 1 a 3.

## El rumor
Quien presenta escribe la problemática (máximo 200 caracteres) y elige a quién plantarla (`--rumor`, `--plantar`; si no elige, decide la semilla). El pueblo no simula el suceso: antes de las 08:00 el agente elegido recuerda «Oí decir: ...» con importancia 8. `rumor_prueba` es un ejemplo para pruebas. `--sin-rumor` corre un día de control.

Los personajes saben quiénes viven en el pueblo y se les pide no inventar vecinos ni testigos. Pueden inventar otros chismes (deciden ellos), pero esos no cuentan en la medición.

### El juez
Al terminar cada tick, una llamada extra clasifica los mensajes de las conversaciones donde alguien ya conocía el rumor (en las demás nadie pudo contarlo y quedan en `false` sin gastar llamada). Para cada mensaje decide:
- `sobre_rumor`: si cuenta, repite, comenta, pregunta, confirma o desmiente el rumor plantado.
- `deformacion` (0-10): cuánto cambió respecto del original; `null` si solo lo comenta.
- `cambios`: qué agregó, quitó o cambió.

Si el rumor se mezcla con un chisme inventado, los mensajes que solo hablan del otro chisme cuentan como `false`. Cuando las historias ya se fusionaron, el juez distingue peor: por eso existe la `similitud` como contraste.

Los prompts de los personajes no dependen del juez. Cambiar las instrucciones del juez y repetir la corrida solo vuelve a pedir los juicios (unas 14 llamadas); el resto sale de la caché.

El juez no es un personaje y no influye en ellos: solo etiqueta. Por eso no se le pregunta al propio agente si habla del rumor plantado, ya que para eso habría que mostrarle el rumor aunque no lo hubiera oído. Quien recibe un mensaje con `sobre_rumor` pasa a conocer el rumor. Si el juez falla, los mensajes de ese tick quedan sin etiqueta (`null`), se registra un `error` con agente `juez` y la corrida sigue. Hay que validarlo contra los ~30 mensajes etiquetados a mano por el equipo.

### Análisis
`python -m analysis.rumor [carpeta]` (por defecto, la corrida más reciente) imprime el alcance, cuándo se enteró cada quien y de quién, y la deformación por generación (0 = quien lo recibió plantado). Deja en la carpeta de la corrida `rumor_mensajes.csv`, `rumor_propagacion.csv` y `rumor_grafo.png`. Además de la deformación del juez, calcula `similitud` (0-1, palabra por palabra con `difflib`), una medida objetiva que no depende del LLM.

## Llamadas al LLM
Por día: una decisión por agente y tick (8 × 14 = 112) más las réplicas.
Con rumor se suma como máximo una llamada del juez por tick (14).
Con 8 agentes el máximo ronda 400 llamadas con 3 intercambios y 180 con 1.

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
El `MockClient` solo usa `gusto_chisme` (frecuencia con que inicia conversación y con que repite el rumor si lo conoce). Sus frases son de relleno y su juez se guía por palabras en común.
Como la distorsión se le pide al modelo, su efecto en el análisis es esperable por diseño: se mide cuánto lo refleja y cómo se acumula.

## Página (Fase 4)
`python -m backend.server` levanta FastAPI en `127.0.0.1:8000` (solo esta computadora, porque la página puede gastar cuota).

| Ruta | Qué hace |
|---|---|
| `/` y `/static/...` | La página (`frontend/`: `index.html`, `app.js`, `mapa.js`, `estilo.css`, `assets/`) |
| `GET /api/pueblo` | Lugares, personajes y rumor de prueba |
| `GET /api/corridas` | Corridas guardadas, de la más nueva a la más vieja |
| `GET /api/corridas/{run_id}/eventos` | El `events.jsonl` de una corrida, como lista |
| `GET /api/vivo` | Si hay una corrida en vivo |
| `WS /ws/vivo` | Manda los eventos de la corrida en vivo. El mensaje `{"iniciar": {...}}` empieza una (una a la vez) |

La consola y la página validan con la misma función (`preparar_corrida` en `backend/run.py`). La corrida en vivo sigue aunque se cierre la página; quien se conecta después recibe todo lo emitido. Además de los eventos de la corrida, el WebSocket manda `reinicio` y `aviso` (nivel `ok` o `error`).

El frontend reproduce eventos en una cola con pausas por tipo (conversación 2.6 s a 1×); el replay y el modo en vivo usan el mismo reproductor. Para saltar a una hora aplica al instante todo lo anterior. Parámetros útiles en la URL: `?corrida=<run_id>&tick=5&velocidad=2&pausa=1` o `?modo=vivo`.

Mapa: lienzo de 1008 × 720 (tiles de 16 px a escala 3); las coordenadas de `town.json` se desplazan 56 px hacia abajo. Edificios y adornos por id de lugar en `frontend/mapa.js` (un lugar nuevo usa una casa genérica). Sprites por id de personaje; uno nuevo toma uno libre. Si no cargan las imágenes, se dibujan figuras simples. Los textos de los agentes se muestran con `textContent`, nunca como HTML.

## Datos de una corrida
`config.json`: `run_id`, fecha, semilla, proveedor, modelo, parámetros, personalidades, estado y estadísticas (llamadas, caché, errores, tokens y duración).

`events.jsonl`: un evento por línea. Todos llevan `tipo`, `tick` y `hora`.

| tipo | campos propios |
|---|---|
| `inicio` | `lugares`, `agentes` (id, nombre, lugar) |
| `rumor` | `agente` (dónde se plantó), `texto`; solo si hay rumor |
| `decision` | `agente`, `lugar`, `accion`, `destino`, `hablar_con`, `mensaje`, `pensamiento` |
| `conversacion` | `lugar`, `conversacion_id`, `turno`, `emisor`, `receptor`, `texto`, `contiene_rumor`, `version_rumor`, `sobre_rumor`, `deformacion`, `cambios` |
| `movimiento` | `agente`, `origen`, `destino` |
| `error` | `agente`, `detalle` |
| `fin` | `estado` |

Para analizar lo que se dijo usa solo `conversacion`: el `mensaje` de una `decision` es una intención que puede no haberse entregado.

`contiene_rumor` y `version_rumor` los marca el propio agente y abarcan cualquier chisme. La medida oficial es `sobre_rumor`, que pone el juez; vale `null` en días sin rumor y en corridas anteriores a la Fase 3.

Con el mock, la misma semilla y el mismo `town.json` producen un `events.jsonl` idéntico.
