"""Tests unitarios del caso de uso PedirTurno.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/conversacion/pedir-turno.feature. Esta
primera rebanada cubre la entrada del flujo: el cliente pide un turno y todavia no eligio un
horario.

El interprete del texto es un puerto (docs/implementacion/conversacion.md): aca se inyecta un doble, asi que estos
tests prueban la maquina de estados y no el parseo. El interprete real tiene sus propios tests.

Los mensajes de la especificacion se afirman como literales propios de este archivo, no importados
del Core: si importaramos las constantes de produccion, el test verificaria que el codigo coincide
consigo mismo.
"""

from datetime import date, time

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.dobles import (
    FakeAgendaPort,
    FakeCalendarPort,
    FakeClock,
    FakeConversacionPort,
    FakeDatosDelNegocio,
    FakeInterpretador,
    FakeMessagingPort,
)
from configuracion_global.jornadas import una_jornada
from configuracion_global.turnos import a_las, un_turno

from core.domain.agenda import Agenda
from core.domain.datos_del_negocio import DatosDelNegocio
from core.domain.conversacion import (
    Conversacion,
    EstadoConversacion,
    Intencion,
    PedidoDeTurno,
    ReferenciaDeSemana,
    TipoDeIntencion,
)
from core.domain.turno import Turno
from core.use_cases.consultar_disponibilidad import ConsultarDisponibilidad
from core.use_cases.informar_turnos import InformarTurnos
from core.use_cases.pedir_turno import PedirTurno
from core.use_cases.registrar_turno import RegistrarTurno
from core.use_cases.saludar import Saludar

CONVERSACION = 7

DATOS_DEL_NEGOCIO_DE_PRUEBA = DatosDelNegocio(
    nombre_del_negocio="Peluquería de Prueba",
    nombre_del_dueno="Santiago",
    ubicacion="Calle de prueba 1",
)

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


# "Y los turnos ocupados" de los escenarios de disponibilidad del .feature.
OCUPADOS_DEL_FEATURE = [
    un_turno(),
    un_turno(hora_inicio=a_las(18, 30), hora_fin=a_las(19, 0)),
    un_turno(hora_inicio=a_las(14, 0, dia=14), hora_fin=a_las(14, 30, dia=14)),
    un_turno(hora_inicio=a_las(11, 0, dia=12), hora_fin=a_las(11, 30, dia=12)),
]

# "Y que hoy es el jueves 12/11/2026" de los escenarios de desambiguacion.
HOY_JUEVES = a_las(12, 0, dia=12)


def un_pedidor(intenciones, ahora=HOY, agenda=None, ocupados=None, conversacion=None):
    """PedirTurno con dobles: cada escenario pone la Agenda, los turnos y el contexto que necesita."""
    conversaciones = FakeConversacionPort([conversacion] if conversacion is not None else None)
    mensajeria = FakeMessagingPort()
    reloj = FakeClock(ahora)
    agenda_port = FakeAgendaPort(
        agenda if agenda is not None else Agenda(jornadas=(una_jornada(),))
    )
    calendario = FakeCalendarPort(ocupados if ocupados is not None else [])
    pedir_turno = PedirTurno(
        conversaciones=conversaciones,
        interpretador=FakeInterpretador(intenciones),
        informar_turnos=InformarTurnos(agenda_port, calendario, reloj),
        mensajeria=mensajeria,
        reloj=reloj,
        registrar_turno=RegistrarTurno(calendario, reloj, agenda_port),
        saludar=Saludar(FakeDatosDelNegocio(DATOS_DEL_NEGOCIO_DE_PRUEBA), conversaciones, mensajeria),
        consultar_disponibilidad=ConsultarDisponibilidad(
            InformarTurnos(agenda_port, calendario, reloj), conversaciones, mensajeria
        ),
    )
    return pedir_turno, conversaciones, mensajeria


def un_confirmador(
    intenciones,
    ahora=HOY,
    borrador=None,
    telefono="+5493402666666",
    ocupados=None,
):
    """Como `un_pedidor`, con el contexto en "confirmando_turno" y el calendario a la vista."""
    conversaciones = FakeConversacionPort(
        [
            Conversacion(
                conversacion_id=CONVERSACION,
                actualizado_en=ahora,
                estado=EstadoConversacion.CONFIRMANDO_TURNO,
                borrador=borrador,
                telefono=telefono,
            )
        ]
    )
    mensajeria = FakeMessagingPort()
    reloj = FakeClock(ahora)
    agenda_port = FakeAgendaPort(Agenda(jornadas=(JORNADA_DEL_FEATURE,)))
    calendario = FakeCalendarPort(ocupados if ocupados is not None else [])
    pedir_turno = PedirTurno(
        conversaciones=conversaciones,
        interpretador=FakeInterpretador(intenciones),
        informar_turnos=InformarTurnos(agenda_port, calendario, reloj),
        mensajeria=mensajeria,
        reloj=reloj,
        registrar_turno=RegistrarTurno(calendario, reloj, agenda_port),
        saludar=Saludar(FakeDatosDelNegocio(DATOS_DEL_NEGOCIO_DE_PRUEBA), conversaciones, mensajeria),
        consultar_disponibilidad=ConsultarDisponibilidad(
            InformarTurnos(agenda_port, calendario, reloj), conversaciones, mensajeria
        ),
    )
    return pedir_turno, conversaciones, mensajeria, calendario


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
        ocupados=OCUPADOS_DEL_FEATURE,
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


# Escenario: El cliente solicita un turno para un dia de la semana.


def test_un_dia_de_la_semana_que_no_es_hoy_muestra_los_horarios_de_ese_dia():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el viernes": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=4
            )
        },
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="quiero un turno para el viernes")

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


# Escenario: el cliente pide un turno para un dia de la semana que tambien es hoy.


def test_un_dia_de_la_semana_que_es_hoy_pregunta_cual_de_los_dos():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero sacar un turno para el jueves": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=3
            )
        },
        ahora=HOY_JUEVES,
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero sacar un turno para el jueves"
    )

    assert mensajeria.mensajes == [(CONVERSACION, "¿Para hoy o el que viene?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA
    assert conversacion.borrador == PedidoDeTurno(dia_semana=3)


# Escenario: el cliente desambigua y elige el jueves que viene.


def test_el_cliente_que_elige_el_que_viene_recibe_los_horarios_de_la_semana_siguiente():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "el que viene": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                semana=ReferenciaDeSemana.LA_QUE_VIENE,
            )
        },
        ahora=HOY_JUEVES,
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY_JUEVES,
            estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA,
            borrador=PedidoDeTurno(dia_semana=3),
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="el que viene")

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el jueves 19/11/2026:\n"
            "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:00 - 15:30 - 16:00 - 16:30 - "
            "17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30",
        )
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_CONFIRMACION_HORARIO
    assert conversacion.borrador == PedidoDeTurno(fecha=date(2026, 11, 19))


# Escenario: el cliente desambigua y elige hoy.


def test_el_cliente_que_elige_hoy_recibe_los_horarios_que_quedan_del_dia():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {"hoy": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, semana=ReferenciaDeSemana.HOY)},
        ahora=a_las(15, 45, dia=12),
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY_JUEVES,
            estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA,
            borrador=PedidoDeTurno(dia_semana=3),
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="hoy")

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el jueves 12/11/2026:\n"
            "16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30",
        )
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_CONFIRMACION_HORARIO
    assert conversacion.borrador == PedidoDeTurno(fecha=date(2026, 11, 12))


# Caso borde: el cliente pide hoy sin que se lo hayan preguntado.


def test_el_cliente_que_pide_hoy_directamente_recibe_los_horarios_que_quedan():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para hoy": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, semana=ReferenciaDeSemana.HOY
            )
        },
        ahora=a_las(15, 45, dia=12),
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="quiero un turno para hoy")

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el jueves 12/11/2026:\n"
            "16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30",
        )
    ]
    assert conversaciones.conversaciones_guardadas[-1].borrador == PedidoDeTurno(
        fecha=date(2026, 11, 12)
    )


# Caso borde: el dia pedido ya paso esta semana, asi que es el de la semana que viene.


def test_un_dia_de_la_semana_que_ya_paso_esta_semana_es_el_de_la_proxima():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el lunes": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=0
            )
        },
        ahora=a_las(12, 0, dia=13),
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="quiero un turno para el lunes")

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el lunes 16/11/2026:\n"
            "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:00 - 15:30 - 16:00 - 16:30 - "
            "17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30",
        )
    ]
    assert conversaciones.conversaciones_guardadas[-1].borrador == PedidoDeTurno(
        fecha=date(2026, 11, 16)
    )


# Escenario: El cliente solicita un turno para una fecha y hora especifica disponible.


def test_con_fecha_y_hora_disponible_pregunta_el_nombre():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el 13/11/2026 a las 15:30": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                fecha=date(2026, 11, 13),
                hora=time(15, 30),
            )
        },
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el 13/11/2026 a las 15:30"
    )

    assert mensajeria.mensajes == [(CONVERSACION, "¿Cuál es tu nombre y apellido?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
    assert conversacion.borrador == PedidoDeTurno(
        fecha=date(2026, 11, 13), hora=time(15, 30)
    )


# Escenario: El cliente solicita un turno diciendo su nombre y apellido.


def test_con_fecha_hora_y_nombre_pide_la_confirmacion():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el 13/11/2026 a las 15:30 a nombre de Rita Pavone": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                fecha=date(2026, 11, 13),
                hora=time(15, 30),
                nombre="Rita Pavone",
            )
        },
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION,
        texto="quiero un turno para el 13/11/2026 a las 15:30 a nombre de Rita Pavone",
    )

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Está disponible. ¿Confirmás el turno del viernes 13/11/2026 a las 15:30 "
            "a nombre de Rita Pavone?",
        )
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.CONFIRMANDO_TURNO
    assert conversacion.borrador == PedidoDeTurno(
        fecha=date(2026, 11, 13), hora=time(15, 30), nombre="Rita Pavone"
    )


# Escenario: El cliente pide un turno para un horario que ya paso (RN03).


def test_un_horario_de_hoy_que_ya_paso_no_se_puede_pedir():
    pedir_turno, _, mensajeria = un_pedidor(
        {
            "quiero un turno para el 13/11/2026 a las 15:00": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                fecha=date(2026, 11, 13),
                hora=time(15, 0),
            )
        },
        ahora=a_las(18, 0, dia=13),
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el 13/11/2026 a las 15:00"
    )

    assert mensajeria.mensajes == [
        (CONVERSACION, "No se puede registrar un turno en un horario ya pasado")
    ]


# El .feature no ejemplifica la respuesta del cliente al "¿Cuál es tu nombre y apellido?",
# pero el paso "esperando_nombre" existe para eso: el mensaje que sigue es el nombre.


def test_el_cliente_responde_el_nombre_y_se_le_pide_la_confirmacion():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {"Rita Pavone": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, nombre="Rita Pavone")},
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY,
            estado=EstadoConversacion.ESPERANDO_NOMBRE,
            borrador=PedidoDeTurno(fecha=date(2026, 11, 13), hora=time(15, 30)),
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="Rita Pavone")

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Está disponible. ¿Confirmás el turno del viernes 13/11/2026 a las 15:30 "
            "a nombre de Rita Pavone?",
        )
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.CONFIRMANDO_TURNO
    assert conversacion.borrador == PedidoDeTurno(
        fecha=date(2026, 11, 13), hora=time(15, 30), nombre="Rita Pavone"
    )


# Casos borde de la hora concreta: el horario no esta libre, no existe, o ya se dijo antes.


def test_un_horario_ocupado_se_responde_con_los_horarios_libres():
    """RF13: el horario pedido esta ocupado; se le ofrecen los que si estan libres."""
    pedir_turno, _, mensajeria = un_pedidor(
        {
            "quiero un turno para el 13/11/2026 a las 15:00": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                fecha=date(2026, 11, 13),
                hora=time(15, 0),
            )
        },
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el 13/11/2026 a las 15:00"
    )

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el viernes 13/11/2026:\n"
            "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - "
            "17:30 - 18:00 - 19:00 - 19:30",
        )
    ]


def test_un_horario_fuera_de_la_jornada_se_responde_con_los_horarios_libres():
    """Las 09:00 no son un horario posible de esa jornada: tampoco se confirma ese horario."""
    pedir_turno, _, mensajeria = un_pedidor(
        {
            "quiero un turno para el 13/11/2026 a las 09:00": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                fecha=date(2026, 11, 13),
                hora=time(9, 0),
            )
        },
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el 13/11/2026 a las 09:00"
    )

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el viernes 13/11/2026:\n"
            "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:30 - 16:00 - 16:30 - 17:00 - "
            "17:30 - 18:00 - 19:00 - 19:30",
        )
    ]


def test_la_hora_que_el_cliente_ya_dijo_se_conserva_al_desambiguar_el_dia():
    """El cliente dijo "el jueves a las 15:30" y hoy es jueves: al elegir hoy no repite la hora."""
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {"hoy": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, semana=ReferenciaDeSemana.HOY)},
        ahora=HOY_JUEVES,
        agenda=Agenda(jornadas=(JORNADA_DEL_FEATURE,)),
        ocupados=OCUPADOS_DEL_FEATURE,
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY_JUEVES,
            estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA,
            borrador=PedidoDeTurno(dia_semana=3, hora=time(15, 30)),
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="hoy")

    assert mensajeria.mensajes == [(CONVERSACION, "¿Cuál es tu nombre y apellido?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
    assert conversacion.borrador == PedidoDeTurno(fecha=date(2026, 11, 12), hora=time(15, 30))


# El telefono del cliente es la identidad con la que se registra el turno (hueco #41 de
# docs/pendientes.md): entra con el mensaje y queda guardado en el contexto.


def test_el_telefono_del_cliente_queda_en_el_contexto():
    pedir_turno, conversaciones, _ = un_pedidor(
        {"quiero sacar un turno": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO)}
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION,
        texto="quiero sacar un turno",
        telefono="+5493402666666",
    )

    assert conversaciones.conversaciones_guardadas[-1].telefono == "+5493402666666"


def test_un_mensaje_sin_telefono_no_borra_el_que_ya_estaba():
    pedir_turno, conversaciones, _ = un_pedidor(
        {"quiero sacar un turno": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO)},
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY,
            telefono="+5493402666666",
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="quiero sacar un turno")

    assert conversaciones.conversaciones_guardadas[-1].telefono == "+5493402666666"


def test_un_telefono_nuevo_reemplaza_al_anterior():
    """El telefono que trae el mensaje manda: es la identidad con la que se registra el turno."""
    pedir_turno, conversaciones, _ = un_pedidor(
        {"quiero sacar un turno": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO)},
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY,
            telefono="+5493402666666",
        ),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION,
        texto="quiero sacar un turno",
        telefono="+5495555555555",
    )

    assert conversaciones.conversaciones_guardadas[-1].telefono == "+5495555555555"


# Escenario: el cliente confirma fecha y hora del turno (confirmar-turno.feature).


def test_el_cliente_confirma_y_el_turno_queda_registrado():
    pedir_turno, conversaciones, mensajeria, calendario = un_confirmador(
        {"sí": Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)},
        borrador=PedidoDeTurno(
            fecha=date(2026, 11, 13), hora=time(15, 0), nombre="Rita Pavone"
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="sí", telefono="+5493402666666")

    assert mensajeria.mensajes == [(CONVERSACION, "Turno registrado. ¡Nos vemos!")]
    assert calendario.turnos_guardados == [
        Turno(
            nombre="Rita Pavone",
            telefono="+5493402666666",
            hora_inicio=a_las(15, 0),
            hora_fin=a_las(15, 30),
        )
    ]
    assert (
        conversaciones.conversaciones_guardadas[-1].estado
        is EstadoConversacion.ESPERANDO_INTENCION
    )


def test_si_el_horario_se_ocupo_mientras_el_cliente_pensaba_no_se_registra():
    """El horario se vuelve a validar al confirmar: no se registra y se ofrecen los que quedan."""
    pedir_turno, _, mensajeria, calendario = un_confirmador(
        {"sí": Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)},
        borrador=PedidoDeTurno(
            fecha=date(2026, 11, 13), hora=time(15, 30), nombre="Rita Pavone"
        ),
        ocupados=[un_turno(hora_inicio=a_las(15, 30), hora_fin=a_las(16, 0))],
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="sí", telefono="+5493402666666")

    assert calendario.turnos_guardados == []
    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el viernes 13/11/2026:\n"
            "10:00 - 10:30 - 11:00 - 11:30 - 14:00 - 14:30 - 15:00 - 16:00 - 16:30 - 17:00 - "
            "17:30 - 18:00 - 18:30 - 19:00 - 19:30",
        )
    ]


# Casos borde de la confirmacion: sin identidad, con el horario ya vencido y sin horario.


def test_sin_telefono_no_se_registra_ni_se_avisa():
    """Hueco #41: sin identidad verificable el turno no se registra y el aviso queda pendiente."""
    pedir_turno, _, mensajeria, calendario = un_confirmador(
        {"sí": Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)},
        borrador=PedidoDeTurno(
            fecha=date(2026, 11, 13), hora=time(15, 0), nombre="Rita Pavone"
        ),
        telefono=None,
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="sí")

    assert calendario.turnos_guardados == []
    assert mensajeria.mensajes == []


def test_un_horario_del_borrador_que_ya_paso_no_se_registra():
    """Si el cliente tarda y el horario quedo atras, no se registra y se le ofrecen los que quedan."""
    pedir_turno, _, mensajeria, calendario = un_confirmador(
        {"sí": Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)},
        ahora=a_las(16, 0, dia=13),
        borrador=PedidoDeTurno(
            fecha=date(2026, 11, 13), hora=time(15, 0), nombre="Rita Pavone"
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="sí", telefono="+5493402666666")

    assert calendario.turnos_guardados == []
    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el viernes 13/11/2026:\n"
            "16:00 - 16:30 - 17:00 - 17:30 - 18:00 - 18:30 - 19:00 - 19:30",
        )
    ]


def test_una_confirmacion_sin_horario_en_el_contexto_vuelve_a_preguntar():
    """El contexto llego a "confirmando_turno" sin fecha ni hora: se le vuelve a preguntar."""
    pedir_turno, conversaciones, mensajeria, calendario = un_confirmador(
        {"sí": Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)},
        borrador=PedidoDeTurno(nombre="Rita Pavone"),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="sí", telefono="+5493402666666")

    assert calendario.turnos_guardados == []
    assert mensajeria.mensajes == [(CONVERSACION, "¿Para qué día y hora querés el turno?")]
    assert (
        conversaciones.conversaciones_guardadas[-1].estado
        is EstadoConversacion.ESPERANDO_FECHA_HORA
    )


# Escenarios de la hora entre 1 y 11 (/features/conversacion/interpretar-horas.feature).
#
# RN13: el numero que escribio el cliente puede ser de la manana o de la tarde, y la jornada decide.
# Si una sola de las dos candidatas cae en las franjas, esa es la hora y el bot avisa cual eligio; si
# caen las dos, pregunta; si no cae ninguna, ofrece los horarios del dia.

JORNADA_SOLO_DE_LA_TARDE = una_jornada(
    franjas=(((14, 0), (20, 0)),), duracion_turno=30, dias_habiles=(0, 1, 2, 3, 4, 5)
)
JORNADA_SOLO_DE_LA_MANANA = una_jornada(
    franjas=(((8, 0), (12, 0)),), duracion_turno=30, dias_habiles=(0, 1, 2, 3, 4, 5)
)
JORNADA_CON_MANANA_Y_TARDE = una_jornada(
    franjas=(((8, 0), (12, 0)), ((14, 0), (20, 0))),
    duracion_turno=30,
    dias_habiles=(0, 1, 2, 3, 4, 5),
)
JORNADA_CON_MANANA_Y_TARDE_LARGA = una_jornada(
    franjas=(((8, 0), (12, 0)), ((16, 0), (21, 0))),
    duracion_turno=30,
    dias_habiles=(0, 1, 2, 3, 4, 5),
)

EL_VIERNES_13 = date(2026, 11, 13)


# Escenario: el cliente escribe la hora sin minutos y sin ambiguedad.


def test_una_hora_que_no_es_ambigua_pasa_a_preguntar_el_nombre():
    """Las 14:00 no se confunden con ninguna otra hora: el bot sigue el flujo normal."""
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el viernes a las 14": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=4, hora=time(14, 0)
            )
        },
        agenda=Agenda(jornadas=(JORNADA_CON_MANANA_Y_TARDE,)),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el viernes a las 14"
    )

    assert mensajeria.mensajes == [(CONVERSACION, "¿Cuál es tu nombre y apellido?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
    assert conversacion.borrador == PedidoDeTurno(fecha=EL_VIERNES_13, hora=time(14, 0))


# Escenario: el cliente escribe una hora entre 1 y 11 y la jornada es solo de la tarde.


def test_una_sola_candidata_en_la_jornada_avisa_cual_es_la_hora():
    """Las 7 son las 19:00: la manana no es parte de la jornada, asi que el bot avisa cual eligio."""
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el viernes a las 7": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=4, hora=time(7, 0)
            )
        },
        agenda=Agenda(jornadas=(JORNADA_SOLO_DE_LA_TARDE,)),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el viernes a las 7"
    )

    assert mensajeria.mensajes == [
        (CONVERSACION, "Las 7 son las 19:00 y no se trabaja a la mañana"),
        (CONVERSACION, "¿Cuál es tu nombre y apellido?"),
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
    assert conversacion.borrador == PedidoDeTurno(fecha=EL_VIERNES_13, hora=time(19, 0))


# Escenario: el cliente escribe una hora entre 1 y 11 y la jornada es solo de la manana.


def test_una_sola_candidata_de_la_manana_avisa_que_la_tarde_no_se_trabaja():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el viernes a las 8": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=4, hora=time(8, 0)
            )
        },
        agenda=Agenda(jornadas=(JORNADA_SOLO_DE_LA_MANANA,)),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el viernes a las 8"
    )

    assert mensajeria.mensajes == [
        (CONVERSACION, "Las 8 son las 08:00 y no se trabaja a la tarde"),
        (CONVERSACION, "¿Cuál es tu nombre y apellido?"),
    ]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
    assert conversacion.borrador == PedidoDeTurno(fecha=EL_VIERNES_13, hora=time(8, 0))


# Escenario: el cliente escribe una hora entre 1 y 11 y la jornada cubre manana y tarde.


def test_las_dos_candidatas_en_la_jornada_preguntan_cual():
    """Las 8 pueden ser las 08:00 o las 20:00: el bot no elige, pregunta."""
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el viernes a las 8": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=4, hora=time(8, 0)
            )
        },
        agenda=Agenda(jornadas=(JORNADA_CON_MANANA_Y_TARDE_LARGA,)),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el viernes a las 8"
    )

    assert mensajeria.mensajes == [(CONVERSACION, "¿A las 08:00 o a las 20:00?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA
    assert conversacion.borrador == PedidoDeTurno(fecha=EL_VIERNES_13)


# Escenario: el cliente desambigua la hora.


def test_el_cliente_que_desambigua_la_hora_pasa_a_preguntar_el_nombre():
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {"a las 20:00": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, hora=time(20, 0))},
        agenda=Agenda(jornadas=(JORNADA_CON_MANANA_Y_TARDE_LARGA,)),
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY,
            estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA,
            borrador=PedidoDeTurno(fecha=EL_VIERNES_13),
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="a las 20:00")

    assert mensajeria.mensajes == [(CONVERSACION, "¿Cuál es tu nombre y apellido?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
    assert conversacion.borrador == PedidoDeTurno(fecha=EL_VIERNES_13, hora=time(20, 0))


# Escenario: el cliente escribe una hora entre 1 y 11 y ninguna de las dos cae en la jornada.


def test_ninguna_candidata_en_la_jornada_ofrece_los_horarios_del_dia():
    """Las 3 no son ni las 03:00 ni las 15:00 de esa jornada: se le ofrecen los horarios del dia."""
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {
            "quiero un turno para el viernes a las 3": Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=4, hora=time(3, 0)
            )
        },
        agenda=Agenda(jornadas=(JORNADA_SOLO_DE_LA_MANANA,)),
    )

    pedir_turno.ejecutar(
        conversacion_id=CONVERSACION, texto="quiero un turno para el viernes a las 3"
    )

    assert mensajeria.mensajes == [
        (
            CONVERSACION,
            "Horarios disponibles para el viernes 13/11/2026:\n"
            "08:00 - 08:30 - 09:00 - 09:30 - 10:00 - 10:30 - 11:00 - 11:30",
        )
    ]
    assert (
        conversaciones.conversaciones_guardadas[-1].estado
        is EstadoConversacion.ESPERANDO_CONFIRMACION_HORARIO
    )


# TRIANGULATE: bordes que la especificacion no ejemplifica pero RN13 alcanza igual.


def test_la_hora_del_borrador_tambien_se_resuelve_contra_la_jornada():
    """El cliente dijo "el jueves a las 8" y hoy es jueves: al elegir hoy, la hora sigue siendo ambigua."""
    pedir_turno, conversaciones, mensajeria = un_pedidor(
        {"hoy": Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, semana=ReferenciaDeSemana.HOY)},
        ahora=HOY_JUEVES,
        agenda=Agenda(jornadas=(JORNADA_CON_MANANA_Y_TARDE_LARGA,)),
        conversacion=Conversacion(
            conversacion_id=CONVERSACION,
            actualizado_en=HOY_JUEVES,
            estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA,
            borrador=PedidoDeTurno(dia_semana=3, hora=time(8, 0)),
        ),
    )

    pedir_turno.ejecutar(conversacion_id=CONVERSACION, texto="hoy")

    assert mensajeria.mensajes == [(CONVERSACION, "¿A las 08:00 o a las 20:00?")]
    conversacion = conversaciones.conversaciones_guardadas[-1]
    assert conversacion.estado is EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA
    assert conversacion.borrador == PedidoDeTurno(fecha=date(2026, 11, 12))
