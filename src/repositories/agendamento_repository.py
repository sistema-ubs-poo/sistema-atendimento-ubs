"""Repositório de agendamentos: armazenamento e consultas (sem regra de negócio)."""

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

    def conflito(
        self,
        profissional,
        data_hora: datetime,
        paciente=None,
        ignorar_id=None,
    ) -> str | None:
        """Indica o tipo de conflito de horário.

        Devolve "profissional", "paciente" ou None. Consideram-se apenas
        agendamentos ativos (não cancelados), e `ignorar_id` permite
        excluir o próprio agendamento em um reagendamento.
        """
        for a in self._itens.values():
            if a.id == ignorar_id:
                continue
            if a.status is StatusAgendamento.CANCELADO or a.data_hora != data_hora:
                continue
            if a.profissional.id == profissional.id:
                return "profissional"
            if paciente is not None and a.paciente.id == paciente.id:
                return "paciente"
        return None

    def existe_conflito(
        self,
        profissional,
        data_hora: datetime,
        paciente=None,
        ignorar_id=None,
    ) -> bool:
        """True se `conflito` encontrar qualquer tipo de conflito."""
        return self.conflito(profissional, data_hora, paciente, ignorar_id) is not None