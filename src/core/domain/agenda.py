"""Entidad de dominio Agenda.

Contiene las jornadas laborales del Dueno y valida que una jornada nueva no pise a
las existentes (RNF11 de docs/requirements.md). Python puro: sin persistencia, sin
adapters ni serializacion (docs/architecture.md, reglas 5 y 6).
"""

from dataclasses import dataclass

from core.domain.errors import JornadaSolapadaError
from core.domain.jornada_laboral import JornadaLaboral

MENSAJE_JORNADA_SOLAPADA = "Esta jornada se solapa con otra"


@dataclass(frozen=True)
class Agenda:
    """Jornadas laborales registradas (a futuro, tambien los dias no laborales)."""

    jornadas: tuple[JornadaLaboral, ...] = ()

    def agregar_jornada(self, jornada: JornadaLaboral) -> "Agenda":
        """Devuelve una Agenda nueva con la jornada agregada.

        Lanza JornadaSolapadaError si la jornada nueva se pisa con alguna existente
        en un dia habil compartido (RNF11).
        """
        if any(jornada.se_solapa_con(existente) for existente in self.jornadas):
            raise JornadaSolapadaError(MENSAJE_JORNADA_SOLAPADA)
        return Agenda(jornadas=(*self.jornadas, jornada))
