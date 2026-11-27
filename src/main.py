"""Composition root: el unico modulo que lee configuracion y arma el sistema.

Reglas 8 y 12 de docs/desarrollo/arquitectura.md, y docs/implementacion/infraestructura.md: aca se cargan las
variables del `.env` y se resuelven las dependencias concretas. Ni el Core ni los
adapters leen el ambiente: reciben lo que necesitan ya construido.

Se levanta con `uvicorn main:app` desde `src/`.

El webhook delega en el caso de uso de conversacion a traves de `ProcesadorDeConversacion`, que
traduce el DTO de la API a la llamada del Core (RNF02 y RNF03).

La mensajeria sale de las variables de Chatwoot. Si falta alguna, la app arranca igual con
`MensajeriaSinConfigurar`: el desarrollo local no depende del token.

El contexto de las conversaciones vive en memoria hasta que se decida el adapter definitivo
(docs/implementacion/conversacion.md), igual que la Agenda y el calendario. La Agenda arranca ademas con la semilla
`AGENDA_DE_DESARROLLO`: es un harcode temporal para poder probar el bot sin credenciales de Google.

Los logs de consola se configuran aca y en ningun otro modulo (`configurar_logs`): sirven para ver
contra la instancia de `chatwoot-selfhost` si el webhook entra, si la firma valida y si la respuesta
sale (docs/implementacion/infraestructura.md). El nivel se toma de `LOG_LEVEL`.
"""

import logging
import os
from dataclasses import dataclass
from datetime import date, time
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import FastAPI

from core.domain.agenda import Agenda
from core.domain.datos_del_negocio import DatosDelNegocio
from core.domain.dia_no_laboral import DiaNoLaboral
from core.domain.errors import MensajeriaNoDisponibleError
from core.domain.franja_horaria import FranjaHoraria
from core.domain.jornada_laboral import JornadaLaboral
from core.ports.agenda_port import AgendaPort
from core.ports.calendar_port import CalendarPort
from core.ports.clock_port import ClockPort
from core.ports.conversacion_port import ConversacionPort
from core.ports.datos_del_negocio_port import DatosDelNegocioPort
from core.ports.messaging_port import MessagingPort
from core.use_cases.informar_turnos import InformarTurnos
from core.use_cases.consultar_disponibilidad import ConsultarDisponibilidad
from core.use_cases.pedir_turno import PedirTurno
from core.use_cases.registrar_dia_no_laboral import RegistrarDiaNoLaboral
from core.use_cases.registrar_jornada_laboral import RegistrarJornadaLaboral
from core.use_cases.registrar_turno import RegistrarTurno
from core.use_cases.saludar import Saludar
from infrastructure.adapters.chatwoot import ChatwootMessaging
from infrastructure.adapters.in_memory_agenda import InMemoryAgenda
from infrastructure.adapters.in_memory_calendar import InMemoryCalendar
from infrastructure.adapters.in_memory_conversacion import InMemoryConversacion
from infrastructure.adapters.in_memory_datos_del_negocio import InMemoryDatosDelNegocio
from infrastructure.adapters.interpretador_de_reglas import InterpretadorDeReglas
from infrastructure.adapters.system_clock import SystemClock
from infrastructure.api.app import create_app
from infrastructure.api.procesador_de_conversacion import ProcesadorDeConversacion

ZONA_POR_DEFECTO = "America/Argentina/Buenos_Aires"
NIVEL_DE_LOG_POR_DEFECTO = "INFO"
FORMATO_DE_LOG = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

MENSAJE_CHATWOOT_SIN_CONFIGURAR = (
    "Chatwoot no está configurado: faltan variables de entorno (ver docs/env.template)"
)

# Semilla de DESARROLLO, harcodeada a proposito: la Agenda en memoria arranca vacia y todavia no hay
# endpoint ni adapter de Sheets para cargarla, asi que sin esto el bot no puede ofrecer ningun
# horario. Se borra cuando llegue el adapter de Google Sheets (S3, que necesita el formato de la
# planilla del Dueno). No debe viajar a produccion con datos inventados: la franja es de ejemplo.
AGENDA_DE_DESARROLLO = Agenda(
    jornadas=(
        JornadaLaboral(
            franjas=(FranjaHoraria(time(10, 0), time(12, 0)),),
            duracion_turno=30,
            dias_habiles=frozenset({0, 1, 2, 3, 4, 5}),
        ),
    ),
    dias_no_laborales=(DiaNoLaboral(fecha=date(2026, 12, 25), motivo="Navidad"),),
)

# Datos del negocio de DESARROLLO, harcodeados a proposito: todavia no hay adapter de Sheets y el
# saludo necesita el nombre del Dueno. Se reemplazan cuando llegue S3 (issue #42). El nombre del
# Dueno es el que fija features/conversacion/saludo.feature.
DATOS_DEL_NEGOCIO_DE_DESARROLLO = DatosDelNegocio(
    nombre_del_negocio="Peluquería de Desarrollo",
    nombre_del_dueno="Santiago",
    ubicacion="Dirección de ejemplo",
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
    datos_del_negocio: DatosDelNegocioPort
    calendario: CalendarPort
    mensajeria: MessagingPort
    conversaciones: ConversacionPort
    registrar_turno: RegistrarTurno
    registrar_jornada_laboral: RegistrarJornadaLaboral
    registrar_dia_no_laboral: RegistrarDiaNoLaboral
    informar_turnos: InformarTurnos
    pedir_turno: PedirTurno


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
    """Arma el adapter de Chatwoot con las variables del ambiente (docs/implementacion/infraestructura.md)."""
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
    logger.info("Agenda, calendario y contexto de conversacion en memoria: desarrollo local")

    reloj = SystemClock(zona)
    agenda = InMemoryAgenda(AGENDA_DE_DESARROLLO)
    datos_del_negocio = InMemoryDatosDelNegocio(DATOS_DEL_NEGOCIO_DE_DESARROLLO)
    calendario = InMemoryCalendar()
    mensajeria = construir_mensajeria()
    conversaciones = InMemoryConversacion()
    informar_turnos = InformarTurnos(agenda, calendario, reloj)
    registrar_turno = RegistrarTurno(calendario, reloj, agenda)

    logger.warning(
        "Agenda de DESARROLLO cargada (franja de 10:00 a 12:00 y 25/12/2026 no laboral): "
        "se borra cuando llegue el adapter de Google Sheets (S3)"
    )

    return Dependencias(
        reloj=reloj,
        agenda=agenda,
        datos_del_negocio=datos_del_negocio,
        calendario=calendario,
        mensajeria=mensajeria,
        conversaciones=conversaciones,
        registrar_turno=registrar_turno,
        registrar_jornada_laboral=RegistrarJornadaLaboral(agenda),
        registrar_dia_no_laboral=RegistrarDiaNoLaboral(agenda),
        informar_turnos=informar_turnos,
        pedir_turno=PedirTurno(
            conversaciones,
            InterpretadorDeReglas(),
            informar_turnos,
            mensajeria,
            reloj,
            registrar_turno,
            Saludar(datos_del_negocio, conversaciones, mensajeria),
            ConsultarDisponibilidad(informar_turnos, conversaciones, mensajeria),
        ),
    )


def build_app() -> FastAPI:
    """Carga el `.env`, configura los logs, arma el grafo y construye la app."""
    load_dotenv()
    configurar_logs()
    dependencias = construir_dependencias()

    app = create_app(
        ProcesadorDeConversacion(dependencias.pedir_turno),
        construir_secreto_del_webhook(),
    )
    app.state.dependencias = dependencias
    logger.info(
        "proyecto-turnos listo: POST /webhooks/chatwoot recibe los eventos y GET /health responde"
    )
    return app


app = build_app()
