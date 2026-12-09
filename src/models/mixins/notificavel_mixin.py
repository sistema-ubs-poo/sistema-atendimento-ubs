"""Padrão Observer: contrato `Notificavel` e mixin `NotificavelMixin`.

Ordem de resolução de métodos (MRO), documentada para evitar ambiguidade:
- `Agendamento` → `NotificavelMixin` → `object`.
  O mixin não herda de `Usuario` e só cria `_observadores` em `__init__`.
- `Paciente` → `Usuario` → `Notificavel` → `ABC` → `object`.
- `Atendente` → `Usuario` → `Notificavel` → `ABC` → `object`.
  `Usuario` não define `receber_notificacao`, então não há conflito de métodos.
"""

from abc import ABC, abstractmethod


class Notificavel(ABC):
    """Contrato mínimo de quem pode receber notificações (princípio ISP)."""

    @abstractmethod
    def receber_notificacao(self, mensagem: str) -> None:
        """Recebe uma mensagem do objeto observado."""


class NotificavelMixin:
    """Dá a um objeto a capacidade de notificar observadores.

    Depende só do contrato `Notificavel`, nunca de classes concretas.
    A classe que usa o mixin deve chamar `super().__init__()`.
    """

    def __init__(self, *args, **kwargs) -> None:
        """Inicializa a lista de observadores e repassa os demais argumentos."""
        super().__init__(*args, **kwargs)
        self._observadores: list[Notificavel] = []

    def adicionar_observador(self, observador: Notificavel) -> None:
        """Cadastra um observador. Não duplica o mesmo objeto."""
        if not isinstance(observador, Notificavel):
            raise TypeError("O observador deve implementar Notificavel.")
        if not any(o is observador for o in self._observadores):
            self._observadores.append(observador)

    def remover_observador(self, observador) -> bool:
        """Descadastra um observador. Devolve True se ele estava cadastrado."""
        for i, o in enumerate(self._observadores):
            if o is observador:
                del self._observadores[i]
                return True
        return False

    def notificar(self, mensagem: str) -> None:
        """Envia a mensagem a todos os observadores cadastrados."""
        for observador in list(self._observadores):
            observador.receber_notificacao(mensagem)