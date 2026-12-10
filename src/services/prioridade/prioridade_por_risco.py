from src.models.clinica.triagem import ClassificacaoRisco
from src.services.prioridade.priorizavel import Priorizavel

# Pontuações sugeridas pelo projeto: risco mais urgente recebe valor maior.
PESO_POR_CLASSIFICACAO = {
    ClassificacaoRisco.VERMELHO: 100,
    ClassificacaoRisco.LARANJA: 80,
    ClassificacaoRisco.AMARELO: 60,
    ClassificacaoRisco.VERDE: 40,
    ClassificacaoRisco.AZUL: 20,
}


class PrioridadePorRisco(Priorizavel):
    """Pontua a classificação de risco simplificada de Manchester."""

    def calcular(self, triagem, paciente) -> int:
        return PESO_POR_CLASSIFICACAO[triagem.classificacao_risco]
