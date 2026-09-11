"""Excepciones propias del dominio.

El Core no deja escapar errores de librerias externas: los adapters traducen sus
fallas a estas excepciones (docs/architecture.md, regla 11).
"""


class TurnoInvalidoError(Exception):
    """El turno no cumple las reglas de negocio de la entidad."""


class HorarioOcupadoError(Exception):
    """Ya existe un turno confirmado que se superpone con la franja pedida."""


class TurnoEnElPasadoError(Exception):
    """Se intento registrar un turno cuya fecha y hora ya pasaron (RF06)."""
