from datetime import date
from types import SimpleNamespace

import pytest

from src.models.clinica.triagem import ClassificacaoRisco, Triagem
from src.models.usuarios.paciente import Paciente
from src.services.prioridade.prioridade_composta import PrioridadeComposta
from src.services.prioridade.prioridade_por_risco import PrioridadePorRisco


def novo_paciente(data_nascimento=date(1980, 1, 1), mobilidade=False):
    return Paciente(
        id=1,
        cpf="12345678909",
        nome="Ana",
        telefone="88999999999",
        cartao_sus="123456789012345",
        data_nascimento=data_nascimento,
        endereco="Rua A",
        mobilidade_reduzida=mobilidade,
        senha="segredo",
    )


def nova_triagem(risco, paciente=None, **dados):
    paciente = novo_paciente() if paciente is None else paciente
    agendamento = SimpleNamespace(paciente=paciente)
    campos = {
        "pressao_arterial": "120/80",
        "temperatura": 36.5,
        "saturacao_o2": 98,
        "sintomas_relatados": "Febre",
        "classificacao_risco": risco,
    }
    campos.update(dados)
    return Triagem(id=1, agendamento=agendamento, **campos)


def test_risco_vermelho_tem_prioridade_maior_que_verde():
    estrategia = PrioridadePorRisco()
    paciente = novo_paciente()

    prioridade_vermelho = nova_triagem(
        ClassificacaoRisco.VERMELHO
    ).calcular_prioridade(estrategia, paciente)
    prioridade_verde = nova_triagem(
        ClassificacaoRisco.VERDE
    ).calcular_prioridade(estrategia, paciente)

    assert prioridade_vermelho > prioridade_verde


def test_idade_e_mobilidade_reduzida_somam_prioridade():
    paciente = novo_paciente(
        date(date.today().year - 65, 1, 1), mobilidade=True
    )
    triagem = nova_triagem(ClassificacaoRisco.VERMELHO, paciente)

    assert triagem.calcular_prioridade(PrioridadeComposta()) == 120


def test_trocar_estrategia_muda_o_resultado_polimorficamente():
    paciente = novo_paciente(
        date(date.today().year - 65, 1, 1), mobilidade=True
    )
    triagem = nova_triagem(ClassificacaoRisco.VERDE, paciente)

    prioridade_risco = triagem.calcular_prioridade(
        PrioridadePorRisco(), paciente
    )
    prioridade_composta = triagem.calcular_prioridade(
        PrioridadeComposta(), paciente
    )

    assert prioridade_risco == 40
    assert prioridade_composta == 60


@pytest.mark.parametrize(
    "dados_invalidos",
    [
        {"pressao_arterial": "12080"},
        {"temperatura": 46},
        {"saturacao_o2": 101},
    ],
)
def test_sinais_vitais_invalidos_lancam_excecao(dados_invalidos):
    with pytest.raises(ValueError):
        nova_triagem(ClassificacaoRisco.AZUL, **dados_invalidos)


def test_triagem_guarda_dados_clinicos_validos():
    triagem = nova_triagem(ClassificacaoRisco.LARANJA)

    assert triagem.pressao_arterial == "120/80"
    assert triagem.temperatura == 36.5
    assert triagem.saturacao_o2 == 98
