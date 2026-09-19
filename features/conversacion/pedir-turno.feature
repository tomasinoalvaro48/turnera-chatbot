# language: es

Característica: Pedir un Turno

  Escenario: el cliente pide un turno pero no especifica fecha ni hora
    Dado que el cliente no está en ningún paso de conversación previo
    Cuando el cliente escribe "quiero sacar un turno"
    Entonces el bot responde "¿Para qué día y hora querés el turno?"
    Y el contexto de la conversación pasa a "esperando_fecha_hora"

  Escenario: el cliente pide un turno para un día de la semana que también es hoy
    Dado que el cliente no está en ningún paso de conversación previo
    Y que hoy es el jueves 12/11/2026 a las 12:00
    Cuando el cliente escribe "quiero sacar un turno para el jueves"
    Entonces el bot responde "¿Para hoy o el que viene?"
    Y el contexto de la conversación pasa a "esperando_desambiguacion_de_fecha"

  Escenario: el cliente desambigua y elige el jueves que viene
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el jueves 12/11/2026 a las 12:00
    Y que el cliente está esperando elegir entre hoy y el jueves que viene
    Cuando el cliente escribe "el que viene"
    Entonces el bot responde:
      """
      Horarios disponibles para el jueves 19/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:00 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30
      """
    Y el contexto de la conversación pasa a "esperando_confirmacion_horario"

  Escenario: el cliente desambigua y elige hoy
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el jueves 12/11/2026 a las 15:45
    Y que el cliente está esperando elegir entre hoy y el jueves que viene
    Cuando el cliente escribe "hoy"
    Entonces el bot responde:
      """
      Horarios disponibles para el jueves 12/11/2026:
      16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30
      """
    Y el contexto de la conversación pasa a "esperando_confirmacion_horario"

  Escenario: el cliente desambigua escribiendo la fecha
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el jueves 12/11/2026 a las 12:00
    Y que el cliente está esperando elegir entre hoy y el jueves que viene
    Cuando el cliente escribe "el 19/11/2026"
    Entonces el bot responde:
      """
      Horarios disponibles para el jueves 19/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:00 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30
      """
    Y el contexto de la conversación pasa a "esperando_confirmacion_horario"

  Escenario: el Cliente pide turno para una fecha con disponibilidad parcial
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero un turno para el 13/11/2026"
    Entonces el bot responde:
      """
      Horarios disponibles para el viernes 13/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 19:00 - 19:30
      """
    Y el contexto de la conversación pasa a "esperando_confirmacion_horario"

  Escenario: el Cliente pide turno para un día no laboral con motivo
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los días no laborales:
      | fecha      | motivo     |
      | 10/10/2026 | Vacaciones |
    Y que hoy es el jueves 01/10/2026
    Cuando el cliente escribe "quiero un turno para el 10 de octubre"
    Entonces el bot responde "Ese día no se trabaja por Vacaciones"

  Escenario: el Cliente pide turno para un día no laboral sin motivo
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los días no laborales:
      | fecha      | motivo     |
      | 17/10/2026 | (vacío)    |
    Y que hoy es el jueves 01/10/2026
    Cuando el cliente escribe "quiero un turno para el 17 de octubre"
    Entonces el bot responde "Ese día no se trabaja"

  Escenario: El cliente solicita un turno para una fecha y hora específica disponible
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "Quiero un turno para el 13/11/2026 a las 15:30"
    Entonces el bot pregunta "¿Cuál es tu nombre y apellido?"
    Y el contexto de la conversación pasa a "esperando_nombre"

  Escenario: El cliente solicita un turno para una fecha y hora específica disponible diciendo su nombre y apellido
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "Quiero un turno para el 13/11/2026 a las 15:30 a nombre de Rita Pavone"
    Entonces el bot responde "Está disponible. ¿Confirmás el turno del viernes 13/11/2026 a las 15:30 a nombre de Rita Pavone?"
    Y el contexto de la conversación pasa a "confirmando_turno"

  Escenario: El cliente solicita un turno para un día de la semana
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
      |             | turno1         | turno2         | turno3         | turno4         |
      | fecha       | 13/11/2026     | 13/11/2026     | 14/11/2026     | 12/11/2026     |
      | nombre      | Alvaro         | Pedro          | Miguel         | Pepe           |
      | telefono    | +5493402666666 | +5495555555555 | +5496666666666 | +5497777457777 |
      | hora_inicio | 15:00          | 18:30          | 14:00          | 11:00          |
      | hora_fin    | 15:30          | 19:00          | 14:30          | 11:30          |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "Quiero un turno para el viernes"
    Entonces el bot responde:
      """
      Horarios disponibles para el viernes 13/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 19:00 - 19:30
      """
    Y el contexto de la conversación pasa a "esperando_confirmacion_horario"

  Escenario: El cliente pide otro turno y ya tiene uno registrado (RF08)
    Dado que el cliente del teléfono +5493402666666 ya tiene un turno:
      | fecha       | 20/11/2026     |
      | nombre      | Alvaro         |
      | telefono    | +5493402666666 |
      | hora_inicio | 15:00          |
      | hora_fin    | 15:30          |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente escribe "quiero otro turno"
    Entonces el bot informa "Ya tenés un turno el viernes 20/11/2026 a las 15:00"
    Y el bot responde "¿Para qué día y hora querés el nuevo turno?"
    Y el contexto de la conversación pasa a "esperando_fecha_hora"

  Escenario: El cliente pide un turno para un horario que ya pasó (RN03)
    Dada la jornada laboral del dueño:
      | hora_inicio1   | 10:00            |
      | hora_fin1      | 12:00            |
      | hora_inicio2   | 14:00            |
      | hora_fin2      | 20:00            |
      | duracion_turno | 30 (minutos)     |
      | dias_habiles   | 0, 1, 2, 3, 4, 5 |
    Y que hoy es el viernes 13/11/2026 a las 18:00
    Cuando el cliente escribe "Quiero un turno para el 13/11/2026 a las 15:00"
    Entonces el bot responde "No se puede registrar un turno en un horario ya pasado"
