"""Entidad de dominio Turno.

Python puro: sin dependencias de infraestructura, sin metodos de persistencia ni
de serializacion (docs/desarrollo/arquitectura.md, reglas 5 y 6).
"""

from dataclasses import dataclass
from datetime import date, datetime

from core.domain.errors import TurnoInvalidoError

MENSAJE_NOMBRE_OBLIGATORIO = "El nombre es obligatorio"
MENSAJE_HORA_FIN_INVALIDA = "La hora de fin debe ser posterior al inicio"
MENSAJE_TURNO_SIN_ZONA = "El turno debe incluir zona horaria"


@dataclass(frozen=True)
class Turno:
    """Turno pedido por un cliente para una franja horaria concreta.

    La fecha no se guarda aparte: se deriva de `hora_inicio` para no tener dos
    fuentes de verdad que puedan quedar incoherentes.
    """

    nombre: str
    telefono: str
    hora_inicio: datetime
    hora_fin: datetime

    def __post_init__(self) -> None:
        # Un datetime naive no dice a que hora del mundo ocurre el turno, asi que
        # ninguna comparacion posterior seria confiable.
        if self.hora_inicio.tzinfo is None or self.hora_fin.tzinfo is None:
            raise TurnoInvalidoError(MENSAJE_TURNO_SIN_ZONA)
        if not self.nombre.strip():
            raise TurnoInvalidoError(MENSAJE_NOMBRE_OBLIGATORIO)
        if self.hora_fin <= self.hora_inicio:
            raise TurnoInvalidoError(MENSAJE_HORA_FIN_INVALIDA)

    @property
    def fecha(self) -> date:
        """Dia al que pertenece el turno."""
        return self.hora_inicio.date()

    def se_solapa_con(self, otro: "Turno") -> bool:
        """Indica si las franjas horarias se pisan.

        RN01 (docs/negocio/reglas-de-negocio.md): la franja es un intervalo semiabierto
        `[hora_inicio, hora_fin)`, asi que un turno que termina justo cuando
        otro empieza no se considera superpuesto.
        """
        return self.hora_inicio < otro.hora_fin and otro.hora_inicio < self.hora_fin
