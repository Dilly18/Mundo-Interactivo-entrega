# Guion de la presentación (7 de diciembre)

Duración objetivo: **12 minutos más preguntas**. Cada bloque dice quién habla (por rol; pongan los nombres) y qué se muestra en pantalla.

| Rol | Bloques |
|---|---|
| Cerebro de agentes | 2 y 3 |
| Visual | 4 (demo en vivo) |
| Datos | 5 |
| Producción y bitácora | 1, 6 y 7 |

## Antes de empezar (15 minutos antes)
1. Conectar la laptop al proyector y al internet del salón.
2. En PowerShell:
   ```powershell
   cd C:\Users\<usuario>\mundo-interactivo
   .\.venv\Scripts\python.exe -m backend.server
   ```
   Dejar esa terminal abierta. La página se abre sola en <http://127.0.0.1:8000>.
3. Revisar que en **Repetir una corrida** aparezca la corrida de referencia y que el mapa se vea.
4. Abrir en otra pestaña `docs/resultados.md` (o las imágenes de `docs/resultados/`).
5. Para Gemini en vivo (capa gratuita): confirmar que `.env` tiene la key, sin mostrar el archivo, y no usar esa key ese día para otras corridas. La cuota es diaria y se reinicia a las 2:00 a. m. (hora del centro de México).

## 1. La pregunta (1 min) — Producción
- "¿Qué le pasa a un rumor cuando pasa de boca en boca? ¿Importa quién lo oye primero?"
- Construimos **Mundo Interactivo**: un pueblo de 8 personajes manejados por un modelo de lenguaje (Gemini). Nadie les escribe un guion: cada hora deciden qué hacer según su personalidad y lo que recuerdan.
- En pantalla: la página en **Repetir una corrida**, pausada a las 08:00.
- **Aquí mismo** (Visual): pedir al salón el rumor, escribirlo en **En vivo**, modelo *Gemini*, y pulsar *Empezar el día*. Con la capa gratuita un día tarda 10-15 minutos, así que avanza mientras se presentan los bloques 2 y 3. Si el filtro rechaza el rumor (groserías o personas reales), pedir otro.

## 2. El pueblo (1.5 min) — Cerebro de agentes
- 8 lugares y 8 personajes. Cada uno tiene personalidad, meta, relaciones y tres rasgos de 0 a 10: **credulidad**, **gusto por el chisme** y **distorsión** (cuánto cambia una historia al contarla).
- Ejemplos: Tomás (chisme 10, distorsión 9), Lupita (credulidad 2, distorsión 0, pide pruebas), Don Chuy (chisme 1: escucha y no repite).
- Los rasgos se describen como inclinaciones, no como órdenes: el modelo decide.

## 3. Cómo funciona (2 min) — Cerebro de agentes
- Un día = 14 horas (08:00 a 21:00). Cada hora: todos deciden a la vez (hablar, moverse o esperar), conversan los que están en el mismo lugar y luego se mueven.
- **Memoria:** cada personaje recuerda lo que vio, dijo y oyó; se le dan los recuerdos recientes y los más importantes.
- **El rumor:** quien presenta lo escribe; a un personaje le llega como "Oí decir: ...". El pueblo no simula el suceso.
- **El juez:** al final de cada hora, otra llamada al modelo revisa los mensajes y marca cuáles hablan del rumor plantado y cuánto lo deformaron (0-10). No es un personaje y no influye en ellos.
- Todo queda registrado en `events.jsonl`: eso es nuestro conjunto de datos.

## 4. Demo en vivo (4 min) — Visual
1. Pestaña **En vivo**: el rumor que arrancó en el bloque 1 ya lleva varias horas del pueblo. Si la página se recargó, la corrida sigue y se pone al día sola.
2. Contar en quién se plantó y por dónde va.
3. Si Gemini falló (sin internet o sin cuota): correr uno con *Simulado*, que se ve igual pero tiene frases de relleno (explicarlo), o ir al plan B.
4. Mientras avanza, señalar: el globo rojo es el rumor, el "!" rojo es quien ya lo sabe, el panel derecho dice cuántos lo saben y la deformación.
5. Activar **Ver lo que piensan** un momento para mostrar el razonamiento de un personaje.

**Plan B** (si falla internet o la API): pestaña **Repetir una corrida**, elegir la corrida de referencia, velocidad 2× y mover la barra a las 09:00-12:00, donde el robo se fusiona con un "ovni" inventado.

## 5. Resultados (3 min) — Datos
Ver `docs/resultados.md`. Mostrar en este orden:
1. **Curvas de propagación:** cuántos lo saben a cada hora, según en quién se plantó.
2. **Tabla por condición:** alcance, horas hasta que lo saben 4 de 8, mensajes y deformación.
3. **Rasgos contra conducta:** gusto por el chisme contra veces que lo contó, y distorsión contra deformación.
4. **Validación del juez:** acuerdo con las etiquetas del equipo (kappa).

Frases para decir (detalle y cifras en `docs/resultados.md`):
- "Plantado en Tomás, medio pueblo lo supo en 1 hora; en Lupita, la escéptica, tardó 5 y casi no se habló de él."
- "Don Chuy lo contó una sola vez, y fue el rumor más fiel: la historia se rompió cuando llegó a Tomás, que le agregó un asalto a mano armada." (Mostrar la tabla de la cadena.)
- "El techo del alcance no lo pone el primero en oírlo: Don Anselmo y el Alcalde se encerraron en la iglesia a platicar entre ellos y nunca se enteraron."
- "No es un teléfono descompuesto que empeora en cada paso: el cambio grande ocurre en el primer eslabón."
- "Los rasgos se notan: distorsión contra deformación da ρ = 0.89. Pero es una corrida por condición: son indicios, no pruebas."

## 6. Límites y uso de IA (1.5 min) — Producción
- Pocas corridas (una por condición): los resultados son indicios, no pruebas.
- El juez es otro modelo de lenguaje: se equivoca cuando las historias se mezclan; por eso medimos también la similitud palabra por palabra (sin IA) y lo validamos a mano.
- Los personajes inventan chismes propios (p. ej. "algo raro en la plaza"), que contaminan la medición; el día de control mide cuánto.
- Bitácora de IA (`docs/bitacora_ia.md`): qué pedimos, qué salió y qué corregimos nosotros.

## 7. Cierre (30 s) — Producción
- "Quién oye primero un rumor decide qué tan rápido corre y cuánto cambia; quién está aislado decide hasta dónde llega."
- "¿Preguntas?"

## Preguntas probables
- **¿Por qué no programaron a los personajes?** Queríamos ver qué hace el modelo con una personalidad; el código no decide por ellos.
- **¿Cómo saben que el juez acierta?** Comparamos con ~30 mensajes etiquetados a mano (acuerdo y kappa) y con la similitud, que no usa IA.
- **¿Es reproducible?** La misma semilla y la caché repiten exactamente la corrida; las corridas del experimento están en el repositorio.
- **¿Cuánto cuesta?** Un día con 8 personajes son ~165 llamadas a Gemini Flash-Lite.
