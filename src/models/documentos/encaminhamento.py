
from .documento_clinico import DocumentoClinico


class Encaminhamento(DocumentoClinico):
    """
    Representa um encaminhamento clínico para outra especialidade.
    """

    def __init__(
        self,
        id: int,
        data_emissao,
        observacoes: str,
        profissional_emissor,
        especialidade_destino: str,
        grau_urgencia: str
    ):
        """
        Inicializa um encaminhamento.

        Args:
            especialidade_destino: Especialidade para a qual o paciente será encaminhado.
            grau_urgencia: Grau de urgência do encaminhamento.
        """
        super().__init__(
            id,
            data_emissao,
            observacoes,
            profissional_emissor
        )

        if not isinstance(especialidade_destino, str) or not especialidade_destino.strip():
            raise ValueError("A especialidade de destino não pode ser vazia.")

        if not isinstance(grau_urgencia, str) or not grau_urgencia.strip():
            raise ValueError("O grau de urgência não pode ser vazio.")

        self._especialidade_destino = especialidade_destino
        self._grau_urgencia = grau_urgencia
        self._contrarreferencia = None

    @property
    def especialidade_destino(self):
        """Retorna a especialidade de destino."""
        return self._especialidade_destino

    @property
    def grau_urgencia(self):
        """Retorna o grau de urgência do encaminhamento."""
        return self._grau_urgencia

    @property
    def contrarreferencia(self):
        """Retorna a contrarreferência registrada, se existir."""
        return self._contrarreferencia

    def registrar_contrarreferencia(self, laudo: str):
        """
        Registra a contrarreferência do encaminhamento.

        A contrarreferência só pode ser registrada uma vez.

        Args:
            laudo: Laudo ou retorno do profissional de destino.

        Raises:
            ValueError: Se o laudo for inválido ou já existir contrarreferência.
        """
        if not isinstance(laudo, str) or not laudo.strip():
            raise ValueError("O laudo não pode ser vazio.")

        if self._contrarreferencia is not None:
            raise ValueError("A contrarreferência já foi registrada.")

        self._contrarreferencia = laudo

    def gerar_resumo(self) -> str:
        """
        Gera um resumo textual do encaminhamento.

        Returns:
            str: Resumo com as informações principais.
        """
        status_contrarreferencia = (
            "Registrada"
            if self._contrarreferencia is not None
            else "Não registrada"
        )

        return (
            f"Encaminhamento #{self._id} | "
            f"Emissão: {self._data_emissao} | "
            f"Especialidade: {self._especialidade_destino} | "
            f"Urgência: {self._grau_urgencia} | "
            f"Contrarreferência: {status_contrarreferencia}"
        )
