# Requerimientos

Actores: Dueño del negocio (Dueño) y cliente que reserva el turno (Cliente).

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
