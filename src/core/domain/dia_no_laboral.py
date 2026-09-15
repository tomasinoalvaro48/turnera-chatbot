"""Entidad de dominio DiaNoLaboral.

Fecha en la que el Dueno no atiende, con un motivo opcional (diccionario de datos de
docs/requirements.md). Python puro: sin puertos, sin reloj y sin persistencia
(docs/architecture.md, reglas 5, 6 y 12).

La entidad no valida nada por si sola: RN04 permite fechas pasadas (RN03 rige solo para
turnos) y RN06 deja la unica validacion -fecha repetida- en manos de la Agenda, que es
la entidad contenedora.
"""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DiaNoLaboral:
    """Fecha no laboral y el motivo opcional (RN05) que dio el Dueno."""

    fecha: date
    motivo: str = ""
