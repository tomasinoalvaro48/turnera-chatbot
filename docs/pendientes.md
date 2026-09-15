# Pendientes

Huecos conocidos: cosas que el sistema todavía no hace, con el motivo por el que se
postergaron y cómo se cierran. Las reglas de negocio no viven acá: viven en
`docs/requirements.md`. Este archivo es el índice del trabajo pendiente; el detalle y la
conversación están en la issue.

**Mantenimiento:** la fila se borra en el mismo PR que cierra el hueco, junto con la issue.

| Hueco | Por qué no se hace ahora | Regla que lo define | Cómo se cierra | Issue |
| --- | --- | --- | --- | --- |
| Los turnos del día anterior que cruzan la medianoche no se descuentan de los horarios disponibles del día siguiente. | El `.feature` de `informar-turnos` no ejemplifica el caso, y no se inventan escenarios dentro de la implementación: quedó fuera de alcance en el PR #16. | RN02 (`docs/requirements.md`) | Un escenario en `features/informar-turnos.feature` (lo escribe el Dueño) y consultar también el día anterior en `InformarTurnos`. | #17 |
