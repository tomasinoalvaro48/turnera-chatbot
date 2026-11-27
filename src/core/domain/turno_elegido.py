"""Value object del turno concreto que eligio el cliente.

`TurnoElegido` es un turno sin datos del cliente: fecha, hora de inicio y hora de fin. Existe
porque la conversacion necesita saber que franja abarca el horario elegido (la duracion la define
la jornada, no el cliente) para poder registrar el turno despues, y porque `HorariosDisponibles`
responde otra cosa: que horarios estan libres, no cuanto dura cada uno.

Python puro: sin puertos, sin reloj y sin persistencia (docs/desarrollo/arquitectura.md, reglas 5, 6 y 12).
"""

from dataclasses import dataclass
from datetime import date, time


@dataclass(frozen=True)
class TurnoElegido:
    """El turno concreto: de que dia, cuando arranca y cuando termina."""

    fecha: date
    hora_inicio: time
    hora_fin: time
