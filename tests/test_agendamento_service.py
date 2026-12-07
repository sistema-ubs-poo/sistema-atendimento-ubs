"""Testes do AgendamentoService (orquestração de agendamentos)."""
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import PRAZO_CANCELAMENTO, StatusAgendamento
from src.repositories.agendamento_repository import AgendamentoRepository
from src.services.agendamento_service import AgendamentoService

S = StatusAgendamento
HORA = datetime(2030, 1, 10, 9, 0)


def paciente(id=1):
    return SimpleNamespace(id=id)


def profissional(id=10):
    return SimpleNamespace(id=id)


def unidade():
    return SimpleNamespace(id=100)


def servico(factory=None):
    return AgendamentoService(AgendamentoRepository(), factory)


def solicitar(svc, pac=None, prof=None, data=HORA):
    return svc.solicitar(
        pac or paciente(), data,
        profissional=prof or profissional(), unidade=unidade(),
    )


# ---------- solicitar ----------
def test_solicitar_cria_agendamento_solicitado_e_salva():
    svc = servico()
    ag = solicitar(svc)
    assert ag.status is S.SOLICITADO
    assert svc._repositorio.buscar_por_id(ag.id) is ag


def test_solicitar_aceita_ordem_antiga_do_paciente():
    svc = servico()
    ag = svc.solicitar(paciente(1), HORA, "consulta", False,
                       profissional=profissional(), unidade=unidade())
    assert ag.tipo_atendimento == "consulta"
    assert ag.visita_domiciliar is False


def test_solicitar_sem_profissional_falha_com_mensagem_clara():
    with pytest.raises(AgendamentoException, match="profissional"):
        servico().solicitar(paciente(1), HORA)


def test_solicitar_sem_unidade_falha_com_mensagem_clara():
    with pytest.raises(AgendamentoException, match="unidade"):
        servico().solicitar(paciente(1), HORA, profissional=profissional())


def test_ids_sao_gerados_em_sequencia():
    svc = servico()
    assert solicitar(svc, data=HORA).id == 1
    assert solicitar(svc, data=HORA + timedelta(hours=1)).id == 2


def test_solicitar_recusa_horario_ocupado_pelo_profissional():
    svc = servico()
    solicitar(svc, pac=paciente(1), prof=profissional(10))
    with pytest.raises(AgendamentoException, match="este profissional"):
        solicitar(svc, pac=paciente(2), prof=profissional(10))


def test_solicitar_recusa_horario_ocupado_pelo_paciente():
    svc = servico()
    solicitar(svc, pac=paciente(1), prof=profissional(10))
    with pytest.raises(AgendamentoException, match="este paciente"):
        solicitar(svc, pac=paciente(1), prof=profissional(11))


def test_cancelado_libera_o_horario():
    svc = servico()
    ag = solicitar(svc, pac=paciente(1), prof=profissional(10))
    svc.cancelar(ag, motivo="desistiu")
    assert solicitar(svc, pac=paciente(1), prof=profissional(10)).status is S.SOLICITADO


# ---------- cancelar ----------
def test_cancelar_so_pelo_proprio_paciente():
    svc = servico()
    ag = solicitar(svc, pac=paciente(1))
    with pytest.raises(AgendamentoException, match="Somente o paciente"):
        svc.cancelar(ag, paciente(2), motivo="motivo")
    svc.cancelar(ag, paciente(1), motivo="motivo")
    assert ag.status is S.CANCELADO


def test_cancelar_sem_motivo_falha_com_mensagem_clara():
    svc = servico()
    ag = solicitar(svc)
    with pytest.raises(AgendamentoException, match="motivo"):
        svc.cancelar(ag, paciente(1))


def test_cancelar_repassa_regra_de_prazo_ao_modelo():
    svc = servico()
    ag = solicitar(svc)
    svc.confirmar(ag)
    agora = HORA - PRAZO_CANCELAMENTO + timedelta(minutes=1)
    with pytest.raises(AgendamentoException, match="fora do prazo"):
        svc.cancelar(ag, motivo="motivo", agora=agora)
    svc.cancelar(ag, motivo="motivo", agora=HORA - PRAZO_CANCELAMENTO)
    assert ag.status is S.CANCELADO


# ---------- transições delegadas ao modelo ----------
def test_confirmar_e_concluir_mudam_status_e_salvam():
    svc = servico()
    ag = solicitar(svc)
    svc.confirmar(ag)
    assert ag.status is S.CONFIRMADO
    svc.concluir(ag)
    assert ag.status is S.CONCLUIDO
    assert svc._repositorio.buscar_por_id(ag.id).status is S.CONCLUIDO


# ---------- reagendar ----------
def test_reagendar_para_horario_livre():
    svc = servico()
    ag = solicitar(svc)
    nova = HORA + timedelta(days=1)
    svc.reagendar(ag, nova)
    assert ag.data_hora == nova
    assert ag.status is S.SOLICITADO


def test_reagendar_recusa_horario_ocupado_por_outro_agendamento():
    svc = servico()
    ag = solicitar(svc, pac=paciente(1), prof=profissional(10), data=HORA)
    solicitar(svc, pac=paciente(2), prof=profissional(10), data=HORA + timedelta(days=1))
    with pytest.raises(AgendamentoException, match="este profissional"):
        svc.reagendar(ag, HORA + timedelta(days=1))


def test_reagendar_para_o_mesmo_horario_nao_conflita_consigo_mesmo():
    svc = servico()
    ag = solicitar(svc)
    svc.reagendar(ag, HORA)
    assert ag.data_hora == HORA


# ---------- triagem ----------
def test_iniciar_triagem_cria_pela_fabrica_e_vincula():
    svc = servico(factory=lambda ag: {"de": ag.id})
    ag = solicitar(svc)
    svc.confirmar(ag)
    triagem = svc.iniciar_triagem(ag)
    assert triagem == {"de": ag.id}
    assert ag.triagem is triagem


def test_iniciar_triagem_exige_agendamento_confirmado():
    svc = servico(factory=lambda ag: object())
    with pytest.raises(AgendamentoException, match="confirmado"):
        svc.iniciar_triagem(solicitar(svc))


def test_iniciar_triagem_nao_duplica():
    svc = servico(factory=lambda ag: object())
    ag = solicitar(svc)
    svc.confirmar(ag)
    svc.iniciar_triagem(ag)
    with pytest.raises(AgendamentoException, match="já possui triagem"):
        svc.iniciar_triagem(ag)


def test_iniciar_triagem_sem_fabrica_falha():
    svc = servico()
    ag = solicitar(svc)
    svc.confirmar(ag)
    with pytest.raises(AgendamentoException, match="fábrica"):
        svc.iniciar_triagem(ag)


def test_repositorio_obrigatorio():
    with pytest.raises(ValueError):
        AgendamentoService(None)