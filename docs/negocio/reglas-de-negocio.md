# Reglas de Negocio

RN01
La franja_horaria de un turno se trata como un intervalo semiabierto `[hora_inicio, hora_fin)`.
Dos turnos se superponen solo si sus franjas se pisan: `turno_a.hora_inicio < turno_b.hora_fin` y `turno_b.hora_inicio < turno_a.hora_fin`.

Consecuencia: un turno que termina exactamente cuando otro comienza NO se superpone.
Ejemplo de dos turnos válidos el mismo día:
- turno A: 13/11/2026 15:30 → 16:00
- turno B: 13/11/2026 16:00 → 16:30

Ambos pueden registrarse. En cambio, 15:00 → 15:30 contra 15:00 → 15:30 sí se superpone.

RN02
Un turno puede cruzar la medianoche: fecha_turno es la fecha de hora_inicio, aunque hora_fin caiga en el día siguiente.
Ejemplo: un turno del 13/11/2026 de 23:45 a 00:30 pertenece al 13/11/2026.

Consecuencia: al verificar la disponibilidad de una fecha hay que mirar también los turnos del día anterior, porque uno que arrancó 23:45 sigue ocupando la franja de las 00:15.
Ejemplo de superposición entre días: el turno 13/11/2026 23:45 → 14/11/2026 00:30 y el turno 14/11/2026 00:15 → 01:00 se superponen, y el segundo se rechaza con "Ese horario ya está ocupado".

RN03
No se puede registrar un turno cuya fecha y hora de inicio sean anteriores al momento actual (RF06).
El momento actual lo aporta un ClockPort inyectado: el Core nunca lee el reloj del sistema por su cuenta.

Ejemplo de fecha: si hoy es 14/11/2026, un turno del 13/11/2026 de 15:00 a 15:30 se rechaza con "No se puede registrar un turno en un horario ya pasado".
Ejemplo de hora: si hoy es 14/11/2026 y ya son las 18:00, un turno de ese mismo día de 15:00 a 15:30 se rechaza con el mismo mensaje.

RN04
Un día no laboral se puede registrar en cualquier fecha, incluso en el pasado (RN03 rige solo para turnos).

Ejemplo: si hoy es 14/11/2026, marcar el 10/10/2026 como no laboral por "Vacaciones" es válido.

RN05
El motivo de un día no laboral es opcional.

Consecuencia: un día no laboral sin motivo es válido y se registra igual.

RN06
Un día no laboral no se valida contra las jornadas de trabajo: la Agenda lo registra con independencia de las franjas horarias y los días hábiles.

Consecuencia: la única validación de un día no laboral es que su fecha no esté ya marcada como no laboral; puede caer en un día hábil de una jornada sin conflicto.

RN07
Al informar los turnos disponibles, una fecha marcada como no laboral y una fecha que no pertenece a ninguna jornada son causas distintas: cada una se informa con su propio value object y su propio mensaje, y no se reutiliza uno para la otra.

Consecuencia: una fecha marcada como no laboral se informa con "Ese día no se trabaja" (`dia_marcado_no_laboral`) y una fecha que no es parte de la jornada del Dueño se informa con "Ese día no es parte de la jornada laboral" (`dia_fuera_de_jornada`).

Consecuencia 2: si una misma fecha está marcada como no laboral y además no pertenece a ninguna jornada, se informan las dos causas: los dos value objects y los dos mensajes, no uno solo.

RN08
Un día marcado como no laboral no ofrece horarios, aunque caiga en un día hábil de una jornada.

Consecuencia: al informar turnos, esa fecha se informa con "Ese día no se trabaja" y sin horarios disponibles.

RN09
Al registrar un turno, el día no laboral se valida primero: si la fecha está marcada como no laboral, el turno se rechaza con "Día no laboral", sin importar si además la fecha ya pasó o el horario está ocupado.

Consecuencia: el rechazo por día no laboral gana sobre RN03 (turno en el pasado) y sobre RN01/RN02 (horario ocupado).

RN10
Al informar los turnos disponibles de una fecha, se descartan los horarios que arrancan antes del momento actual: es la misma regla que RN03 aplica al registrar, para que el cliente no pueda elegir un horario que el registro va a rechazar.
El momento actual lo aporta el ClockPort, igual que en RN03.

Consecuencia: si el cliente pide la disponibilidad del día de hoy a las 16:10, no se le ofrece ningún horario anterior a las 16:10.

Consecuencia 2: un horario que arranca exactamente en el momento actual sí se ofrece y sí se puede registrar: el límite es semiabierto, igual que RN01 y RN03.

RN11
Al informar los turnos disponibles, una fecha anterior a hoy es una causa propia, distinta de la fecha marcada como no laboral y de la fecha fuera de jornada: se informa con su propio value object y su propio mensaje, y no ofrece horarios.
El momento actual lo aporta el ClockPort, igual que en RN03 y RN10.

Consecuencia: una fecha pasada se informa con "Ese día ya pasó" (`dia_ya_pasado`) y sin horarios disponibles, en vez de una lista vacía.

Consecuencia 2: si la fecha pasada además está marcada como no laboral, gana la marca, igual que en RN09: se informa "Ese día no se trabaja".

RN12
La hora que escribe el cliente se lee en formato de 24 horas y el bot responde siempre en ese formato ("14:00"), nunca con "hs" ni con AM/PM.
Una hora escrita sin minutos ("14", "14hs") es esa hora en punto.

Consecuencia: "14", "14hs" y "14:00" son la misma hora: el cliente no necesita escribir los minutos ni decir si es de la mañana o de la tarde.
Ejemplo: "quiero un turno para el viernes a las 14" y "quiero un turno para el viernes a las 14:00" piden el mismo horario.

Consecuencia 2: un número pelado es una hora solo cuando el cliente lo escribe como hora, después de "a las" o "las". Un día se escribe con barra ("25/11") o después del nombre del día ("el viernes 25").
Ejemplo: en "quiero un turno para el viernes a las 14" el 14 es la hora; en "quiero un turno para el viernes 25" el 25 es el día.

RN13
Cuando la hora que escribe el cliente está entre 1 y 11, la jornada decide si es de la mañana o de la tarde: se consideran las dos candidatas, el número y ese mismo número más 12, contra las franjas de la jornada.

Consecuencia: si una sola de las dos candidatas cae en las franjas, esa es la hora y el bot avisa cuál eligió ("Las 7 son las 19:00 y no se trabaja a la mañana"), para que el cliente vea la hora con el formato de RN12. Después el flujo sigue con esa hora como si el cliente la hubiera escrito entera.

Consecuencia 2: si las dos candidatas caen en las franjas, el bot no elige: pregunta ("¿A las 08:00 o a las 20:00?") y espera la respuesta antes de seguir.

Consecuencia 3: si ninguna de las dos candidatas cae en las franjas, el bot no adivina la hora: informa los horarios disponibles de ese día, igual que cuando el horario elegido está ocupado (RF13 y RF14).
