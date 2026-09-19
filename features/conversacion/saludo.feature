# language: es

Característica: Saludar

  Escenario: El cliente realiza un saludo de presentación
    Dado que el cliente no tiene una conversación activa
    Y que el nombre del dueño en la agenda es "Santiago"
    Cuando el cliente envía "Hola"
    Entonces el sistema responde "¡Hola! Soy el asistente de Santiago ¿Querés reservar un turno, consultar disponibilidad, o cancelar un turno?"
    Y el sistema guarda el contexto de la conversación como "esperando_intencion"

  Escenario: El cliente saluda y ya tiene un turno registrado
    Dado que el cliente del teléfono +5493402666666 tiene un turno con fecha_turno >= hoy
    Y que el nombre del dueño en la agenda es "Santiago"
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente envía "Hola"
    Entonces el sistema informa "Ya tenés un turno el viernes 20/11/2026 a las 15:00" además del saludo "¡Hola! Soy el asistente de Santiago"
