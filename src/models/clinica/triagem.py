"""Registro do acolhimento clínico realizado pelo enfermeiro."""

import inspect
import re
from enum import Enum


class ClassificacaoRisco(Enum):
    """Níveis do protocolo de Manchester simplificado.

    VERMELHO é prioridade imediata; LARANJA é muito urgente;
    AMARELO é urgente; VERDE é pouco urgente; AZUL é não urgente.
    """

    VERMELHO = "VERMELHO"
    LARANJA = "LARANJA"
    AMARELO = "AMARELO"
    VERDE = "VERDE"
    AZUL = "AZUL"


# Nome curto alternativo útil a consumidores da classe.
ClassificacaoRiscoTriagem = ClassificacaoRisco


class Triagem:
    """Acolhimento composto por um agendamento confirmado.

    A triagem existe somente vinculada ao objeto Agendamento que a originou.
    """

    _PADRAO_PRESSAO = re.compile(r"^\d{2,3}/\d{2,3}$")

    def __init__(
        self,
        id,
        agendamento=None,
        pressao_arterial=None,
        temperatura=None,
        saturacao_o2=None,
        sintomas_relatados=None,
        classificacao_risco=None,
        *args,
        **kwargs,
    ) -> None:
        """Cria uma triagem ligada a um agendamento.

        Aceita o agendamento em segundo argumento ou como palavra-chave.
        Também aceita, por compatibilidade, os dados clínicos antes do
        agendamento em chamadas posicionais.
        """
        if "id" in kwargs:
            id = kwargs.pop("id")
        if "agendamento" in kwargs:
            agendamento = kwargs.pop("agendamento")
        for nome in kwargs:
            if nome not in {
                "id",
                "pressao_arterial",
                "temperatura",
                "saturacao_o2",
                "sintomas_relatados",
                "classificacao_risco",
            }:
                raise TypeError(f"Argumento inesperado: {nome}")

        if "pressao_arterial" in kwargs:
            pressao_arterial = kwargs.pop("pressao_arterial")
        if "temperatura" in kwargs:
            temperatura = kwargs.pop("temperatura")
        if "saturacao_o2" in kwargs:
            saturacao_o2 = kwargs.pop("saturacao_o2")
        if "sintomas_relatados" in kwargs:
            sintomas_relatados = kwargs.pop("sintomas_relatados")
        if "classificacao_risco" in kwargs:
            classificacao_risco = kwargs.pop("classificacao_risco")

        # Compatibilidade: Triagem(id, pressao, temperatura, saturacao,
        # sintomas, risco, agendamento)
        if (
            agendamento is not None
            and isinstance(agendamento, str)
            and classificacao_risco is not None
        ):
            agendamento_final = classificacao_risco
            classificacao_risco = sintomas_relatados
            sintomas_relatados = saturacao_o2
            saturacao_o2 = temperatura
            temperatura = pressao_arterial
            pressao_arterial = agendamento
            agendamento = agendamento_final

        if agendamento is None:
            raise ValueError("A triagem não pode existir sem um agendamento.")

        self._id = id
        self._agendamento = agendamento
        self._pressao_arterial = self._validar_pressao(pressao_arterial)
        self._temperatura = self._validar_temperatura(temperatura)
        self._saturacao_o2 = self._validar_saturacao(saturacao_o2)
        self._sintomas_relatados = self._validar_sintomas(sintomas_relatados)
        self._classificacao_risco = self._validar_classificacao(
            classificacao_risco
        )

    @property
    def id(self):
        return self._id

    @property
    def agendamento(self):
        return self._agendamento

    @property
    def pressao_arterial(self) -> str:
        return self._pressao_arterial

    @property
    def temperatura(self) -> float:
        return self._temperatura

    @property
    def saturacao_o2(self) -> float:
        return self._saturacao_o2

    @property
    def sintomas_relatados(self) -> str:
        return self._sintomas_relatados

    @property
    def classificacao_risco(self) -> ClassificacaoRisco:
        return self._classificacao_risco

    def calcular_prioridade(self, estrategia, paciente=None):
        """Delega o cálculo para a estratégia informada."""
        if estrategia is None:
            raise ValueError("Informe uma estratégia de prioridade.")
        if paciente is None:
            paciente = getattr(self._agendamento, "paciente", None)

        metodo = getattr(estrategia, "calcular_prioridade", None)
        if metodo is None:
            metodo = getattr(estrategia, "calcular", None)
        if not callable(metodo):
            raise ValueError("A estratégia não possui um método de cálculo.")

        try:
            assinatura = inspect.signature(metodo)
            try:
                assinatura.bind(self, paciente)
            except TypeError:
                assinatura.bind(self)
                resultado = metodo(self)
            else:
                resultado = metodo(self, paciente)
        except (TypeError, ValueError):
            resultado = metodo(self, paciente)

        if isinstance(resultado, ClassificacaoRisco):
            self._classificacao_risco = resultado
        elif isinstance(resultado, str):
            try:
                self._classificacao_risco = self._validar_classificacao(resultado)
            except ValueError:
                pass
        return resultado

    @classmethod
    def _validar_pressao(cls, valor) -> str:
        if not isinstance(valor, str):
            raise ValueError("A pressão arterial deve estar no formato 120/80.")
        valor = valor.strip()
        if not cls._PADRAO_PRESSAO.fullmatch(valor):
            raise ValueError("A pressão arterial deve estar no formato 120/80.")
        return valor

    @staticmethod
    def _validar_temperatura(valor) -> float:
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError("A temperatura deve ser numérica e estar entre 30 e 45 °C.")
        valor = float(valor)
        if valor < 30 or valor > 45:
            raise ValueError("A temperatura deve estar entre 30 e 45 °C.")
        return valor

    @staticmethod
    def _validar_saturacao(valor) -> float:
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError("A saturação deve ser numérica e estar entre 0 e 100.")
        valor = float(valor)
        if valor < 0 or valor > 100:
            raise ValueError("A saturação deve estar entre 0 e 100.")
        return valor

    @staticmethod
    def _validar_sintomas(valor) -> str:
        if not valor or not str(valor).strip():
            raise ValueError("Os sintomas relatados não podem ser vazios.")
        return str(valor).strip()

    @staticmethod
    def _validar_classificacao(valor) -> ClassificacaoRisco:
        if isinstance(valor, ClassificacaoRisco):
            return valor
        if isinstance(valor, str):
            normalizado = valor.strip().upper()
            try:
                return ClassificacaoRisco(normalizado)
            except ValueError:
                pass
        raise ValueError("A classificação de risco é inválida.")