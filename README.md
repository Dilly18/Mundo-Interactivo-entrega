# Mundo Interactivo

Simulación de un pueblo virtual donde viven agentes controlados por un LLM. Cada agente tiene personalidad, memoria y metas; conversan entre ellos y toman decisiones solos. Durante la demo, el salón **planta un rumor** y observamos cómo se propaga y se deforma.

Proyecto final de *Introducción a Datos* (Ing. en Datos e Inteligencia Artificial).

## Estado
- **Fase 1 lista:** un día del pueblo corre por consola con un LLM falso (`mock`), sin internet ni API key.
- **Fase 2 lista:** días completos con Gemini y 8 agentes; repetir una corrida sale de caché sin gastar cuota.
- **Fase 3 lista:** rumor plantado, juez que clasifica y mide la deformación, grafo y tablas de propagación.
- **Fase 4 lista:** página con el pueblo en pixel art, en vivo y para repetir corridas guardadas.
- **Fase 5 en revisión:** experimento (¿importa quién oye primero el rumor?), resultados, guion y bitácora de prompts.

## Resultados
Ver [docs/resultados.md](docs/resultados.md). En corto: quién oye primero el rumor decide qué tan rápido corre (1 hora plantado en Tomás, 5 en Lupita) y cuánto cambia (deformación 5.5 plantado en Don Chuy contra 9.7 en Marisol). El techo del alcance lo pone el par que se aísla en la iglesia. Una corrida por condición: son indicios, no pruebas.

Otros documentos: [guion de la presentación](docs/guion.md) y [bitácora de ingeniería de prompts](docs/Bitacora_Ingenieria_de_Prompts_Mundo_Interactivo.docx).

## Qué se mide (parte de datos)
- Grafo de propagación del rumor (quién se lo contó a quién y en qué turno)
- Índice de deformación (0-10) del rumor en cada retransmisión
- Comparación entre corridas con distintas personalidades

## Instalación (Windows, Python 3.11 o superior)
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # solo hace falta con un LLM real
```
En macOS o Linux: `python3 -m venv .venv` y `.venv/bin/python` en los comandos.

**Nunca subas el archivo `.env` al repositorio** y no pegues tu API key en chats ni capturas.

## Abrir la página (demo)
En una terminal (PowerShell), primero entra a la carpeta del proyecto y luego abre la página:
```powershell
cd C:\Users\<tu usuario>\mundo-interactivo   # o donde hayas descargado el proyecto
.\.venv\Scripts\python.exe -m backend.server
```
Se abre el navegador en <http://127.0.0.1:8000>. Para cerrar: Ctrl+C en la terminal.
- **En vivo:** quien presenta escribe el rumor, elige en quién plantarlo y pulsa *Empezar el día*. Con *Simulado* no gasta nada; con *Gemini* gasta cuota.
- **Repetir una corrida:** elige una corrida guardada y muévete por las horas con la barra. Sirve de respaldo si falla internet.
- La página solo se puede abrir desde esta computadora.

## Uso por consola
```powershell
# Un día con 3 agentes, mostrando lo que piensan
.\.venv\Scripts\python.exe -m backend.run --provider mock --agentes 3 --pensamientos

# Los 8 agentes, o una selección
.\.venv\Scripts\python.exe -m backend.run --provider mock
.\.venv\Scripts\python.exe -m backend.run --provider mock --agentes rosa,beto,tomas --semilla 7

# Plantar un rumor propio (texto libre) en un agente; sin --plantar, decide la semilla
.\.venv\Scripts\python.exe -m backend.run --provider mock --rumor "Dicen que van a cerrar la escuela" --plantar tomas
# Día de control sin rumor
.\.venv\Scripts\python.exe -m backend.run --provider mock --sin-rumor

# Analizar el rumor de la corrida más reciente: tablas CSV y grafo PNG en su carpeta
.\.venv\Scripts\python.exe -m analysis.rumor

# Experimento: tablas y gráficas en docs/resultados/ a partir de analysis/experimento.json
.\.venv\Scripts\python.exe -m analysis.experimento

# Pruebas (no usan internet ni tu key)
.\.venv\Scripts\python.exe -m pytest

# Con Gemini: primero sigue docs/tutorial_gemini.md
.\.venv\Scripts\python.exe -m backend.probar
.\.venv\Scripts\python.exe -m backend.run --provider gemini --intercambios 1
```
Cada corrida queda en `data/runs/<run_id>/` con `events.jsonl` y `config.json` (ver [docs/diseno.md](docs/diseno.md)).
Para conservar una corrida final en git: `git add -f data/runs/<run_id>`.

## Estructura
```
backend/    Simulación, agentes, llamadas al LLM
frontend/   Página: mapa en pixel art, en vivo y replay (sin librerías externas)
data/       town.json (editable) y registros de las corridas
analysis/   Grafo, métricas y gráficas del experimento
docs/       Bitácora de uso de IA y diseño
tests/      Pruebas automáticas
tasks/      Pendientes y lecciones aprendidas
```

## Editar el pueblo
Lugares y personajes viven en `data/town.json`. `credulidad`, `gusto_chisme` y `distorsion` van de 0 a 10.
Después de editar, corre las pruebas: detectan ids mal escritos y relaciones faltantes.

## Equipo y roles
| Rol | Responsable |
|---|---|
| Cerebro de agentes (prompts, memoria, backend) | |
| Visual (mapa, sprites, interfaz) | |
| Datos (registro, grafo, métricas, gráficas) | |
| Producción y bitácora (personajes, pruebas, presentación) | |

## Créditos
Gráficos: [Tiny Town](https://kenney.nl/assets/tiny-town) y [Tiny Dungeon](https://kenney.nl/assets/tiny-dungeon) de Kenney, licencia CC0 (dominio público). Las licencias están en `frontend/assets/`.

## Bitácora de IA
Todo uso de IA se registra en `docs/bitacora_ia.md`: qué se pidió, a qué herramienta, qué salió y qué corregimos nosotros.
