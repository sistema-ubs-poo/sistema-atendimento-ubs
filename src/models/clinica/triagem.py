import re
from enum import Enum
from math import isfinite


class ClassificacaoRisco(Enum):
    """Classificação simplificada inspirada no Protocolo de Manchester.

    As cores indicam prioridade decrescente: emergência, muito urgente,
    urgente, pouco urgente e não urgente. A classificação não substitui
    avaliação clínica profissional.
    """

    VERMELHO = "vermelho"
    LARANJA = "laranja"
    AMARELO = "amarelo"
    VERDE = "verde"
    AZUL = "azul"


class Triagem:
    def __init__(
        self,
        id,
        pressao_arterial,
        temperatura,
        saturacao_o2,
        sintomas_relatados,
        classificacao_risco,
        agendamento,
    ):
        if agendamento is None:
            raise ValueError("A triagem deve ser relacionada a um agendamento.")
        if getattr(agendamento, "triagem", None) is not None:
            raise ValueError("O agendamento já possui triagem.")

        self._id = id
        self.pressao_arterial = pressao_arterial
        self.temperatura = temperatura
        self.saturacao_o2 = saturacao_o2
        self.sintomas_relatados = sintomas_relatados
        self.classificacao_risco = classificacao_risco
        self._agendamento = agendamento
        agendamento.triagem = self

    @property
    def id(self):
        return self._id

    @property
    def agendamento(self):
        return self._agendamento

    @property
    def pressao_arterial(self):
        return self._pressao_arterial

    @pressao_arterial.setter
    def pressao_arterial(self, valor):
        if (
            not isinstance(valor, str)
            or re.fullmatch(r"\d{2,3}/\d{2,3}", valor) is None
        ):
            raise ValueError("A pressão arterial deve estar no formato 120/80.")
        self._pressao_arterial = valor

    @property
    def temperatura(self):
        return self._temperatura

    @temperatura.setter
    def temperatura(self, valor):
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not isfinite(valor)
            or not 30 <= valor <= 45
        ):
            raise ValueError("A temperatura deve estar entre 30 e 45 °C.")
        self._temperatura = valor

    @property
    def saturacao_o2(self):
        return self._saturacao_o2

    @saturacao_o2.setter
    def saturacao_o2(self, valor):
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not isfinite(valor)
            or not 0 <= valor <= 100
        ):
            raise ValueError("A saturação de O2 deve estar entre 0 e 100.")
        self._saturacao_o2 = valor

    @property
    def sintomas_relatados(self):
        return self._sintomas_relatados

    @sintomas_relatados.setter
    def sintomas_relatados(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("Os sintomas relatados não podem estar vazios.")
        self._sintomas_relatados = valor

    @property
    def classificacao_risco(self):
        return self._classificacao_risco

    @classificacao_risco.setter
    def classificacao_risco(self, valor):
        if not isinstance(valor, ClassificacaoRisco):
            raise ValueError("A classificação de risco deve ser um valor do enum.")
        self._classificacao_risco = valor

    def calcular_prioridade(self, estrategia, paciente):
        return estrategia.calcular(self, paciente)
