"""Entidad de dominio Agenda.

Contiene las jornadas laborales del Dueno y los dias no laborales, y valida que una
jornada nueva no pise a las existentes (RNF11) y que una fecha no se marque dos veces
como no laboral (RN06). Python puro: sin persistencia, sin adapters ni serializacion
(docs/desarrollo/arquitectura.md, reglas 5 y 6).
"""

from dataclasses import dataclass

from core.domain.dia_no_laboral import DiaNoLaboral
from core.domain.errors import DiaNoLaboralDuplicadoError, JornadaSolapadaError
from core.domain.jornada_laboral import JornadaLaboral

MENSAJE_JORNADA_SOLAPADA = "Esta jornada se solapa con otra"
MENSAJE_DIA_YA_MARCADO = "Ese día ya está marcado como día no laboral"


@dataclass(frozen=True)
class Agenda:
    """Jornadas laborales y dias no laborales registrados."""

    jornadas: tuple[JornadaLaboral, ...] = ()
    dias_no_laborales: tuple[DiaNoLaboral, ...] = ()

    def agregar_jornada(self, jornada: JornadaLaboral) -> "Agenda":
        """Devuelve una Agenda nueva con la jornada agregada.

        Lanza JornadaSolapadaError si la jornada nueva se pisa con alguna existente
        en un dia habil compartido (RNF11).
        """
        if any(jornada.se_solapa_con(existente) for existente in self.jornadas):
            raise JornadaSolapadaError(MENSAJE_JORNADA_SOLAPADA)
        return Agenda(
            jornadas=(*self.jornadas, jornada),
            dias_no_laborales=self.dias_no_laborales,
        )

    def agregar_dia_no_laboral(self, dia: DiaNoLaboral) -> "Agenda":
        """Devuelve una Agenda nueva con el dia no laboral agregado.

        Lanza DiaNoLaboralDuplicadoError si la fecha ya estaba marcada (RN06). El motivo
        no participa de la validacion: la fecha es la unica clave.
        """
        if any(marcado.fecha == dia.fecha for marcado in self.dias_no_laborales):
            raise DiaNoLaboralDuplicadoError(MENSAJE_DIA_YA_MARCADO)
        return Agenda(
            jornadas=self.jornadas,
            dias_no_laborales=(*self.dias_no_laborales, dia),
        )
