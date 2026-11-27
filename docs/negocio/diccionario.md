# Diccionario de datos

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
