# Tutorial: conectar Gemini (key y límites)

Tiempo aproximado: 10 minutos más la primera corrida. Cada integrante usa **su propia key**.

## Reglas de seguridad
- La key va **solo** en el archivo `.env`. No la pegues en chats (tampoco en el de la IA), capturas, commits ni documentos.
- No compartas pantalla con `.env` abierto.
- Si se filtra: bórrala en AI Studio y crea otra.
- En la capa gratuita, Google usa lo que se envía para mejorar sus productos. No metas datos personales ni nombres reales.

## Antes de empezar
En una computadora nueva, instala primero el proyecto siguiendo la sección **Instalación** del [README](../README.md).

## 1. Crear la key
1. Entra a <https://aistudio.google.com/apikey> con tu cuenta de Google y acepta los términos si los pide.
2. Pulsa **Create API key**. Si te pide proyecto, usa el que aparece por defecto o crea uno.
3. Si la página ofrece restringirla (**Add restrictions**), elige **Restrict to Gemini API only**.
4. Copia la key.

No actives facturación todavía: eso es para las corridas finales.

## 2. Guardarla en `.env`
`.env` es un archivo de texto dentro de la carpeta del proyecto **en tu computadora**. No se sube a GitHub ni se edita en la página de GitHub: git lo ignora. Cada integrante tiene el suyo.

Abre la carpeta `mundo-interactivo` en VS Code (**File > Open Folder**), abre una terminal (**Terminal > New Terminal**) y ejecuta:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
```

Completa estas líneas, sin comillas ni espacios, y guarda:

```
LLM_PROVIDER=gemini
GEMINI_API_KEY=pega_aqui_tu_key
LLM_RPM=10
MAX_INTERCAMBIOS=1
```

Comprueba que git la ignora. Este comando debe responder `.env`:

```powershell
git check-ignore .env
```

## 3. Anotar tus límites
1. Entra a <https://aistudio.google.com/rate-limit> y elige el mismo proyecto de tu key.
2. Busca **Gemini 3.5 Flash-Lite** y anota:

| Dato | Qué es | Tu valor |
|---|---|---|
| RPM | llamadas por minuto | |
| TPM | tokens por minuto | |
| RPD | llamadas por día | |

3. En `.env`, pon `LLM_RPM` igual a tu RPM o un poco menor. Si no encuentras los valores, deja `10` y continúa.

Los límites son por proyecto, no por key. El contador diario se reinicia a medianoche del Pacífico (2:00 a. m. en el centro de México durante el invierno).

## 4. Probar la conexión (2 llamadas)
```powershell
.\.venv\Scripts\python.exe -m backend.probar
```
Si funciona, verás una decisión de Doña Rosa, una réplica de Don Chuy y la línea `Todo bien: ...`.

## 5. Primera corrida pequeña
Tres agentes, hasta 56 llamadas, unos 6 minutos a 10 por minuto:

```powershell
.\.venv\Scripts\python.exe -m backend.run --agentes 3 --intercambios 1 --pensamientos
```

## 6. Corrida completa
Ocho agentes, hasta 168 llamadas, unos 17 minutos a 10 por minuto. Antes revisa que tu RPD alcance.

```powershell
.\.venv\Scripts\python.exe -m backend.run --intercambios 1 --pensamientos
```

Con `LLM_PROVIDER=gemini` en `.env`, **cada corrida gasta cuota**. Para practicar sin gastar agrega `--provider mock`.

Si la corrida se corta, repite el mismo comando: lo ya respondido sale de `data/cache/` sin gastar cuota.

## Problemas comunes

| Mensaje | Qué hacer |
|---|---|
| `falta GEMINI_API_KEY` | Revisa que el archivo se llame `.env` (no `.env.txt`), esté en la carpeta del proyecto y esté guardado |
| `400 ... API key not valid` | Copia la key de nuevo, sin espacios. Si tienes una variable de Windows `GEMINI_API_KEY`, esa gana sobre `.env` |
| `403 ...` | Revisa en AI Studio si tu proyecto pide verificación o si la key tiene otra restricción |
| `404 ... model` | Comprueba qué modelos Flash-Lite aparecen en tu proyecto y ponlo en `LLM_MODEL` |
| Muchos errores transitorios (429) | Baja `LLM_RPM` |
| `cuota_agotada` | Espera al reinicio diario o usa la key de otra persona del equipo |
| `sin_respuesta` | Revisa tu conexión a internet |

## Qué compartir con el equipo
La salida de los comandos de los pasos 4 a 6 y tus límites. **Nunca la key.**
