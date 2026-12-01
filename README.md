# Pueblo de Agentes de IA

Simulación de un pueblo virtual donde viven agentes controlados por un LLM. Cada agente tiene personalidad, memoria y metas; conversan entre ellos y toman decisiones solos. Durante la demo, el salón **planta un rumor** y observamos cómo se propaga y se deforma.

Proyecto final de *Introducción a Datos* (Ing. en Datos e Inteligencia Artificial).

## Qué se mide (parte de datos)
- Grafo de propagación del rumor (quién se lo contó a quién y en qué turno)
- Índice de deformación (0-10) del rumor en cada retransmisión
- Comparación entre corridas con distintas personalidades

## Estructura
```
backend/    Simulación, agentes, llamadas al LLM
frontend/   Mapa 2D y panel en vivo (navegador)
data/       Registros de las corridas (CSV/JSON)
analysis/   Notebooks y gráficas del experimento
docs/       Bitácora de uso de IA, diseño del pueblo
```

## Configuración
1. Copia `.env.example` a `.env` y pon tu API key (cada integrante usa la suya).
2. `pip install -r requirements.txt`
3. **Nunca subas el archivo `.env` al repositorio.**

## Equipo y roles
| Rol | Responsable |
|---|---|
| Cerebro de agentes (prompts, memoria, backend) | |
| Visual (mapa, sprites, interfaz) | |
| Datos (registro, grafo, métricas, gráficas) | |
| Producción y bitácora (personajes, pruebas, presentación) | |

## Bitácora de IA
Todo uso de IA se registra en `docs/bitacora_ia.md`: qué se pidió, a qué herramienta, qué salió y qué corregimos nosotros.
