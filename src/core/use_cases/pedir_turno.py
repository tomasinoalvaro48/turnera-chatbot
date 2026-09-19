"""Caso de uso PedirTurno.

Entrada del flujo de conversacion: interpreta el mensaje del cliente, avanza el contexto de la
charla y responde (RNF02 y RNF03 de docs/requirements.md).

Compone `InformarTurnos` en vez de reimplementar la disponibilidad: las reglas de turnos tienen una
sola fuente de verdad en el Core y el contexto de la conversacion no sabe de reglas
(docs/conversacion.md). Por eso una fecha marcada no laboral, fuera de jornada o ya pasada se
informan con el mensaje de su causa, sin que este caso de uso las evalue.

Los textos de las respuestas son contenido del negocio y viven aca, no en el adapter de mensajeria.

Todavia no hay caso de uso para las otras intenciones: se ignoran hasta que llegue su feature
(mensaje-no-entendido, pedir-humano).
"""

from datetime import date, datetime, timedelta

from core.domain.conversacion import (
    Conversacion,
    EstadoConversacion,
    Intencion,
    PedidoDeTurno,
    ReferenciaDeSemana,
    TipoDeIntencion,
)
from core.ports.clock_port import ClockPort
from core.ports.conversacion_port import ConversacionPort
from core.ports.interpretador_port import InterpretadorDeMensajes
from core.ports.messaging_port import MessagingPort
from core.use_cases.informar_turnos import (
    DiaMarcadoNoLaboral,
    HorariosDisponibles,
    InformarTurnos,
    ResultadoDeFecha,
)

MENSAJE_SIN_FECHA_HORA = "¿Para qué día y hora querés el turno?"
MENSAJE_HOY_O_EL_QUE_VIENE = "¿Para hoy o el que viene?"
MENSAJE_DIA_NO_SE_TRABAJA = "Ese día no se trabaja"
MENSAJE_DIA_NO_SE_TRABAJA_POR = "Ese día no se trabaja por {}"

DIAS_DE_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


class PedirTurno:
    """Atiende un mensaje del cliente dentro del flujo de pedir un turno."""

    def __init__(
        self,
        conversaciones: ConversacionPort,
        interpretador: InterpretadorDeMensajes,
        informar_turnos: InformarTurnos,
        mensajeria: MessagingPort,
        reloj: ClockPort,
    ) -> None:
        self._conversaciones = conversaciones
        self._interpretador = interpretador
        self._informar_turnos = informar_turnos
        self._mensajeria = mensajeria
        self._reloj = reloj

    def ejecutar(self, conversacion_id: int, texto: str) -> None:
        """Interpreta el texto, avanza el contexto de la conversacion y le responde al cliente."""
        ahora = self._reloj.ahora()
        conversacion = self._conversaciones.obtener(conversacion_id) or Conversacion(
            conversacion_id=conversacion_id,
            actualizado_en=ahora,
        )
        intencion = self._interpretador.interpretar(texto, conversacion)

        if intencion.tipo is not TipoDeIntencion.PEDIR_TURNO:
            return

        if _es_ambigua(intencion, ahora.date()):
            # El dia de la semana que pidio el cliente cae hoy, asi que "el jueves" puede ser hoy o
            # el de la semana que viene: el sistema no elige, pregunta (y guarda el dia pendiente).
            self._avanzar(
                conversacion,
                [MENSAJE_HOY_O_EL_QUE_VIENE],
                EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA,
                ahora,
                borrador=PedidoDeTurno(dia_semana=intencion.dia_semana),
            )
            return

        fecha = self._fecha_de(intencion, ahora.date(), conversacion)
        if fecha is None:
            self._avanzar(
                conversacion,
                [MENSAJE_SIN_FECHA_HORA],
                EstadoConversacion.ESPERANDO_FECHA_HORA,
                ahora,
            )
            return

        self._informar_la_fecha(conversacion, fecha, ahora)

    def _informar_la_fecha(self, conversacion: Conversacion, fecha: date, ahora: datetime) -> None:
        """Responde con lo que InformarTurnos sabe de esa fecha y deja el contexto donde va."""
        resultados = self._informar_turnos.ejecutar([fecha])
        pide_confirmar = any(isinstance(resultado, HorariosDisponibles) for resultado in resultados)

        self._avanzar(
            conversacion,
            [self._mensaje_de(resultado) for resultado in resultados],
            (
                EstadoConversacion.ESPERANDO_CONFIRMACION_HORARIO
                if pide_confirmar
                else EstadoConversacion.ESPERANDO_FECHA_HORA
            ),
            ahora,
            borrador=PedidoDeTurno(fecha=fecha) if pide_confirmar else None,
        )

    def _fecha_de(self, intencion: Intencion, hoy: date, conversacion: Conversacion) -> date | None:
        """Resuelve la referencia del cliente: el anio y el dia salen del reloj del negocio."""
        if intencion.fecha is not None:
            return intencion.fecha
        if intencion.dia_y_mes is not None:
            dia, mes = intencion.dia_y_mes
            return date(hoy.year, mes, dia)
        if intencion.semana is ReferenciaDeSemana.HOY:
            return hoy
        if intencion.semana is ReferenciaDeSemana.LA_QUE_VIENE:
            pendiente = conversacion.borrador.dia_semana if conversacion.borrador else None
            # Sin dia pendiente no hay nada que desambiguar: se le vuelve a preguntar la fecha.
            return None if pendiente is None else _el_dia_de_la_semana_que_viene(pendiente, hoy)
        if intencion.dia_semana is not None:
            return _el_proximo_dia_de_la_semana(intencion.dia_semana, hoy)
        return None

    def _mensaje_de(self, resultado: ResultadoDeFecha) -> str:
        """Traduce el resultado del Core al texto que ve el cliente."""
        if isinstance(resultado, HorariosDisponibles):
            return _horarios_disponibles(resultado)
        if isinstance(resultado, DiaMarcadoNoLaboral):
            return _dia_no_laboral(resultado)
        return resultado.mensaje

    def _avanzar(
        self,
        conversacion: Conversacion,
        mensajes: list[str],
        estado: EstadoConversacion,
        ahora: datetime,
        borrador: PedidoDeTurno | None = None,
    ) -> None:
        """Responde y guarda el contexto nuevo (la entidad es inmutable)."""
        for mensaje in mensajes:
            self._mensajeria.enviar_mensaje(conversacion.conversacion_id, mensaje)

        self._conversaciones.guardar(
            Conversacion(
                conversacion_id=conversacion.conversacion_id,
                actualizado_en=ahora,
                estado=estado,
                borrador=borrador,
            )
        )


def _es_ambigua(intencion: Intencion, hoy: date) -> bool:
    """El dia de la semana que pidio el cliente cae hoy: hay dos jueves posibles."""
    return intencion.semana is None and intencion.dia_semana == hoy.weekday()


def _el_proximo_dia_de_la_semana(dia_semana: int, hoy: date) -> date:
    """El proximo dia de la semana pedido. Si cae hoy, el caso de uso ya pregunto antes."""
    return hoy + timedelta(days=(dia_semana - hoy.weekday()) % 7)


def _el_dia_de_la_semana_que_viene(dia_semana: int, hoy: date) -> date:
    """El mismo dia de la semana, pero de la semana que viene: nunca hoy."""
    return hoy + timedelta(days=(dia_semana - hoy.weekday()) % 7 or 7)


def _horarios_disponibles(resultado: HorariosDisponibles) -> str:
    """Mensaje de la especificacion: el dia con su nombre y los horarios separados por guiones."""
    dia = DIAS_DE_SEMANA[resultado.fecha.weekday()]
    horarios = " - ".join(hora.strftime("%H:%M") for hora in resultado.horarios)
    return f"Horarios disponibles para el {dia} {resultado.fecha:%d/%m/%Y}:\n{horarios}"


def _dia_no_laboral(resultado: DiaMarcadoNoLaboral) -> str:
    """RN05: el motivo es opcional, y cuando esta se informa con el."""
    if resultado.motivo:
        return MENSAJE_DIA_NO_SE_TRABAJA_POR.format(resultado.motivo)
    return MENSAJE_DIA_NO_SE_TRABAJA
