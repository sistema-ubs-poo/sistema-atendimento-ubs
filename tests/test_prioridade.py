from types import SimpleNamespace

import pytest

from src.models.clinica.triagem import ClassificacaoRisco, Triagem
from src.services.prioridade import (
    PrioridadeComposta,
    PrioridadeIdoso,
    PrioridadeMobilidadeReduzida,
    PrioridadePorRisco,
)
from src.services.prioridade.prioridade_idoso import (
    BONUS_IDOSO,
    IDADE_MINIMA_IDOSO,
)
from src.services.prioridade.prioridade_mobilidade_reduzida import (
    BONUS_MOBILIDADE_REDUZIDA,
)


@pytest.mark.parametrize(
    ("classificacao", "peso"),
    [
        (ClassificacaoRisco.VERMELHO, 100),
        (ClassificacaoRisco.LARANJA, 80),
        (ClassificacaoRisco.AMARELO, 60),
        (ClassificacaoRisco.VERDE, 40),
        (ClassificacaoRisco.AZUL, 20),
    ],
)
def test_prioridade_por_risco(classificacao, peso):
    triagem = SimpleNamespace(classificacao_risco=classificacao)

    assert PrioridadePorRisco().calcular(triagem, SimpleNamespace()) == peso


@pytest.mark.parametrize(
    ("idade", "pontuacao"),
    [
        (IDADE_MINIMA_IDOSO - 1, 0),
        (IDADE_MINIMA_IDOSO, BONUS_IDOSO),
        (IDADE_MINIMA_IDOSO + 1, BONUS_IDOSO),
    ],
)
def test_prioridade_idoso_respeita_limite_de_60_anos(idade, pontuacao):
    paciente = SimpleNamespace(idade=idade)

    assert PrioridadeIdoso().calcular(None, paciente) == pontuacao


@pytest.mark.parametrize(
    ("mobilidade_reduzida", "pontuacao"),
    [(False, 0), (True, BONUS_MOBILIDADE_REDUZIDA)],
)
def test_prioridade_mobilidade_reduzida(mobilidade_reduzida, pontuacao):
    paciente = SimpleNamespace(mobilidade_reduzida=mobilidade_reduzida)

    assert (
        PrioridadeMobilidadeReduzida().calcular(None, paciente)
        == pontuacao
    )


def test_prioridade_composta_soma_risco_idade_e_mobilidade():
    triagem = Triagem(
        id=1,
        pressao_arterial="120/80",
        temperatura=37,
        saturacao_o2=98,
        sintomas_relatados="Dor intensa",
        classificacao_risco=ClassificacaoRisco.VERMELHO,
        agendamento=SimpleNamespace(),
    )
    paciente = SimpleNamespace(idade=60, mobilidade_reduzida=True)
    estrategia = PrioridadeComposta(
        [
            PrioridadePorRisco(),
            PrioridadeIdoso(),
            PrioridadeMobilidadeReduzida(),
        ]
    )

    assert triagem.calcular_prioridade(estrategia, paciente) == 120


@pytest.mark.parametrize(
    ("estrategia", "paciente"),
    [
        (PrioridadeIdoso(), SimpleNamespace(idade=-1)),
        (PrioridadeIdoso(), SimpleNamespace(idade=60.5)),
        (
            PrioridadeMobilidadeReduzida(),
            SimpleNamespace(mobilidade_reduzida="sim"),
        ),
    ],
)
def test_estrategias_rejeitam_dados_de_paciente_invalidos(estrategia, paciente):
    with pytest.raises(ValueError):
        estrategia.calcular(None, paciente)
