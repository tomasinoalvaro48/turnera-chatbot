"""Caso de uso RegistrarDiaNoLaboral.

Coordina la entidad DiaNoLaboral con el AgendaPort. El dia no laboral es configuracion
del negocio y vive fuera del Core (Google Sheets, RNF10); el caso de uso no sabe como se
persiste ni que se serializa (docs/desarrollo/arquitectura.md, reglas 6 y 10).

No depende del ClockPort a proposito: RN04 dice que cualquier fecha es valida, incluso
una pasada, asi que este caso de uso no necesita saber que dia es hoy.
"""

from core.domain.dia_no_laboral import DiaNoLaboral
from core.ports.agenda_port import AgendaPort

MENSAJE_DIA_NO_LABORAL_REGISTRADO = "Día no laboral registrado"


class RegistrarDiaNoLaboral:
    """Registra un dia no laboral en la Agenda si la fecha no estaba marcada."""

    def __init__(self, agenda_port: AgendaPort) -> None:
        self._agenda_port = agenda_port

    def ejecutar(self, dia: DiaNoLaboral) -> str:
        """Agrega el dia no laboral a la Agenda y devuelve el mensaje de confirmacion.

        Lanza DiaNoLaboralDuplicadoError si la fecha ya estaba marcada (RN06); en ese
        caso no se guarda nada.
        """
        agenda_actualizada = self._agenda_port.obtener_agenda().agregar_dia_no_laboral(dia)
        self._agenda_port.guardar_agenda(agenda_actualizada)
        return MENSAJE_DIA_NO_LABORAL_REGISTRADO
