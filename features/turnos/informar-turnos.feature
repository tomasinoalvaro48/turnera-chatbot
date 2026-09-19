# language: es
Característica: Informar Turno

Escenario: El cliente solicita ver los turnos disponibles para un día
    Dada la jornada laboral del dueño:
    | hora_inicio    |  14:00            |
    | hora_fin       |  20:00            |
    | duracion_turno |  30 (minutos)     |
    | dias_habiles   |  0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
    |             |  turno1    |  turno2    |  turno3     |
    | fecha       | 13/11/2026 | 13/11/2026 |  14/11/2026 |
    | nombre      | Alvaro     | Pedro      |  Pepe       |
    | telefono    | 3402666666 | 5555555555 |  7777457777 |
    | hora_inicio | 15:00      | 18:30      |  14:00      |
    | hora_fin    | 15:30      | 19:00      |  14:30      |
    Cuando el cliente solicita ver los turnos disponibles para la fecha 13/11/2026
    Entonces se ven los horarios disponibles calculando los turnos disponibles en base a la hora de inicio, hora de fin, la duración del turno (turnos libres) y los turnos ocupados

Escenario: El cliente solicita ver los turnos disponibles para más de un día
    Dada la jornada laboral del dueño:
    | hora_inicio1    |  10:00            |
    | hora_fin1       |  12:00            |
    | hora_inicio2    |  14:00            |
    | hora_fin2       |  20:00            |
    | duracion_turno  |  30 (minutos)     |
    | dias_habiles    |  0, 1, 2, 3, 4, 5 |
    Y los turnos ocupados:
    |             |  turno1    |  turno2    |  turno3     |  turno4     |
    | fecha       | 13/11/2026 | 13/11/2026 |  14/11/2026 |  15/11/2026 |
    | nombre      | Alvaro     | Pedro      |  Miguel     |  Pepe       |
    | telefono    | 3402666666 | 5555555555 |  6666666666 |  7777457777 |
    | hora_inicio | 15:00      | 18:30      |  14:00      |  11:00      |
    | hora_fin    | 15:30      | 19:00      |  14:30      |  11:30      |
    Cuando el cliente solicita ver los turnos disponibles para las fechas 13/11/2026 y 14/11/2026
    Entonces se ven los horarios disponibles de las fechas 13/11/2026 y 14/11/2026

Escenario: El cliente solicita ver los turnos disponibles para un día que no coincide con la jornada laboral del dueño
Dadas las jornadas laborales del dueño:
    | hora_inicio1    |  10:00         |
    | hora_fin1       |  12:00         |
    | hora_inicio2    |  14:00         |
    | hora_fin2       |  20:00         |
    | duracion_turno  |  30 (minutos)  |
    | dias_habiles    |  0, 1, 2, 3, 4 |
    -
    | hora_inicio     |  10:00        |
    | hora_fin        |  12:00        |
    | duracion_turno  |  60 (minutos) |
    | dias_habiles    |  sabado       |
    Cuando el cliente solicita ver los turnos disponibles para la fecha 14/11/2026
    Entonces se muestra "Ese día no es parte de la jornada laboral"
    Y muestra las jornadas laborales del dueño

Escenario: El cliente solicita ver los turnos disponibles para un día que está registrado como día no laboral
Dados los días no laborales del dueño:
    | fecha  | 10/10/2026   |
    | motivo | "Vacaciones" |
    -
    | fecha  | 11/10/2026   |
    | motivo | "Vacaciones" |
    Cuando el cliente solicita ver los turnos disponibles para la fecha 10/10/2026
    Entonces se muestra "Ese día no se trabaja"
    Escenario: El cliente solicita ver los turnos disponibles para el día de hoy
        Dada la jornada laboral del dueño:
        | hora_inicio    |  14:00            |
        | hora_fin       |  20:00            |
        | duracion_turno |  30 (minutos)     |
        | dias_habiles   |  0, 1, 2, 3, 4, 5 |
        Y los turnos ocupados:
        |             |  turno1    |
        | fecha       | 13/11/2026 |
        | nombre      | Alvaro     |
        | telefono    | 3402666666 |
        | hora_inicio | 15:00      |
        | hora_fin    | 15:30      |
        Y que hoy es el viernes 13/11/2026 a las 16:10
        Cuando el cliente solicita ver los turnos disponibles para la fecha 13/11/2026
        Entonces se ven los horarios disponibles:
        """
        16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30
        """

    Escenario: El cliente solicita ver los turnos disponibles para el día de hoy y el horario que arranca ahora mismo sigue disponible
        Dada la jornada laboral del dueño:
        | hora_inicio    |  14:00            |
        | hora_fin       |  20:00            |
        | duracion_turno |  30 (minutos)     |
        | dias_habiles   |  0, 1, 2, 3, 4, 5 |
        Y que hoy es el viernes 13/11/2026 a las 16:00
        Cuando el cliente solicita ver los turnos disponibles para la fecha 13/11/2026
        Entonces se ven los horarios disponibles:
        """
        16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30
        """
