# language: es

Característica: Consultar Disponibilidad

  Escenario: el cliente pide conocer los turnos para un día en específico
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
    Cuando el cliente pide conocer los turnos disponibles para el día 13/11/2026
    Entonces el bot responde:
      """
      Horarios disponibles para el viernes 13/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 19:00 - 19:30
      """

  Escenario: el cliente pide conocer los turnos para más de un día en específico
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
    Cuando el cliente pide conocer los turnos disponibles para el día 13/11/2026 y el 14/11/2026
    Entonces el bot responde:
      """
      Horarios disponibles para el viernes 13/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 19:00 - 19:30

      Horarios disponibles para el sábado 14/11/2026:
      10:00 - 10:30 - 11:00 - 11:30 - 14:30 - 15:00 - 15:30 - 16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30
      """
