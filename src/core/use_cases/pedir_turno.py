"""Caso de uso PedirTurno.

Entrada del flujo de conversacion: interpreta el mensaje del cliente, avanza el contexto de la
charla y responde (RNF02 y RNF03 de docs/requirements.md).

Compone `InformarTurnos` en vez de reimplementar la disponibilidad: las reglas de turnos tienen una
sola fuente de verdad en el Core y el contexto de la conversacion no sabe de reglas
(docs/conversacion.md). Por eso una fecha marcada no laboral, fuera de jornada o ya pasada se
informan con el mensaje de su causa, sin que este caso de uso las evalue.

Los textos de las respuestas son contenido del negocio y viven aca, no en el adapter de mensajeria.

El saludo (`Saludar`) se atiende antes de este caso de uso: esta clase es la entrada del flujo de
turnos. Las demas intenciones todavia no tienen caso de uso y se ignoran hasta que llegue su
feature (mensaje-no-entendido, pedir-humano).
"""

from datetime import date, datetime, time, timedelta
from dataclasses import replace

from core.domain.conversacion import (
    Conversacion,
    EstadoConversacion,
    Intencion,
    PedidoDeTurno,
    ReferenciaDeSemana,
    TipoDeIntencion,
)
from core.domain.errors import DiaNoLaboralError, HorarioOcupadoError, TurnoEnElPasadoError
from core.domain.turno import Turno
from core.domain.turno_elegido import TurnoElegido
from core.ports.clock_port import ClockPort
from core.ports.conversacion_port import ConversacionPort
from core.ports.interpretador_port import InterpretadorDeMensajes
from core.ports.messaging_port import MessagingPort
from core.use_cases.informar_turnos import (
    DiaMarcadoNoLaboral,
    HorariosDisponibles,
    InformarTurnos,
    ResultadoDeFecha,
    ya_paso,
)
from core.use_cases.registrar_turno import MENSAJE_TURNO_EN_EL_PASADO, RegistrarTurno
from core.use_cases.saludar import Saludar

MENSAJE_SIN_FECHA_HORA = "¿Para qué día y hora querés el turno?"
MENSAJE_HOY_O_EL_QUE_VIENE = "¿Para hoy o el que viene?"
MENSAJE_NOMBRE = "¿Cuál es tu nombre y apellido?"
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
        registrar_turno: RegistrarTurno,
        saludar: Saludar,
    ) -> None:
        self._conversaciones = conversaciones
        self._interpretador = interpretador
        self._informar_turnos = informar_turnos
        self._mensajeria = mensajeria
        self._reloj = reloj
        self._registrar_turno = registrar_turno
        self._saludar = saludar

    def ejecutar(self, conversacion_id: int, texto: str, telefono: str | None = None) -> None:
        """Interpreta el texto, avanza el contexto de la conversacion y le responde al cliente.

        `telefono` es la identidad con la que se registra el turno y la que permite buscar los
        turnos del cliente: entra con el mensaje y queda en el contexto. Un mensaje sin telefono no
        borra el que ya estaba guardado (hueco #41 de docs/pendientes.md).
        """
        ahora = self._reloj.ahora()
        conversacion = self._conversaciones.obtener(conversacion_id) or Conversacion(
            conversacion_id=conversacion_id,
            actualizado_en=ahora,
        )
        if telefono is not None and telefono != conversacion.telefono:
            conversacion = replace(conversacion, telefono=telefono)

        intencion = self._interpretador.interpretar(texto, conversacion)

        if intencion.tipo is TipoDeIntencion.SALUDO:
            self._saludar.ejecutar(conversacion, ahora)
            return

        if intencion.tipo is TipoDeIntencion.CONFIRMAR_TURNO:
            self._confirmar(conversacion, ahora)
            return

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
                borrador=PedidoDeTurno(dia_semana=intencion.dia_semana, hora=intencion.hora),
            )
            return

        # La fecha y la hora pueden venir en este mensaje o estar ya elegidas en el borrador: cuando
        # el cliente responde el nombre, el borrador es el que sabe que dia y a que hora.
        fecha = self._fecha_de(intencion, ahora.date(), conversacion) or _fecha_del_borrador(
            conversacion
        )
        if fecha is None:
            self._avanzar(
                conversacion,
                [MENSAJE_SIN_FECHA_HORA],
                EstadoConversacion.ESPERANDO_FECHA_HORA,
                ahora,
            )
            return

        hora = intencion.hora or _hora_del_borrador(conversacion)
        if hora is not None:
            self._elegir_la_hora(conversacion, fecha, hora, intencion.nombre, ahora)
            return

        self._informar_la_fecha(conversacion, fecha, ahora)

    def _confirmar(self, conversacion: Conversacion, ahora: datetime) -> None:
        """El cliente confirmo el horario: se registra el turno y se le avisa.

        El horario se vuelve a resolver ahora en vez de confiar en el borrador: si se ocupo mientras
        el cliente pensaba, no se registra nada y se le ofrecen los horarios que quedan.
        """
        borrador = conversacion.borrador
        elegido = self._turno_elegido(borrador)

        if elegido is None:
            if borrador is not None and borrador.fecha is not None:
                self._informar_la_fecha(conversacion, borrador.fecha, ahora)
            else:
                self._avanzar(
                    conversacion,
                    [MENSAJE_SIN_FECHA_HORA],
                    EstadoConversacion.ESPERANDO_FECHA_HORA,
                    ahora,
                )
            return

        if conversacion.telefono is None:
            # Sin telefono no hay identidad con la que registrar el turno: el aviso al cliente queda
            # pendiente de su propia feature (hueco #41 de docs/pendientes.md).
            return

        turno = Turno(
            nombre=borrador.nombre or "",
            telefono=conversacion.telefono,
            hora_inicio=_a_datetime(elegido.fecha, elegido.hora_inicio, ahora),
            hora_fin=_a_datetime(elegido.fecha, elegido.hora_fin, ahora),
        )

        try:
            mensaje = self._registrar_turno.ejecutar(turno)
        except (DiaNoLaboralError, HorarioOcupadoError, TurnoEnElPasadoError) as error:
            # El error del dominio ya trae el texto que fija su regla (RN09, RN01 y RN03).
            self._avanzar(
                conversacion,
                [str(error)],
                EstadoConversacion.ESPERANDO_FECHA_HORA,
                ahora,
            )
            return

        self._avanzar(
            conversacion,
            [f"{mensaje}. ¡Nos vemos!"],
            EstadoConversacion.ESPERANDO_INTENCION,
            ahora,
        )

    def _turno_elegido(self, borrador: PedidoDeTurno | None) -> TurnoElegido | None:
        """El horario del borrador, si el contexto tiene todo lo que hace falta para registrarlo."""
        if borrador is None or borrador.fecha is None or borrador.hora is None:
            return None
        return self._informar_turnos.turno_elegido(borrador.fecha, borrador.hora)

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

    def _elegir_la_hora(
        self,
        conversacion: Conversacion,
        fecha: date,
        hora: time,
        nombre: str | None,
        ahora: datetime,
    ) -> None:
        """El cliente eligio un horario concreto: se valida contra la disponibilidad del dia."""
        resultados = self._informar_turnos.ejecutar([fecha])
        disponibles = next(
            (resultado for resultado in resultados if isinstance(resultado, HorariosDisponibles)),
            None,
        )

        if disponibles is None:
            # El dia entero esta marcado, fuera de jornada o ya paso: alcanza con su causa.
            self._avanzar(
                conversacion,
                [self._mensaje_de(resultado) for resultado in resultados],
                EstadoConversacion.ESPERANDO_FECHA_HORA,
                ahora,
            )
            return

        if ya_paso(fecha, hora, ahora):
            # RN03: es el mismo texto con el que RegistrarTurno rechaza el turno del pasado.
            self._avanzar(
                conversacion,
                [MENSAJE_TURNO_EN_EL_PASADO],
                EstadoConversacion.ESPERANDO_FECHA_HORA,
                ahora,
            )
            return

        if hora not in disponibles.horarios:
            # El horario pedido no esta entre los libres: se le ofrecen los que si (RF13 y RF14).
            self._avanzar(
                conversacion,
                [_horarios_disponibles(disponibles)],
                EstadoConversacion.ESPERANDO_FECHA_HORA,
                ahora,
            )
            return

        if nombre is None:
            self._avanzar(
                conversacion,
                [MENSAJE_NOMBRE],
                EstadoConversacion.ESPERANDO_NOMBRE,
                ahora,
                borrador=PedidoDeTurno(fecha=fecha, hora=hora),
            )
            return

        self._avanzar(
            conversacion,
            [_confirmacion(fecha, hora, nombre)],
            EstadoConversacion.CONFIRMANDO_TURNO,
            ahora,
            borrador=PedidoDeTurno(fecha=fecha, hora=hora, nombre=nombre),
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
                telefono=conversacion.telefono,
            )
        )


def _a_datetime(fecha: date, hora: time, ahora: datetime) -> datetime:
    """Fecha y hora con la zona del reloj: el Core no conoce el nombre de la zona (RN01)."""
    return datetime.combine(fecha, hora, tzinfo=ahora.tzinfo)


def _es_ambigua(intencion: Intencion, hoy: date) -> bool:
    """El dia de la semana que pidio el cliente cae hoy: hay dos jueves posibles."""
    return intencion.semana is None and intencion.dia_semana == hoy.weekday()


def _el_proximo_dia_de_la_semana(dia_semana: int, hoy: date) -> date:
    """El proximo dia de la semana pedido. Si cae hoy, el caso de uso ya pregunto antes."""
    return hoy + timedelta(days=(dia_semana - hoy.weekday()) % 7)


def _el_dia_de_la_semana_que_viene(dia_semana: int, hoy: date) -> date:
    """El mismo dia de la semana, pero de la semana que viene: nunca hoy."""
    return hoy + timedelta(days=(dia_semana - hoy.weekday()) % 7 or 7)


def _fecha_del_borrador(conversacion: Conversacion) -> date | None:
    """La fecha ya elegida, si la hay: el cliente puede estar respondiendo el nombre."""
    return conversacion.borrador.fecha if conversacion.borrador else None


def _hora_del_borrador(conversacion: Conversacion) -> time | None:
    """La hora ya elegida, si la hay."""
    return conversacion.borrador.hora if conversacion.borrador else None


def _dia_con_fecha(fecha: date) -> str:
    """Como nombra la especificacion un dia: "viernes 13/11/2026"."""
    return f"{DIAS_DE_SEMANA[fecha.weekday()]} {fecha:%d/%m/%Y}"


def _confirmacion(fecha: date, hora: time, nombre: str) -> str:
    """Pregunta de confirmacion del horario y el nombre que dicto el cliente."""
    return (
        f"Está disponible. ¿Confirmás el turno del {_dia_con_fecha(fecha)} "
        f"a las {hora:%H:%M} a nombre de {nombre}?"
    )


def _horarios_disponibles(resultado: HorariosDisponibles) -> str:
    """Mensaje de la especificacion: el dia con su nombre y los horarios separados por guiones."""
    horarios = " - ".join(hora.strftime("%H:%M") for hora in resultado.horarios)
    return f"Horarios disponibles para el {_dia_con_fecha(resultado.fecha)}:\n{horarios}"


def _dia_no_laboral(resultado: DiaMarcadoNoLaboral) -> str:
    """RN05: el motivo es opcional, y cuando esta se informa con el."""
    if resultado.motivo:
        return MENSAJE_DIA_NO_SE_TRABAJA_POR.format(resultado.motivo)
    return MENSAJE_DIA_NO_SE_TRABAJA
