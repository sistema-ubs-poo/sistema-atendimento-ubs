
from enum import Enum

from .documento_clinico import DocumentoClinico


class StatusAprovacao(Enum):
    """Representa os possíveis estados de aprovação de um exame."""

    PENDENTE = "pendente"
    AUTORIZADO = "autorizado"
    NEGADO = "negado"


class SolicitacaoExame(DocumentoClinico):
    """
    Representa uma solicitação de exame clínico.
    """

    def __init__(
        self,
        id: int,
        data_emissao,
        observacoes: str,
        profissional_emissor,
        tipo_exame: str,
        justificativa_clinica: str
    ):
        """
        Inicializa uma solicitação de exame.

        Args:
            tipo_exame: Tipo de exame solicitado.
            justificativa_clinica: Motivo clínico da solicitação.
        """
        super().__init__(
            id,
            data_emissao,
            observacoes,
            profissional_emissor
        )

        if not isinstance(tipo_exame, str) or not tipo_exame.strip():
            raise ValueError("O tipo de exame não pode ser vazio.")

        if not isinstance(justificativa_clinica, str) or not justificativa_clinica.strip():
            raise ValueError("A justificativa clínica não pode ser vazia.")

        self._tipo_exame = tipo_exame
        self._justificativa_clinica = justificativa_clinica
        self._status_aprovacao = StatusAprovacao.PENDENTE
        self._resultado = None

    @property
    def tipo_exame(self):
        """Retorna o tipo de exame solicitado."""
        return self._tipo_exame

    @property
    def justificativa_clinica(self):
        """Retorna a justificativa clínica da solicitação."""
        return self._justificativa_clinica

    @property
    def status_aprovacao(self):
        """Retorna o status atual de aprovação."""
        return self._status_aprovacao

    @property
    def resultado(self):
        """Retorna o resultado registrado, se disponível."""
        return self._resultado

    def autorizar_exame(self):
        """
        Autoriza a solicitação de exame.

        Só permite a transição do estado pendente para autorizado.

        Raises:
            ValueError: Se a solicitação não estiver pendente.
        """
        if self._status_aprovacao != StatusAprovacao.PENDENTE:
            raise ValueError("A solicitação não está pendente.")

        self._status_aprovacao = StatusAprovacao.AUTORIZADO

    def negar_exame(self):
        """
        Nega a solicitação de exame.

        Só permite a transição do estado pendente para negado.

        Raises:
            ValueError: Se a solicitação não estiver pendente.
        """
        if self._status_aprovacao != StatusAprovacao.PENDENTE:
            raise ValueError("A solicitação não está pendente.")

        self._status_aprovacao = StatusAprovacao.NEGADO

    def registrar_resultado(self, resultado: str):
        """
        Registra o resultado do exame.

        O registro só é permitido quando o exame estiver autorizado.

        Args:
            resultado: Resultado textual do exame.

        Raises:
            ValueError: Se o exame não estiver autorizado ou o resultado for inválido.
        """
        if self._status_aprovacao != StatusAprovacao.AUTORIZADO:
            raise ValueError("O exame precisa estar autorizado para registrar resultado.")

        if not isinstance(resultado, str) or not resultado.strip():
            raise ValueError("O resultado não pode ser vazio.")

        if self._resultado is not None:
            raise ValueError("O resultado já foi registrado.")

        self._resultado = resultado

    def gerar_resumo(self) -> str:
        """
        Gera um resumo textual da solicitação de exame.

        Returns:
            str: Resumo com os dados principais da solicitação.
        """
        return (
            f"Solicitação de Exame #{self._id} | "
            f"Emissão: {self._data_emissao} | "
            f"Exame: {self._tipo_exame} | "
            f"Justificativa: {self._justificativa_clinica} | "
            f"Status: {self._status_aprovacao.value}"
        )
