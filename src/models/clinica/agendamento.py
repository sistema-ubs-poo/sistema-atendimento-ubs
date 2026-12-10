"""Agendamento: estado e regras próprias de uma consulta ou visita.

Não conhece repositórios, services nem as classes concretas dos
observadores. Depende apenas de `NotificavelMixin` (e, por ele, de
`Notificavel`). Regras que cruzam objetos (conflito, prazo de cancelamento,
visita domiciliar, existência de paciente e profissional) ficam em
`AgendamentoService`.
"""

from datetime import datetime
from enum import Enum

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.mixins.notificavel_mixin import NotificavelMixin


class StatusAgendamento(Enum):
    """Estados possíveis de um agendamento."""

    SOLICITADO = "SOLICITADO"
    CONFIRMADO = "CONFIRMADO"
    CONCLUIDO = "CONCLUIDO"
    CANCELADO = "CANCELADO"


_S = StatusAgendamento

# Transições permitidas por confirmar/concluir/cancelar.
# CONCLUIDO e CANCELADO são estados finais (conjuntos vazios).
_TRANSICOES: dict[StatusAgendamento, frozenset[StatusAgendamento]] = {
    _S.SOLICITADO: frozenset({_S.CONFIRMADO, _S.CANCELADO}),
    _S.CONFIRMADO: frozenset({_S.CONCLUIDO, _S.CANCELADO}),
    _S.CONCLUIDO: frozenset(),
    _S.CANCELADO: frozenset(),
}


class Agendamento(NotificavelMixin):
    """Consulta ou visita agendada entre um paciente e um profissional.

    O status só muda pelos métodos da classe. A triagem é composição
    (0..1): só pode ser vinculada a um agendamento confirmado. Os
    observadores são notificados em confirmar, concluir, cancelar e reagendar.
    """

    def __init__(
        self,
        id,
        paciente,
        profissional,
        unidade,
        data_hora: datetime,
        tipo_atendimento: str,
        visita_domiciliar: bool = False,
    ) -> None:
        """Cria um agendamento no status SOLICITADO."""
        super().__init__()
        self._id = id
        self._paciente = paciente
        self._profissional = profissional
        self._unidade = unidade
        self._data_hora = self._validar_data_hora(data_hora)
        self._tipo_atendimento = self._validar_texto(
            tipo_atendimento, "O tipo de atendimento"
        )
        self._visita_domiciliar = self._validar_booleano(visita_domiciliar)
        self._status = _S.SOLICITADO
        self._motivo_cancelamento: str | None = None
        self._triagem = None

    # ---------- propriedades (somente leitura) ----------
    @property
    def id(self):
        """Identificador do agendamento."""
        return self._id

    @property
    def paciente(self):
        """Paciente do agendamento."""
        return self._paciente

    @property
    def profissional(self):
        """Profissional de saúde responsável."""
        return self._profissional

    @property
    def unidade(self):
        """Unidade de saúde onde ocorre o atendimento."""
        return self._unidade

    @property
    def data_hora(self) -> datetime:
        """Data e hora do atendimento."""
        return self._data_hora

    @property
    def tipo_atendimento(self) -> str:
        """Tipo do atendimento (ex.: consulta)."""
        return self._tipo_atendimento

    @property
    def visita_domiciliar(self) -> bool:
        """True se o atendimento é em domicílio."""
        return self._visita_domiciliar

    @property
    def status(self) -> StatusAgendamento:
        """Status atual, alterado somente pelos métodos da classe."""
        return self._status

    @property
    def motivo_cancelamento(self) -> str | None:
        """Motivo informado no cancelamento (None se não cancelado)."""
        return self._motivo_cancelamento

    @property
    def triagem(self):
        """Triagem vinculada (None até ser anexada)."""
        return self._triagem

    # ---------- transições de status ----------
    def confirmar(self) -> None:
        """SOLICITADO → CONFIRMADO. Notifica os observadores."""
        self._transicionar(_S.CONFIRMADO, "confirmar")
        self.notificar(
            f"Seu agendamento {self._id} foi confirmado para "
            f"{self._formatar_data(self._data_hora)}."
        )

    def concluir(self) -> None:
        """CONFIRMADO → CONCLUIDO. Notifica os observadores."""
        self._transicionar(_S.CONCLUIDO, "concluir")
        self.notificar(
            f"Seu agendamento {self._id} de "
            f"{self._formatar_data(self._data_hora)} foi concluído."
        )

    def cancelar(self, motivo: str) -> None:
        """SOLICITADO ou CONFIRMADO → CANCELADO. Exige motivo não vazio.

        Notifica os observadores. O prazo mínimo de cancelamento é
        verificado pelo service.
        """
        if not motivo or not str(motivo).strip():
            raise AgendamentoException("O cancelamento exige um motivo não vazio.")
        self._transicionar(_S.CANCELADO, "cancelar")
        self._motivo_cancelamento = str(motivo).strip()
        self.notificar(
            f"Seu agendamento {self._id} de "
            f"{self._formatar_data(self._data_hora)} foi cancelado. "
            f"Motivo: {self._motivo_cancelamento}."
        )

    def reagendar(self, nova_data: datetime) -> None:
        """Troca a data/hora e volta o status para SOLICITADO.

        Notifica os observadores. O conflito no novo horário é verificado
        pelo service.
        """
        if self._status not in (_S.SOLICITADO, _S.CONFIRMADO):
            raise AgendamentoException(
                "Não é possível reagendar um agendamento com status "
                f"{self._status.value}."
            )
        self._data_hora = self._validar_data_hora(nova_data)
        self._status = _S.SOLICITADO
        self.notificar(
            f"Seu agendamento {self._id} foi reagendado para "
            f"{self._formatar_data(self._data_hora)}. "
            "Aguarde a nova confirmação."
        )

    # ---------- composição: triagem ----------
    def iniciar_triagem(self, triagem=None, **dados) -> object:
        """Cria ou vincula a triagem no agendamento confirmado.

        Quando os dados clínicos são informados, a Triagem é criada aqui
        para preservar o controle da composição no próprio Agendamento.
        """
        if triagem is None:
            from src.models.clinica.triagem import Triagem

            triagem = Triagem(
                id=dados.pop("id", self._id),
                agendamento=self,
                **dados,
            )
        return triagem if self.anexar_triagem(triagem) is None else triagem

    def anexar_triagem(self, triagem) -> None:
        """Vincula a triagem criada pelo service. Exige CONFIRMADO e
        ausência de triagem anterior.
        """
        if self._status is not _S.CONFIRMADO:
            raise AgendamentoException(
                "A triagem só pode ser vinculada a agendamento confirmado."
            )
        if self._triagem is not None:
            raise AgendamentoException("Este agendamento já possui triagem.")
        if triagem is None:
            raise ValueError("Informe a triagem a ser vinculada.")
        self._triagem = triagem

    # ---------- internos ----------
    def _transicionar(self, novo: StatusAgendamento, acao: str) -> None:
        if novo not in _TRANSICOES[self._status]:
            raise AgendamentoException(
                f"Transição inválida: não é possível {acao} um agendamento "
                f"com status {self._status.value}."
            )
        self._status = novo

    @staticmethod
    def _formatar_data(valor: datetime) -> str:
        return valor.strftime("%d/%m/%Y às %H:%M")

    @staticmethod
    def _validar_data_hora(valor) -> datetime:
        if not isinstance(valor, datetime):
            raise ValueError("A data/hora do agendamento deve ser um datetime.")
        return valor

    @staticmethod
    def _validar_texto(valor, rotulo: str) -> str:
        if not valor or not str(valor).strip():
            raise ValueError(f"{rotulo} não pode ser vazio.")
        return str(valor).strip()

    @staticmethod
    def _validar_booleano(valor) -> bool:
        if not isinstance(valor, bool):
            raise ValueError("visita_domiciliar deve ser True ou False.")
        return valor