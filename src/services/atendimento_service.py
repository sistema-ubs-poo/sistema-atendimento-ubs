"""Coordena a chegada, a triagem, a fila e o atendimento clínico."""

from datetime import date, datetime

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import StatusAgendamento
from src.models.usuarios.profissional_saude import ProfissionalSaude
from src.services.prioridade.priorizavel import Priorizavel


class AtendimentoService:
    """Orquestra o fluxo dos agendamentos confirmados até sua conclusão."""

    def __init__(self, repositorio, estrategia_prioridade: Priorizavel) -> None:
        if repositorio is None:
            raise ValueError("O repositório de agendamentos é obrigatório.")
        if not isinstance(estrategia_prioridade, Priorizavel):
            raise TypeError("A estratégia deve implementar Priorizavel.")
        self._repositorio = repositorio
        self._estrategia_prioridade = estrategia_prioridade
        self._chegadas: dict[object, datetime] = {}
        self._prioridades: dict[object, int] = {}

    def registrar_chegada(self, agendamento_id):
        """Registra a chegada de um paciente com agendamento confirmado."""
        agendamento = self._buscar_agendamento(agendamento_id)
        if agendamento.status is not StatusAgendamento.CONFIRMADO:
            raise AgendamentoException(
                "A chegada só pode ser registrada para agendamento confirmado."
            )
        self._chegadas.setdefault(agendamento_id, datetime.now())
        return agendamento

    def realizar_triagem(self, agendamento_id, enfermeiro: ProfissionalSaude, dados):
        """Registra a triagem e calcula a prioridade do paciente."""
        agendamento = self._buscar_agendamento(agendamento_id)
        self._validar_profissional(enfermeiro)
        self._exigir_chegada(agendamento_id)
        if agendamento.status is not StatusAgendamento.CONFIRMADO:
            raise AgendamentoException(
                "A triagem só pode ser realizada em agendamento confirmado."
            )
        if not isinstance(dados, dict):
            raise TypeError("Os dados da triagem devem ser informados em um dicionário.")

        triagem = enfermeiro.registrar_triagem(
            agendamento, dados_triagem=dados
        )
        prioridade = triagem.calcular_prioridade(
            self._estrategia_prioridade, agendamento.paciente
        )
        self._prioridades[agendamento_id] = prioridade
        self._repositorio.salvar(agendamento)
        return triagem

    def gerar_fila_do_dia(self, unidade, data: date) -> list:
        """Lista agendamentos chegados e triados, por prioridade decrescente."""
        if not isinstance(data, date):
            raise TypeError("A data do atendimento deve ser uma data.")
        dia = (
            data.date()
            if isinstance(data, datetime)
            else data
        )
        unidade_id = getattr(unidade, "id", None)
        fila = []
        for agendamento in self._repositorio.listar():
            if agendamento.id not in self._chegadas:
                continue
            if agendamento.status is not StatusAgendamento.CONFIRMADO:
                continue
            if agendamento.triagem is None:
                continue
            if getattr(agendamento.unidade, "id", None) != unidade_id:
                continue
            if agendamento.data_hora.date() != dia:
                continue
            fila.append(agendamento)

        return sorted(
            fila,
            key=lambda agendamento: (
                -self._prioridades[agendamento.id],
                self._chegadas[agendamento.id],
            ),
        )

    def atender(self, agendamento_id, profissional: ProfissionalSaude):
        """Executa o procedimento profissional e conclui o agendamento."""
        agendamento = self._buscar_agendamento(agendamento_id)
        self._validar_profissional(profissional)
        if agendamento.status is not StatusAgendamento.CONFIRMADO:
            raise AgendamentoException(
                "Não é possível atender o agendamento "
                f"{agendamento_id} com status {agendamento.status.value}; "
                "somente agendamentos confirmados podem ser atendidos."
            )
        hoje = datetime.now().date()
        if agendamento.data_hora.date() != hoje:
            raise AgendamentoException(
                f"O agendamento {agendamento_id} está marcado para "
                f"{agendamento.data_hora.date().strftime('%d/%m/%Y')}; "
                f"o atendimento só pode ser realizado em {hoje.strftime('%d/%m/%Y')}."
            )
        self._exigir_chegada(agendamento_id)
        if agendamento.triagem is None:
            raise AgendamentoException(
                "O agendamento precisa de triagem antes do atendimento."
            )

        resultado = profissional.realizar_procedimento(agendamento)
        agendamento.concluir()
        self._repositorio.salvar(agendamento)
        self._chegadas.pop(agendamento_id, None)
        self._prioridades.pop(agendamento_id, None)
        return resultado

    def _buscar_agendamento(self, agendamento_id):
        agendamento = self._repositorio.buscar_por_id(agendamento_id)
        if agendamento is None:
            raise AgendamentoException(
                f"Agendamento {agendamento_id} não encontrado."
            )
        return agendamento

    def _exigir_chegada(self, agendamento_id) -> None:
        if agendamento_id not in self._chegadas:
            raise AgendamentoException(
                "A chegada do paciente deve ser registrada antes desta operação."
            )

    @staticmethod
    def _validar_profissional(profissional: ProfissionalSaude) -> None:
        if not isinstance(profissional, ProfissionalSaude):
            raise TypeError("O profissional deve implementar ProfissionalSaude.")