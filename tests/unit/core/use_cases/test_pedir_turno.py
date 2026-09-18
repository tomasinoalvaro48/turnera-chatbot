"""Tests unitarios del caso de uso PedirTurno.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/conversacion/pedir-turno.feature. Esta
primera rebanada cubre la entrada del flujo: el cliente pide un turno y todavia no eligio un
horario.

El interprete del texto es un puerto (docs/conversacion.md): aca se inyecta un doble, asi que estos
tests prueban la maquina de estados y no el parseo. El interprete real tiene sus propios tests.

Los mensajes de la especificacion se afirman como literales propios de este archivo, no importados
del Core: si importaramos las constantes de produccion, el test verificaria que el codigo coincide
consigo mismo.
"""

from datetime import date

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.dobles import (
    FakeAgendaPort,
    FakeCalendarPort,
    FakeClock,
    FakeConversacionPort,
    FakeInterpretador,
    FakeMessagingPort,
)
from configuracion_global.jornadas import una_jornada
from configuracion_global.turnos import a_las, un_turno

from core.domain.agenda import Agenda
from core.domain.conversacion import (
    EstadoConversacion,
    Intencion,
    PedidoDeTurno,
    TipoDeIntencion,
)
from core.use_cases.informar_turnos import InformarTurnos
from core.use_cases.pedir_turno import PedirTurno

CONVERSACION = 7

# El escenario "fecha con disponibilidad parcial" del .feature: dos franjas, 30 minutos, de lunes a
# sabado.
JORNADA_DEL_FEATURE = una_jornada(
    franjas=(((10, 0), (12, 0)), ((14, 0), (20, 0))),
    duracion_turno=30,
    dias_habiles=(0, 1, 2, 3, 4, 5),
)

# "Y que hoy es el lunes 09/11/2026" de los escenarios de disponibilidad.
HOY = a_las(12, 0, dia=9)

# "Y que hoy es el jueves 01/10/2026" de los escenarios de dia no laboral.
HOY_DE_LOS_DIAS_NO_LABORALES = a_las(12, 0, dia=1, mes=10)


def un_pedidor(intenciones, ahora=HOY, agenda=None, ocupados=None):
    """PedirTurno con dobles: cada escenario pone la Agenda y los turnos que necesita."""
    conversaciones = FakeConversacionPort()
    mensajeria = FakeMessagingPort()
    pedir_turno = PedirTurno(
        conversaciones=conversaciones,
        interpretador=FakeInterpretador(intenciones),
        informar_turnos=InformarTurnos(
            FakeAgendaPort(agenda if agenda is not None else Agenda(jornadas=(una_jornada(),))),
            FakeCalendarPort(ocupados if ocupados is not None else []),
            FakeClock(ahora),
        ),
        mensajeria=mensajeria,
        reloj=FakeClock(ahora),
    )
    return pedir_turno, conversaciones, mensajeria


# Escenario: el cliente pide un turno pero no especifica fecha ni hora.


def test_sin_fecha_ni_hora_pregunta_para_cuando_quiere_el_turno():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {"quiero sacar un turno": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO)}
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="quiero sacar un turno")

    assert mensajeria.mensajes == [(CONVERSACION, "¿Para qué día y hora querés el turno?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_FECHA_HORA
    assert conversacion.actualizado_en == HOY


# Escenario: el Cliente pide turno para una fecha con disponibilidad parcial.


def test_con_fecha_y_disponibilidad_muestra_los_horarios_y_espera_la_confirmacion():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el 13/11/2026": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, fecha=date(2026, 11, 13)
            )
        },
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=[
            un_turno(),
            un_turno(hora_inicio=a_las(18, 30), hora_fin=a_las(19, 0)),
            un_turno(hora_inicio=a_las(14, 0, dia=14), hora_fin=a_las(14, 30, dia=14)),
            un_turno(hora_inicio=a_las(11, 0, dia=12), hora_fin=a_las(11, 30, dia=12)),
        ],
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="quiero un turno para el 13/11/2026")

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el viernes 13/11/2026:\n"
            "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - "
            "17:30 - 18:00 - 19:00 - 19:30",
        )
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_CONFIRMACION_HORARIO
    assert conversacion.borrador == PedidoDeTurno(fecha=date(2026, 11, 13))


# Escenario: el Cliente pide turno para un dia no laboral con motivo.


def test_un_dia_no_laboral_con_motivo_lo_informa():
    pedir_turno, _, mensajeria = un_pedidor(
        {
            "quiero un turno para el 10 de octubre": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_y_mes=(10, 10)
            )
        },
        ahora=HOY_DE_LOS_DIAS_NO_LABORALES,
        agenda=Agenda(
            jornadas=(JORNADA_DEL_FEATURE,),
            dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(10, 10), motivo="Vacaciones"),),
        ),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el 10 de octubre"
    )

    assert mensajeria.mensajes == [(CONVERSACION, "Ese día no se trabaja por Vacaciones")]


# Escenario: el Cliente pide turno para un dia no laboral sin motivo.


def test_un_dia_no_laboral_sin_motivo_no_agrega_el_por_que():
    pedir_turno, _, mensajeria = un_pedidor(
        {
            "quiero un turno para el 17 de octubre": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_y_mes=(17, 10)
            )
        },
        ahora=HOY_DE_LOS_DIAS_NO_LABORALES,
        agenda=Agenda(
            jornadas=(JORNADA_DEL_FEATURE,),
            dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(17, 10), motivo=""),),
        ),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el 17 de octubre"
    )

    assert mensajeria.mensajes == [(CONVERSACION, "Ese día no se trabaja")]
