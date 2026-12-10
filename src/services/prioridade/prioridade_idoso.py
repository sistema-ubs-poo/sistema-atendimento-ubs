"""Estratégia de prioridade para pacientes idosos."""

from datetime import date

from src.services.prioridade.priorizavel import (
    BONUS_IDOSO,
    IDADE_IDOSO,
    Priorizavel,
)

BONUS_IDOSO_PONTOS = BONUS_IDOSO
IDADE_MINIMA_IDOSO = IDADE_IDOSO


class PrioridadeIdoso(Priorizavel):
    """Adiciona bônus a pacientes com 60 anos ou mais."""

    def calcular(self, triagem, paciente) -> int:
        if paciente is None:
            return 0

        idade = getattr(paciente, "idade", None)
        if callable(idade):
            idade = idade()
        if isinstance(idade, int):
            return BONUS_IDOSO if idade >= IDADE_IDOSO else 0

        calcular_idade = getattr(paciente, "calcular_idade", None)
        if callable(calcular_idade):
            try:
                idade = calcular_idade(date.today())
            except TypeError:
                idade = calcular_idade()
            if isinstance(idade, int):
                return BONUS_IDOSO if idade >= IDADE_IDOSO else 0

        nascimento = getattr(paciente, "data_nascimento", None)
        if isinstance(nascimento, str):
            try:
                nascimento = date.fromisoformat(nascimento)
            except ValueError:
                return 0
        if isinstance(nascimento, date):
            hoje = date.today()
            idade = hoje.year - nascimento.year - (
                (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
            )
            return BONUS_IDOSO if idade >= IDADE_IDOSO else 0

        return 0
