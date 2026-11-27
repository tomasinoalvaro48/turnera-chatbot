"""Caso de uso PedirTurno.

Entrada del flujo de conversacion: interpreta el mensaje del cliente, avanza el contexto de la
charla y responde (RNF02 y RNF03 de docs/negocio/requerimientos.md).

Compone `InformarTurnos` en vez de reimplementar la disponibilidad: las reglas de turnos tienen una
sola fuente de verdad en el Core y el contexto de la conversacion no sabe de reglas
(docs/implementacion/conversacion.md). Por eso una fecha marcada no laboral, fuera de jornada o ya pasada se
informan con el mensaje de su causa, sin que este caso de uso las evalue.

Los textos de las respuestas son contenido del negocio y viven aca, no en el adapter de mensajeria.

El saludo (`Saludar`) y la consulta de disponibilidad (`ConsultarDisponibilidad`) se atienden antes
de este caso de uso: esta clase es la entrada de la conversacion. Las demas intenciones todavia no
tienen caso de uso y se ignoran (mensaje-no-entendido, pedir-humano).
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
from core.use_cases.consultar_disponibilidad import ConsultarDisponibilidad
from core.use_cases.informar_turnos import (
    HorariosDisponibles,
    InformarTurnos,
    dia_con_fecha,
    mensaje_de,
    ya_paso,
)
from core.use_cases.registrar_turno import MENSAJE_TURNO_EN_EL_PASADO, RegistrarTurno
from core.use_cases.saludar import Saludar

MENSAJE_SIN_FECHA_HORA = "¿Para qué día y hora querés el turno?"
MENSAJE_HOY_O_EL_QUE_VIENE = "¿Para hoy o el que viene?"
MENSAJE_NOMBRE = "¿Cuál es tu nombre y apellido?"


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
        consultar_disponibilidad: ConsultarDisponibilidad,
    ) -> None:
        self._conversaciones = conversaciones
        self._interpretador = interpretador
        self._informar_turnos = informar_turnos
        self._mensajeria = mensajeria
        self._reloj = reloj
        self._registrar_turno = registrar_turno
        self._saludar = saludar
        self._consultar_disponibilidad = consultar_disponibilidad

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

        if intencion.tipo is TipoDeIntencion.CONSULTAR_DISPONIBILIDAD:
            self._consultar_disponibilidad.ejecutar(conversacion, intencion.fechas, ahora)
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
            self._resolver_la_hora(conversacion, fecha, hora, intencion.nombre, ahora)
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
            [mensaje_de(resultado) for resultado in resultados],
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
                [mensaje_de(resultado) for resultado in resultados],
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
                [mensaje_de(disponibles)],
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

    def _resolver_la_hora(
        self,
        conversacion: Conversacion,
        fecha: date,
        hora: time,
        nombre: str | None,
        ahora: datetime,
    ) -> None:
        """RN13: la jornada decide si el numero que escribio el cliente es de la manana o de la tarde.

        Si una sola de las dos candidatas cae en las franjas, esa es la hora y el bot avisa cual
        eligio; si caen las dos, pregunta; si no cae ninguna, ofrece los horarios del dia. Un horario
        ocupado no cambia la resolucion: la candidata sigue siendo de la jornada y `_elegir_la_hora`
        avisa despues que ese horario no esta libre (RF13 y RF14).
        """
        candidatas = self._candidatas_en_la_jornada(fecha, hora)

        if len(candidatas) == 2:
            # El bot no elige por el cliente: pregunta, y guarda la fecha para la respuesta.
            self._avanzar(
                conversacion,
                [_pregunta_de_la_hora(candidatas)],
                EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA,
                ahora,
                borrador=PedidoDeTurno(fecha=fecha),
            )
            return

        if not candidatas:
            self._informar_la_fecha(conversacion, fecha, ahora)
            return

        elegida = candidatas[0]
        if _es_un_numero_ambiguo(hora):
            # El numero podia ser de la manana o de la tarde: el bot avisa cual de las dos tomo,
            # aunque la jornada haya resuelto la misma hora que el cliente escribio.
            self._mensajeria.enviar_mensaje(
                conversacion.conversacion_id, _aviso_de_la_hora(hora, elegida)
            )
        self._elegir_la_hora(conversacion, fecha, elegida, nombre, ahora)

    def _candidatas_en_la_jornada(self, fecha: date, hora: time) -> tuple[time, ...]:
        """Las horas que el cliente pudo haber querido decir con ese numero (RN13).

        Fuera de 1 a 11 no hay ambiguedad: la hora es la que escribio. Dentro del rango, las
        candidatas son el numero y el numero mas doce, y quedan solo las que caen en la jornada.
        """
        if not _es_un_numero_ambiguo(hora):
            return (hora,)
        return tuple(
            candidata
            for candidata in (hora, _la_de_la_tarde(hora))
            if self._informar_turnos.es_de_la_jornada(fecha, candidata)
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


def _confirmacion(fecha: date, hora: time, nombre: str) -> str:
    """Pregunta de confirmacion del horario y el nombre que dicto el cliente."""
    return (
        f"Está disponible. ¿Confirmás el turno del {dia_con_fecha(fecha)} "
        f"a las {hora:%H:%M} a nombre de {nombre}?"
    )


def _es_un_numero_ambiguo(hora: time) -> bool:
    """RN13: un numero entre 1 y 11 puede ser de la manana o de la tarde."""
    return 1 <= hora.hour <= 11


def _la_de_la_tarde(hora: time) -> time:
    """La otra candidata de un numero entre 1 y 11: la misma hora, doce horas despues."""
    return time(hora.hour + 12, hora.minute)


def _pregunta_de_la_hora(candidatas: tuple[time, ...]) -> str:
    """La pregunta de RN13: el bot no elige por el cliente, le pregunta cual de las dos quiso."""
    primera, segunda = candidatas
    return f"¿A las {primera:%H:%M} o a las {segunda:%H:%M}?"


def _aviso_de_la_hora(escrita: time, elegida: time) -> str:
    """RN13: avisa cual de las dos candidatas se tomo, nombrando el turno que no se trabaja.

    El numero se nombra como lo escribio el cliente ("Las 7") y la hora elegida va en formato de 24
    horas (RN12).
    """
    no_se_trabaja = "mañana" if elegida.hour >= 12 else "tarde"
    return f"Las {escrita.hour} son las {elegida:%H:%M} y no se trabaja a la {no_se_trabaja}"
