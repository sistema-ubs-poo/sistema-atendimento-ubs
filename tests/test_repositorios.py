import tempfile
import unittest
from pathlib import Path
from datetime import datetime
from types import SimpleNamespace

from src.repositories import persistencia_json
from src.repositories.base_repository import BaseRepository
from src.repositories.persistencia_json import RepositorioJson
from src.repositories.repositorio_em_memoria import RepositorioEmMemoria
from src.models.clinica.agendamento import Agendamento, StatusAgendamento
from src.repositories.agendamento_repository import AgendamentoRepository
from src.repositories.base_repository import BaseRepository

S = StatusAgendamento
HORA = datetime(2030, 1, 1, 8)


class Pessoa:
    def __init__(self, id, nome):
        self.id = id
        self.nome = nome


class PessoaRepositorio(RepositorioJson):
    def __init__(self):
        super().__init__("pessoas_teste.json")

    def _para_dict(self, entidade):
        return {"id": entidade.id, "nome": entidade.nome}

    def _de_dict(self, dados):
        return Pessoa(dados["id"], dados["nome"])


class TestBaseRepository(unittest.TestCase):
    def test_e_abstrata(self):
        with self.assertRaises(TypeError):
            BaseRepository()


class TestEmMemoria(unittest.TestCase):
    def test_crud(self):
        repo = RepositorioEmMemoria()
        repo.salvar(Pessoa(1, "Ana"))
        self.assertEqual(repo.buscar_por_id(1).nome, "Ana")
        self.assertEqual(len(repo.listar()), 1)
        self.assertTrue(repo.remover(1))
        self.assertFalse(repo.remover(1))
        self.assertIsNone(repo.buscar_por_id(1))


class TestJson(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._original = persistencia_json.DATA_DIR
        persistencia_json.DATA_DIR = Path(self._tmp.name)
        self.repo = PessoaRepositorio()

    def tearDown(self):
        persistencia_json.DATA_DIR = self._original
        self._tmp.cleanup()

    def test_arquivo_inexistente_devolve_lista_vazia(self):
        self.assertEqual(self.repo.listar(), [])

    def test_salva_e_recarrega(self):
        self.repo.salvar(Pessoa(1, "Ana"))
        self.repo.salvar(Pessoa(2, "Bia"))
        novo = PessoaRepositorio()  # simula reabrir o programa
        self.assertEqual([p.nome for p in novo.listar()], ["Ana", "Bia"])

    def test_atualiza_sem_duplicar(self):
        self.repo.salvar(Pessoa(1, "Ana"))
        self.repo.salvar(Pessoa(1, "Ana Maria"))
        self.assertEqual(len(self.repo.listar()), 1)
        self.assertEqual(self.repo.buscar_por_id(1).nome, "Ana Maria")

    def test_remover(self):
        self.repo.salvar(Pessoa(1, "Ana"))
        self.assertTrue(self.repo.remover(1))
        self.assertFalse(self.repo.remover(1))

    def test_arquivo_vazio(self):
        (persistencia_json.DATA_DIR / "pessoas_teste.json").write_text("")
        self.assertEqual(self.repo.listar(), [])

    def test_arquivo_corrompido(self):
        (persistencia_json.DATA_DIR / "pessoas_teste.json").write_text("{ruim")
        self.assertEqual(self.repo.listar(), [])


if __name__ == "__main__":
    unittest.main()


    """Testes do AgendamentoRepository (armazenamento e consultas)."""

def paciente(id=1):
    return SimpleNamespace(id=id)


def profissional(id=10):
    return SimpleNamespace(id=id)


def novo(id=1, pac=None, prof=None, data=HORA):
    return Agendamento(
        id, pac or paciente(), prof or profissional(), SimpleNamespace(id=100),
        data, "consulta",
    )


def test_repositorio_implementa_base_repository():
    assert issubclass(AgendamentoRepository, BaseRepository)


def test_crud_do_contrato_base():
    repo = AgendamentoRepository()
    ag = novo(id=7)
    repo.salvar(ag)
    assert repo.buscar_por_id(7) is ag
    assert repo.listar() == [ag]
    assert repo.remover(7) is True
    assert repo.remover(7) is False
    assert repo.buscar_por_id(7) is None


def test_consultas_por_paciente_profissional_e_status():
    repo = AgendamentoRepository()
    p1, p2 = paciente(1), paciente(2)
    r1, r2 = profissional(10), profissional(11)
    a = novo(id=1, pac=p1, prof=r1, data=datetime(2030, 1, 1, 8))
    b = novo(id=2, pac=p2, prof=r1, data=datetime(2030, 1, 1, 9))
    c = novo(id=3, pac=p1, prof=r2, data=datetime(2030, 1, 1, 10))
    b.confirmar()
    for ag in (a, b, c):
        repo.salvar(ag)
    assert repo.listar_por_paciente(p1) == [a, c]
    assert repo.listar_por_profissional(r1) == [a, b]
    assert repo.listar_por_status(S.CONFIRMADO) == [b]
    assert repo.listar_por_status(S.SOLICITADO) == [a, c]


def test_conflito_identifica_profissional_ou_paciente():
    repo = AgendamentoRepository()
    repo.salvar(novo(id=1, pac=paciente(1), prof=profissional(10)))
    assert repo.conflito(profissional(10), HORA) == "profissional"
    assert repo.conflito(profissional(11), HORA, paciente(1)) == "paciente"
    assert repo.conflito(profissional(11), HORA, paciente(2)) is None
    assert repo.conflito(profissional(10), datetime(2030, 2, 1, 8)) is None


def test_existe_conflito_retorna_bool():
    repo = AgendamentoRepository()
    repo.salvar(novo(id=1, prof=profissional(10)))
    assert repo.existe_conflito(profissional(10), HORA) is True
    assert repo.existe_conflito(profissional(11), HORA) is False


def test_ignorar_id_exclui_o_proprio_agendamento():
    repo = AgendamentoRepository()
    repo.salvar(novo(id=1, prof=profissional(10)))
    assert repo.existe_conflito(profissional(10), HORA, ignorar_id=1) is False


def test_agendamento_cancelado_nao_gera_conflito():
    repo = AgendamentoRepository()
    ag = novo(id=1, prof=profissional(10))
    ag.cancelar("motivo")
    repo.salvar(ag)
    assert repo.existe_conflito(profissional(10), HORA) is False