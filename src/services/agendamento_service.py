"""Serviço de agendamentos: orquestra conflitos, triagem e transições."""

import itertools
from datetime import datetime
from typing import Callable

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento
from src.repositories.agendamento_repository import AgendamentoRepository


class AgendamentoService:
    """Coordena as operações de agendamento e as regras que dependem de
    mais de um objeto (conflito de horário, criação da triagem, persistência).

    Regras que pertencem só ao agendamento (transições, motivo, prazo)
    ficam em `Agendamento`.
    """

    def __init__(
        self,
        repositorio: AgendamentoRepository,
        triagem_factory: Callable | None = None,
    ) -> None:
        """Recebe o repositório e, opcionalmente, a fábrica de triagem."""
        if repositorio is None:
            raise ValueError("O repositório de agendamentos é obrigatório.")
        self._repositorio = repositorio
        self._triagem_factory = triagem_factory
        self._ids = itertools.count(1)

    def solicitar(
        self,
        paciente,
        data_hora: datetime,
        tipo_atendimento: str = "consulta",
        visita_domiciliar: bool = False,
        *,
        profissional=None,
        unidade=None,
    ) -> Agendamento:
        """Cria um agendamento SOLICITADO se não houver conflito de horário.

        Mantém a ordem de parâmetros usada por `Paciente.solicitar_agendamento`.
        Profissional e unidade são obrigatórios, mas essa chamada ainda não os
        fornece, então ela falha com mensagem explícita até a Issue correspondente.
        """
        if profissional is None:
            raise AgendamentoException(
                "É preciso informar o profissional para solicitar o agendamento."
            )
        if unidade is None:
            raise AgendamentoException(
                "É preciso informar a unidade para solicitar o agendamento."
            )
        self._verificar_conflito(profissional, data_hora, paciente)
        agendamento = Agendamento(
            next(self._ids), paciente, profissional, unidade,
            data_hora, tipo_atendimento, visita_domiciliar,
        )
        return self._repositorio.salvar(agendamento)

    def confirmar(self, agendamento: Agendamento) -> Agendamento:
        """Confirma o agendamento e salva a alteração."""
        agendamento.confirmar()
        return self._repositorio.salvar(agendamento)

    def concluir(self, agendamento: Agendamento) -> Agendamento:
        """Conclui o agendamento e salva a alteração."""
        agendamento.concluir()
        return self._repositorio.salvar(agendamento)

    def cancelar(
        self,
        agendamento: Agendamento,
        paciente=None,
        motivo: str | None = None,
        agora: datetime | None = None,
    ) -> Agendamento:
        """Cancela o agendamento.

        Mantém a ordem de parâmetros usada por `Paciente.cancelar_agendamento`:
        se `paciente` for informado, precisa ser o paciente do agendamento.
        Motivo e prazo são validados pelo modelo. Essa chamada ainda não
        fornece motivo, então ela falha com mensagem explícita.
        """
        if paciente is not None and paciente.id != agendamento.paciente.id:
            raise AgendamentoException(
                "Somente o paciente do agendamento pode cancelá-lo."
            )
        agendamento.cancelar(motivo, agora)
        return self._repositorio.salvar(agendamento)

    def reagendar(self, agendamento: Agendamento, nova_data: datetime) -> Agendamento:
        """Reagenda após checar conflito no novo horário, ignorando o próprio."""
        self._verificar_conflito(
            agendamento.profissional,
            nova_data,
            agendamento.paciente,
            ignorar_id=agendamento.id,
        )
        agendamento.reagendar(nova_data)
        return self._repositorio.salvar(agendamento)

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

    # ---------- interno ----------
    def _verificar_conflito(self, profissional, data_hora, paciente, ignorar_id=None):
        conflito = self._repositorio.conflito(
            profissional, data_hora, paciente, ignorar_id
        )
        if conflito == "profissional":
            raise AgendamentoException("horário já ocupado para este profissional")
        if conflito == "paciente":
            raise AgendamentoException("horário já ocupado para este paciente")