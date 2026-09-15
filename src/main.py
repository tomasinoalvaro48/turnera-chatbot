"""Composition root: el unico modulo que lee configuracion y arma el sistema.

Reglas 8 y 12 de docs/architecture.md, y docs/infraestructura.md: aca se cargan las
variables del `.env` y se resuelven las dependencias concretas. Ni el Core ni los
adapters leen el ambiente: reciben lo que necesitan ya construido.

Se levanta con `uvicorn main:app` desde `src/`.

Todavia no hay caso de uso de conversacion (RNF02 y RNF03): el webhook delega en
`ConversacionSinEspecificar` y el grafo de casos de uso queda armado en `app.state` para
S4b, que es quien lo va a consumir.
"""

import logging
import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import FastAPI

from core.ports.agenda_port import AgendaPort
from core.ports.calendar_port import CalendarPort
from core.ports.clock_port import ClockPort
from core.use_cases.informar_turnos import InformarTurnos
from core.use_cases.registrar_dia_no_laboral import RegistrarDiaNoLaboral
from core.use_cases.registrar_jornada_laboral import RegistrarJornadaLaboral
from core.use_cases.registrar_turno import RegistrarTurno
from infrastructure.adapters.in_memory_agenda import InMemoryAgenda
from infrastructure.adapters.in_memory_calendar import InMemoryCalendar
from infrastructure.adapters.system_clock import SystemClock
from infrastructure.api.app import create_app
from infrastructure.api.dtos import MensajeEntrante

ZONA_POR_DEFECTO = "America/Argentina/Buenos_Aires"

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Dependencias:
    """Grafo de puertos concretos y casos de uso que arma este modulo."""

    reloj: ClockPort
    agenda: AgendaPort
    calendario: CalendarPort
    registrar_turno: RegistrarTurno
    registrar_jornada_laboral: RegistrarJornadaLaboral
    registrar_dia_no_laboral: RegistrarDiaNoLaboral
    informar_turnos: InformarTurnos


class ConversacionSinEspecificar:
    """Colaborador provisorio del webhook: registra el mensaje y no decide nada.

    La logica de conversacion (RNF02 y RNF03) es Core y todavia no tiene especificacion,
    asi que el transporte queda cerrado y testeado, pero sin interpretar nada. Se
    reemplaza por el caso de uso de conversacion en S4b.
    """

    def procesar(self, mensaje: MensajeEntrante) -> None:
        logger.info(
            "Mensaje sin procesar de la conversacion %s: %r",
            mensaje.conversacion_id,
            mensaje.texto,
        )


def construir_dependencias() -> Dependencias:
    """Arma el grafo con la configuracion del ambiente y los adapters de esta rebanada."""
    zona = ZoneInfo(os.environ.get("TIMEZONE", ZONA_POR_DEFECTO))

    reloj = SystemClock(zona)
    agenda = InMemoryAgenda()
    calendario = InMemoryCalendar()

    return Dependencias(
        reloj=reloj,
        agenda=agenda,
        calendario=calendario,
        registrar_turno=RegistrarTurno(calendario, reloj, agenda),
        registrar_jornada_laboral=RegistrarJornadaLaboral(agenda),
        registrar_dia_no_laboral=RegistrarDiaNoLaboral(agenda),
        informar_turnos=InformarTurnos(agenda, calendario),
    )


def build_app() -> FastAPI:
    """Carga el `.env`, arma el grafo y construye la app."""
    load_dotenv()
    dependencias = construir_dependencias()

    app = create_app(ConversacionSinEspecificar())
    app.state.dependencias = dependencias
    return app


app = build_app()
