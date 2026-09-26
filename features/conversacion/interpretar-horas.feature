# language: es

Característica: interpretar la hora que escribe el cliente

  El cliente escribe la hora de muchas formas: "14", "14hs", "14:00". El bot interpreta
  siempre una hora en punto y responde en formato de 24 horas ("14:00", "15:30"), nunca con
  "hs" ni con AM/PM.

  Cuando el número es de 1 a 11 puede ser de la mañana o de la tarde. El bot resuelve la
  ambigüedad con las franjas de la jornada: si una sola de las dos cae dentro de la jornada,
  la usa y avisa cuál es; si las dos caen, pregunta; si ninguna cae, ofrece los horarios del día.

  Escenario: el cliente escribe la hora sin minutos y sin ambigüedad
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 08:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el viernes a las 14"
    Entonces el bot pregunta "¿Cuál es tu nombre y apellido?"
    Y el contexto de la conversación pasa a "esperando_nombre"

  Escenario: el cliente escribe la hora con "hs" y sin minutos
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 08:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el viernes a las 14hs"
    Entonces el bot pregunta "¿Cuál es tu nombre y apellido?"
    Y el contexto de la conversación pasa a "esperando_nombre"

  Escenario: el cliente escribe una hora entre 1 y 11 y la jornada es solo de la tarde
    Dada la jornada laboral del dueño:
      | hora_inicio    | 14:00            |
      | hora_fin       | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el viernes a las 7"
    Entonces el bot avisa "Las 7 son las 19:00 y no se trabaja a la mañana"
    Y el bot pregunta "¿Cuál es tu nombre y apellido?"
    Y el contexto de la conversación pasa a "esperando_nombre"

  Escenario: el cliente escribe una hora entre 1 y 11 y la jornada es solo de la mañana
    Dada la jornada laboral del dueño:
      | hora_inicio    | 08:00            |
      | hora_fin       | 12:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el viernes a las 8"
    Entonces el bot avisa "Las 8 son las 08:00 y no se trabaja a la tarde"
    Y el bot pregunta "¿Cuál es tu nombre y apellido?"
    Y el contexto de la conversación pasa a "esperando_nombre"

  Escenario: el cliente escribe una hora entre 1 y 11 y la jornada cubre mañana y tarde
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 08:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 16:00            |
      | hora_fin2      | 21:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el viernes a las 8"
    Entonces el bot pregunta "¿A las 08:00 o a las 20:00?"
    Y el contexto de la conversación pasa a "esperando_desambiguacion_de_hora"

  Escenario: el cliente desambigua la hora
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 08:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 16:00            |
      | hora_fin2      | 21:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Y que el cliente está esperando elegir entre las 08:00 y las 20:00
    Cuando el cliente escribe "a las 20:00"
    Entonces el bot pregunta "¿Cuál es tu nombre y apellido?"
    Y el contexto de la conversación pasa a "esperando_nombre"

  Escenario: el cliente escribe una hora entre 1 y 11 y ninguna de las dos cae en la jornada
    Dada la jornada laboral del dueño:
      | hora_inicio    | 08:00            |
      | hora_fin       | 12:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el viernes a las 3"
    Entonces el bot responde:
      """
      Horarios disponibles para el viernes 13/11/2026:
      08:00 - 08:30 - 09:00 - 09:30 - 10:00 - 10:30 - 11:00 - 11:30
      """
    Y el contexto de la conversación pasa a "esperando_confirmacion_horario"
