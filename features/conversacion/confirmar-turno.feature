# language: es

Característica: Confirmar Turno

  Escenario: el cliente confirma fecha y hora del turno
    Dado el estado de la conversación "confirmando_turno"
    Y el turno del cliente:
      | fecha       | 13/11/2026     |
      | nombre      | Alvaro         |
      | telefono    | +5493402666666 |
      | hora_inicio | 15:00          |
      | hora_fin    | 15:30          |
    Y que hoy es el lunes 09/11/2026
    Cuando el cliente confirma el turno
    Entonces se registra el turno
    Y el bot responde "Turno registrado. ¡Nos vemos!"
