"""Estratégia de prioridade baseada na classificação de risco."""

from src.models.clinica.triagem import ClassificacaoRisco
from src.services.prioridade.priorizavel import (
    PESOS_RISCO,
    Priorizavel,
    RISCO_AMARELO,
    RISCO_AZUL,
    RISCO_LARANJA,
    RISCO_VERDE,
    RISCO_VERMELHO,
)

PESO_RISCO_VEREMELHO = RISCO_VERMELHO
PESO_RISCO_LARANJA = RISCO_LARANJA
PESO_RISCO_AMARELO = RISCO_AMARELO
PESO_RISCO_VERDE = RISCO_VERDE
PESO_RISCO_AZUL = RISCO_AZUL


class PrioridadePorRisco(Priorizavel):
    """Converte a classificação Manchester simplificada em pontos."""

    def calcular(self, triagem, paciente) -> int:
        classificacao = getattr(triagem, "classificacao_risco", None)
        if isinstance(classificacao, ClassificacaoRisco):
            nome = classificacao.name
        else:
            nome = str(classificacao).strip().upper()
            if "." in nome:
                nome = nome.rsplit(".", 1)[-1]

        return PESOS_RISCO.get(nome, 0)
