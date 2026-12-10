import unittest
from datetime import date, datetime

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento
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
        self.assertEqual(
            estrategia.calcular(
                nova_triagem(ClassificacaoRisco.AZUL),
                paciente,
            ),
            10,
        )

    def test_mobilidade_recebe_bonus(self):
        estrategia = PrioridadeMobilidadeReduzida()
        paciente = novo_paciente(mobilidade=True)
        self.assertEqual(
            estrategia.calcular(
                nova_triagem(ClassificacaoRisco.AZUL),
                paciente,
            ),
            10,
        )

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

    def test_triagem_rejeita_dados_fora_da_faixa(self):
        agendamento = AgendamentoFicticio(novo_paciente())
        casos = (
            dict(pressao_arterial="12080", temperatura=36.5, saturacao_o2=98),
            dict(pressao_arterial="120/80", temperatura=29.9, saturacao_o2=98),
            dict(pressao_arterial="120/80", temperatura=45.1, saturacao_o2=98),
            dict(pressao_arterial="120/80", temperatura=36.5, saturacao_o2=-1),
            dict(pressao_arterial="120/80", temperatura=36.5, saturacao_o2=101),
            dict(pressao_arterial="120/80", temperatura=36.5, saturacao_o2=98,
                 sintomas_relatados=" "),
        )
        for dados in casos:
            with self.subTest(dados=dados):
                with self.assertRaises(ValueError):
                    Triagem(
                        id=1,
                        agendamento=agendamento,
                        sintomas_relatados=dados.pop(
                            "sintomas_relatados", "Febre"
                        ),
                        classificacao_risco=ClassificacaoRisco.AZUL,
                        **dados,
                    )

    def test_triagem_exige_enum_e_agendamento(self):
        agendamento = AgendamentoFicticio(novo_paciente())
        with self.assertRaises(ValueError):
            Triagem(
                id=1,
                agendamento=agendamento,
                pressao_arterial="120/80",
                temperatura=36.5,
                saturacao_o2=98,
                sintomas_relatados="Febre",
                classificacao_risco="AMARELO",
            )
        with self.assertRaises(ValueError):
            Triagem(
                id=1,
                pressao_arterial="120/80",
                temperatura=36.5,
                saturacao_o2=98,
                sintomas_relatados="Febre",
                classificacao_risco=ClassificacaoRisco.AZUL,
            )

    def test_segunda_triagem_e_rejeitada_pelo_agendamento(self):
        paciente = novo_paciente()
        agendamento = Agendamento(
            id=1,
            paciente=paciente,
            profissional=novo_paciente(),
            unidade=object(),
            data_hora=datetime.now(),
            tipo_atendimento="consulta",
        )
        agendamento.confirmar()
        triagem = nova_triagem(ClassificacaoRisco.AZUL)
        agendamento.anexar_triagem(triagem)
        with self.assertRaises(AgendamentoException):
            agendamento.anexar_triagem(nova_triagem(ClassificacaoRisco.VERDE))
