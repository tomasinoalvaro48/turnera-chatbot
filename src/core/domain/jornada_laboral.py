"""Entidad de dominio JornadaLaboral.

Configuracion del Dueno: 1..n franjas horarias, la duracion de cada turno y los
dias habiles (diccionario de datos de docs/requirements.md). Python puro, sin
puertos, sin adapters y sin persistencia (docs/architecture.md, reglas 5 y 6).
"""

from dataclasses import dataclass

from core.domain.errors import JornadaInvalidaError
from core.domain.franja_horaria import FranjaHoraria

MENSAJE_DURACION_NO_POSITIVA = "La duración del turno debe ser mayor a cero"
MENSAJE_SIN_DIAS_HABILES = "Debe haber por lo menos un día de la semana laboral"
MENSAJE_FRANJAS_SOLAPADAS = "Franjas horarias solapadas"


@dataclass(frozen=True)
class JornadaLaboral:
    """Franjas de atencion, duracion del turno y dias habiles del negocio."""

    franjas: tuple[FranjaHoraria, ...]
    duracion_turno: int
    dias_habiles: frozenset[int]

    def __post_init__(self) -> None:
        if self.duracion_turno <= 0:
            raise JornadaInvalidaError(MENSAJE_DURACION_NO_POSITIVA)
        if not self.dias_habiles:
            raise JornadaInvalidaError(MENSAJE_SIN_DIAS_HABILES)
        if self._hay_franjas_solapadas():
            raise JornadaInvalidaError(MENSAJE_FRANJAS_SOLAPADAS)

    def _hay_franjas_solapadas(self) -> bool:
        for indice, franja in enumerate(self.franjas):
            for otra in self.franjas[indice + 1 :]:
                if franja.se_solapa_con(otra):
                    return True
        return False

    def se_solapa_con(self, otra: "JornadaLaboral") -> bool:
        """Indica si dos jornadas se pisan en al menos un dia habil compartido."""
        if not self.dias_habiles & otra.dias_habiles:
            return False
        return any(
            franja.se_solapa_con(otra_franja)
            for franja in self.franjas
            for otra_franja in otra.franjas
        )
