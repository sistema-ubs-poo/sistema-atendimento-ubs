"""Testes do padrão Observer: Notificavel, NotificavelMixin e MRO."""
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento
from src.models.mixins.notificavel_mixin import Notificavel, NotificavelMixin
from src.models.usuarios.atendente import Atendente
from src.models.usuarios.paciente import Paciente
from src.models.usuarios.usuario import Usuario

HORA = datetime(2030, 1, 10, 9, 0)


class Observador(Notificavel):
    """Observador simples que só guarda o que recebe."""

    def __init__(self):
        self.recebidas = []

    def receber_notificacao(self, mensagem):
        self.recebidas.append(mensagem)


def novo_agendamento():
    return Agendamento(
        1, SimpleNamespace(id=1), SimpleNamespace(id=10),
        SimpleNamespace(id=100), HORA, "consulta",
    )


def novo_paciente():
    return Paciente(
        id=1, cpf="11111111111", nome="Ana", telefone="88999999999",
        cartao_sus="123456789012345", data_nascimento=date(2000, 5, 10),
        endereco="Rua A, 1", senha="segredo",
    )


def novo_atendente():
    return Atendente(
        id=2, cpf="22222222222", nome="Bia", telefone="88988888888",
        matricula="A-001", setor="recepção", senha="segredo",
    )


# ---------- contrato e mixin ----------
def test_notificavel_e_abstrato():
    with pytest.raises(TypeError):
        Notificavel()


def test_adicionar_e_notificar_observadores():
    mixin = type("Emissor", (NotificavelMixin,), {})()
    obs1, obs2 = Observador(), Observador()
    mixin.adicionar_observador(obs1)
    mixin.adicionar_observador(obs2)
    mixin.notificar("oi")
    assert obs1.recebidas == ["oi"]
    assert obs2.recebidas == ["oi"]


def test_nao_duplica_observador():
    mixin = type("Emissor", (NotificavelMixin,), {})()
    obs = Observador()
    mixin.adicionar_observador(obs)
    mixin.adicionar_observador(obs)
    mixin.notificar("oi")
    assert obs.recebidas == ["oi"]


def test_remover_observador_interrompe_recebimento():
    mixin = type("Emissor", (NotificavelMixin,), {})()
    obs = Observador()
    mixin.adicionar_observador(obs)
    assert mixin.remover_observador(obs) is True
    mixin.notificar("depois de remover")
    assert obs.recebidas == []
    assert mixin.remover_observador(obs) is False


def test_observador_precisa_implementar_notificavel():
    mixin = type("Emissor", (NotificavelMixin,), {})()
    with pytest.raises(TypeError, match="Notificavel"):
        mixin.adicionar_observador(object())


# ---------- Agendamento notifica os observadores ----------
def test_agendamento_notifica_em_confirmar():
    ag = novo_agendamento()
    obs = Observador()
    ag.adicionar_observador(obs)
    ag.confirmar()
    assert len(obs.recebidas) == 1
    assert "confirmado" in obs.recebidas[0]


def test_agendamento_notifica_em_cancelar():
    ag = novo_agendamento()
    obs = Observador()
    ag.adicionar_observador(obs)
    ag.cancelar("motivo")
    assert "cancelado" in obs.recebidas[0]
    assert "motivo" in obs.recebidas[0]


def test_agendamento_notifica_em_reagendar():
    ag = novo_agendamento()
    obs = Observador()
    ag.adicionar_observador(obs)
    ag.reagendar(HORA + timedelta(days=1))
    assert "reagendado" in obs.recebidas[0]


def test_agendamento_notifica_todos_os_observadores():
    ag = novo_agendamento()
    obs1, obs2 = Observador(), Observador()
    ag.adicionar_observador(obs1)
    ag.adicionar_observador(obs2)
    ag.confirmar()
    assert len(obs1.recebidas) == len(obs2.recebidas) == 1


def test_removido_nao_recebe_notificacao_do_agendamento():
    ag = novo_agendamento()
    obs = Observador()
    ag.adicionar_observador(obs)
    ag.remover_observador(obs)
    ag.confirmar()
    assert obs.recebidas == []


def test_falha_de_transicao_nao_notifica():
    ag = novo_agendamento()
    obs = Observador()
    ag.adicionar_observador(obs)
    ag.cancelar("motivo")
    with pytest.raises(AgendamentoException):
        ag.confirmar()
    assert len(obs.recebidas) == 1  # só o cancelamento


# ---------- MRO e caixa de entrada ----------
def test_paciente_e_atendente_sao_usuario_e_notificavel():
    for classe in (Paciente, Atendente):
        assert issubclass(classe, Usuario)
        assert issubclass(classe, Notificavel)


def test_mro_sem_ambiguidade():
    for classe in (Paciente, Atendente):
        mro = classe.__mro__
        assert mro.index(Usuario) < mro.index(Notificavel)
        # receber_notificacao é implementado pela própria classe, não herdado de forma ambígua
        assert "receber_notificacao" in classe.__dict__


def test_paciente_guarda_mensagens_na_caixa_de_entrada():
    paciente = novo_paciente()
    paciente.receber_notificacao("primeira")
    paciente.receber_notificacao("segunda")
    assert paciente.caixa_de_entrada == ("primeira", "segunda")


def test_atendente_guarda_mensagens_na_caixa_de_entrada():
    atendente = novo_atendente()
    atendente.receber_notificacao("aviso")
    assert atendente.caixa_de_entrada == ("aviso",)


def test_caixa_de_entrada_e_somente_leitura():
    paciente = novo_paciente()
    with pytest.raises(AttributeError):
        paciente.caixa_de_entrada.append("x")