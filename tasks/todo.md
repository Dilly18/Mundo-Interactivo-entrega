# Pendientes (demo: 7 de diciembre de 2026)

## Para retomar (actualizado el 6-dic-2026)
- **Fase actual:** 5 aprobada el 6-dic (tag `fase-5`). Respaldos: tags `fase-2` a `fase-5`. Solo falta el ensayo y entregar.
- **Para Classroom:** subir `classroom/Bitacora_...docx` (lleva los nombres; es local y no se publica). La de `docs/` es la pública, sin nombres.
- **Dos repositorios:** `origin` (privado, Dilly18/Mundo-Interactivo, donde se trabaja) y la copia pública para el profesor (Dilly18/Mundo-Interactivo-entrega). Después de subir cambios a `main`, actualizar la copia con `bash tools/publicar_entrega.sh` (anonimiza el correo de los commits).
- **Entregables:** `docs/resultados.md` (+ `docs/resultados/`), `docs/guion.md`, la bitácora .docx y `docs/conversaciones/`.
- **Bitácora .docx:** se genera con `python tools/bitacora/generar.py` desde la plantilla y los insumos de `tools/bitacora/insumos/`. Fecha y enlace en `tools/bitacora/datos_equipo.json`; nombres en `datos_equipo.local.json` (git lo ignora). Correr sin argumentos (Classroom) y con `--publica` (docs/). Nunca reescribir los prompts originales: las versiones técnicas van marcadas como reescritura.
- **Gemini:** solo capa gratuita (decisión del 2-dic). La demo arranca la corrida en el bloque 1 del guion.
- **Siguiente paso:** ensayo y subir a Classroom `classroom/Bitacora_...docx`. El guion ya proyecta la corrida guardada (copia en Word: `classroom/Guion_presentacion.docx`) y no promete la validación a mano. Falta que el usuario confirme si usó el chat de claude.ai en la ideación (la bitácora dice que sí).
- **Página:** `python -m backend.server` (ver README). Para probarla sin ventana se usó Chrome headless controlado por DevTools (un script temporal, no está en el repo).
- **Corrida de referencia con Gemini:** `data/runs/20261201-103205-gemini-s42` (guardada en git a propósito). Trae `events.jsonl`, las tablas del rumor y el grafo. Sirve para el replay de la Fase 4 sin gastar cuota.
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
- [x] 4. Frontend en vivo y replay (aprobada el 2-dic, tag `fase-4`)
  - Aprobado: pixel art con paquetes CC0 de Kenney; si una imagen no carga, se dibujan círculos
  - [x] `backend/server.py`: página, API de corridas y WebSocket en vivo (se reanuda al recargar)
  - [x] Mapa con edificios, caminos, árboles, globos de diálogo, marca roja de quién conoce el rumor y tono nocturno
  - [x] Replay con barra de horas, pausa y velocidad; en vivo con rumor, a quién plantarlo y modelo
  - [x] 79 pruebas pasan (9 nuevas del servidor); probado en Chrome a 1366×768 y 1920×1080, sin imágenes y en vivo con mock y con Gemini desde caché (0 llamadas)
- [x] 5. Experimento, tablas, README y guion (aprobada el 6-dic, tag `fase-5`)
  - [x] Experimento elegido por el equipo: mismo rumor plantado en Marisol, Tomás, Lupita y Don Chuy + control, capa gratuita
  - [x] 4 corridas nuevas con Gemini (437 llamadas, 0 inválidas); manifiesto en `analysis/experimento.json`
  - [x] `python -m analysis.experimento`: tablas, curvas, rasgos (Spearman), generaciones; hoja ciega y validación (kappa)
  - [x] `docs/resultados.md`, `docs/guion.md` con frases de resultados, README actualizado
  - [x] Bitácora de ingeniería de prompts (.docx) con prompts exactos y prueba de inyección (2 llamadas)
  - [ ] Validación del juez: el equipo llena `docs/resultados/etiquetar.csv` y se corre `validar`
  - [x] Filtro del rumor (groserías y personas reales) en `backend/filtro.py`; listas en `data/filtro.json` y `data/filtro_local.json`
  - [x] Bitácora .docx: prompts originales exactos + versión técnica marcada como reescritura (no se presentan reescrituras como originales)
  - [x] Copia pública para el profesor: github.com/Dilly18/Mundo-Interactivo-entrega (correo de los commits cambiado al anónimo de GitHub)
- [ ] Ensayo y corrida de respaldo

## Observaciones para la Fase 5
- **Demo en vivo con Gemini (capa gratuita, decisión del 2-dic):** a 10 llamadas por minuto un día tarda 10-15 min, así que el guion arranca la corrida en el bloque 1 y la muestra en el bloque 4. Medirlo en el ensayo. Respaldo: repetir la corrida de referencia, o correr en vivo con el rumor de prueba, que sale de la caché al instante en la computadora que la generó.
- Doña Rosa inventa un chisme sobre "algo raro en la plaza" a las 08:00 en las dos corridas reales. En la de la Fase 3, Tomás lo volvió un ovni y Marisol lo fusionó con el robo plantado. Es buen material para la demo, pero contamina la medición: considerar un día de control (`--sin-rumor`) para comparar.
- El juez distingue mal cuando las historias ya se fusionaron (cuenta mensajes que solo hablan de naves) y a veces pone deformación a mensajes que solo niegan. La `similitud` (sin LLM) sirve de contraste.
- Don Anselmo y el Alcalde casi no hablan con el resto; Doña Rosa y Lupita casi no salen de la panadería por platicar.
- Con `LLM_RPM=10` hubo 17 errores 429 en una corrida y 0 en otra: revisar el límite real del proyecto.

## Equipo
- [ ] Seguir `docs/tutorial_gemini.md` (key en `.env` y límites)
- [x] Decisión del 2-dic: no se activa facturación; todo el proyecto y la demo usan la capa gratuita de Gemini
- [ ] Revisar en AI Studio el RPM real de Gemini 3.5 Flash-Lite; si es mayor que 10, subir `LLM_RPM` para que la demo vaya más rápido
- [ ] Agregar a `data/filtro_local.json` (solo local, git lo ignora) los nombres y apellidos de los compañeros del salón antes de la demo; el del profesor ya está
- [ ] Llenar la columna "Quién" de la bitácora
- [ ] Agregar a los compañeros como colaboradores en GitHub (listo salvo uno, que se agrega después)
- [ ] Etiquetar a mano los 30 mensajes de `docs/resultados/etiquetar.csv` (instrucciones en `docs/resultados.md`)
- [x] Bitácora .docx: nombres puestos (sin matrículas); sin enlace de ideación, se enlaza la transcripción
