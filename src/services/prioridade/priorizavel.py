"""Contrato abstrato das estratégias de prioridade."""

from abc import ABC, abstractmethod


# Pesos do protocolo simplificado de Manchester.
RISCO_VERMELHO = 100
RISCO_LARANJA = 80
RISCO_AMARELO = 60
RISCO_VERDE = 40
RISCO_AZUL = 20

# Bônus aplicados a condições que exigem atendimento diferenciado.
IDADE_IDOSO = 60
BONUS_IDOSO = 10
BONUS_MOBILIDADE_REDUZIDA = 10

PESO_RISCO_VEREMELHO = RISCO_VERMELHO
PESO_RISCO_LARANJA = RISCO_LARANJA
PESO_RISCO_AMARELO = RISCO_AMARELO
PESO_RISCO_VERDE = RISCO_VERDE
PESO_RISCO_AZUL = RISCO_AZUL

PESOS_RISCO = {
    "VERMELHO": RISCO_VERMELHO,
    "LARANJA": RISCO_LARANJA,
    "AMARELO": RISCO_AMARELO,
    "VERDE": RISCO_VERDE,
    "AZUL": RISCO_AZUL,
}


class Priorizavel(ABC):
    """Contrato pequeno para cálculo de pontos de prioridade."""

    @abstractmethod
    def calcular(self, triagem, paciente) -> int:
        """Retorna os pontos desta estratégia para a triagem e o paciente."""
