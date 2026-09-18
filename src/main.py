"""Composition root: el unico modulo que lee configuracion y arma el sistema.

Reglas 8 y 12 de docs/architecture.md, y docs/infraestructura.md: aca se cargan las
variables del `.env` y se resuelven las dependencias concretas. Ni el Core ni los
adapters leen el ambiente: reciben lo que necesitan ya construido.

Se levanta con `uvicorn main:app` desde `src/`.

Todavia no hay caso de uso de conversacion (RNF02 y RNF03): el webhook delega en
`ConversacionSinEspecificar` y el grafo de casos de uso queda armado en `app.state` para
S4b, que es quien lo va a consumir.

La mensajeria sale de las variables de Chatwoot. Si falta alguna, la app arranca igual con
`MensajeriaSinConfigurar`: el desarrollo local no depende del token.

Los logs de consola se configuran aca y en ningun otro modulo (`configurar_logs`): sirven para ver
contra la instancia de `chatwoot-selfhost` si el webhook entra, si la firma valida y si la respuesta
sale (docs/infraestructura.md). El nivel se toma de `LOG_LEVEL`.
"""

import logging
import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import FastAPI

from core.domain.errors import MensajeriaNoDisponibleError
from core.ports.agenda_port import AgendaPort
from core.ports.calendar_port import CalendarPort
from core.ports.clock_port import ClockPort
from core.ports.messaging_port import MessagingPort
from core.use_cases.informar_turnos import InformarTurnos
from core.use_cases.registrar_dia_no_laboral import RegistrarDiaNoLaboral
from core.use_cases.registrar_jornada_laboral import RegistrarJornadaLaboral
from core.use_cases.registrar_turno import RegistrarTurno
from infrastructure.adapters.chatwoot import ChatwootMessaging
from infrastructure.adapters.in_memory_agenda import InMemoryAgenda
from infrastructure.adapters.in_memory_calendar import InMemoryCalendar
from infrastructure.adapters.system_clock import SystemClock
from infrastructure.api.app import create_app
from infrastructure.api.dtos import MensajeEntrante

ZONA_POR_DEFECTO = "America/Argentina/Buenos_Aires"
NIVEL_DE_LOG_POR_DEFECTO = "INFO"
FORMATO_DE_LOG = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

MENSAJE_CHATWOOT_SIN_CONFIGURAR = (
    "Chatwoot no está configurado: faltan variables de entorno (ver docs/env.template)"
)

logger = logging.getLogger(__name__)


def configurar_logs() -> None:
    """Configura los logs de consola con el nivel de `LOG_LEVEL`.

    `basicConfig` no hace nada si la raiz ya tiene handlers, asi que llamarlo de nuevo (los tests
    construyen la app varias veces y uvicorn arma los suyos) no duplica lineas.
    """
    nivel = os.environ.get("LOG_LEVEL", NIVEL_DE_LOG_POR_DEFECTO).upper()
    logging.basicConfig(level=nivel, format=FORMATO_DE_LOG, datefmt="%H:%M:%S")


@dataclass(frozen=True)
class Dependencias:
    """Grafo de puertos concretos y casos de uso que arma este modulo."""

    reloj: ClockPort
    agenda: AgendaPort
    calendario: CalendarPort
    mensajeria: MessagingPort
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


class MensajeriaSinConfigurar:
    """Placeholder de mensajeria para cuando falta configuracion de Chatwoot.

    Deja arrancar la app y los tests sin token; falla recien cuando alguien intenta usar
    la mensajeria, con el error de dominio que el Core ya sabe manejar (regla 11).
    """

    def enviar_mensaje(self, conversacion_id: int, texto: str) -> None:
        raise MensajeriaNoDisponibleError(MENSAJE_CHATWOOT_SIN_CONFIGURAR)

    def derivar_a_humano(self, conversacion_id: int) -> None:
        raise MensajeriaNoDisponibleError(MENSAJE_CHATWOOT_SIN_CONFIGURAR)


def construir_mensajeria() -> MessagingPort:
    """Arma el adapter de Chatwoot con las variables del ambiente (docs/infraestructura.md)."""
    base_url = os.environ.get("CHATWOOT_BASE_URL", "")
    cuenta = os.environ.get("CHATWOOT_ACCOUNT_ID", "")
    token = os.environ.get("CHATWOOT_API_TOKEN", "")

    if not (base_url and cuenta and token):
        logger.warning("Chatwoot sin configurar: la mensajeria va a fallar si se usa")
        return MensajeriaSinConfigurar()

    logger.info("Mensajeria: Chatwoot en %s (cuenta %s)", base_url, cuenta)
    return ChatwootMessaging(base_url=base_url, cuenta=cuenta, token=token)


def construir_secreto_del_webhook() -> str:
    """Secret del Agent Bot con el que se verifica la firma de los webhooks (RNF01)."""
    secreto = os.environ.get("CHATWOOT_WEBHOOK_SECRET", "")
    if not secreto:
        logger.warning("Webhook sin secret: la firma no se va a poder verificar")
    return secreto


def construir_dependencias() -> Dependencias:
    """Arma el grafo con la configuracion del ambiente y los adapters de esta rebanada."""
    zona = ZoneInfo(os.environ.get("TIMEZONE", ZONA_POR_DEFECTO))

    logger.info("Zona horaria del negocio: %s", zona)
    logger.info("Agenda y calendario en memoria: adapters de desarrollo local")

    reloj = SystemClock(zona)
    agenda = InMemoryAgenda()
    calendario = InMemoryCalendar()
    mensajeria = construir_mensajeria()

    return Dependencias(
        reloj=reloj,
        agenda=agenda,
        calendario=calendario,
        mensajeria=mensajeria,
        registrar_turno=RegistrarTurno(calendario, reloj, agenda),
        registrar_jornada_laboral=RegistrarJornadaLaboral(agenda),
        registrar_dia_no_laboral=RegistrarDiaNoLaboral(agenda),
        informar_turnos=InformarTurnos(agenda, calendario, reloj),
    )


def build_app() -> FastAPI:
    """Carga el `.env`, configura los logs, arma el grafo y construye la app."""
    load_dotenv()
    configurar_logs()
    dependencias = construir_dependencias()

    app = create_app(ConversacionSinEspecificar(), construir_secreto_del_webhook())
    app.state.dependencias = dependencias
    logger.info(
        "proyecto-turnos listo: POST /webhooks/chatwoot recibe los eventos y GET /health responde"
    )
    return app


app = build_app()
