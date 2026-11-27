"""Puerto de interpretacion del texto del cliente.

Declara *que* necesita el Core (RNF02), no *como* se hace (docs/desarrollo/arquitectura.md, regla 3). El
adapter de reglas y, mas adelante, el adapter del LLM implementan este mismo contrato, asi que el
Core no cambia cuando cambia el interprete (docs/implementacion/conversacion.md).

El interprete solo propone: devuelve la intencion que cree leer, nunca decide disponibilidad, nunca
escribe en Calendar y nunca avanza el estado de la conversacion.
"""

from typing import Protocol

from core.domain.conversacion import Conversacion, Intencion


class InterpretadorDeMensajes(Protocol):
    """Contrato de traduccion de texto libre a intencion."""

    def interpretar(self, texto: str, conversacion: Conversacion) -> Intencion:
        """Devuelve la intencion candidata del texto, en el contexto actual de la charla."""
