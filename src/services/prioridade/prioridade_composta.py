from collections.abc import Iterable

from src.services.prioridade.priorizavel import Priorizavel


class PrioridadeComposta(Priorizavel):
    """Combina estratégias somando suas pontuações."""

    def __init__(self, estrategias: Iterable[Priorizavel]):
        self._estrategias = tuple(estrategias)

    def calcular(self, triagem, paciente) -> int:
        return sum(
            estrategia.calcular(triagem, paciente)
            for estrategia in self._estrategias
        )
