# language: es
Característica: Registrar Turno

Escenario: El cliente registra un turno con horario disponible
    Dado un turno con los siguientes datos:
    | fecha       | 13/11/2026 |
    | nombre      | Alvaro     |
    | telefono    | 3402666666 |
    | hora_inicio | 15:00      |
    | hora_fin    | 15:30      |
    Cuando el cliente confirma el turno
    Entonces se registra el turno
    Y se ve un mensaje de confirmación

Escenario: El cliente intenta registrar un turno en un horario ya ocupado
    Dado que existe un turno confirmado el 13/11/2026 de 15:00 a 15:30
    Y un nuevo turno con fecha 13/11/2026, nombre Bruno, hora de inicio 15:00 y hora de fin 15:30
    Cuando el cliente confirma el turno
    Entonces no se registra el turno
    Y se ve el mensaje "Ese horario ya está ocupado"

Esquema del escenario: El cliente intenta registrar un turno con datos inválidos
    Dado un turno con nombre Alvaro, hora de inicio 15:30 y hora de fin 15:00
    Cuando el cliente confirma el turno
    Entonces no se registra el turno
    Y se ve el mensaje "<mensaje_error>"
Ejemplos:
    | nombre | inicio | fin   | mensaje_error                               |
    |(vacío) | 15:00  | 15:30 | El nombre es obligatorio                    |
    | Alvaro | 15:30  | 15:00 | La hora de fin debe ser posterior al inicio |

Escenario: El cliente intenta registrar un turno que se superpone con uno que cruza la medianoche
    Dado que existe un turno confirmado el 13/11/2026 de 23:45 a 00:30 del 14/11/2026
    Y un nuevo turno con fecha 14/11/2026, nombre Bruno, hora de inicio 00:15 y hora de fin 01:00
    Cuando el cliente confirma el turno
    Entonces no se registra el turno
    Y se ve el mensaje "Ese horario ya está ocupado"

Escenario: El cliente intenta registrar un turno con fecha anterior a hoy
    Dado que hoy es 14/11/2026
    Y un turno con fecha 13/11/2026, nombre Alvaro, hora de inicio 15:00 y hora de fin 15:30
    Cuando el cliente confirma el turno
    Entonces no se registra el turno
    Y se ve el mensaje "No se puede registrar un turno en un horario ya pasado"

Escenario: El cliente intenta registrar un turno para hoy en un horario que ya pasó
    Dado que hoy es 14/11/2026 y ya son las 18:00
    Y un turno con fecha 14/11/2026, nombre Alvaro, hora de inicio 15:00 y hora de fin 15:30
    Cuando el cliente confirma el turno
    Entonces no se registra el turno
    Y se ve el mensaje "No se puede registrar un turno en un horario ya pasado"
