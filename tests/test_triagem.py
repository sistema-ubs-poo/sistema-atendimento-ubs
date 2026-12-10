from types import SimpleNamespace

import pytest

from src.models.clinica.triagem import ClassificacaoRisco, Triagem


def criar_triagem(**alteracoes):
    dados = {
        "id": 1,
        "pressao_arterial": "120/80",
        "temperatura": 36.5,
        "saturacao_o2": 98,
        "sintomas_relatados": "Dor de cabeça",
        "classificacao_risco": ClassificacaoRisco.VERDE,
        "agendamento": SimpleNamespace(),
    }
    dados.update(alteracoes)
    return Triagem(**dados)


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("temperatura", 29.9),
        ("temperatura", 45.1),
        ("temperatura", float("nan")),
        ("saturacao_o2", -1),
        ("saturacao_o2", 101),
        ("pressao_arterial", "120-80"),
        ("sintomas_relatados", "  "),
    ],
)
def test_rejeita_dados_de_triagem_invalidos(campo, valor):
    with pytest.raises(ValueError):
        criar_triagem(**{campo: valor})


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("temperatura", 30),
        ("temperatura", 45),
        ("saturacao_o2", 0),
        ("saturacao_o2", 100),
    ],
)
def test_limites_dos_sinais_vitais_sao_inclusivos(campo, valor):
    triagem = criar_triagem(**{campo: valor})

    assert getattr(triagem, campo) == valor


def test_agendamento_e_dono_de_no_maximo_uma_triagem():
    agendamento = SimpleNamespace()
    triagem = criar_triagem(agendamento=agendamento)

    assert triagem.agendamento is agendamento
    assert agendamento.triagem is triagem
    with pytest.raises(ValueError, match="já possui triagem"):
        criar_triagem(agendamento=agendamento)


def test_triagem_exige_agendamento():
    with pytest.raises(ValueError, match="relacionada a um agendamento"):
        criar_triagem(agendamento=None)


def test_calcular_prioridade_delega_para_estrategia():
    triagem = criar_triagem()

    class Estrategia:
        def calcular(self, triagem_recebida, paciente_recebido):
            assert triagem_recebida is triagem
            assert paciente_recebido is paciente
            return 100

    paciente = SimpleNamespace()
    assert triagem.calcular_prioridade(Estrategia(), paciente) == 100
