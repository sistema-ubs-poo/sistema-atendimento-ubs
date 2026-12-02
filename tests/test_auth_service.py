import tempfile
import unittest
from pathlib import Path

from src.exceptions.autenticacao_exception import AutenticacaoException
from src.exceptions.sru_exception import SRUException
from src.repositories import persistencia_json
from src.repositories.usuario_repository import UsuarioRepository
from src.services.auth_service import AuthService


def _dados_paciente(cpf: str = "12345678901", ativo: bool = True) -> dict:
    return {
        "cpf": cpf,
        "nome": "Ana Pereira",
        "telefone": "88988887777",
        "cartao_sus": "987654321098765",
        "data_nascimento": "1985-08-20",
        "endereco": "Av. Principal, 50",
        "senha": "segredo123",
        "ativo": ativo,
    }


class TestAuthService(unittest.TestCase):
    def setUp(self):
        self._temp_dir = tempfile.TemporaryDirectory()
        self._data_dir_original = persistencia_json.DATA_DIR
        persistencia_json.DATA_DIR = Path(self._temp_dir.name)
        self.repo = UsuarioRepository("usuarios_teste.json")
        self.auth = AuthService(self.repo)

    def tearDown(self):
        persistencia_json.DATA_DIR = self._data_dir_original
        self._temp_dir.cleanup()

    def test_login_com_sucesso(self):
        self.auth.cadastrar("paciente", _dados_paciente())
        autenticado = self.auth.login("12345678901", "segredo123")
        self.assertEqual(autenticado.nome, "Ana Pereira")

    def test_login_com_senha_errada_nao_expoe_senha(self):
        self.auth.cadastrar("paciente", _dados_paciente())
        with self.assertRaises(AutenticacaoException) as ctx:
            self.auth.login("12345678901", "senha_incorreta")

        mensagem = str(ctx.exception)
        self.assertIn("CPF ou senha inválidos", mensagem)
        self.assertNotIn("segredo123", mensagem)
        self.assertNotIn("senha_incorreta", mensagem)

    def test_login_com_conta_inativa(self):
        self.auth.cadastrar("paciente", _dados_paciente(ativo=False))
        with self.assertRaises(AutenticacaoException):
            self.auth.login("12345678901", "segredo123")

    def test_cadastro_com_cpf_duplicado(self):
        self.auth.cadastrar("paciente", _dados_paciente(cpf="123.456.789-01"))
        with self.assertRaises(SRUException):
            self.auth.cadastrar("paciente", _dados_paciente(cpf="12345678901"))

    def test_acesso_metodo_restrito_de_outro_perfil(self):
        paciente = self.auth.cadastrar("paciente", _dados_paciente())
        with self.assertRaises(AutenticacaoException):
            self.auth.verificar_permissao(paciente, "medico")

    def test_alterar_senha_e_crud_repositorio(self):
        usuario = self.auth.cadastrar("paciente", _dados_paciente())
        self.assertIsNotNone(self.repo.buscar_por_id(usuario.id))
        self.assertEqual(len(self.repo.listar()), 1)

        self.auth.alterar_senha("12345678901", "segredo123", "novaSenha456")
        self.assertEqual(self.auth.login("12345678901", "novaSenha456").id, usuario.id)

        self.assertTrue(self.repo.remover(usuario.id))
        self.assertIsNone(self.repo.buscar_por_id(usuario.id))


if __name__ == "__main__":
    unittest.main()