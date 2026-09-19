# language: es
Característica: Registrar Jornada Laboral

Escenario: El dueño registra o actualiza su jornada laboral
    Dada la jornada laboral del dueño:
    | hora_inicio    |  14:00            |
    | hora_fin       |  20:00            |
    | duracion_turno |  30 (minutos)     |
    | dias_habiles   |  0, 1, 2, 3, 4, 5 |
    Cuando el dueño confirma la jornada laboral
    Entonces se registra la jornada laboral
    Y se ve un mensaje de confirmación "Jornada Laboral Actualizada"

Esquema del escenario: El dueño intenta registrar una jornada laboral con datos inválidos
    Dado una jornada laboral con datos inválidos
    Cuando el dueño confirma la jornada laboral
    Entonces no se registra la jornada laboral
    Y se ve el mensaje "<mensaje_error>"
Ejemplo:
    | hora_inicio1    |  14:30                                         |
    | hora_fin1       |  13:30                                         |
    | hora_inicio2    |  16:00                                         |
    | hora_fin2       |  18:00                                         |
    | duracion_turno  |  30 (minutos)                                  |
    | dias_habiles    |  0, 1, 2, 3, 4, 5                              |
    | mensaje_error   |  "La hora de fin debe ser posterior al inicio" |
    -
    | hora_inicio1    |  10:30                                          |
    | hora_fin1       |  13:30                                          |
    | hora_inicio2    |  15:00                                          |
    | hora_fin2       |  18:30                                          |
    | duracion_turno  |  -5                                             |
    | dias_habiles    |  0, 1, 2, 3, 4, 5                               |
    | mensaje_error   |  "La duración del turno debe ser mayor a cero"  |
    -
    | hora_inicio    |  10:30                                                     |
    | hora_fin       |  13:30                                                     |
    | duracion_turno |  60                                                        |
    | dias_habiles   |                                                            |
    | mensaje_error  |  "Debe haber por lo menos un día de la semana laboral"     |
    -
    | hora_inicio1    |  10:30                        |
    | hora_fin1       |  13:30                        |
    | hora_inicio2    |  13:00                        |
    | hora_fin2       |  18:30                        |
    | duracion_turno  |  30                           |
    | dias_habiles    |  0, 1, 2, 3, 4, 5             |
    | mensaje_error   |  "Franjas horarias solapadas" |

Escenario: El dueño intenta registrar una jornada laboral en un horario ya ocupado por otra jornada laboral
    Dado que existe una jornada laboral:
    | hora_inicio    |  19:30            |
    | hora_fin       |  21:00            |
    | duracion_turno |  30 (minutos)     |
    | dias_habiles   |  0, 1, 2, 3, 4, 5 |
    Y la nueva jornada laboral del dueño:
    | hora_inicio1    |  07:00        |
    | hora_fin1       |  17:00        |
    | hora_inicio2    |  18:00        |
    | hora_fin2       |  20:00        |
    | duracion_turno  |  60 (minutos) |
    | dias_habiles    |  3            |
    Cuando el dueño confirma la jornada laboral
    Entonces no se registra la jornada laboral
    Y se ve el mensaje "Esta jornada se solapa con otra"