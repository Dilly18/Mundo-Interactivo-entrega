# Mundo Interactivo

Proyecto universitario (4 personas, entrega en 8 días desde el 30-nov-2026). La demo no debe fallar y el análisis de datos pesa tanto como la simulación.

## Al empezar cada sesión
Lee `tasks/lessons.md` y `tasks/todo.md`. La sección "Para retomar" de `todo.md` dice en qué fase vamos, en qué rama y cuál es el siguiente paso.

## Reglas
- Trabaja por fases; al terminar cada una, muestra evidencia (pruebas, corrida, logs) y espera el visto bueno.
- Los personajes ya fueron revisados por el equipo: no cambies `data/town.json` sin avisar.
- Cambios mínimos, sin sobreingeniería, causa raíz antes que parches. Docstrings breves en español.
- Las API keys viven solo en `.env`. Nunca imprimirlas ni registrarlas. Avisa si ves un secreto en el repo.
- Commits pequeños y descriptivos en español, con la identidad de git ya configurada.
- Registra cada uso relevante de IA en `docs/bitacora_ia.md` y cada corrección del equipo en `tasks/lessons.md`.
- El nombre es "Mundo Interactivo".

## Git y GitHub
- Remoto: `origin` = github.com/Dilly18/Mundo-Interactivo (privado).
- Push permitido sin preguntar después de cada commit (autorizado el 1-dic-2026).
- Cambios importantes (prompts, esquemas, simulación, frontend) en una rama propia (`trabajo/fase-N`) hasta que pasen las pruebas; luego merge a `main`.
- Copia pública para el profesor: `entrega` = github.com/Dilly18/Mundo-Interactivo-entrega. Se actualiza con `tools/publicar_entrega.sh`, que reescribe el correo de los commits al anónimo de GitHub. Nunca empujar `origin` directo a la copia.
- No presentar prompts reescritos como si fueran los originales: en la bitácora va el texto exacto y, si se quiere, una versión técnica marcada como reescritura.
- Al cerrar cada fase (con visto bueno), tag anotado `fase-N` como respaldo estable. La rama vieja `fase-3` comparte nombre con su tag: súbelo con `git push origin refs/tags/fase-3`. Nunca force push ni borrar ramas o tags de respaldo.

## Comandos
- Pruebas: `.\.venv\Scripts\python.exe -m pytest`
- Corrida: `.\.venv\Scripts\python.exe -m backend.run --provider mock --agentes 3`
- Con Gemini (gasta cuota): `.\.venv\Scripts\python.exe -m backend.run --intercambios 1 --pensamientos`
- Página (demo): `.\.venv\Scripts\python.exe -m backend.server`
- Bitácora de prompts (.docx): `.\.venv\Scripts\python.exe tools/bitacora/generar.py` (sale en `classroom/`, que git ignora; nombres solo en `datos_equipo.local.json`). La bitácora, `tools/bitacora/` y el guion no van en el repositorio: son archivos solo de esta computadora.
- Copia pública: `bash tools/publicar_entrega.sh` (si se detiene, hay una edición hecha en GitHub: traerla aquí primero)
- Análisis del rumor: `.\.venv\Scripts\python.exe -m analysis.rumor [carpeta]`
- Diseño y formato de datos: `docs/diseno.md`
- Si `.env` dice que hay key, compruébalo sin mostrarla (solo nombre y largo del valor): a veces no se guardó.
