# Requerimientos y contexto de negocio

Actores: Dueño del negocio (Dueño) y cliente que reserva el turno (Cliente).

## Diccionario de datos
franja_horaria = hora_inicio + hora_fin

hora_inicio: hora de inicio de una jornada de trabajo de 1 día.

hora_fin: hora de fin de una jornada de trabajo de 1 día.

duracion_turno: entero positivo indicando minutos que durará el turno.

dias_habiles: días de la semana en los que el peluquero va a atender (lunes, martes, miercoles, etc), los días son números enteros de 0-6 respectivamente.

jornada_laboral = 1{franja_horaria}n + duracion_turno + dias_habiles

dia_no_laboral = fecha + motivo

dia_fuera_de_jornada = fecha + jornadas + mensaje

dia_marcado_no_laboral = fecha + motivo + mensaje

Value objects de la respuesta de informar_turnos (RN07). `dia_fuera_de_jornada` no es la entidad `dia_no_laboral`: la entidad es configuración del Dueño y no tiene mensaje; el value object es lo que se le responde al cliente.

mensaje_cancelacion: plantilla de mensaje para enviar a clientes por si el Dueño quiere cancelar un turno (dentro de la api de WhatsApp).

turno = cliente6 + fecha_turno + hora_ini_turno + hora_fin_turno

cliente = nombre_cli + telefono_cli

zona_horaria: zona horaria del negocio, fijada en America/Argentina/Buenos_Aires (variable TIMEZONE del .env). Todos los datetime del dominio son tz-aware: el Core no conoce el nombre de la zona, solo exige que el datetime la traiga. La zona concreta la inyecta el adapter.

## Reglas de Negocio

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

## Requerimientos FUNCIONALES:

RF01
Registrar 1 o más franja_horaria1 en las que el Dueño va a atender

RF02
Registrar duracion_turno2 para cada franja_horaria1

RF03
Registrar dias_semana_habiles4

RF04
Registrar turno5 de un cliente6

RF05
Registrar mensaje_cancelacion3 por parte del Dueño

RF06
Validar que un turno5 no se superponga con otro y que la fecha y hora pedida sea >= a la actual (se pueden pedir turnos para el mismo día si hay disponibilidad)

RF07
Actualizar turno5 de un cliente6 si solicita el cambio

RF08
Informar al cliente6 que ya tiene registrado un turno5 con fecha_turno >= hoy si pide solicitar otro turno (lo puede registrar igualmente, solo hay que informarle)

RF09
Validar que exista el turno y sea del cliente que está escribiendo (según número de teléfono) y eliminar turno si lo solicita el cliente

RF10
Informar mediante notificaciones push a la aplicación móvil del Dueño cada vez que se le asigne una conversación

RF11
Informar al peluquero 15 min antes del turno del cliente el nombre_cli de este mediante notificaciones push de Google Calendar

RF12
Informar al cliente los turnos disponibles para uno o más días si este lo solicita

RF13
Informar la falta de turnos y turnos disponibles de ese día si el cliente pregunta por una fecha y hora específica y está ocupada

RF14
Informar horarios de turnos disponibles al cliente para el día que eligió si el horario que propuso antes está ocupado

RF15
Validar que el horario que eligió el cliente sea un horario posible según la franja_horaria y la duracion_turno que eligió el Dueño

RF16
Validar si la intención es "hablar con humano" o hay un fallo y, si es así, informar al cliente y al Dueño y derivar la conversación a este último

## Requerimientos NO FUNCIONALES:
RNF01
El servidor debe exponer un endpoint HTTP POST público para recibir de Chatwoot los eventos de nuevos mensajes entrantes (message_created).

RNF02
El código debe procesar el payload JSON entrante, aislando el texto del usuario y determinando la acción a seguir (ej: solicitar turnos, confirmar horario, cancelar, o pedir ayuda).

RNF03
El servidor debe mantener el contexto de la charla por usuario (ej: saber si el cliente está en el paso de elegir servicio, elegir fecha, o confirmar reserva).

RNF04
El sistema debe conectarse a la API de Calendar, consultar los eventos de una fecha específica y calcular los bloques de tiempo (slots) disponibles según la duración del servicio.

RNF05
Al recibir la confirmación del usuario, el backend debe hacer un POST a Calendar para crear el evento, bloqueando el horario con los datos del cliente.

RNF06
El servidor debe construir la respuesta en texto y enviarla de regreso haciendo una petición a la API REST de Chatwoot (/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages).

RNF07
Si la intención es "hablar con humano" o hay un fallo, el servidor debe hacer un POST a la API de Chatwoot para cambiar el estado de la conversación de bot a open (o asignar un agente humano).

Interpretación (Dueño): el objetivo es que el cliente sepa que tiene que aguardar hasta que el Dueño vea el mensaje y le conteste, y que la conversación quede del lado del Dueño. El mecanismo de Chatwoot (pasar la conversación a `open`) es implementación del adapter, y el aviso al cliente es un mensaje aparte cuyo texto es contenido del negocio.

RNF08
Informar mediante notificaciones push a la aplicación móvil del Dueño cada vez que se le asigne una conversación.

RNF09
Informar al peluquero 15 min antes del turno del cliente el nombre de este mediante notificaciones push de Google Calendar

RNF10
Registrar datos simples que el Dueño edita frecuentemente mediante un Google Sheets. Este google sheets va a estar vinculado al servidor.

RNF11
Las franjas no viven aisladas; pertenecen a la entidad Agenda. La entidad Agenda contiene los Dias No Laborales y las Jornadas De Trabajo. Al agregar una nueva Franja Horaria a una jornada específica, la entidad contenedora debe validar que no haya colisiones con las franjas existentes.
