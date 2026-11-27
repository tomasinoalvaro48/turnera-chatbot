"""Caso de uso RegistrarJornadaLaboral.

Coordina la entidad Agenda con el AgendaPort. La jornada es configuracion del
negocio y vive fuera del Core (Google Sheets, RNF10); el caso de uso no sabe como
se persiste ni que se serializa (docs/desarrollo/arquitectura.md, reglas 6 y 10).
"""

from core.domain.jornada_laboral import JornadaLaboral
from core.ports.agenda_port import AgendaPort

MENSAJE_JORNADA_ACTUALIZADA = "Jornada Laboral Actualizada"


class RegistrarJornadaLaboral:
    """Registra la jornada laboral del Dueno si no se solapa con otra."""

    def __init__(self, agenda_port: AgendaPort) -> None:
        self._agenda_port = agenda_port

    def ejecutar(self, jornada: JornadaLaboral) -> str:
        """Agrega la jornada a la Agenda y devuelve el mensaje de confirmacion.

        Lanza JornadaSolapadaError si la jornada se pisa con una ya registrada
        (RNF11); en ese caso no se guarda nada.
        """
        agenda_actualizada = self._agenda_port.obtener_agenda().agregar_jornada(jornada)
        self._agenda_port.guardar_agenda(agenda_actualizada)
        return MENSAJE_JORNADA_ACTUALIZADA
