"""Tests unitarios del caso de uso ConsultarDisponibilidad.

Derivados de /features/conversacion/consultar-disponibilidad.feature: el cliente pregunta por los
turnos de uno o mas dias y el bot contesta los horarios.

El caso de uso compone `InformarTurnos` (el Core ya calcula la disponibilidad); aca se prueba el
armado de la respuesta y el contexto, con dobles de los puertos. Los mensajes de la especificacion
se afirman como literales propios de este archivo.
"""

from datetime import date

from configuracion_global.dobles import (
    FakeAgendaPort,
    FakeCalendarPort,
    FakeClock,
    FakeConversacionPort,
    FakeMessagingPort,
)
from configuracion_global.jornadas import una_jornada
from configuracion_global.turnos import a_las, un_turno

from core.domain.agenda import Agenda
from core.domain.conversacion import Conversacion, EstadoConversacion
from core.use_cases.consultar_disponibilidad import ConsultarDisponibilidad
from core.use_cases.informar_turnos import InformarTurnos

CONVERSACION = 7
HOY = a_las(12, 0, dia=9)
JORNADA_DEL_FEATURE = una_jornada(
    franjas=(((10, 0), (12, 0)), ((14, 0), (20, 0))),
    duracion_turno=30,
    dias_habiles=(0, 1, 2, 3, 4, 5),
)
OCUPADOS_DEL_FEATURE = [
    un_turno(),
    un_turno(hora_inicio=a_las(18, 30), hora_fin=a_las(19, 0)),
    un_turno(hora_inicio=a_las(14, 0, dia=14), hora_fin=a_las(14, 30, dia=14)),
    un_turno(hora_inicio=a_las(11, 0, dia=12), hora_fin=a_las(11, 30, dia=12)),
]
HORARIOS_DEL_13 = (
    "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - "
    "17:00 - 17:30 - 18:00 - 19:00 - 19:30"
)
HORARIOS_DEL_14 = (
    "10:00 - 10:30 - 11:00 - 11:30 - 14:30 - 15:00 - 15:30 - 16:00 - 16:30 - "
    "17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30"
)


def un_consultador(ocupados=None, ahora=HOY):
    conversaciones = FakeConversacionPort()
    mensajeria = FakeMessagingPort()
    reloj = FakeClock(ahora)
    agenda_port = FakeAgendaPort(Agenda(jornadas=(JORNADA_DEL_FEATURE,)))
    calendario = FakeCalendarPort(OCUPADOS_DEL_FEATURE if ocupados is None else ocupados)
    consultar = ConsultarDisponibilidad(
        InformarTurnos(agenda_port, calendario, reloj), conversaciones, mensajeria
    )
    return consultar, conversaciones, mensajeria


def test_un_dia_responde_los_horarios_disponibles():
    consultar, _, mensajeria = un_consultador()
    conversacion = Conversacion(conversacion_id=CONVERSACION, actualizado_en=HOY)

    consultar.ejecutar(conversacion, (date(2026, 11, 13),), HOY)

    assert mensajeria.mensajes == [
        (CONVERSACION, f"Horarios disponibles para el viernes 13/11/2026:\n{HORARIOS_DEL_13}")
    ]


def test_mas_de_un_dia_responde_los_horarios_de_cada_uno_en_orden():
    consultar, _, mensajeria = un_consultador()
    conversacion = Conversacion(conversacion_id=CONVERSACION, actualizado_en=HOY)

    consultar.ejecutar(conversacion, (date(2026, 11, 13), date(2026, 11, 14)), HOY)

    assert mensajeria.mensajes == [
        (CONVERSACION, f"Horarios disponibles para el viernes 13/11/2026:\n{HORARIOS_DEL_13}"),
        (CONVERSACION, f"Horarios disponibles para el sábado 14/11/2026:\n{HORARIOS_DEL_14}"),
    ]


def test_la_consulta_deja_el_contexto_listo_para_la_proxima_intencion():
    consultar, conversaciones, _ = un_consultador()
    conversacion = Conversacion(
        conversacion_id=CONVERSACION, actualizado_en=HOY, telefono="+5493402666666"
    )

    consultar.ejecutar(conversacion, (date(2026, 11, 13),), HOY)

    guardada = conversaciones.conversaciones_guardadas[-1]
    assert guardada.estado is EstadoConversacion.ESPERANDO_INTENCION
    assert guardada.telefono == "+5493402666666"


def test_un_dia_no_laboral_se_informa_con_su_causa():
    from configuracion_global.dias_no_laborales import un_dia_no_laboral

    agenda_con_marca = Agenda(
        jornadas=(JORNADA_DEL_FEATURE,),
        dias_no_laborales=(un_dia_no_laboral(fecha=date(2026, 11, 13), motivo="Inventario"),),
    )
    mensajeria = FakeMessagingPort()
    consultar = ConsultarDisponibilidad(
        InformarTurnos(FakeAgendaPort(agenda_con_marca), FakeCalendarPort(), FakeClock(HOY)),
        FakeConversacionPort(),
        mensajeria,
    )
    conversacion = Conversacion(conversacion_id=CONVERSACION, actualizado_en=HOY)

    consultar.ejecutar(conversacion, (date(2026, 11, 13),), HOY)

    assert mensajeria.mensajes == [(CONVERSACION, "Ese día no se trabaja por Inventario")]
