# Mundo Interactivo

Proyecto universitario (4 personas, entrega en 8 días desde el 30-nov-2026). La demo no debe fallar y el análisis de datos pesa tanto como la simulación.

## Al empezar cada sesión
Lee `tasks/lessons.md` y `tasks/todo.md`.

## Reglas
- Trabaja por fases; al terminar cada una, muestra evidencia (pruebas, corrida, logs) y espera el visto bueno.
- Los personajes ya fueron revisados por el equipo: no cambies `data/town.json` sin avisar.
- Cambios mínimos, sin sobreingeniería, causa raíz antes que parches. Docstrings breves en español.
- Las API keys viven solo en `.env`. Nunca imprimirlas ni registrarlas. Avisa si ves un secreto en el repo.
- Commits pequeños y descriptivos en español, con la identidad de git ya configurada. No hagas push sin permiso.
- Registra cada uso relevante de IA en `docs/bitacora_ia.md` y cada corrección del equipo en `tasks/lessons.md`.
- El nombre es "Mundo Interactivo".

## Comandos
- Pruebas: `.\.venv\Scripts\python.exe -m pytest`
- Corrida: `.\.venv\Scripts\python.exe -m backend.run --provider mock --agentes 3`
- Diseño y formato de datos: `docs/diseno.md`
