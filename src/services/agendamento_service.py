"""Serviço de agendamentos: aplica as regras de agendamento.

Recebe os repositórios por parâmetro e não conhece a interface de terminal.
As regras que dependem de mais de um objeto (existência de paciente e
profissional, conflito de horário, prazo de cancelamento, visita domiciliar)
ficam aqui. Regras só do agendamento ficam em `Agendamento`.
"""

import itertools
from datetime import datetime, timedelta
from typing import Callable

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento, StatusAgendamento
from src.models.usuarios.paciente import Paciente
from src.models.usuarios.profissional_saude import ProfissionalSaude
from src.repositories.agendamento_repository import AgendamentoRepository

# Antecedência mínima para cancelar um agendamento ainda não concluído.
CANCELAMENTO_ANTECEDENCIA_MINIMA = timedelta(hours=2)

_S = StatusAgendamento


class AgendamentoService:
    """Coordena as operações de agendamento e a notificação dos pacientes.

    Ao solicitar, o paciente cadastrado é registrado como observador do
    agendamento. Assim ele recebe a mensagem em cada mudança de estado.
    """

    def __init__(
        self,
        repositorio: AgendamentoRepository,
        usuario_repositorio,
        triagem_factory: Callable | None = None,
    ) -> None:
        """Recebe os repositórios de agendamentos e de usuários, e a fábrica
        de triagem (opcional).
        """
        if repositorio is None or usuario_repositorio is None:
            raise ValueError("Os repositórios de agendamento e de usuário são obrigatórios.")
        self._repositorio = repositorio
        self._usuarios = usuario_repositorio
        self._triagem_factory = triagem_factory
        self._ids = itertools.count(1)

    def solicitar(
        self,
        paciente,
        profissional,
        unidade,
        data_hora: datetime,
        tipo_atendimento: str = "consulta",
        visita_domiciliar: bool = False,
    ) -> Agendamento:
        """Cria um agendamento SOLICITADO após validar as regras."""
        paciente_cadastrado = self._buscar_paciente(paciente)
        profissional_cadastrado = self._buscar_profissional(profissional)
        agendamento = Agendamento(
            next(self._ids), paciente_cadastrado, profissional_cadastrado,
            unidade, data_hora, tipo_atendimento, visita_domiciliar,
        )
        if visita_domiciliar and not paciente_cadastrado.mobilidade_reduzida:
            raise AgendamentoException(
                "Visita domiciliar só é permitida para paciente com mobilidade reduzida."
            )
        self._verificar_conflito(profissional_cadastrado, data_hora, paciente_cadastrado)
        agendamento.adicionar_observador(paciente_cadastrado)
        return self._repositorio.salvar(agendamento)

    def confirmar(self, id) -> Agendamento:
        """Confirma o agendamento e notifica o paciente."""
        agendamento = self._buscar_agendamento(id)
        agendamento.confirmar()
        return self._repositorio.salvar(agendamento)

    def concluir(self, id) -> Agendamento:
        """Conclui o agendamento e salva a alteração."""
        agendamento = self._buscar_agendamento(id)
        agendamento.concluir()
        return self._repositorio.salvar(agendamento)

    def cancelar(self, id, motivo: str, agora: datetime | None = None) -> Agendamento:
        """Cancela o agendamento respeitando a antecedência mínima e notifica o paciente.

        `agora` existe para testes. Por padrão usa o horário atual.
        """
        agendamento = self._buscar_agendamento(id)
        agora = datetime.now() if agora is None else agora
        ainda_cancelavel = agendamento.status in (_S.SOLICITADO, _S.CONFIRMADO)
        if ainda_cancelavel and agendamento.data_hora - agora < CANCELAMENTO_ANTECEDENCIA_MINIMA:
            horas = int(CANCELAMENTO_ANTECEDENCIA_MINIMA.total_seconds() // 3600)
            raise AgendamentoException(
                "Cancelamento fora do prazo: é preciso cancelar com pelo menos "
                f"{horas} horas de antecedência."
            )
        agendamento.cancelar(motivo)
        return self._repositorio.salvar(agendamento)

    def reagendar(self, id, nova_data: datetime) -> Agendamento:
        """Reagenda após checar conflito no novo horário e notifica o paciente.

        O próprio agendamento é ignorado na checagem de conflito.
        """
        agendamento = self._buscar_agendamento(id)
        self._verificar_conflito(
            agendamento.profissional,
            nova_data,
            agendamento.paciente,
            ignorar_id=agendamento.id,
        )
        agendamento.reagendar(nova_data)
        return self._repositorio.salvar(agendamento)

    def listar_do_paciente(self, cpf: str) -> list[Agendamento]:
        """Lista os agendamentos do paciente identificado pelo CPF."""
        paciente = self._usuarios.buscar_por_cpf(cpf)
        if not isinstance(paciente, Paciente):
            raise AgendamentoException("Paciente não encontrado para o CPF informado.")
        return self._repositorio.listar_por_paciente(paciente)

    def iniciar_triagem(self, agendamento: Agendamento):
        """Cria a triagem pela fábrica configurada e a vincula ao agendamento."""
        if self._triagem_factory is None:
            raise AgendamentoException(
                "Nenhuma fábrica de triagem configurada para este serviço."
            )
        triagem = self._triagem_factory(agendamento)
        agendamento.anexar_triagem(triagem)
        self._repositorio.salvar(agendamento)
        return triagem

    # ---------- internos ----------
    def _buscar_agendamento(self, id) -> Agendamento:
        agendamento = self._repositorio.buscar_por_id(id)
        if agendamento is None:
            raise AgendamentoException(f"Agendamento {id} não encontrado.")
        return agendamento

    def _buscar_paciente(self, paciente):
        cadastrado = self._usuarios.buscar_por_id(getattr(paciente, "id", None))
        if not isinstance(cadastrado, Paciente):
            raise AgendamentoException("Paciente não encontrado.")
        return cadastrado

    def _buscar_profissional(self, profissional):
        cadastrado = self._usuarios.buscar_por_id(getattr(profissional, "id", None))
        if not isinstance(cadastrado, ProfissionalSaude):
            raise AgendamentoException("Profissional não encontrado.")
        return cadastrado

    def _verificar_conflito(self, profissional, data_hora, paciente, ignorar_id=None):
        conflito = self._repositorio.conflito(
            profissional, data_hora, paciente, ignorar_id
        )
        if conflito == "profissional":
            raise AgendamentoException("horário já ocupado para este profissional")
        if conflito == "paciente":
            raise AgendamentoException("horário já ocupado para este paciente")