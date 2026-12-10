"""Estratégia de prioridade para mobilidade reduzida."""

from src.services.prioridade.priorizavel import (
    BONUS_MOBILIDADE_REDUZIDA,
    Priorizavel,
)

BONUS_MOBILIDADE = BONUS_MOBILIDADE_REDUZIDA


class PrioridadeMobilidadeReduzida(Priorizavel):
    """Adiciona bônus quando o paciente tem mobilidade reduzida."""

    def calcular(self, triagem, paciente) -> int:
        if paciente is None:
            return 0
        mobilidade = getattr(paciente, "mobilidade_reduzida", None)
        if callable(mobilidade):
            mobilidade = mobilidade()
        if mobilidade is None:
            mobilidade = getattr(paciente, "_mobilidade_reduzida", False)
        return BONUS_MOBILIDADE_REDUZIDA if mobilidade else 0
