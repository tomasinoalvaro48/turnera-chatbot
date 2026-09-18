# Pendientes

Huecos conocidos: cosas que el sistema todavía no hace, con el motivo por el que se
postergaron y cómo se cierran. Las reglas de negocio no viven acá: viven en
`docs/requirements.md`. Este archivo es el índice del trabajo pendiente; el detalle y la
conversación están en la issue.

**Mantenimiento:** la fila se borra en el mismo PR que cierra el hueco, junto con la issue.

| Hueco | Por qué no se hace ahora | Regla que lo define | Cómo se cierra | Issue |
| --- | --- | --- | --- | --- |
| Los turnos del día anterior que cruzan la medianoche no se descuentan de los horarios disponibles del día siguiente. | El `.feature` de `informar-turnos` no ejemplifica el caso, y no se inventan escenarios dentro de la implementación: quedó fuera de alcance en el PR #16. | RN02 (`docs/requirements.md`) | Un escenario en `features/turnos/informar-turnos.feature` (lo escribe el Dueño) y consultar también el día anterior en `InformarTurnos`. | #17 |
| Un mensaje puede llegar sin el teléfono del cliente. Chatwoot no exige `phone_number` en un contacto, así que el payload puede traerlo en `null` y el sistema queda sin identidad verificable. | Falta el `.feature` que fije el comportamiento y el texto del aviso: lo escribe el Dueño. | RF09 y RNF02 (`docs/requirements.md`) | Escenarios en el `.feature` de conversación (sin teléfono no se registra nada, no se avanza el flujo y se le pide al cliente que escriba por WhatsApp) e implementación en el caso de uso. | #41 |
| Los datos del negocio (nombre del negocio, nombre del Dueño, ubicación y precios de los turnos) no existen en el dominio: solo están las jornadas y los días no laborales de la `Agenda`. | RNF10 los ubica en un Google Sheets, y el formato de esa planilla lo define el Dueño (rebanada S3). En S4b solo hace falta el nombre del Dueño. | RNF10 (`docs/requirements.md`) | Value object `DatosDelNegocio` y puerto `DatosDelNegocioPort`, servidos por el adapter de Sheets junto con `AgendaPort`. | #42 |
| Un mismo mensaje de Chatwoot puede procesarse dos veces: el bot reintenta la entrega ante `429` o `500` (3 intentos, 3 s) y nada distingue una entrega repetida, así que el contexto puede avanzar dos veces o el cliente recibir dos respuestas. | Falta el `.feature` que fije el comportamiento y la regla que lo defina: los escribe el Dueño. El contrato de reintentos ya está documentado en `docs/chatwoot.md`. | Sin regla todavía: RNF01 fija el webhook, no la deduplicación. | Escenarios en el `.feature` de conversación (la entrega repetida no vuelve a avanzar el contexto ni a responder dos veces) e implementación en el caso de uso, deduplicando por `X-Chatwoot-Delivery`. | #43 |
| La mensajería de Chatwoot puede fallar al responder: hoy el webhook devuelve `500` y deja que Chatwoot reintente la entrega. | Falta el `.feature` que fije el comportamiento y la respuesta esperada. Lo que sí está definido es el reintento del lado de Chatwoot (`docs/chatwoot.md`). | Sin regla todavía: RNF01 fija el webhook, no qué pasa cuando la respuesta no sale. | Un escenario en el `.feature` (lo escribe el Dueño), la regla en `requirements.md` y el manejo en la capa de API; se combina con la idempotencia (#43). | #44 |
