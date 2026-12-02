# Resultados del experimento: ¿importa quién oye primero el rumor?

**Diseño.** Mismo rumor («Se robaron la caja de la panadería y dicen que fue alguien del pueblo.»), misma semilla (42), los 8 personajes, un intercambio por conversación y Gemini 3.5 Flash-Lite. Solo cambia en quién se planta: Marisol, Tomás, Lupita y Don Chuy, que tienen rasgos opuestos. Además se corrió un día de control sin rumor. Es una corrida por condición, así que los resultados son **indicios, no pruebas**.

Para reproducirlo: `python -m analysis.experimento` (corridas fijadas en `analysis/experimento.json` y guardadas en `data/runs/`). Las tablas en CSV y las gráficas están en [docs/resultados/](resultados/).

## Tabla 1. Resultados por condición

| Plantado en | Gusto por el chisme | Distorsión | Alcance (de 8) | Horas hasta 4 de 8 | Mensajes sobre el rumor | Veces que lo contó el plantado | Deformación media (juez, 0-10) | Similitud con el original (0-1) | Otros chismes |
|---|---|---|---|---|---|---|---|---|---|
| Marisol | 8 | 7 | 5 | 3 | 18 | 9 | 9.7 | 0.15 | 25 |
| Tomás | 10 | 9 | 5 | **1** | **37** | 9 | 9.5 | 0.32 | 9 |
| Lupita | 5 | 0 | 4 | **5** | **9** | 3 | 8.4 | 0.14 | 33 |
| Don Chuy | 1 | 1 | 5 | 2 | 35 | **1** | **5.5** | **0.38** | 8 |
| Control (sin rumor) | – | – | – | – | – | – | – | – | **40** |

- **Horas hasta 4 de 8:** horas desde las 08:00 hasta que la mitad del pueblo lo conoce.
- **Deformación:** la pone el juez (otro prompt de Gemini) a cada mensaje que narra el rumor.
- **Similitud:** parecido palabra por palabra con el texto original (`difflib`, sin IA).
- **Otros chismes:** mensajes que el propio personaje marcó como chisme, pero que no hablan del rumor plantado.

![Curvas de propagación](resultados/curvas.png)

## Hallazgos

### 1. El alcance lo limita el pueblo, no quién lo oye primero
En las cuatro condiciones el rumor llegó a 4 o 5 de los 8 personajes. **Don Anselmo y el Alcalde Ramírez nunca se enteraron**, y Marisol solo cuando se le plantó a ella. En las 5 corridas, Don Anselmo pasó todo el día en la iglesia y el Alcalde se fue con él desde temprano: hablaron **solo entre ellos** (130 mensajes, ninguno con otra persona). Ese par aislado decide el techo del alcance, más que la personalidad de quien oye primero. Ellos mismos decidieron no seguir su rutina; no fue una regla del código.

### 2. La velocidad sí depende de quién lo oye primero
Plantado en Tomás (chisme 10), la mitad del pueblo lo supo en **1 hora**. Plantado en Lupita (la escéptica), tardó **5 horas**, solo llegó a 4 personajes y generó 9 mensajes, contra 37 con Tomás. Lupita lo repite para comprobarlo, no para difundirlo.

### 3. La sorpresa: Don Chuy, el más callado, produjo el rumor más fiel… y uno de los más difundidos
Don Chuy lo contó **una sola vez**. Ese mensaje bastó, y el rumor generó 35 mensajes. Fue además el menos deformado: deformación 5.5 y similitud 0.38, las mejores del experimento. La cadena real muestra dónde se rompe la historia:

| Hora | Quién → a quién | Deformación | Lo que dijo (fragmento) |
|---|---|---|---|
| 08:00 | Don Chuy → Lupita | 0 | «…yo nomás sé que se robaron la caja de la panadería y dicen que fue alguien del pueblo. ¿Y usted cómo sabe?» |
| 09:00 | Lupita → Doña Rosa | 0 | «Don Chuy me dijo que se robaron la caja… ¿A usted le consta eso o es pura habladuría?» |
| 10:00 | Doña Rosa → Tomás | 2 | «No le digas a nadie, pero Lupita me acaba de venir con el chisme de que Don Chuy anda diciendo…» |
| 10:00 | Tomás → Doña Rosa | **6** | «¡Neta me acaba de decir Don Chuy que se robaron toditita la caja registradora… **y que hasta asaltaron a mano armada!**» |

La historia se mantuvo fiel mientras pasó por personajes de distorsión baja. Cambió al llegar a Tomás (distorsión 9), que agregó un asalto armado y además se la atribuyó directamente a Don Chuy.

### 4. La deformación depende sobre todo del primer eslabón
Plantado en personajes que distorsionan (Marisol 7, Tomás 9), la deformación media fue de 9.5 a 9.7. Plantado en Don Chuy (distorsión 1), fue de 5.5. Con Marisol, además, el rumor se fusionó con un chisme inventado de un ovni en la plaza (ver la Fase 3).

### 5. No es un «teléfono descompuesto» que empeora en cada paso
La deformación **no crece** con cada retransmisión: el salto más grande ocurre en el primer eslabón.

| Generación de quien lo cuenta | Mensajes | Deformación media | Similitud media |
|---|---|---|---|
| 0 (quien lo recibió plantado) | 22 | 8.7 | 0.26 |
| 1 | 35 | 7.8 | 0.31 |
| 2 | 19 | 7.5 | 0.32 |
| 3 | 16 | 7.8 | 0.34 |

### 6. Los rasgos de cada personaje se notan en los datos
![Rasgos contra conducta](resultados/rasgos.png)

Con el promedio de cada personaje en las corridas en que supo el rumor:
- Gusto por el chisme contra veces que lo contó: ρ de Spearman = **0.75**.
- Distorsión contra deformación de sus mensajes: ρ = **0.89**.

Con n = 6 personajes son indicios. Además, a cada personaje se le describe su tendencia, así que el efecto es esperable por diseño: lo que se mide es cuánto lo refleja el modelo.

### 7. El rumor plantado desplaza a los chismes inventados
Sin rumor, los personajes inventaron **40** chismes en el día (el más común: «algo raro en la plaza»). Con el rumor plantado inventaron menos, y menos cuanto más se habló del rumor: Tomás 37 mensajes del rumor y 9 chismes; Don Chuy 35 y 8; Marisol 18 y 25; Lupita 9 y 33.

## Límites
- **Una corrida por condición.** Con otra semilla los números pueden cambiar; la variación no está medida.
- **El juez es otro modelo de lenguaje.** Falla cuando dos historias se fusionan. La similitud (sin IA) sirve de contraste y falta validarlo con etiquetas humanas (abajo).
- **Los rasgos se le dicen al modelo**, así que la correlación entre rasgo y conducta es esperable. Lo interesante es dónde no se cumple: por ejemplo, Don Chuy casi no habla y aun así su rumor se difundió mucho.
- La corrida de Marisol se hizo un día antes, con la misma configuración y la misma versión del juez.

## Validación del juez (pendiente del equipo)
1. Abrir [docs/resultados/etiquetar.csv](resultados/etiquetar.csv) en Excel. Son 30 mensajes al azar: la mitad son mensajes que el juez marcó como rumor y la otra mitad no. **No dice qué decidió el juez.**
2. En cada fila, escribir `si` o `no` en *habla_del_rumor* y, si narra el rumor, un número del 0 al 10 en *deformacion*. Guardar como CSV.
3. Correr `python -m analysis.experimento validar docs/resultados/etiquetar.csv` y agregar aquí el acuerdo y el kappa.

## Costo
Las 4 corridas nuevas hicieron 437 llamadas a Gemini (el resto salió de la caché), con 0 respuestas inválidas y unos 9-12 minutos por corrida.
