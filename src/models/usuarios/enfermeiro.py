"""Módulo que define a classe concreta Enfermeiro da equipe clínica."""

import re
from typing import Any

from src.exceptions.autenticacao_exception import AutenticacaoException
from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento, StatusAgendamento
from src.models.clinica.triagem import Triagem
from src.models.usuarios.profissional_saude import ProfissionalSaude


class Enfermeiro(ProfissionalSaude):
    """Representa um enfermeiro da UBS, subclasse concreta de ProfissionalSaude."""

    # Formato aceito: COREN-UF 123456 ou 123456/UF (4 a 8 dígitos + sigla de 2 letras)
    PADRAO_COREN = re.compile(
        r"^(?:COREN[-\s]?[A-Z]{2}\s?\d{4,8}|\d{4,8}[-\s/]?[A-Z]{2})$"
    )

    def __init__(
        self,
        id: str,
        cpf: str,
        nome: str,
        telefone: str,
        coren: str,
        especialidade: str,
        turno_atendimento: str,
        senha: str | None = None,
        senha_hash: str | None = None,
        ativo: bool = True,
    ) -> None:
        """Inicializa um enfermeiro validando o COREN e os atributos de profissional de saúde."""
        coren_validado = self._validar_coren(coren)
        super().__init__(
            id=id,
            cpf=cpf,
            nome=nome,
            telefone=telefone,
            registro_conselho=coren_validado,
            especialidade=especialidade,
            turno_atendimento=turno_atendimento,
            senha=senha,
            senha_hash=senha_hash,
            ativo=ativo,
        )
        self._coren = coren_validado

    @classmethod
    def _validar_coren(cls, valor: str) -> str:
        """Valida se o COREN não é vazio e segue o padrão definido (ex.: COREN-CE 123456)."""
        if not valor or not str(valor).strip():
            raise ValueError("O COREN do enfermeiro não pode ser vazio.")
        coren_normalizado = str(valor).strip().upper()
        if not cls.PADRAO_COREN.match(coren_normalizado):
            raise ValueError(
                f"COREN inválido: '{valor}'. Utilize o formato 'COREN-UF 123456' ou '123456/UF'."
            )
        return coren_normalizado

    @property
    def coren(self) -> str:
        """Retorna o número de COREN validado do enfermeiro."""
        return self._coren

    @coren.setter
    def coren(self, valor: str) -> None:
        coren_validado = self._validar_coren(valor)
        self._coren = coren_validado
        self.registro_conselho = coren_validado

    def realizar_procedimento(self, agendamento: Any) -> str:
        """Realiza o procedimento de enfermagem / acolhimento associado ao agendamento."""
        agendamento_id = getattr(agendamento, "id", agendamento)
        return (
            f"Procedimento de enfermagem ({self.especialidade}) - "
            f"Acolhimento realizado pelo(a) Enf. {self.nome} "
            f"[{self.coren}] no agendamento {agendamento_id}."
        )

    def exibir_painel(self) -> str:
        """Retorna o painel de atendimento específico do enfermeiro."""
        return (
            f"=== PAINEL DO ENFERMEIRO ===\n"
            f"Profissional: Enf. {self.nome} | {self.coren}\n"
            f"Área: {self.especialidade} | Turno: {self.turno_atendimento}\n"
            f"Ações: Realizar acolhimento, registrar triagem, executar procedimento de enfermagem"
        )

    def registrar_triagem(
        self,
        agendamento: Any,
        pa: Any = None,
        temp: Any = None,
        saturacao: Any = None,
        sintomas: Any = None,
        classificacao_risco: Any = None,
        **kwargs: Any,
    ) -> Any:
        """Registra o acolhimento em um agendamento confirmado.

        Aceita os dados separadamente ou em um dicionário:
        `dados_triagem={"pa": ..., "temp": ..., "saturacao": ...,
        "sintomas": ..., "classificacao_risco": ...}`.
        """
        if not isinstance(self, Enfermeiro):
            raise AutenticacaoException(
                "Acesso não autorizado: somente enfermeiros registram triagem."
            )
        if not isinstance(agendamento, Agendamento):
            raise AgendamentoException("O agendamento informado é inválido.")
        if agendamento.status is not StatusAgendamento.CONFIRMADO:
            raise AgendamentoException(
                "A triagem só pode ser registrada em agendamento confirmado."
            )

        dados_triagem = kwargs.pop("dados_triagem", None)
        if dados_triagem is not None:
            if not isinstance(dados_triagem, dict):
                raise ValueError("Os dados da triagem devem ser um dicionário.")
            pa = dados_triagem.get("pa", dados_triagem.get("pressao_arterial", pa))
            temp = dados_triagem.get("temp", dados_triagem.get("temperatura", temp))
            saturacao = dados_triagem.get(
                "saturacao",
                dados_triagem.get("saturacao_o2", saturacao),
            )
            sintomas = dados_triagem.get("sintomas", dados_triagem.get("sintomas_relatados", sintomas))
            classificacao_risco = dados_triagem.get(
                "classificacao_risco",
                classificacao_risco,
            )

        pa = kwargs.pop("pressao_arterial", pa)
        temp = kwargs.pop("temperatura", temp)
        saturacao = kwargs.pop("saturacao_o2", saturacao)
        sintomas = kwargs.pop("sintomas_relatados", sintomas)
        classificacao_risco = kwargs.pop(
            "risco",
            kwargs.pop("classificacao", classificacao_risco),
        )
        if kwargs:
            campo = next(iter(kwargs))
            raise ValueError(f"Campo de triagem desconhecido: {campo}")

        triagem = Triagem(
            id=agendamento.id,
            agendamento=agendamento,
            pressao_arterial=pa,
            temperatura=temp,
            saturacao_o2=saturacao,
            sintomas_relatados=sintomas,
            classificacao_risco=classificacao_risco,
        )
        agendamento.iniciar_triagem(triagem)
        self.realizar_procedimento(agendamento)
        return triagem