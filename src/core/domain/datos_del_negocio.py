"""Value objects de los datos del negocio (RNF10, issue #42).

Lo que el Dueno configura y la conversacion necesita para presentarse: el nombre del negocio,
el nombre del Dueno, la ubicacion y los precios de los turnos. Python puro: sin persistencia,
sin serializacion y sin saber de Google Sheets (docs/desarrollo/arquitectura.md, reglas 5 y 12).

Vive detras de `DatosDelNegocioPort`. El adapter real de Sheets lo va a servir junto con la
Agenda (issue #42); hasta entonces hay un adapter en memoria para desarrollo y tests.
"""

from dataclasses import dataclass
from decimal import Decimal

from core.domain.errors import DatosDelNegocioInvalidoError

MENSAJE_NOMBRE_DEL_NEGOCIO_OBLIGATORIO = "El nombre del negocio es obligatorio"
MENSAJE_NOMBRE_DEL_DUENO_OBLIGATORIO = "El nombre del dueño es obligatorio"
MENSAJE_TIPO_DE_TURNO_OBLIGATORIO = "El tipo de turno es obligatorio"
MENSAJE_MONTO_NEGATIVO = "El monto del precio no puede ser negativo"


@dataclass(frozen=True)
class PrecioDeTurno:
    """Precio de un tipo de turno.

    El monto no es un numero suelto: depende de lo que el cliente pida, asi que cada tipo de
    turno tiene el suyo. Es un value object, sin identidad ni persistencia.
    """

    tipo_de_turno: str
    monto: Decimal

    def __post_init__(self) -> None:
        if not self.tipo_de_turno.strip():
            raise DatosDelNegocioInvalidoError(MENSAJE_TIPO_DE_TURNO_OBLIGATORIO)
        if self.monto < 0:
            raise DatosDelNegocioInvalidoError(MENSAJE_MONTO_NEGATIVO)


@dataclass(frozen=True)
class DatosDelNegocio:
    """Datos que el Dueno configura y la conversacion consume.

    `nombre_del_dueno` es lo unico que la conversacion necesita hoy: con eso se presenta el bot
    en el saludo. El resto queda modelado para cuando llegue el adapter de Sheets.
    """

    nombre_del_negocio: str
    nombre_del_dueno: str
    ubicacion: str
    precios: tuple[PrecioDeTurno, ...] = ()

    def __post_init__(self) -> None:
        if not self.nombre_del_negocio.strip():
            raise DatosDelNegocioInvalidoError(MENSAJE_NOMBRE_DEL_NEGOCIO_OBLIGATORIO)
        if not self.nombre_del_dueno.strip():
            raise DatosDelNegocioInvalidoError(MENSAJE_NOMBRE_DEL_DUENO_OBLIGATORIO)
