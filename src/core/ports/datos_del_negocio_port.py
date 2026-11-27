"""Puerto de los datos del negocio (RNF10, issue #42).

Declara *que* necesita el Core, no *como* se hace (docs/desarrollo/arquitectura.md, regla 3). Es un puerto
propio y angosto (interface segregation): la conversacion necesita los datos del negocio, no la
Agenda entera, asi que `AgendaPort` y sus casos de uso quedan como estan.

El adapter concreto (Google Sheets) se inyecta en main.py y sirve los dos puertos; hasta que
llegue, hay un adapter en memoria.
"""

from typing import Protocol

from core.domain.datos_del_negocio import DatosDelNegocio


class DatosDelNegocioPort(Protocol):
    """Contrato de acceso a los datos del negocio."""

    def obtener_datos_del_negocio(self) -> DatosDelNegocio:
        """Devuelve los datos del negocio configurados actualmente."""
