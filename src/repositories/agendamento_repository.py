"""Repositório de agendamentos, com as consultas pedidas na Issue 3."""

from datetime import datetime

from src.models.clinica.agendamento import StatusAgendamento
from src.repositories.base_repository import BaseRepository


class AgendamentoRepository(BaseRepository):
    """Guarda agendamentos em memória, implementando todo o contrato base."""

    def __init__(self) -> None:
        """Cria o repositório vazio."""
        self._itens: dict = {}

    # ---------- contrato de BaseRepository ----------
    def salvar(self, entidade):
        """Cria ou atualiza o agendamento pelo id."""
        self._itens[entidade.id] = entidade
        return entidade

    def buscar_por_id(self, id):
        """Devolve o agendamento ou None."""
        return self._itens.get(id)

    def listar(self):
        """Devolve todos os agendamentos."""
        return list(self._itens.values())

    def remover(self, id) -> bool:
        """Remove pelo id. Devolve True se existia."""
        return self._itens.pop(id, None) is not None

    # ---------- consultas ----------
    def listar_por_paciente(self, paciente) -> list:
        """Agendamentos do paciente, comparando pelo id."""
        return [a for a in self._itens.values() if a.paciente.id == paciente.id]

    def listar_por_profissional(self, profissional) -> list:
        """Agendamentos do profissional, comparando pelo id."""
        return [
            a for a in self._itens.values()
            if a.profissional.id == profissional.id
        ]

    def listar_por_status(self, status: StatusAgendamento) -> list:
        """Agendamentos com o status informado."""
        return [a for a in self._itens.values() if a.status is status]

    def existe_conflito(
        self, profissional, data_hora: datetime, paciente=None
    ) -> bool:
        """True se há agendamento ativo no mesmo horário para o profissional
        ou, se `paciente` for informado, para o paciente.
        Agendamentos cancelados não geram conflito.
        """
        for a in self._itens.values():
            if a.status is StatusAgendamento.CANCELADO or a.data_hora != data_hora:
                continue
            if a.profissional.id == profissional.id:
                return True
            if paciente is not None and a.paciente.id == paciente.id:
                return True
        return False