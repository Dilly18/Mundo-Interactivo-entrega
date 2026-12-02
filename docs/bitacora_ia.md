# Bitácora de uso de IA

Evidencia de cómo usamos IA en el proyecto. Una fila por uso relevante.

| Fecha | Quién | Herramienta | Qué pedimos | Qué salió | Qué corregimos nosotros |
|---|---|---|---|---|---|
| 2026-11-30 | | Claude | Lluvia de ideas del proyecto; evaluación de opciones | Se eligió el pueblo de agentes | |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Revisar el repo y proponer un plan por fases | Plan aprobado. Detectó correo de ejemplo en el commit inicial y que el modelo de `.env.example` (Gemini 2.5) está limitado a usuarios previos | Se decidió: reescribir el commit; capa gratuita para desarrollar y pago para la demo |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Fase 1: núcleo con MockClient, consola, registro y pruebas | Código en `backend/` y `tests/`; un día completo corre sin errores | Una prueba falló (modelo vacío en `config.json`) y la IA corrigió la causa en `Config`. Revisión del equipo pendiente |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Redactar 8 personajes con rasgos, relaciones y horarios | Borrador en `data/town.json` | Revisado por los 4 integrantes; ver la fila siguiente |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Aplicar la crítica de personajes, que decidan según su forma de ser | Rasgo `distorsion`, personalidades como inclinaciones, horarios ajustados | El equipo confirmó la revisión. La IA descartó su propia idea del secreto sobre la panadería porque contaminaba el experimento |
| 2026-11-30 | | Claude Code (Claude Sonnet 5.5) | Fase 2: cliente de Gemini y tutorial de configuración | `backend/llm/gemini.py`, `backend/probar.py`, pruebas sin red | Pendiente: corrida real con key |
| 2026-12-01 | | Claude Code (Claude Sonnet 5.5) | Fase 2: corridas reales con Gemini (3 y 8 agentes) y repetición desde caché | Días completos sin respuestas inválidas; la caché reproduce eventos idénticos. Detectó personas inventadas (p. ej. "comadre Chole") y que cualquier chisme se marcaba como rumor | El equipo aprobó: limitar a las personas del pueblo y medir solo el rumor plantado. Se eligió pixel art para la Fase 4 |
| 2026-12-01 | | Claude Code (Claude Opus 5.5) | Fase 3: plantar el rumor, juez que lo clasifica, análisis de propagación, grafo y deformación | `backend/rumor.py`, `analysis/rumor.py`, 11 pruebas nuevas, corrida real con 8 agentes | La IA propuso un juez en vez de la marca del agente (para no mostrarle el rumor); revisó la corrida, vio que el juez contaba mensajes de un chisme inventado que se fusionó con el rumor y ajustó sus instrucciones (de 24 a 18 mensajes). Pendiente: validar con etiquetas a mano |
| 2026-12-01 | | Claude Code (Claude Opus 5.5) | Fase 4: página en pixel art, en vivo y replay | `backend/server.py`, `frontend/` con gráficos CC0 de Kenney, 9 pruebas del servidor | La IA revisó capturas de Chrome y corrigió nombres encimados, globos que se tapaban, controles cortados en 1366×768 y un aviso viejo que tapaba el de error. Pendiente: revisión del equipo |
