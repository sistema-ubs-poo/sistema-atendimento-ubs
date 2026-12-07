"""Agendamento: estado e regras próprias de uma consulta ou visita.

Não conhece repositórios nem services. Orquestração (conflitos, criação
de triagem, persistência) fica em `AgendamentoService`.

Decisões provisórias (revisáveis pelo grupo):
- `reagendar()` devolve o agendamento para SOLICITADO, exigindo nova
  confirmação.
- Cancelar um agendamento CONFIRMADO exige antecedência mínima de
  `PRAZO_CANCELAMENTO`. Um SOLICITADO pode ser cancelado a qualquer momento.
"""

from datetime import datetime, timedelta
from enum import Enum

from src.exceptions.agendamento_exception import AgendamentoException

PRAZO_CANCELAMENTO = timedelta(hours=24)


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


class Agendamento:
    """Consulta ou visita agendada entre um paciente e um profissional.

    O status só muda pelos métodos da classe. A triagem é composição
    (0..1): só pode ser vinculada a um agendamento confirmado.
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
        """SOLICITADO → CONFIRMADO."""
        self._transicionar(_S.CONFIRMADO, "confirmar")

    def concluir(self) -> None:
        """CONFIRMADO → CONCLUIDO."""
        self._transicionar(_S.CONCLUIDO, "concluir")

    def cancelar(self, motivo: str, agora: datetime | None = None) -> None:
        """SOLICITADO ou CONFIRMADO → CANCELADO.

        Exige motivo não vazio. Cancelar um CONFIRMADO fora do
        `PRAZO_CANCELAMENTO` lança AgendamentoException.
        """
        if not motivo or not str(motivo).strip():
            raise AgendamentoException("O cancelamento exige um motivo não vazio.")
        if self._status is _S.CONFIRMADO:
            agora = datetime.now() if agora is None else agora
            if self._data_hora - agora < PRAZO_CANCELAMENTO:
                raise AgendamentoException(
                    "Cancelamento fora do prazo: é preciso cancelar com "
                    f"pelo menos {PRAZO_CANCELAMENTO.total_seconds() // 3600:.0f} "
                    "horas de antecedência."
                )
        self._transicionar(_S.CANCELADO, "cancelar")
        self._motivo_cancelamento = str(motivo).strip()

    def reagendar(self, nova_data: datetime) -> None:
        """Troca a data/hora e volta o status para SOLICITADO."""
        if self._status not in (_S.SOLICITADO, _S.CONFIRMADO):
            raise AgendamentoException(
                "Não é possível reagendar um agendamento com status "
                f"{self._status.value}."
            )
        self._data_hora = self._validar_data_hora(nova_data)
        self._status = _S.SOLICITADO

    # ---------- composição: triagem ----------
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