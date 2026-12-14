
from ..models.documentos.receita_medica import ReceitaMedica
from ..models.documentos.solicitacao_exame import SolicitacaoExame
from ..models.documentos.encaminhamento import Encaminhamento


class DocumentoClinicoFactory:
    """
    Fábrica responsável pela criação de documentos clínicos.

    Centraliza a instanciação dos diferentes tipos de documentos,
    evitando que outras classes precisem conhecer suas implementações.
    """

    @staticmethod
    def criar_documento(tipo: str, **dados):
        """
        Cria um documento clínico de acordo com o tipo informado.

        Args:
            tipo: Tipo do documento a ser criado.
            **dados: Dados necessários para inicializar o documento.

        Returns:
            DocumentoClinico: Instância do documento criado.

        Raises:
            ValueError: Se o tipo informado não for reconhecido.
            TypeError: Se os dados fornecidos forem incompatíveis
                       com o construtor do documento.
        """

        tipos_documentos = {
            "receita": ReceitaMedica,
            "solicitacao_exame": SolicitacaoExame,
            "encaminhamento": Encaminhamento,
        }

        if not isinstance(tipo, str):
            raise ValueError("O tipo do documento deve ser um texto.")

        tipo_normalizado = tipo.strip().lower()

        classe_documento = tipos_documentos.get(tipo_normalizado)

        if classe_documento is None:
            tipos_validos = ", ".join(tipos_documentos.keys())

            raise ValueError(
                f"Tipo de documento desconhecido: '{tipo}'. "
                f"Tipos disponíveis: {tipos_validos}."
            )

        return classe_documento(**dados)
