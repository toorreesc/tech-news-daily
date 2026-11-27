from typing import Protocol

from ..models import OutgoingMessage


class Notifier(Protocol):
    """Contrato mínimo: cualquier canal sabe enviar un mensaje saliente."""

    def send(self, mensaje: OutgoingMessage) -> None: ...
