"""Exceções do fluxo de agendamento (conflitos, transições e prazos)."""

from src.exceptions.sru_exception import SRUException


class AgendamentoException(SRUException):
    """Falha de regra de negócio em agendamentos.

    Usada para conflito de horário, transição de status inválida e
    cancelamento fora do prazo. A mensagem explica o motivo.
    """

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)