# Revisión de personajes (antes de la Fase 2)

Borrador escrito con IA. Los 4 integrantes deben leerlo y decidir qué cambiar. La fuente es `data/town.json`.
Credulidad y chisme van de 0 a 10.

| Nombre | Oficio | Cómo se comporta | Cred. | Chisme | Relaciones principales |
|---|---|---|:-:|:-:|---|
| Doña Rosa | Panadera | Cálida; cuenta todo como confidencia | 6 | 9 | Quiere a Beto; comadre de Don Chuy; fuente de Marisol |
| Don Chuy | Cantinero | Seco, refranes; no lo cree y cambia de tema | 3 | 1 | Protege a Beto; esquiva a Marisol; calla cosas del alcalde |
| Lupita | Maestra | Pide pruebas, verifica y corrige en voz alta | 2 | 4 | Corrige a Rosa; exige cuentas al alcalde |
| Beto | Mecánico | Ingenuo y leal; confunde detalles al repetir | 10 | 5 | Adora a Rosa; le gusta Marisol; cree al alcalde |
| Marisol | Reportera | Interroga, busca culpables, hace titulares | 4 | 8 | Fuente: Rosa; quiere destapar al alcalde |
| Don Anselmo | Sacerdote | Reprende, quita nombres y suaviza | 5 | 2 | Regaña a Rosa; frena a Marisol; apoya al alcalde en público |
| Tomás | Universitario | Acelerado, jerga; exagera y cuenta al primero que ve | 7 | 10 | Cuate de Beto; quiere colaborar con Marisol |
| Alcalde Ramírez | Alcalde | Encantador; cambia la versión a su favor | 1 | 6 | Usa a Beto; teme a Don Chuy y a Lupita |

## Qué tan distintos son

Los rasgos entran al prompt en tres tramos (0-3, 4-6, 7-10). Dos personajes en el mismo tramo reciben la misma instrucción de conducta y solo los separa su texto de personalidad.

| Grupo que se parece | Por qué | Ajuste propuesto |
|---|---|---|
| Don Chuy, Lupita, Don Anselmo | Los tres frenan el rumor | Lupita: chisme 4 → 5 y "repite el rumor solo para comprobarlo o desmentirlo". Anselmo: chisme 2 → 4, porque habla del asunto para reprender |
| Rosa, Marisol, Tomás | Los tres en el tramo alto de chisme | Marisol: "antes de contarlo intenta sacar un nombre". Rosa y Tomás ya tienen voz propia |
| Beto y Tomás | Ambos crédulos | Beto: "al repetir cambia un detalle y siempre aclara que se lo dijo alguien" |

**Riesgo de personaje plano:** Don Chuy, que casi no habla del tema, se verá poco en la demo. Propuesta: agregar "anoche vio algo cerca de la panadería y no quiere decir qué".

**Rasgo nuevo propuesto:** `distorsion` (0-10), cuánto cambia la historia al contarla. Separa a los grupos y da una variable para analizar la deformación.

| Rosa | Chuy | Lupita | Beto | Marisol | Anselmo | Tomás | Ramírez |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| 5 | 1 | 0 | 6 | 7 | 4 | 9 | 8 |

## Errores del borrador en los horarios
Las relaciones dicen que a Beto le gusta Marisol y que el alcalde usa a Beto, pero según la rutina base nunca coinciden. Beto y el alcalde pasan solos 8 de las 14 horas.

Propuesta:
- Beto: 8 taller, 10 panadería, 11 mercado, 12 taller, 14 plaza, 15 taller, 17 panadería, 18 taller, 19 plaza, 20 cantina.
- Alcalde: 8 ayuntamiento, 10 panadería, 11 plaza, 12 ayuntamiento, 14 plaza, 15 ayuntamiento, 16 mercado, 17 panadería, 18 ayuntamiento, 19 plaza, 21 cantina.

| Horas juntos o solos (de 14) | Ahora | Con la propuesta |
|---|:-:|:-:|
| Beto con Rosa | 2 | 5 |
| Beto con Marisol | 0 | 4 |
| Beto con el alcalde | 0 | 5 |
| Beto solo | 8 | 6 |
| Alcalde solo | 8 | 7 |

La rutina es una sugerencia para el modelo; los agentes pueden decidir otra cosa.

## Para la demo
El rumor de prueba trata de la panadería, así que Doña Rosa sería la afectada y debería saber si es cierto. Conviene plantarlo en otra persona (por ejemplo Tomás o Beto).

## Visto bueno
| Integrante | Revisó | Cambios que pide |
|---|:-:|---|
| 1 | [ ] | |
| 2 | [ ] | |
| 3 | [ ] | |
| 4 | [ ] | |
