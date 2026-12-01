# Bitácora de uso de IA

Evidencia de cómo usamos IA en el proyecto. Una fila por uso relevante.

| Fecha | Quién | Herramienta | Qué pedimos | Qué salió | Qué corregimos nosotros |
|---|---|---|---|---|---|
| 2026-11-30 | | Claude | Lluvia de ideas del proyecto; evaluación de opciones | Se eligió el pueblo de agentes | |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Revisar el repo y proponer un plan por fases | Plan aprobado. Detectó correo de ejemplo en el commit inicial y que el modelo de `.env.example` (Gemini 2.5) está limitado a usuarios previos | Se decidió: reescribir el commit; capa gratuita para desarrollar y pago para la demo |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Fase 1: núcleo con MockClient, consola, registro y pruebas | Código en `backend/` y `tests/`; un día completo corre sin errores | Una prueba falló (modelo vacío en `config.json`) y la IA corrigió la causa en `Config`. Revisión del equipo pendiente |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Redactar 8 personajes con rasgos, relaciones y horarios | Borrador en `data/town.json` | Pendiente de revisión por los 4 integrantes |
