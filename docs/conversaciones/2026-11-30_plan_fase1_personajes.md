# Conversación con Claude Code: 2026-11-30 plan fase1 personajes
Exportada de la transcripción local de Claude Code. Incluye los mensajes del usuario tal como se escribieron, las respuestas en texto de Claude y las opciones que eligió el usuario. Se omiten los comandos y archivos que Claude ejecutó o leyó. Horas en tiempo del centro de México.

## Usuario · 2026-11-30 20:04

Eres el ingeniero principal de un proyecto universitario en equipo (4 personas) para la materia "Introducción a Datos" de Ingeniería en Datos e Inteligencia Artificial. El repositorio se llama "Mundo Interactivo". Tenemos 8 días, así que el alcance debe ser realista y la demo no debe fallar.

ANTES DE ESCRIBIR CÓDIGO: entra en modo plan, revisa el contenido actual del repo (puede estar vacío o ya tener archivos; no sobrescribas nada sin avisarme) y propón un plan por fases. Espera mi aprobación del plan. Si algo es ambiguo, hazme preguntas antes de decidir.

## Qué estamos construyendo
Un pueblo virtual simulado donde viven 8 agentes controlados por un LLM. Cada agente tiene personalidad, memoria y metas; se mueven entre lugares, conversan y toman decisiones solos. En la demo, el salón escribe un RUMOR, lo plantamos en un agente y todos ven en vivo cómo se propaga y se deforma. Después analizamos los datos (grafo de propagación, índice de deformación, comparación entre personalidades).

La asignatura exige demostrar uso de IA y tener una parte de datos real, así que la parte de análisis es tan importante como la simulación.

## Reglas generales
- Nombre del proyecto: "Mundo Interactivo". Si algún archivo (README, etc.) dice "Pueblo de Agentes de IA", corrígelo a "Mundo Interactivo".
- Backend en Python 3.11+, frontend web simple (HTML + JavaScript con canvas, sin frameworks pesados). Backend con FastAPI y WebSocket.
- Proveedor de LLM intercambiable con una sola variable en .env (LLM_PROVIDER = gemini | anthropic | mock). Implementa una interfaz común (clase base LLMClient) con GeminiClient, AnthropicClient y MockClient. Usamos primero Gemini (capa gratuita de Google AI Studio, con límites estrictos por minuto) y quizá Claude para las corridas finales.
- MockClient devuelve respuestas deterministas válidas para poder probar toda la simulación sin gastar API ni depender de internet.
- Control de costos y límites: limitador de tasa con reintentos y backoff exponencial, tope máximo de llamadas por corrida (configurable) y caché de respuestas por hash del prompt para poder repetir corridas.
- Salida estructurada: pide JSON al modelo, valida con pydantic y reintenta si es inválido. Nunca confíes en texto libre.
- Seguridad: la API key solo vive en .env, que debe estar en .gitignore desde el primer commit. Hay un .env.example sin valores. Nunca imprimas ni registres keys. Si ves algún secreto en el repo, avísame.
- El pueblo es ficticio. Lo que el usuario escriba como rumor se limita a 200 caracteres y pasa un filtro básico (sin insultos ni personas reales).
- Git: usa la identidad de git ya configurada en mi máquina; no inventes nombres ni correos. Commits pequeños y descriptivos en español.
- Mantén lo simple: cambios mínimos, sin sobreingeniería, causa raíz en lugar de parches. Docstrings breves en español.
- Registra en docs/bitacora_ia.md cada paso relevante donde se usó IA (fecha, herramienta, qué se pidió, qué salió, qué se corrigió). Si te corrijo algo, anota la lección en tasks/lessons.md para no repetir el error. Revisa ese archivo al inicio de cada sesión.

## Estructura del repo
backend/ (simulación, agentes, LLM), frontend/ (mapa y panel en vivo), data/ (town.json y corridas en data/runs/), analysis/ (grafo, métricas, gráficas), docs/ (bitácora y diseño). Si el repo ya trae esta estructura, úsala; si no, créala.

## Mundo (datos en data/town.json, editable por el equipo)
8 lugares: Plaza, Panadería, Cantina, Escuela, Iglesia, Taller, Mercado, Ayuntamiento.

8 personajes (BORRADOR escrito por Claude; el equipo de 4 los debe revisar y aprobar antes de la Fase 2):
1. Doña Rosa, panadera: chismosa, cálida, conoce a todos.
2. Don Chuy, cantinero: discreto, escéptico.
3. Lupita, maestra: racional, verifica antes de creer.
4. Beto, mecánico: ingenuo, crédulo, leal a Doña Rosa.
5. Marisol, reportera del boletín del pueblo: curiosa, ambiciosa.
6. Don Anselmo, sacerdote: moralista, cuida la reputación de todos.
7. Tomás, universitario de 19 años: inquieto, comparte todo.
8. Alcalde Ramírez: cuida su imagen, manipula la información.

Cada uno con: nombre, oficio, personalidad (con rasgos numéricos que sí influyan en cómo propaga o frena rumores, p. ej. credulidad 0-10 y gusto por el chisme 0-10), relaciones con los demás y un horario base.

Rumor de prueba: "Se robaron la caja de la panadería y dicen que fue alguien del pueblo."

## Simulación
- Tiempo por ticks: 1 tick = 1 hora del pueblo, día de 8:00 a 22:00.
- En cada tick, cada agente recibe: su perfil, sus memorias relevantes, su ubicación, quién está ahí y la hora. Responde en JSON: {accion, destino, hablar_con, mensaje, pensamiento}.
- Si dos o más agentes coinciden en un lugar, pueden conversar hasta 3 intercambios por tick. Todo lo dicho y escuchado entra a la memoria de los participantes.
- Memoria: lista de observaciones con tick, texto e importancia (1-10). Recuperación simple: las más recientes más las de mayor importancia o que compartan palabras clave con la situación actual. Una reflexión (resumen de memorias) cada cierto número de ticks puede ir en la Fase 5.
- Para ahorrar llamadas: los agentes de un mismo tick se llaman en paralelo con un límite de concurrencia configurable.

## Registro de datos (crítico para el análisis)
Cada corrida guarda en data/runs/<run_id>/ un events.jsonl y un config.json (semilla, proveedor, modelo, personalidades). Cada evento de conversación registra: tick, lugar, emisor, receptor, texto y si el mensaje contiene el rumor (contiene_rumor: true/false) con la versión del rumor tal como se dijo. Cada agente que "se entera" del rumor queda registrado con quién se lo contó y en qué tick.

## Frontend
Una sola página: mapa 2D con los 8 lugares, agentes como círculos con nombre, globos de diálogo, feed lateral de conversaciones, reloj del pueblo, control de velocidad, campo para escribir y plantar un rumor en un agente elegido, y un modo REPLAY que reproduce un events.jsonl grabado (respaldo si falla la API durante la demo).

## Análisis (carpeta analysis/)
Script o notebook que, dada una corrida: construya el grafo de propagación con networkx, calcule velocidad y alcance, y puntúe de 0 a 10 la deformación de cada versión del rumor respecto al original (puntuación hecha por un LLM en lote, con caché). Gráficas con matplotlib. Después, una comparación entre al menos 5 corridas variando personalidades (p. ej. todos escépticos vs. todos chismosos) y una tabla resumen.

## Fases (detente al final de cada una, muéstrame evidencia y espera mi visto bueno)

Fase 1 — Núcleo con MockClient: estructura del proyecto, LLMClient + MockClient, town.json, 3 agentes moviéndose y conversando por consola durante un día completo, logging a events.jsonl. Prueba: un comando corre un día sin errores y produce un events.jsonl válido. Incluye pruebas automáticas (pytest) del esquema JSON y de la memoria.

PUNTO DE CONTROL OBLIGATORIO ANTES DE LA FASE 2: los personajes de town.json son un borrador. Al terminar la Fase 1, detente y no avances hasta que el equipo los apruebe. Muéstrame los 8 personajes en una tabla legible (nombre, oficio, personalidad, credulidad, gusto por el chisme, relaciones principales). Revisa tú mismo que sean lo bastante distintos entre sí y tengan carácter marcado, porque de eso depende que la demo se vea bien. Si ves personajes parecidos o planos, propón ajustes concretos. Espera a que yo confirme que los 4 integrantes los revisaron y a que te diga qué cambiar. Solo entonces empieza la Fase 2.

Fase 2 — LLM real: GeminiClient con validación, reintentos, límite de tasa y caché. Sube a los 8 agentes. Prueba: una corrida real de un día dentro de los límites de la capa gratuita, reportando número de llamadas y tiempo.

Fase 3 — Rumor y datos: inyección del rumor, detección de propagación, grafo y métrica de deformación. Prueba: una corrida con rumor produce el grafo y una gráfica.

Fase 4 — Frontend en vivo y modo replay, con WebSocket. Prueba: abrir el navegador, ver la simulación y plantar un rumor.

Fase 5 — Experimento y pulido: 5 corridas comparativas, tablas y gráficas finales, AnthropicClient opcional, reflexiones de los agentes si hay tiempo, README actualizado y guion de la demo.

## Definición de terminado de cada fase
No marques una fase como completa sin demostrarlo: corre las pruebas, ejecuta la simulación, revisa los logs y muéstrame la salida. Antes de presentarme algo, pregúntate si un ingeniero senior

### Claude · 2026-11-30 20:04

Voy a entrar en modo plan y revisar lo que ya existe antes de proponer nada.

### Claude · 2026-11-30 20:04

Encontré `pueblo-agentes-ia.zip` en Descargas. Reviso su contenido sin extraerlo.

### Claude · 2026-11-30 20:05

Ya hay un esqueleto de repo dentro del zip. Antes de calcular el presupuesto de llamadas, verifico los modelos y límites actuales de Gemini.

### Claude pregunta · 2026-11-30 20:06

Encontré el esqueleto del repo solo como zip: Descargas\pueblo-agentes-ia.zip (con .git, 1 commit, README y carpetas vacías). No está extraído y no vi otra copia en las carpetas que revisé. ¿Desde dónde trabajamos?

  - **Extraer a mundo-interactivo (Recomendado)**: Lo extraigo en C:\Users\dulio\mundo-interactivo (carpeta nueva). El zip queda intacto como respaldo.
  - **Hay otra copia**: Ya existe en GitHub u otra carpeta. Escribe la URL o la ruta en 'Otro'.

### Claude pregunta · 2026-11-30 20:06

El único commit de ese zip está firmado como 'Dulio <dulio@example.com>', un correo de ejemplo que no es el configurado en tu git (Dilly18). Pediste no inventar identidades. ¿Qué hago con ese commit? (El zip no tiene remoto configurado.)

  - **Reescribirlo (Recomendado)**: Cambio autor a tu identidad configurada y el mensaje a 'Mundo Interactivo'. Reescribe historial: solo es seguro si nadie del equipo lo ha subido o clonado.
  - **Dejarlo igual**: Los commits nuevos usan tu identidad; el inicial conserva el correo de ejemplo y el nombre viejo.

### Claude pregunta · 2026-11-30 20:06

La capa gratuita de Gemini ronda 10-15 llamadas/minuto y 500/día en Flash-Lite (cifra de terceros; confírmenla en AI Studio). Un día con 8 agentes son unas 170-390 llamadas, o sea 12-40 min por corrida: lento para una demo en vivo. ¿Qué presupuesto de API tienen?

  - **Gratis + pago solo en demo**: Desarrollo en capa gratuita; activan facturación de Gemini (unos pocos dólares) para corridas finales y demo.
  - **Solo capa gratuita**: Cada integrante usa su propia key. La demo en vivo corre con pocos agentes por turno, caché y replay de respaldo.
  - **Tendremos Claude**: Hay créditos o presupuesto de Anthropic para las corridas finales; AnthropicClient pasa a ser obligatorio.

**Elección del usuario:** Your questions have been answered: "Encontré el esqueleto del repo solo como zip: Descargas\pueblo-agentes-ia.zip (con .git, 1 commit, README y carpetas vacías). No está extraído y no vi otra copia en las carpetas que revisé. ¿Desde dónde trabajamos?"="Extraer a mundo-interactivo (Recomendado)", "El único commit de ese zip está firmado como 'Dulio <dulio@example.com>', un correo de ejemplo que no es el configurado en tu git (Dilly18). Pediste no inventar identidades. ¿Qué hago con ese commit? (El zip no tiene remoto configurado.)"="Reescribirlo (Recomendado)", "La capa gratuita de Gemini ronda 10-15 llamadas/minuto y 500/día en Flash-Lite (cifra de terceros; confírmenla en AI Studio). Un día con 8 agentes son unas 170-390 llamadas, o sea 12-40 min por corrida: lento para una demo en vivo. ¿Qué presupuesto de API tienen?"="Gratis + pago solo en demo". You can now continue with these answers in mind.

### Claude · 2026-11-30 20:50

Plan aprobado. Empiezo con el Paso 0: extraer el repo y revisarlo antes de tocar nada.

### Claude · 2026-11-30 20:52

Repo limpio y commit reescrito. Ahora hago los cambios mínimos a los archivos existentes.

### Claude · 2026-11-30 20:54

Ahora el pueblo: `town.json` con los 8 personajes en borrador.

### Claude · 2026-11-30 20:55

La falla es real: `Config()` creado sin pasar por `cargar_config` dejaba el modelo vacío. Lo corrijo en la causa, dentro de `Config`.

### Claude · 2026-11-30 20:55

Pruebas en verde (42/42) y el día corre completo. Ahora escribo la documentación y luego verifico la evidencia.

### Claude · 2026-11-30 20:58

## Fase 1 terminada: me detengo en el punto de control

El repo está en `C:\Users\dulio\mundo-interactivo`. Un día completo corre en consola con el LLM falso (`mock`). No empiezo la Fase 2 hasta que me confirmes que los 4 revisaron los personajes.

### Evidencia

| Comprobación | Resultado |
|---|---|
| `pytest` (esquema JSON, memoria, límites del LLM, simulación) | 42 pasan; también en un clon limpio |
| `python -m backend.run --provider mock --agentes 3` | `completada`, 0 errores |
| Validación de `events.jsonl` | 83 eventos válidos: 42 decisiones, 21 mensajes, 18 movimientos, inicio y fin |
| Misma semilla dos veces | Archivos idénticos (hash `1BF80DA37878F68E`) |
| 8 agentes con mock | 248 eventos; 188 llamadas con 3 intercambios, 137 con 1 |
| Secretos en el historial de git | Ninguno; todavía no existe `.env` |

```
===== 14:00 =====
  Plaza | Doña Rosa -> Lupita: Oye, Lupita, ¿tienes un momento?
  Plaza | Lupita -> Doña Rosa: Luego te cuento con más calma, Doña Rosa.

events.jsonl válido: 83 eventos
Llamadas al LLM: 56 | aciertos de caché: 0
```

- **El mock solo prueba la mecánica:** sus frases son de relleno y de los rasgos solo usa el gusto por el chisme. Las llamadas con un modelo real pueden llegar a unas 390 por día.
- **Un fallo corregido:** una prueba detectó que `config.json` podía guardar el modelo vacío; lo arreglé en [config.py](backend/config.py).
- **Git:** reescribí el commit inicial con tu identidad e hice commits pequeños en español. No hice push y el zip sigue intacto.
- **Dependencias:** instalé solo las de esta fase; las demás únicamente comprobé que pip puede resolverlas.
- **Para correrlo:** usa `.\.venv\Scripts\python.exe`, porque `python` no funciona en tu PATH.

### Los 8 personajes (borrador)

| Nombre | Oficio | Personalidad | Cred. | Chisme | Relaciones principales |
|---|---|---|:-:|:-:|---|
| Doña Rosa | Panadera | Cálida, cuenta todo como confidencia | 6 | 9 | Quiere a Beto; comadre de Chuy |
| Don Chuy | Cantinero | Seco, con refranes; no cree y cambia de tema | 3 | 1 | Protege a Beto; esquiva a Marisol |
| Lupita | Maestra | Pide pruebas y corrige en voz alta | 2 | 4 | Corrige a Rosa; exige cuentas al alcalde |
| Beto | Mecánico | Ingenuo, leal, confunde detalles | 10 | 5 | Adora a Rosa; le gusta Marisol |
| Marisol | Reportera | Interroga, busca culpables, hace titulares | 4 | 8 | Su fuente es Rosa; quiere destapar al alcalde |
| Don Anselmo | Sacerdote | Reprende, quita nombres, suaviza | 5 | 2 | Regaña a Rosa; frena a Marisol |
| Tomás | Universitario | Acelerado, con jerga, exagera | 7 | 10 | Cuate de Beto; quiere colaborar con Marisol |
| Alcalde Ramírez | Alcalde | Encantador, acomoda la versión a su favor | 1 | 6 | Usa a Beto; teme a Chuy y a Lupita |

### Mi crítica y propuestas (sin aplicar)

1. **Chuy, Lupita y Anselmo se parecen:** los tres frenan el rumor. Propongo Lupita con chisme 5 (lo repite solo para comprobarlo o desmentirlo) y Anselmo con 4 (habla del asunto para reprender).
2. **Rosa, Marisol y Tomás reciben la misma instrucción de chisme:** los rasgos entran en tres tramos (0-3, 4-6, 7-10). Propongo que Marisol intente sacar un nombre antes de contarlo.
3. **Beto y Tomás son los dos crédulos:** que Beto cambie un detalle al repetir y aclare que alguien se lo dijo.
4. **Chuy se verá plano en la demo:** darle un secreto, "anoche vio algo cerca de la panadería y no quiere decirlo".
5. **Agregar el rasgo `distorsion` (0-10):** Rosa 5, Chuy 1, Lupita 0, Beto 6, Marisol 7, Anselmo 4, Tomás 9, Alcalde 8. Separa a los parecidos y da una variable para analizar la deformación. Es la que más recomiendo.
6. **Error mío en los horarios:** Beto nunca coincide con Marisol ni con el alcalde, pese a sus relaciones. Con el horario propuesto pasaría de 0 a 4 y 5 horas con ellos.
7. **Demo:** Rosa es la dueña de la panadería afectada; conviene plantar el rumor en Tomás o Beto.

**Escrito para: los 4 integrantes del equipo.** La ficha con el detalle, los horarios y las casillas de visto bueno está en [docs/personajes_revision.md](docs/personajes_revision.md).

### Lo que necesito de ti
1. Tu visto bueno a la Fase 1.
2. La confirmación de que **los 4 revisaron** los personajes, y qué propuestas aceptan o qué más cambiar. El plan lo pone para mañana, 1 de diciembre.
3. Para la Fase 2: una key de Gemini escrita por ti en `.env` (no la pegues aquí) y los límites por minuto y por día que muestre [AI Studio](https://aistudio.google.com/docs/rate-limits). Las cifras que usé son de [terceros](https://aiplug.work/en/blog/gemini-free-tier-limits).

## Usuario · 2026-11-30 21:17

me gusta la fase 1, la parte de tu crutuca y propuesta has que sea lo mejor y mas viable para que tambien los personajes decidan por si mismos dependiendo como son como personas, se confirma que los 4 checamos los personajes, para el punto 3 si despues que trabajes me haces un tutorial para hacer eso

### Claude · 2026-11-30 21:18

Anotado: los 4 revisaron los personajes, así que paso el punto de control. Aplico las propuestas dejando que cada personaje decida según cómo es, avanzo la Fase 2 hasta donde se puede sin tu key, y al final te dejo el tutorial.

### Claude · 2026-11-30 21:20

El SDK ya cambió bastante, así que reviso la versión instalada antes de escribir el cliente.

### Claude · 2026-11-30 21:21

Cambios del pueblo aplicados. Ahora el código: el rasgo `distorsion`, instrucciones escritas como inclinaciones (para que decida cada personaje) y el cliente de Gemini.

### Claude · 2026-11-30 21:23

Las 59 pruebas pasan, pero el SDK simulado se salta la serialización real. Lo compruebo con el SDK verdadero interceptando solo la red.

### Claude · 2026-11-30 21:23

El cliente funciona con el SDK real: la key viaja solo en la cabecera, no hay reintentos duplicados y respeta la espera que pide la API. Ahora la documentación y el tutorial.

### Claude · 2026-11-30 21:24

Apliqué los cambios a los personajes y dejé listo el código de la Fase 2. **La Fase 2 aún no está terminada:** falta una corrida real con tu key.

## Personajes
Ahora el modelo recibe **cómo es cada quien** y decide en cada momento qué hacer; el código no decide por nadie y los horarios son costumbres, no obligaciones.

| Cambio | Detalle |
|---|---|
| Rasgo nuevo `distorsion` | Rosa 5, Chuy 1, Lupita 0, Beto 6, Marisol 7, Anselmo 4, Tomás 9, Alcalde 8 |
| Separar a los parecidos | Lupita sube a chisme 5 y Anselmo a 4 |
| Personalidades | Reescritas como formas de ser, sin pasos a seguir |
| Horarios | Beto coincide ahora 4 horas con Marisol y 5 con el alcalde (antes 0) |
| Don Chuy | Insinúa que sabe más de lo que dice |

- **Cambié una propuesta mía:** descarté que Chuy hubiera visto algo en la panadería, porque metía el tema del rumor antes de plantarlo y contaminaba los datos.
- **Para el análisis:** como a cada agente se le dice cuánto tiende a distorsionar, ese efecto es esperable. Conviene presentarlo así y medir cuánto lo refleja el modelo y cómo se acumula.

## Estado de la Fase 2
- **Hecho:** cliente de Gemini, comando de prueba, reintentos, límite por minuto, tope de llamadas, caché y corte limpio si se acaba la cuota.
- **Probado:** 59 pruebas sin internet, también en un clon limpio. Además usé el SDK real interceptando la red.
- **Sin verificar:** que Google acepte la petición con una key real y que los personajes se comporten según sus rasgos.

## Tutorial: key y límites
**Escrito para: ti y tus 3 compañeros.** La versión completa, con solución de problemas, está en [docs/tutorial_gemini.md](docs/tutorial_gemini.md).

**1. Crea la key.** Entra a [AI Studio > API keys](https://aistudio.google.com/apikey), pulsa **Create API key** y cópiala. Si ofrece restringirla, elige **Restrict to Gemini API only**. No actives facturación todavía.

**2. Guárdala en `.env`.** En la terminal de VS Code, dentro de `mundo-interactivo`:
```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
```
Completa estas líneas y guarda:
```
LLM_PROVIDER=gemini
GEMINI_API_KEY=pega_aqui_tu_key
LLM_RPM=10
MAX_INTERCAMBIOS=1
```

**3. Revisa tus límites.** En [AI Studio > Rate limit](https://aistudio.google.com/rate-limit), busca **Gemini 3.5 Flash-Lite** y anota RPM (por minuto), TPM (tokens por minuto) y RPD (por día). Ajusta `LLM_RPM` a tu RPM.

**4. Prueba la conexión** (2 llamadas):
```powershell
.\.venv\Scripts\python.exe -m backend.probar
```

**5. Si dice `Todo bien`, corre 3 agentes** (hasta 56 llamadas, unos 6 minutos a 10 por minuto):
```powershell
.\.venv\Scripts\python.exe -m backend.run --agentes 3 --intercambios 1 --pensamientos
```

**6. Corre el día completo** (hasta 168 llamadas, unos 17 minutos):
```powershell
.\.venv\Scripts\python.exe -m backend.run --intercambios 1 --pensamientos
```
Si se corta, repite el mismo comando: lo ya respondido sale de la caché.

⚠️ **Nunca pegues la key aquí** ni la muestres en capturas. En la capa gratuita Google usa lo que envías para mejorar sus productos, así que no metas datos personales.

## Qué necesito de ti
Tus valores de RPM, TPM y RPD, y la salida de los pasos 4 a 6 (o avísame cuando `.env` esté listo y las corro yo). Con eso reviso llamadas, tiempo, tokens y si los rasgos se notan, y te pido el visto bueno de la Fase 2.

## Usuario · 2026-11-30 21:38

se supone que yo debo de poner la problematica en el pueblo, entonces no es necesario que haya pasado algo en la panaderia, solo quiero aclarar eso y tengo duda, no hbas puesto nada en el repositorio de github?? y aparte no se de que valores ocupas y no entiendo aun bien lo de .env porque creo dices de hacerlo en el repositorio

### Claude · 2026-11-30 21:38

Sí tienes un repo en GitHub: `Dilly18/Mundo-Interactivo`. Reviso qué contiene.

### Claude · 2026-11-30 21:38

Está vacío, así que nada se había subido. Mientras tanto te dejo el `.env` preparado en tu computadora y corrijo lo del rumor.

### Claude · 2026-11-30 21:39

## 1. El rumor
Entendido: **tú pones la problemática** y no hace falta que haya pasado nada en el pueblo. Escribes el rumor que quieras, eliges a quién plantarlo y los personajes deciden qué hacer con él. La frase de la panadería queda solo como ejemplo para pruebas.

Quité la recomendación sobre Doña Rosa y lo anoté para la Fase 3, donde se programa plantar el rumor.

## 2. GitHub: todavía no he subido nada
Todo está **solo en tu computadora**, en `C:\Users\dulio\mundo-interactivo`. Debí decírtelo más claro.

Tu repositorio [Dilly18/Mundo-Interactivo](https://github.com/Dilly18/Mundo-Interactivo) es privado y está vacío. No subo nada sin tu permiso. Si me dices **"súbelo"**:
- Se suben el código, los documentos y los 13 commits, con el nombre y correo de tu git.
- No se suben tu `.env` ni las corridas.
- Tus compañeros podrán verlo cuando los agregues en **Settings > Collaborators**.

## 3. Qué es `.env`
Es un archivo de texto en la carpeta de tu computadora donde se guarda tu contraseña de Gemini (la "key"). **No va en la página de GitHub.** Git está configurado para ignorarlo, así que no se sube.

```
Tu computadora                      GitHub
mundo-interactivo/
├── backend/, docs/ ...   ──────►   se sube
└── .env  (tu key)          ✖       nunca se sube
```

**Ya te lo creé.** Solo falta tu key:

1. Entra a [aistudio.google.com/apikey](https://aistudio.google.com/apikey), pulsa **Create API key** y cópiala.
2. Abre el archivo: [.env](.env). Si el enlace no abre, pega esto en la terminal:
   ```powershell
   notepad C:\Users\dulio\mundo-interactivo\.env
   ```
3. Pega la key justo después del `=`, sin espacios ni comillas, y guarda con **Ctrl+S**:
   ```
   GEMINI_API_KEY=tu_key_va_aqui
   ```
4. No cambies las demás líneas.

## Qué necesito de ti
**Solo avísame "ya puse la key".** No me la mandes. Yo corro las pruebas y reviso los resultados.

Los "valores" que te pedí son los límites que Google le da a tu cuenta, y **son opcionales por ahora**:

| Sigla | Significa |
|---|---|
| RPM | llamadas permitidas por minuto |
| TPM | tokens (trozos de texto) por minuto |
| RPD | llamadas permitidas por día |

Se ven en [aistudio.google.com/rate-limit](https://aistudio.google.com/rate-limit), en la fila **Gemini 3.5 Flash-Lite**. Una captura de esa tabla sirve, siempre que no aparezca tu key. Si no la encuentras, dejamos 10 por minuto y seguimos.

¿Subo el proyecto a GitHub?
