from datetime import date, datetime, timedelta

import pytest

from src.exceptions.autenticacao_exception import AutenticacaoException
from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento, StatusAgendamento
from src.models.clinica.triagem import ClassificacaoRisco
from src.models.usuarios.enfermeiro import Enfermeiro
from src.models.usuarios.medico import Medico
from src.models.usuarios.paciente import Paciente
from src.repositories.agendamento_repository import AgendamentoRepository
from src.services import atendimento_service as atendimento_service_module
from src.services.atendimento_service import AtendimentoService
from src.services.prioridade.prioridade_por_risco import PrioridadePorRisco


def novo_paciente(id):
    return Paciente(
        id=id,
        cpf=f"{id:011d}",
        nome=f"Paciente {id}",
        telefone="88999999999",
        cartao_sus="123456789012345",
        data_nascimento=date(1990, 1, 1),
        endereco="Rua A",
        senha="segredo",
    )


def novo_enfermeiro():
    return Enfermeiro(
        id="e1",
        cpf="11111111111",
        nome="Enfermeiro",
        telefone="88999999998",
        coren="COREN-CE 123456",
        especialidade="Acolhimento",
        turno_atendimento="manha",
        senha="segredo",
    )


def novo_medico():
    return Medico(
        id="m1",
        cpf="22222222222",
        nome="Médico",
        telefone="88999999997",
        crm="CRM-CE 12345",
        especialidade="Clínica Geral",
        turno_atendimento="manha",
        senha="segredo",
    )


def novo_agendamento(id, risco, unidade_id=1, dia=date.today()):
    agendamento = Agendamento(
        id=id,
        paciente=novo_paciente(id),
        profissional=novo_medico(),
        unidade=type("Unidade", (), {"id": unidade_id})(),
        data_hora=datetime.combine(dia, datetime.min.time()),
        tipo_atendimento="consulta",
    )
    agendamento.confirmar()
    return agendamento, {
        "pressao_arterial": "120/80",
        "temperatura": 36.5,
        "saturacao_o2": 98,
        "sintomas_relatados": "Mal-estar",
        "classificacao_risco": risco,
    }


def novo_service(*agendamentos):
    repositorio = AgendamentoRepository()
    for agendamento in agendamentos:
        repositorio.salvar(agendamento)
    return AtendimentoService(repositorio, PrioridadePorRisco())


def test_fila_prioriza_risco_e_filtra_unidade_data_e_chegada():
    urgente, dados_urgente = novo_agendamento(
        1, ClassificacaoRisco.VERMELHO, dia=date(2030, 1, 10)
    )
    nao_urgente, dados_nao_urgente = novo_agendamento(
        2, ClassificacaoRisco.AZUL, dia=date(2030, 1, 10)
    )
    outra_unidade, dados_outra_unidade = novo_agendamento(
        3, ClassificacaoRisco.LARANJA, unidade_id=2
    )
    outro_dia, dados_outro_dia = novo_agendamento(
        4, ClassificacaoRisco.LARANJA, dia=date(2030, 1, 11)
    )
    service = novo_service(
        urgente, nao_urgente, outra_unidade, outro_dia
    )
    enfermeiro = novo_enfermeiro()

    for agendamento, dados in (
        (urgente, dados_urgente),
        (nao_urgente, dados_nao_urgente),
        (outra_unidade, dados_outra_unidade),
        (outro_dia, dados_outro_dia),
    ):
        service.registrar_chegada(agendamento.id)
        service.realizar_triagem(agendamento.id, enfermeiro, dados)

    assert service.gerar_fila_do_dia(
        type("Unidade", (), {"id": 1})(), date(2030, 1, 10)
    ) == [urgente, nao_urgente]
    assert service.gerar_fila_do_dia(
        type("Unidade", (), {"id": 1})(), date(2030, 1, 11)
    ) == [outro_dia]
    assert service.gerar_fila_do_dia(
        type("Unidade", (), {"id": 1})(), date(2030, 1, 12)
    ) == []


def test_fila_em_empate_respeita_horario_de_chegada(monkeypatch):
    class Relogio(datetime):
        horarios = iter(
            (
                datetime(2030, 1, 10, 8, 0),
                datetime(2030, 1, 10, 8, 5),
            )
        )

        @classmethod
        def now(cls, tz=None):
            return next(cls.horarios)

    monkeypatch.setattr(atendimento_service_module, "datetime", Relogio)
    chegou_primeiro, dados_primeiro = novo_agendamento(
        1, ClassificacaoRisco.VERMELHO, dia=date(2030, 1, 10)
    )
    chegou_depois, dados_depois = novo_agendamento(
        2, ClassificacaoRisco.VERMELHO, dia=date(2030, 1, 10)
    )
    service = novo_service(chegou_depois, chegou_primeiro)
    enfermeiro = novo_enfermeiro()

    service.registrar_chegada(chegou_primeiro.id)
    service.realizar_triagem(chegou_primeiro.id, enfermeiro, dados_primeiro)
    service.registrar_chegada(chegou_depois.id)
    service.realizar_triagem(chegou_depois.id, enfermeiro, dados_depois)

    assert service.gerar_fila_do_dia(
        type("Unidade", (), {"id": 1})(), date(2030, 1, 10)
    ) == [chegou_primeiro, chegou_depois]


def test_atender_executa_procedimento_e_conclui():
    agendamento, dados = novo_agendamento(1, ClassificacaoRisco.AMARELO)
    agendamento.adicionar_observador(agendamento.paciente)
    service = novo_service(agendamento)
    service.registrar_chegada(agendamento.id)
    service.realizar_triagem(agendamento.id, novo_enfermeiro(), dados)

    resultado = service.atender(agendamento.id, novo_medico())

    assert "Consulta médica" in resultado
    assert agendamento.status is StatusAgendamento.CONCLUIDO
    assert "foi concluído" in agendamento.paciente.caixa_de_entrada[-1]


def test_medico_nao_pode_registrar_triagem():
    agendamento, dados = novo_agendamento(1, ClassificacaoRisco.AMARELO)
    service = novo_service(agendamento)
    service.registrar_chegada(agendamento.id)

    with pytest.raises(AutenticacaoException, match="somente enfermeiros"):
        service.realizar_triagem(agendamento.id, novo_medico(), dados)

    assert agendamento.triagem is None


def test_atender_invoca_procedimento_polimorficamente_para_medico_e_enfermeiro():
    agendamento_enfermeiro, dados_enfermeiro = novo_agendamento(
        1, ClassificacaoRisco.VERDE
    )
    agendamento_medico, dados_medico = novo_agendamento(
        2, ClassificacaoRisco.AMARELO
    )
    service = novo_service(agendamento_enfermeiro, agendamento_medico)
    enfermeiro = novo_enfermeiro()

    for agendamento, dados in (
        (agendamento_enfermeiro, dados_enfermeiro),
        (agendamento_medico, dados_medico),
    ):
        service.registrar_chegada(agendamento.id)
        service.realizar_triagem(agendamento.id, enfermeiro, dados)

    resultado_enfermeiro = service.atender(
        agendamento_enfermeiro.id, enfermeiro
    )
    resultado_medico = service.atender(
        agendamento_medico.id, novo_medico()
    )

    assert "Procedimento de enfermagem" in resultado_enfermeiro
    assert "Consulta médica" in resultado_medico


def test_triagem_e_atendimento_exigem_chegada():
    agendamento, dados = novo_agendamento(1, ClassificacaoRisco.VERDE)
    service = novo_service(agendamento)

    with pytest.raises(AgendamentoException, match="chegada"):
        service.realizar_triagem(agendamento.id, novo_enfermeiro(), dados)
    with pytest.raises(AgendamentoException, match="chegada"):
        service.atender(agendamento.id, novo_medico())
    service.registrar_chegada(agendamento.id)
    with pytest.raises(AgendamentoException, match="não encontrado"):
        service.atender(999, novo_medico())
    with pytest.raises(AgendamentoException, match="triagem"):
        service.atender(agendamento.id, novo_medico())


def test_atender_informa_status_cancelado_e_data_de_outro_dia():
    cancelado, _ = novo_agendamento(1, ClassificacaoRisco.VERDE)
    cancelado.cancelar("Paciente desistiu")
    service_cancelado = novo_service(cancelado)

    with pytest.raises(AgendamentoException, match="CANCELADO"):
        service_cancelado.atender(cancelado.id, novo_medico())

    outro_dia, dados = novo_agendamento(
        2,
        ClassificacaoRisco.VERDE,
        dia=date.today() + timedelta(days=1),
    )
    service_outro_dia = novo_service(outro_dia)
    service_outro_dia.registrar_chegada(outro_dia.id)
    service_outro_dia.realizar_triagem(outro_dia.id, novo_enfermeiro(), dados)

    with pytest.raises(AgendamentoException, match="marcado para"):
        service_outro_dia.atender(outro_dia.id, novo_medico())
