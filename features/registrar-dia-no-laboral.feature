# language: es
Característica: Registrar Día No Laboral

Escenario: El dueño registra un día no laboral
    Dado que el dueño quiere registrar un nuevo día no laboral
    | fecha  | 25/12/2026 |
    | motivo | "Navidad"  |
    -
    | fecha  | 10/10/2026   |
    | motivo | "Vacaciones" |
    -
    | fecha  | 11/10/2026   |
    | motivo | "Vacaciones" |
    -
    | fecha  | 13/11/2026   |
    | motivo |  (vacío)     |
    Cuando el dueño confirma el día no laboral
    Entonces se registra el día no laboral en la Agenda
    Y se muestra "Día no laboral registrado"

Escenario: El dueño intenta registrar un día no laboral que ya está marcado
    Dado el día no laboral:
    | fecha  | 25/12/2026 |
    | motivo | "Navidad"  |
    Cuando el dueño quiere registrar un día no laboral con fecha 25/12/2026
    Entonces no se registra el día no laboral
    Y se muestra "Ese día ya está marcado como día no laboral"

Escenario: El dueño registra un día no laboral en una fecha pasada
    Dado que hoy es 14/11/2026
    Cuando el dueño quiere registrar un día no laboral con fecha 10/10/2026
    Entonces se registra el día no laboral en la Agenda
    Y se muestra "Día no laboral registrado"
