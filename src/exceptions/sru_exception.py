"""Exceção base do Sistema de Regulação e Atendimento de UBS (SRU)."""


class SRUException(Exception):
    """Classe base para todas as exceções de domínio da aplicação SRU."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem