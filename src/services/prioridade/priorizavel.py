from abc import ABC, abstractmethod


class Priorizavel(ABC):
    """Contrato mínimo para uma estratégia de prioridade de atendimento."""

    @abstractmethod
    def calcular(self, triagem, paciente) -> int:
        """Retorna a pontuação desta estratégia."""
        raise NotImplementedError
