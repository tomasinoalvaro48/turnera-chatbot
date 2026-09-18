# language: es
Característica: Validar agendar turno en día pasado

Escenario: El cliente pide los turnos disponibles para un día que ya pasó
    Dado que hoy es el viernes 13/11/2026 a las 16:10
    Cuando el cliente solicita ver los turnos disponibles para la fecha 12/11/2026
    Entonces se muestra "Ese día ya pasó"
    Y no se ofrecen horarios disponibles

Escenario: El cliente intenta agendar un turno en un día pasado
    Dado que hoy es el viernes 13/11/2026 a las 16:10
    Cuando un cliente intenta registrar el turno:
    | nombre | Alvaro     |
    | fecha  | 12/11/2026 |
    | inicio | 15:00      |
    | fin    | 15:30      |
    Entonces no se registra el turno
    Y se ve el mensaje "No se puede registrar un turno en un horario ya pasado"

Escenario: El día no laboral gana sobre el día pasado
    Dados los días no laborales del dueño:
    | fecha  | 12/11/2026   |
    | motivo | "Vacaciones" |
    Y que hoy es el viernes 13/11/2026 a las 16:10
    Cuando el cliente solicita ver los turnos disponibles para la fecha 12/11/2026
    Entonces se muestra "Ese día no se trabaja"
    Y no se ofrecen horarios disponibles
