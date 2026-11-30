"""Exceções relacionadas à autenticação, cadastro e controle de acesso."""

from src.exceptions.sru_exception import SRUException


class AutenticacaoException(SRUException):
    """Exceção lançada em falhas de autenticação, permissão ou cadastro de usuário."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)