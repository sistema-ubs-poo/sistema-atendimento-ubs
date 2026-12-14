
from abc import ABC, abstractmethod
from datetime import date


class DocumentoClinico(ABC):
    """
    Classe abstrata que representa um documento clínico.

    Reúne os atributos e comportamentos comuns aos documentos
    clínicos emitidos por profissionais de saúde.
    """

    def __init__(
        self,
        id: int,
        data_emissao: date,
        observacoes: str,
        profissional_emissor
    ):
        """
        Inicializa um documento clínico.

        Args:
            id: Identificador do documento.
            data_emissao: Data em que o documento foi emitido.
            observacoes: Observações adicionais do documento.
            profissional_emissor: Profissional responsável pela emissão.

        Raises:
            ValueError: Se os dados obrigatórios forem inválidos.
        """
        if id is None:
            raise ValueError("O ID do documento não pode ser None.")

        if not isinstance(data_emissao, date):
            raise ValueError("A data de emissão deve ser uma data válida.")

        if data_emissao > date.today():
            raise ValueError("A data de emissão não pode ser futura.")

        if observacoes is None:
            raise ValueError("As observações não podem ser None.")

        self._id = id
        self._data_emissao = data_emissao
        self._observacoes = observacoes
        self._profissional_emissor = profissional_emissor

    @property
    def id(self):
        """Retorna o identificador do documento."""
        return self._id

    @property
    def data_emissao(self):
        """Retorna a data de emissão do documento."""
        return self._data_emissao

    @property
    def observacoes(self):
        """Retorna as observações do documento."""
        return self._observacoes

    @property
    def profissional_emissor(self):
        """Retorna o profissional responsável pela emissão."""
        return self._profissional_emissor

    def validar_assinatura_profissional(self) -> bool:
        """
        Verifica se existe um profissional emissor ativo.

        Returns:
            bool: True se o profissional existir e estiver ativo.
        """
        return (
            self._profissional_emissor is not None
            and self._profissional_emissor.ativo
        )

    @abstractmethod
    def gerar_resumo(self) -> str:
        """
        Gera um resumo textual do documento clínico.

        Deve ser implementado pelas subclasses.
        """
        pass
