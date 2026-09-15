"""Franja horaria de una jornada laboral.

Es un valor del dominio: dos horas de reloj (inicio y fin) sin fecha ni zona
horaria. La fecha y la zona son propias de un turno, no de la configuracion del
negocio (docs/requirements.md, diccionario de datos).

Se trata como intervalo semiabierto `[hora_inicio, hora_fin)`, igual que los turnos
(RN01): una franja que termina justo cuando otra empieza no se superpone.
"""

from dataclasses import dataclass
from datetime import time

from core.domain.errors import JornadaInvalidaError

MENSAJE_HORA_FIN_INVALIDA = "La hora de fin debe ser posterior al inicio"


@dataclass(frozen=True)
class FranjaHoraria:
    """Hora de inicio y de fin de una franja de atencion."""

    hora_inicio: time
    hora_fin: time

    def __post_init__(self) -> None:
        if self.hora_fin <= self.hora_inicio:
            raise JornadaInvalidaError(MENSAJE_HORA_FIN_INVALIDA)

    def se_solapa_con(self, otra: "FranjaHoraria") -> bool:
        """Indica si las dos franjas se pisan (intervalo semiabierto)."""
        return self.hora_inicio < otra.hora_fin and otra.hora_inicio < self.hora_fin
