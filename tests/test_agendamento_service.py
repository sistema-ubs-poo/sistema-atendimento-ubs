"""Testes de agendamento: modelo, repositório e service."""
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from src.exceptions.agendamento_exception import AgendamentoException
from src.exceptions.sru_exception import SRUException
from src.models.clinica.agendamento import Agendamento, StatusAgendamento
from src.models.usuarios.medico import Medico
from src.models.usuarios.paciente import Paciente
from src.repositories.agendamento_repository import AgendamentoRepository
from src.repositories.base_repository import BaseRepository
from src.repositories.repositorio_em_memoria import RepositorioEmMemoria
from src.services.agendamento_service import (
    CANCELAMENTO_ANTECEDENCIA_MINIMA,
    AgendamentoService,
)

S = StatusAgendamento
HORA = datetime(2030, 1, 10, 9, 0)
HORA_REPO = datetime(2030, 1, 1, 8)
DATA_MODELO = datetime(2030, 1, 10, 9, 0)
UNIDADE = SimpleNamespace(id=100)


# =====================================================================
# Modelo: Agendamento
# =====================================================================
def _ag_modelo(id=1, data=DATA_MODELO, **kw):
    return Agendamento(
        id, SimpleNamespace(id=1), SimpleNamespace(id=10),
        SimpleNamespace(id=100), data, "consulta", **kw,
    )


def _em_status(status, **kw):
    """Leva um agendamento ao status pedido, usando os métodos públicos."""
    ag = _ag_modelo(**kw)
    if status in (S.CONFIRMADO, S.CONCLUIDO):
        ag.confirmar()
    if status is S.CONCLUIDO:
        ag.concluir()
    if status is S.CANCELADO:
        ag.cancelar("motivo")
    return ag


# ---------- máquina de estados ----------
def test_novo_agendamento_comeca_solicitado():
    assert _ag_modelo().status is S.SOLICITADO


def test_fluxo_solicitado_confirmado_concluido():
    ag = _ag_modelo()
    ag.confirmar()
    assert ag.status is S.CONFIRMADO
    ag.concluir()
    assert ag.status is S.CONCLUIDO


def test_confirmar_cancelado_lanca_agendamento_exception():
    with pytest.raises(AgendamentoException, match="Transição inválida"):
        _em_status(S.CANCELADO).confirmar()


def test_estados_finais_nao_aceitam_mudanca():
    with pytest.raises(AgendamentoException):
        _em_status(S.CONCLUIDO).cancelar("motivo")
    with pytest.raises(AgendamentoException):
        _em_status(S.CANCELADO).concluir()


def test_status_nao_pode_ser_atribuido_diretamente():
    with pytest.raises(AttributeError):
        _ag_modelo().status = S.CONFIRMADO


def test_agendamento_exception_herda_de_sru_exception():
    assert issubclass(AgendamentoException, SRUException)


# ---------- cancelamento ----------
def test_cancelar_exige_motivo_nao_vazio():
    for motivo in ("", "   ", None):
        with pytest.raises(AgendamentoException, match="motivo"):
            _ag_modelo().cancelar(motivo)


def test_cancelar_guarda_motivo():
    ag = _ag_modelo()
    ag.cancelar("  paciente desistiu  ")
    assert ag.status is S.CANCELADO
    assert ag.motivo_cancelamento == "paciente desistiu"


# A regra de prazo de cancelamento fica no service (ver test_agendamento_service.py).


# ---------- reagendar ----------
def test_reagendar_volta_para_solicitado_e_troca_data():
    ag = _em_status(S.CONFIRMADO)
    nova = datetime(2030, 2, 1, 14, 0)
    ag.reagendar(nova)
    assert ag.status is S.SOLICITADO
    assert ag.data_hora == nova


def test_reagendar_estado_final_falha():
    with pytest.raises(AgendamentoException):
        _em_status(S.CONCLUIDO).reagendar(DATA_MODELO)


# ---------- validação de campos ----------
def test_visita_domiciliar_deve_ser_booleano():
    assert _ag_modelo(visita_domiciliar=True).visita_domiciliar is True
    with pytest.raises(ValueError):
        _ag_modelo(visita_domiciliar="sim")


# ---------- composição com triagem ----------
def test_anexar_triagem_so_em_agendamento_confirmado():
    ag = _ag_modelo()
    with pytest.raises(AgendamentoException, match="confirmado"):
        ag.anexar_triagem(object())
    ag.confirmar()
    triagem = object()
    ag.anexar_triagem(triagem)
    assert ag.triagem is triagem


def test_anexar_triagem_nao_substitui_triagem_existente():
    ag = _em_status(S.CONFIRMADO)
    ag.anexar_triagem(object())
    with pytest.raises(AgendamentoException, match="já possui triagem"):
        ag.anexar_triagem(object())


def test_anexar_triagem_rejeita_none():
    ag = _em_status(S.CONFIRMADO)
    with pytest.raises(ValueError):
        ag.anexar_triagem(None)


# =====================================================================
# Repositório: AgendamentoRepository
# =====================================================================
def _pac_repo(id=1):
    return SimpleNamespace(id=id)


def _prof_repo(id=10):
    return SimpleNamespace(id=id)


def _ag_repo(id=1, pac=None, prof=None, data=HORA_REPO):
    return Agendamento(
        id, pac or _pac_repo(), prof or _prof_repo(), SimpleNamespace(id=100),
        data, "consulta",
    )


def test_repositorio_implementa_base_repository():
    assert issubclass(AgendamentoRepository, BaseRepository)


def test_crud_do_contrato_base():
    repo = AgendamentoRepository()
    ag = _ag_repo(id=7)
    repo.salvar(ag)
    assert repo.buscar_por_id(7) is ag
    assert repo.listar() == [ag]
    assert repo.remover(7) is True
    assert repo.remover(7) is False
    assert repo.buscar_por_id(7) is None


def test_consultas_por_paciente_profissional_e_status():
    repo = AgendamentoRepository()
    p1, p2 = _pac_repo(1), _pac_repo(2)
    r1, r2 = _prof_repo(10), _prof_repo(11)
    a = _ag_repo(id=1, pac=p1, prof=r1, data=datetime(2030, 1, 1, 8))
    b = _ag_repo(id=2, pac=p2, prof=r1, data=datetime(2030, 1, 1, 9))
    c = _ag_repo(id=3, pac=p1, prof=r2, data=datetime(2030, 1, 1, 10))
    b.confirmar()
    for ag in (a, b, c):
        repo.salvar(ag)
    assert repo.listar_por_paciente(p1) == [a, c]
    assert repo.listar_por_profissional(r1) == [a, b]
    assert repo.listar_por_status(S.CONFIRMADO) == [b]
    assert repo.listar_por_status(S.SOLICITADO) == [a, c]


def test_conflito_identifica_profissional_ou__pac_repo():
    repo = AgendamentoRepository()
    repo.salvar(_ag_repo(id=1, pac=_pac_repo(1), prof=_prof_repo(10)))
    assert repo.conflito(_prof_repo(10), HORA_REPO) == "profissional"
    assert repo.conflito(_prof_repo(11), HORA_REPO, _pac_repo(1)) == "paciente"
    assert repo.conflito(_prof_repo(11), HORA_REPO, _pac_repo(2)) is None
    assert repo.conflito(_prof_repo(10), datetime(2030, 2, 1, 8)) is None


def test_existe_conflito_retorna_bool():
    repo = AgendamentoRepository()
    repo.salvar(_ag_repo(id=1, prof=_prof_repo(10)))
    assert repo.existe_conflito(_prof_repo(10), HORA_REPO) is True
    assert repo.existe_conflito(_prof_repo(11), HORA_REPO) is False


def test_ignorar_id_exclui_o_proprio_agendamento():
    repo = AgendamentoRepository()
    repo.salvar(_ag_repo(id=1, prof=_prof_repo(10)))
    assert repo.existe_conflito(_prof_repo(10), HORA_REPO, ignorar_id=1) is False


def test_agendamento_cancelado_nao_gera_conflito():
    repo = AgendamentoRepository()
    ag = _ag_repo(id=1, prof=_prof_repo(10))
    ag.cancelar("motivo")
    repo.salvar(ag)
    assert repo.existe_conflito(_prof_repo(10), HORA_REPO) is False


# =====================================================================
# Service: AgendamentoService
# =====================================================================
class UsuariosEmMemoria(RepositorioEmMemoria):
    """Repositório de usuários em memória, com busca por CPF."""

    def buscar_por_cpf(self, cpf):
        digitos = "".join(c for c in str(cpf) if c.isdigit())
        for usuario in self.listar():
            if usuario.cpf == digitos:
                return usuario
        return None


def novo_paciente(id, mobilidade=False):
    return Paciente(
        id=id, cpf=f"{id:011d}", nome=f"Paciente {id}", telefone="88999999999",
        cartao_sus="123456789012345", data_nascimento=date(2000, 5, 10),
        endereco="Rua A, 1", mobilidade_reduzida=mobilidade, senha="segredo",
    )


def novo_medico(id):
    return Medico(
        id=id, cpf=f"{id:011d}", nome=f"Médico {id}", telefone="88999990001",
        crm="CRM-CE 12345", especialidade="Clínica Geral",
        turno_atendimento="manha", senha="segredo",
    )


@pytest.fixture
def ambiente():
    pac = novo_paciente(1)
    pac2 = novo_paciente(2)
    pac_mobilidade = novo_paciente(3, mobilidade=True)
    med = novo_medico(10)
    med2 = novo_medico(11)
    usuarios = UsuariosEmMemoria()
    for u in (pac, pac2, pac_mobilidade, med, med2):
        usuarios.salvar(u)
    svc = AgendamentoService(AgendamentoRepository(), usuarios)
    return SimpleNamespace(
        svc=svc, usuarios=usuarios, pac=pac, pac2=pac2,
        pac_mobilidade=pac_mobilidade, med=med, med2=med2,
    )


def solicitar(amb, paciente=None, profissional=None, data=HORA, **kw):
    return amb.svc.solicitar(
        paciente or amb.pac, profissional or amb.med, UNIDADE, data, **kw
    )


# ---------- solicitar ----------
def test_solicitar_com_sucesso(ambiente):
    ag = solicitar(ambiente)
    assert ag.status is S.SOLICITADO
    assert ambiente.svc._repositorio.buscar_por_id(ag.id) is ag


def test_paciente_inexistente_gera_mensagem_clara(ambiente):
    fantasma = novo_paciente(99)
    with pytest.raises(AgendamentoException, match="Paciente não encontrado"):
        solicitar(ambiente, paciente=fantasma)


def test_profissional_inexistente_gera_mensagem_clara(ambiente):
    fantasma = novo_medico(99)
    with pytest.raises(AgendamentoException, match="Profissional não encontrado"):
        solicitar(ambiente, profissional=fantasma)


def test_conflito_de_horario_para_o_mesmo_profissional(ambiente):
    solicitar(ambiente, paciente=ambiente.pac, profissional=ambiente.med)
    with pytest.raises(AgendamentoException, match="este profissional"):
        solicitar(ambiente, paciente=ambiente.pac2, profissional=ambiente.med)


def test_conflito_de_horario_para_o_mesmo_paciente(ambiente):
    solicitar(ambiente, paciente=ambiente.pac, profissional=ambiente.med)
    with pytest.raises(AgendamentoException, match="este paciente"):
        solicitar(ambiente, paciente=ambiente.pac, profissional=ambiente.med2)


def test_visita_domiciliar_sem_mobilidade_reduzida_falha(ambiente):
    with pytest.raises(AgendamentoException, match="mobilidade reduzida"):
        solicitar(ambiente, visita_domiciliar=True)


def test_visita_domiciliar_com_mobilidade_reduzida_funciona(ambiente):
    ag = solicitar(ambiente, paciente=ambiente.pac_mobilidade, visita_domiciliar=True)
    assert ag.visita_domiciliar is True


def test_visita_domiciliar_deve_ser_booleano(ambiente):
    with pytest.raises(ValueError):
        solicitar(ambiente, paciente=ambiente.pac_mobilidade, visita_domiciliar="sim")


def test_ids_sao_gerados_em_sequencia(ambiente):
    assert solicitar(ambiente, data=HORA).id == 1
    assert solicitar(ambiente, data=HORA + timedelta(hours=1)).id == 2


def test_cancelado_libera_o_horario(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.cancelar(ag.id, "desistiu", agora=HORA - timedelta(days=1))
    assert solicitar(ambiente).status is S.SOLICITADO


# ---------- cancelamento e prazo ----------
def test_cancelamento_fora_do_prazo_falha(ambiente):
    ag = solicitar(ambiente)
    agora = HORA - CANCELAMENTO_ANTECEDENCIA_MINIMA + timedelta(minutes=1)
    with pytest.raises(AgendamentoException, match="fora do prazo"):
        ambiente.svc.cancelar(ag.id, "motivo", agora=agora)
    assert ag.status is S.SOLICITADO


def test_cancelamento_dentro_do_prazo_funciona(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.cancelar(ag.id, "motivo", agora=HORA - CANCELAMENTO_ANTECEDENCIA_MINIMA)
    assert ag.status is S.CANCELADO
    assert ag.motivo_cancelamento == "motivo"


def test_cancelamento_sem_motivo_falha(ambiente):
    ag = solicitar(ambiente)
    with pytest.raises(AgendamentoException, match="motivo"):
        ambiente.svc.cancelar(ag.id, "", agora=HORA - timedelta(days=1))


def test_cancelar_estado_final_informa_transicao_invalida(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.cancelar(ag.id, "motivo", agora=HORA - timedelta(days=1))
    with pytest.raises(AgendamentoException, match="Transição inválida"):
        ambiente.svc.cancelar(ag.id, "outro", agora=HORA - timedelta(days=1))


# ---------- operações por id ----------
def test_confirmar_e_concluir_por_id(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.confirmar(ag.id)
    assert ag.status is S.CONFIRMADO
    ambiente.svc.concluir(ag.id)
    assert ag.status is S.CONCLUIDO


def test_operacao_com_id_inexistente_gera_mensagem_clara(ambiente):
    with pytest.raises(AgendamentoException, match="não encontrado"):
        ambiente.svc.confirmar(999)


# ---------- reagendar ----------
def test_reagendar_para_horario_livre(ambiente):
    ag = solicitar(ambiente)
    nova = HORA + timedelta(days=1)
    ambiente.svc.reagendar(ag.id, nova)
    assert ag.data_hora == nova
    assert ag.status is S.SOLICITADO


def test_reagendar_recusa_horario_ocupado_por_outro_agendamento(ambiente):
    ag = solicitar(ambiente, paciente=ambiente.pac, profissional=ambiente.med, data=HORA)
    solicitar(ambiente, paciente=ambiente.pac2, profissional=ambiente.med,
              data=HORA + timedelta(days=1))
    with pytest.raises(AgendamentoException, match="este profissional"):
        ambiente.svc.reagendar(ag.id, HORA + timedelta(days=1))


def test_reagendar_para_o_mesmo_horario_nao_conflita_consigo_mesmo(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.reagendar(ag.id, HORA)
    assert ag.data_hora == HORA


# ---------- listar do paciente ----------
def test_listar_do_paciente_pelo_cpf(ambiente):
    ag = solicitar(ambiente, paciente=ambiente.pac)
    solicitar(ambiente, paciente=ambiente.pac2, profissional=ambiente.med2)
    assert ambiente.svc.listar_do_paciente(ambiente.pac.cpf) == [ag]


def test_listar_do_paciente_com_cpf_inexistente_falha(ambiente):
    with pytest.raises(AgendamentoException, match="Paciente não encontrado"):
        ambiente.svc.listar_do_paciente("00000000000")


# ---------- notificação (Observer) ----------
def test_paciente_recebe_notificacao_em_confirmar_cancelar_e_reagendar(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.confirmar(ag.id)
    ambiente.svc.reagendar(ag.id, HORA + timedelta(days=1))
    ambiente.svc.cancelar(ag.id, "motivo", agora=HORA - timedelta(days=5))
    caixa = ambiente.pac.caixa_de_entrada
    assert len(caixa) == 3
    assert "foi confirmado" in caixa[0]
    assert "foi reagendado" in caixa[1]
    assert "foi cancelado" in caixa[2]


def test_paciente_nao_recebe_notificacao_de_agendamento_de_outro(ambiente):
    solicitar(ambiente, paciente=ambiente.pac2, profissional=ambiente.med2)
    ag = solicitar(ambiente, paciente=ambiente.pac, profissional=ambiente.med)
    ambiente.svc.confirmar(ag.id)
    assert ambiente.pac2.caixa_de_entrada == ()


# ---------- triagem ----------
def test_iniciar_triagem_cria_pela_fabrica_e_vincula(ambiente):
    svc = AgendamentoService(
        AgendamentoRepository(), ambiente.usuarios, lambda ag: {"de": ag.id}
    )
    ag = svc.solicitar(ambiente.pac, ambiente.med, UNIDADE, HORA)
    svc.confirmar(ag.id)
    triagem = svc.iniciar_triagem(ag)
    assert triagem == {"de": ag.id}
    assert ag.triagem is triagem


def test_iniciar_triagem_exige_agendamento_confirmado(ambiente):
    svc = AgendamentoService(
        AgendamentoRepository(), ambiente.usuarios, lambda ag: object()
    )
    ag = svc.solicitar(ambiente.pac, ambiente.med, UNIDADE, HORA)
    with pytest.raises(AgendamentoException, match="confirmado"):
        svc.iniciar_triagem(ag)


def test_iniciar_triagem_sem_fabrica_falha(ambiente):
    ag = solicitar(ambiente)
    ambiente.svc.confirmar(ag.id)
    with pytest.raises(AgendamentoException, match="fábrica"):
        ambiente.svc.iniciar_triagem(ag)


def test_repositorios_sao_obrigatorios():
    with pytest.raises(ValueError):
        AgendamentoService(None, UsuariosEmMemoria())
    with pytest.raises(ValueError):
        AgendamentoService(AgendamentoRepository(), None)