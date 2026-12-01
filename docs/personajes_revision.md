# Personajes

**Estado:** revisados por los 4 integrantes (confirmado el 30-nov-2026). Los ajustes propuestos en la revisión ya están aplicados en `data/town.json`, que es la fuente.

Los tres rasgos van de 0 a 10.

| Nombre | Oficio | Cómo es | Cred. | Chisme | Distorsión | Relaciones principales |
|---|---|---|:-:|:-:|:-:|---|
| Doña Rosa | Panadera | Cálida; cuenta todo como confidencia | 6 | 9 | 5 | Quiere a Beto; comadre de Don Chuy |
| Don Chuy | Cantinero | Seco, con refranes; insinúa que sabe más | 3 | 1 | 1 | Protege a Beto; esquiva a Marisol |
| Lupita | Maestra | Quiere saber quién lo vio; no deja pasar exageraciones | 2 | 5 | 0 | Corrige a Rosa; exige cuentas al alcalde |
| Beto | Mecánico | Ingenuo y leal; se le revuelven los detalles | 10 | 5 | 6 | Adora a Rosa; le gusta Marisol |
| Marisol | Reportera | Busca nombre, culpable y titular | 4 | 8 | 7 | Su fuente es Rosa; quiere destapar al alcalde |
| Don Anselmo | Sacerdote | Corrige a quien acusa; suaviza | 5 | 4 | 4 | Regaña a Rosa; frena a Marisol |
| Tomás | Universitario | Acelerado, con jerga, exagera | 7 | 10 | 9 | Cuate de Beto; quiere colaborar con Marisol |
| Alcalde Ramírez | Alcalde | Encantador; acomoda la versión | 1 | 6 | 8 | Usa a Beto; teme a Don Chuy y a Lupita |

## Cómo influyen en la conducta
Los rasgos y la personalidad se le describen al modelo como **inclinaciones**. Ningún código decide si un personaje cuenta, calla o cambia un rumor: lo decide el modelo en cada situación, según carácter, meta, relaciones y recuerdos. Los horarios son costumbres, no obligaciones.

Para el análisis: a cada agente se le dice cuánto tiende a distorsionar, así que ver más deformación en quien tiene `distorsion` alta es esperable por diseño. Lo que se puede medir es cuánto lo refleja el modelo y cómo se acumula en la cadena.

## Cambios aplicados tras la revisión
- Rasgo nuevo `distorsion`.
- Lupita: chisme 4 → 5. Anselmo: chisme 2 → 4.
- Personalidades reescritas como formas de ser y no como pasos a seguir.
- Don Chuy deja caer que sabe más de lo que dice. Se descartó que hubiera visto algo en la panadería: habría metido el tema del rumor de prueba antes de plantarlo y contaminado los datos.
- Beto y el alcalde cambiaron de horario para coincidir con quienes se relacionan.

| Horas juntos o solos (de 14) | Antes | Ahora |
|---|:-:|:-:|
| Beto con Rosa | 2 | 5 |
| Beto con Marisol | 0 | 4 |
| Beto con el alcalde | 0 | 5 |
| Beto solo | 8 | 6 |
| Alcalde solo | 8 | 7 |

## El rumor
Quien presenta pone la problemática: escribe cualquier rumor y elige a quién plantarlo. El pueblo no tiene ningún suceso previo y no hace falta que lo dicho haya pasado. El `rumor_prueba` de `town.json` (la caja de la panadería) solo es un texto de ejemplo para pruebas.
