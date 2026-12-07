"""Módulo que define a classe concreta Medico da equipe clínica."""

import re
from typing import Any

from src.models.usuarios.profissional_saude import ProfissionalSaude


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

    def emitir_receita(self, prontuario: Any, medicamentos: list[Any], **kwargs: Any) -> Any:
        """Emite uma receita médica vinculada ao prontuário (implementação na Issue 8)."""
        raise NotImplementedError("Emissão de receita médica será implementada na Issue 8.")

    def solicitar_exame(self, prontuario: Any, tipo_exame: str, **kwargs: Any) -> Any:
        """Gera uma solicitação de exame clínico (implementação na Issue 8)."""
        raise NotImplementedError("Solicitação de exame será implementada na Issue 8.")

    def encaminhar_especialista(
        self, prontuario: Any, especialidade_destino: str, **kwargs: Any
    ) -> Any:
        """Gera um encaminhamento para especialista (implementação na Issue 8)."""
        raise NotImplementedError("Encaminhamento para especialista será implementada na Issue 8.")