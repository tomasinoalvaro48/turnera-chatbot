# language: es
Característica: Validar agendar turno en día no laborable

Escenario: El cliente intenta agendar turno en día no laborable
    Dado que el "25/12/2026" está registrado como día no laborable por motivo "Navidad"
    Cuando un cliente intenta registrar el turno:
    | nombre | Alvaro     |
    | fecha  | 25/12/2026 |
    | inicio | 14:30      |
    | fin    | 15:00      |
    Entonces no se registra el turno 
    Y se ve el mensaje "Día no laboral"