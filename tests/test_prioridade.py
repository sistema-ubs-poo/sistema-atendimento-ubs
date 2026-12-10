import unittest
from datetime import date

from src.models.clinica.triagem import ClassificacaoRisco, Triagem
from src.models.usuarios.paciente import Paciente
from src.services.prioridade.prioridade_composta import PrioridadeComposta
from src.services.prioridade.prioridade_idoso import PrioridadeIdoso
from src.services.prioridade.prioridade_mobilidade_reduzida import (
    PrioridadeMobilidadeReduzida,
)
from src.services.prioridade.prioridade_por_risco import PrioridadePorRisco
from src.services.prioridade.priorizavel import Priorizavel


class AgendamentoFicticio:
    def __init__(self, paciente):
        self.paciente = paciente


def novo_paciente(data_nascimento=date(1980, 1, 1), mobilidade=False):
    return Paciente(
        id=1,
        cpf="123.456.789-09",
        nome="Ana",
        telefone="88999999999",
        cartao_sus="123456789012345",
        data_nascimento=data_nascimento,
        endereco="Rua A",
        mobilidade_reduzida=mobilidade,
        senha="segredo",
    )


def nova_triagem(risco):
    paciente = novo_paciente()
    agendamento = AgendamentoFicticio(paciente)
    return Triagem(
        id=1,
        agendamento=agendamento,
        pressao_arterial="120/80",
        temperatura=36.5,
        saturacao_o2=98,
        sintomas_relatados="Febre",
        classificacao_risco=risco,
    )


class TestPrioridade(unittest.TestCase):
    def test_priorizavel_e_abstrata(self):
        with self.assertRaises(TypeError):
            Priorizavel()

    def test_pesos_por_risco(self):
        estrategia = PrioridadePorRisco()
        pesos = {
            ClassificacaoRisco.VERMELHO: 100,
            ClassificacaoRisco.LARANJA: 80,
            ClassificacaoRisco.AMARELO: 60,
            ClassificacaoRisco.VERDE: 40,
            ClassificacaoRisco.AZUL: 20,
        }
        paciente = novo_paciente()
        for risco, peso in pesos.items():
            with self.subTest(risco=risco):
                self.assertEqual(
                    estrategia.calcular(nova_triagem(risco), paciente),
                    peso,
                )

    def test_idoso_com_60_anos_recebe_bonus(self):
        estrategia = PrioridadeIdoso()
        paciente = novo_paciente(date(date.today().year - 60, 1, 1))
        self.assertEqual(estrategia.calcular(nova_triagem("AZUL"), paciente), 10)

    def test_mobilidade_recebe_bonus(self):
        estrategia = PrioridadeMobilidadeReduzida()
        paciente = novo_paciente(mobilidade=True)
        self.assertEqual(estrategia.calcular(nova_triagem("AZUL"), paciente), 10)

    def test_prioridade_composta_soma_risco_idoso_e_mobilidade(self):
        paciente = novo_paciente(date(date.today().year - 65, 1, 1), True)
        triagem = nova_triagem(ClassificacaoRisco.VERMELHO)
        composta = PrioridadeComposta()
        self.assertEqual(composta.calcular(triagem, paciente), 120)

    def test_triagem_delega_para_prioridade_composta(self):
        paciente = novo_paciente(date(date.today().year - 65, 1, 1), True)
        triagem = nova_triagem(ClassificacaoRisco.LARANJA)
        triagem._agendamento.paciente = paciente
        self.assertEqual(
            triagem.calcular_prioridade(PrioridadeComposta()),
            100,
        )
