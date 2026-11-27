"""Excepciones propias del dominio.

El Core no deja escapar errores de librerias externas: los adapters traducen sus
fallas a estas excepciones (docs/desarrollo/arquitectura.md, regla 11).
"""


class TurnoInvalidoError(Exception):
    """El turno no cumple las reglas de negocio de la entidad."""


class HorarioOcupadoError(Exception):
    """Ya existe un turno confirmado que se superpone con la franja pedida."""


class TurnoEnElPasadoError(Exception):
    """Se intento registrar un turno cuya fecha y hora ya pasaron (RF06)."""


class JornadaInvalidaError(Exception):
    """La jornada o alguna de sus franjas no cumple las reglas de negocio."""


class JornadaSolapadaError(Exception):
    """Ya existe una jornada que se superpone en un dia habil compartido."""


class DiaNoLaboralDuplicadoError(Exception):
    """Esa fecha ya esta marcada como no laboral en la Agenda (RN06)."""


class DiaNoLaboralError(Exception):
    """Se intento registrar un turno en una fecha marcada como no laboral (RN09)."""


class DatosDelNegocioInvalidoError(Exception):
    """Los datos del negocio no cumplen las reglas de negocio del value object."""


class MensajeriaNoDisponibleError(Exception):
    """La mensajeria externa no respondio; el adapter traduce la falla (regla 11)."""
