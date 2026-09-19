"""Tests unitarios del caso de uso Saludar.

Derivados del primer escenario de /features/conversacion/saludo.feature: el cliente escribe "Hola"
y el bot se presenta con el nombre del Dueno.

El nombre sale de `DatosDelNegocioPort`, no de la Agenda: son datos del negocio (issue #42). El
mensaje de la especificacion se afirma como literal propio de este archivo, no importado del Core.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from configuracion_global.dobles import (
    FakeConversacionPort,
    FakeDatosDelNegocio,
    FakeMessagingPort,
)

from core.domain.conversacion import Conversacion, EstadoConversacion
from core.domain.datos_del_negocio import DatosDelNegocio
from core.use_cases.saludar import Saludar

CONVERSACION = 7
AHORA = datetime(2026, 11, 9, 12, 0, tzinfo=ZoneInfo("America/Argentina/Buenos_Aires"))
DATOS = DatosDelNegocio(
    nombre_del_negocio="Peluquería Ejemplo",
    nombre_del_dueno="Santiago",
    ubicacion="Av. Siempre Viva 742",
)
BIENVENIDA = "¡Hola! Soy el asistente de Santiago ¿Querés reservar un turno, consultar disponibilidad, o cancelar un turno?"


def un_saludador():
    conversaciones = FakeConversacionPort()
    mensajeria = FakeMessagingPort()
    saludar = Saludar(FakeDatosDelNegocio(DATOS), conversaciones, mensajeria)
    return saludar, conversaciones, mensajeria


def test_el_bot_se_presenta_con_el_nombre_del_dueno():
    saludar, _, mensajeria = un_saludador()
    conversacion = Conversacion(conversacion_id=CONVERSACION, actualizado_en=AHORA)

    saludar.ejecutar(conversacion, AHORA)

    assert mensajeria.mensajes == [(CONVERSACION, BIENVENIDA)]


def test_el_saludo_deja_el_contexto_esperando_una_intencion():
    saludar, conversaciones, _ = un_saludador()
    conversacion = Conversacion(
        conversacion_id=CONVERSACION, actualizado_en=AHORA, telefono="+5493402666666"
    )

    saludar.ejecutar(conversacion, AHORA)

    guardada = conversaciones.conversaciones_guardadas[-1]
    assert guardada.estado is EstadoConversacion.ESPERANDO_INTENCION
    assert guardada.telefono == "+5493402666666"
