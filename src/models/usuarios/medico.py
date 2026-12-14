"""Módulo que define a classe concreta Medico da equipe clínica."""

import re
from typing import Any
from datetime import date

from src.models.usuarios.profissional_saude import ProfissionalSaude
from src.exceptions.autenticacao_exception import AutenticacaoException
from src.models.clinica.prontuario import Prontuario
from src.services.documento_factory import DocumentoClinicoFactory


class Medico(ProfissionalSaude):
    """Representa um médico da UBS, subclasse concreta de ProfissionalSaude."""

    # Formato aceito: CRM-UF 12345 ou 12345/UF (4 a 7 dígitos + sigla de 2 letras)
    PADRAO_CRM = re.compile(r"^(?:CRM[-\s]?[A-Z]{2}\s?\d{4,7}|\d{4,7}[-\s/]?[A-Z]{2})$")

    def __init__(
        self,
        id: str,
        cpf: str,
        nome: str,
        telefone: str,
        crm: str,
        especialidade: str,
        turno_atendimento: str,
        senha: str | None = None,
        senha_hash: str | None = None,
        ativo: bool = True,
    ) -> None:
        """Inicializa um médico validando o CRM e os atributos de profissional de saúde."""
        crm_validado = self._validar_crm(crm)
        super().__init__(
            id=id,
            cpf=cpf,
            nome=nome,
            telefone=telefone,
            registro_conselho=crm_validado,
            especialidade=especialidade,
            turno_atendimento=turno_atendimento,
            senha=senha,
            senha_hash=senha_hash,
            ativo=ativo,
        )
        self._crm = crm_validado

    @classmethod
    def _validar_crm(cls, valor: str) -> str:
        """Valida se o CRM não é vazio e segue o padrão definido (ex.: CRM-CE 12345)."""
        if not valor or not str(valor).strip():
            raise ValueError("O CRM do médico não pode ser vazio.")
        crm_normalizado = str(valor).strip().upper()
        if not cls.PADRAO_CRM.match(crm_normalizado):
            raise ValueError(
                f"CRM inválido: '{valor}'. Utilize o formato 'CRM-UF 12345' ou '12345/UF'."
            )
        return crm_normalizado

    @property
    def crm(self) -> str:
        """Retorna o número de CRM validado do médico."""
        return self._crm

    @crm.setter
    def crm(self, valor: str) -> None:
        crm_validado = self._validar_crm(valor)
        self._crm = crm_validado
        self.registro_conselho = crm_validado

    def realizar_procedimento(self, agendamento: Any) -> str:
        """Realiza a consulta médica associada ao agendamento."""
        agendamento_id = getattr(agendamento, "id", agendamento)
        return (
            f"Consulta médica ({self.especialidade}) realizada pelo(a) Dr(a). "
            f"{self.nome} [{self.crm}] no agendamento {agendamento_id}."
        )

    def exibir_painel(self) -> str:
        """Retorna o painel de atendimento específico do médico."""
        return (
            f"=== PAINEL DO MÉDICO ===\n"
            f"Profissional: Dr(a). {self.nome} | {self.crm}\n"
            f"Especialidade: {self.especialidade} | Turno: {self.turno_atendimento}\n"
            f"Ações: Realizar consulta, emitir receita, solicitar exame, encaminhar especialista"
        )

    def _validar_emissao(self, prontuario: Prontuario) -> None:
        """Valida as condições necessárias para emitir um documento."""
        if not self.ativo:
            raise AutenticacaoException(
                "Acesso não autorizado: médico inativo não pode emitir documentos."
            )

        if not isinstance(prontuario, Prontuario):
            raise TypeError("É necessário informar um prontuário válido.")

    @staticmethod
    def _proximo_id_documento(prontuario: Prontuario) -> int:
        """Gera um ID com base nos documentos existentes."""
        ids = [
            documento.id
            for documento in prontuario.documentos
            if isinstance(documento.id, int)
            and not isinstance(documento.id, bool)
        ]

        return max(ids, default=0) + 1

    def _criar_e_registrar_documento(
        self,
        prontuario: Prontuario,
        tipo: str,
        **dados: Any,
    ) -> Any:
        """Cria um documento pela fábrica e adiciona ao prontuário."""
        self._validar_emissao(prontuario)

        dados_comuns = {
            "id": dados.pop("id", self._proximo_id_documento(prontuario)),
            "data_emissao": dados.pop("data_emissao", date.today()),
            "observacoes": dados.pop("observacoes", ""),
            "profissional_emissor": self,
        }

        documento = DocumentoClinicoFactory.criar_documento(
            tipo,
            **dados_comuns,
            **dados,
        )

        prontuario.adicionar_documento(documento)

        return documento

    def emitir_receita(
        self,
        prontuario: Any,
        medicamentos: list[Any],
        **kwargs: Any,
    ) -> Any:
        """Emite uma receita médica e adiciona ao prontuário."""
        return self._criar_e_registrar_documento(
            prontuario,
            "receita",
            medicamentos_prescritos=medicamentos,
            **kwargs,
        )

    def solicitar_exame(
        self,
        prontuario: Any,
        tipo_exame: str,
        **kwargs: Any,
    ) -> Any:
        """Emite uma solicitação de exame e adiciona ao prontuário."""
        return self._criar_e_registrar_documento(
            prontuario,
            "solicitacao_exame",
            tipo_exame=tipo_exame,
            **kwargs,
        )

    def encaminhar_especialista(
        self,
        prontuario: Any,
        especialidade_destino: str,
        **kwargs: Any,
    ) -> Any:
        """Emite um encaminhamento e adiciona ao prontuário."""
        return self._criar_e_registrar_documento(
            prontuario,
            "encaminhamento",
            especialidade_destino=especialidade_destino,
            **kwargs,
        )