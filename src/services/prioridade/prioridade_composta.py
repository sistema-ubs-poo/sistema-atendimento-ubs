"""Combina várias estratégias de prioridade por soma."""

from src.services.prioridade.prioridade_idoso import PrioridadeIdoso
from src.services.prioridade.prioridade_mobilidade_reduzida import (
    PrioridadeMobilidadeReduzida,
)
from src.services.prioridade.prioridade_por_risco import PrioridadePorRisco
from src.services.prioridade.priorizavel import Priorizavel


class PrioridadeComposta(Priorizavel):
    """Soma os pontos calculados pelas estratégias configuradas."""

    def __init__(self, estrategias=None, *outras) -> None:
        if outras:
            if estrategias is None:
                estrategias = []
            elif isinstance(estrategias, Priorizavel):
                estrategias = [estrategias]
            elif not isinstance(estrategias, (list, tuple)):
                estrategias = list(estrategias)
            estrategias = list(estrategias) + list(outras)
        elif isinstance(estrategias, Priorizavel):
            estrategias = [estrategias]
        elif estrategias is None:
            estrategias = [
                PrioridadePorRisco(),
                PrioridadeIdoso(),
                PrioridadeMobilidadeReduzida(),
            ]
        elif not isinstance(estrategias, (list, tuple)):
            estrategias = list(estrategias)

        for estrategia in estrategias:
            if not isinstance(estrategia, Priorizavel):
                raise TypeError("Toda estratégia deve implementar Priorizavel.")
        self._estrategias = tuple(estrategias)

    @property
    def estrategias(self) -> tuple[Priorizavel, ...]:
        return self._estrategias

    def calcular(self, triagem, paciente) -> int:
        return sum(
            estrategia.calcular(triagem, paciente)
            for estrategia in self._estrategias
        )
