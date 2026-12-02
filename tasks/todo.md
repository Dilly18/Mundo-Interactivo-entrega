# Pendientes (demo: 7 de diciembre de 2026)

## Para retomar (actualizado el 1-dic-2026, 22:45)
- **Fase actual:** 4 terminada en código y unida a `main`. El usuario abrió la página y le pareció bien, pero **pidió revisarla con calma el 2-dic antes de aprobarla**. No poner el tag `fase-4` ni empezar la Fase 5 hasta ese visto bueno explícito.
- **Primer paso de la siguiente sesión:** abrir la página con el usuario (`cd` a la carpeta del proyecto y luego `python -m backend.server`), recoger sus cambios, aplicarlos en `trabajo/fase-4` y pedir el visto bueno.
- Respaldos estables: tags `fase-2` y `fase-3`.
- **Rama:** `main`. La Fase 4 se hizo en `trabajo/fase-4`. Para la Fase 5, crear `trabajo/fase-5`.
- **Página:** `python -m backend.server` (ver README). Para probarla sin ventana se usó Chrome headless controlado por DevTools (un script temporal, no está en el repo).
- **Corrida de referencia con Gemini:** `data/runs/20261201-103205-gemini-s42` (guardada en git a propósito). Trae `events.jsonl`, las tablas del rumor y el grafo. Sirve para el replay de la Fase 4 sin gastar cuota.
- **Siguiente paso:** Fase 5 (experimento, tablas, README y guion), después del visto bueno de la Fase 4.
- **Cuota:** un día completo con 8 agentes y rumor gasta unas 165 llamadas y ~18 min con `LLM_RPM=10`. Repetirlo sale de `data/cache/` (local, no está en git).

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
- [x] 3. Rumor, propagación, grafo y deformación (aprobada el 1-dic, tag `fase-3`)
  - [x] Prompt: solo existen las personas del pueblo
  - [x] `--rumor`, `--plantar`, `--sin-rumor`; evento `rumor`
  - [x] Juez por tick: `sobre_rumor`, `deformacion`, `cambios` (sustituye a pedirle la marca al agente, para no mostrarle el rumor)
  - [x] `python -m analysis.rumor`: alcance, generaciones, similitud, CSV y grafo PNG
  - [x] 70 pruebas pasan
  - [x] Corrida real: rumor plantado en Marisol, llegó a 5 de 8 en 4 horas, 18 mensajes, deformación media 9.7/10
  - [ ] Validar al juez con los ~30 mensajes etiquetados a mano (`rumor_mensajes.csv` de la corrida de referencia)
- [ ] 4. Frontend en vivo y replay (código listo; falta el visto bueno)
  - Aprobado: pixel art con paquetes CC0 de Kenney; si una imagen no carga, se dibujan círculos
  - [x] `backend/server.py`: página, API de corridas y WebSocket en vivo (se reanuda al recargar)
  - [x] Mapa con edificios, caminos, árboles, globos de diálogo, marca roja de quién conoce el rumor y tono nocturno
  - [x] Replay con barra de horas, pausa y velocidad; en vivo con rumor, a quién plantarlo y modelo
  - [x] 79 pruebas pasan (9 nuevas del servidor); probado en Chrome a 1366×768 y 1920×1080, sin imágenes y en vivo con mock y con Gemini desde caché (0 llamadas)
- [ ] 5. Experimento, tablas, README y guion
- [ ] Ensayo y corrida de respaldo

## Observaciones para la Fase 5
- **Demo en vivo con Gemini:** a 10 llamadas por minuto un día tarda ~18 min. Con facturación (más RPM) debería bajar a 1-2 min: medirlo en el ensayo. Respaldo: repetir la corrida de referencia, o correr en vivo con el rumor de prueba, que sale de la caché al instante en la computadora que la generó.
- Doña Rosa inventa un chisme sobre "algo raro en la plaza" a las 08:00 en las dos corridas reales. En la de la Fase 3, Tomás lo volvió un ovni y Marisol lo fusionó con el robo plantado. Es buen material para la demo, pero contamina la medición: considerar un día de control (`--sin-rumor`) para comparar.
- El juez distingue mal cuando las historias ya se fusionaron (cuenta mensajes que solo hablan de naves) y a veces pone deformación a mensajes que solo niegan. La `similitud` (sin LLM) sirve de contraste.
- Don Anselmo y el Alcalde casi no hablan con el resto; Doña Rosa y Lupita casi no salen de la panadería por platicar.
- Con `LLM_RPM=10` hubo 17 errores 429 en una corrida y 0 en otra: revisar el límite real del proyecto.

## Equipo
- [ ] Seguir `docs/tutorial_gemini.md` (key en `.env` y límites)
- [ ] Antes de Fase 4/5: activar facturación en un proyecto de Gemini
- [ ] Llenar la columna "Quién" de la bitácora
- [ ] Agregar a los compañeros como colaboradores en GitHub (listo salvo uno, que se agrega después)
- [ ] Etiquetar a mano ~30 mensajes (Fase 3/5)
