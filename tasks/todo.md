# Pendientes (demo: 7 de diciembre de 2026)

## Fases
- [x] 1. Núcleo con MockClient (aprobada)
- [x] Control: los 4 integrantes revisaron los personajes
- [x] 2. GeminiClient y 8 agentes (aprobada el 1-dic, tag `fase-2`)
  - [x] Código y pruebas sin red
  - [x] `python -m backend.probar` con una key real
  - [x] Corrida real de un día con 3 agentes (55 llamadas, 5 min, 0 inválidas)
  - [x] Corrida real de un día con 8 agentes (163 llamadas, 16 min, 161k/21k tokens, 0 inválidas, 17 errores 429 reintentados)
  - [x] Segunda pasada desde caché (0 llamadas, eventos idénticos)
  - [x] Los rasgos se notan: Tomás y Marisol con rumor en 12/12 mensajes, Don Chuy 0 y casi callado
  - Para Fase 5: Don Anselmo no habló en todo el día; Rosa y Lupita no dejaron la panadería por platicar
- [ ] 3. Rumor, propagación, grafo y deformación
  - Aprobado: indicar en el prompt que solo existen las personas del pueblo
  - Aprobado: `contiene_rumor` marca solo el rumor plantado; los chismes inventados se permiten pero no cuentan
- [ ] 4. Frontend en vivo y replay
  - Aprobado: pixel art con paquetes CC0 de Kenney; si una imagen no carga, se dibujan círculos
- [ ] 5. Experimento, tablas, README y guion
- [ ] Ensayo y corrida de respaldo

## Equipo
- [ ] Seguir `docs/tutorial_gemini.md` (key en `.env` y límites)
- [ ] Antes de Fase 4/5: activar facturación en un proyecto de Gemini
- [ ] Llenar la columna "Quién" de la bitácora
- [ ] Etiquetar a mano ~30 mensajes (Fase 3/5)
