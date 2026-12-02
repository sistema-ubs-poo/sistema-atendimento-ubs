"""Serviço de autenticação, cadastro, troca de senha e controle de perfil."""

import unicodedata
from typing import Any

from src.exceptions.autenticacao_exception import AutenticacaoException
from src.exceptions.sru_exception import SRUException
from src.models.usuarios.usuario import Usuario
from src.repositories.base_repository import BaseRepository
from src.services.usuario_factory import UsuarioFactory


def _normalizar_perfil(texto: str) -> str:
    """Remove acentos e converte o nome do perfil para minúsculo."""
    sem_acento = unicodedata.normalize("NFD", str(texto))
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.strip().lower()


class AuthService:
    """Orquestra cadastro, autenticação, alteração de senha e permissões."""

    def __init__(self, usuario_repository: BaseRepository) -> None:
        """Recebe o repositório de usuários por injeção de dependência."""
        if usuario_repository is None:
            raise ValueError("O repositório de usuários é obrigatório.")
        self._usuario_repository = usuario_repository

    def cadastrar(self, tipo: str, dados: dict[str, Any]) -> Usuario:
        """Cadastra um novo usuário garantindo unicidade de CPF e senha válida."""
        if not isinstance(dados, dict):
            raise SRUException("Os dados de cadastro devem ser um dicionário.")

        cpf = dados.get("cpf")
        if not cpf or not str(cpf).strip():
            raise SRUException("O CPF é obrigatório para o cadastro.")

        senha = dados.get("senha")
        senha_hash = dados.get("senha_hash")
        if (not senha or not str(senha).strip()) and not senha_hash:
            raise AutenticacaoException("A senha é obrigatória para o cadastro.")

        if self._usuario_repository.buscar_por_cpf(str(cpf)) is not None:
            raise SRUException("Já existe um usuário cadastrado com o CPF informado.")

        usuario = UsuarioFactory.criar(tipo, dados)
        return self._usuario_repository.salvar(usuario)

    def login(self, cpf: str, senha: str) -> Usuario:
        """Autentica um usuário por CPF e senha, verificando se a conta está ativa."""
        if not cpf or not str(cpf).strip() or not senha or not str(senha):
            raise AutenticacaoException("CPF ou senha inválidos.")

        usuario = self._usuario_repository.buscar_por_cpf(str(cpf))
        if usuario is None:
            raise AutenticacaoException("CPF ou senha inválidos.")

        if not usuario.ativo:
            raise AutenticacaoException(
                "Conta de usuário inativa. Procure a recepção da UBS."
            )

        if not usuario.verificar_senha(str(senha)):
            raise AutenticacaoException("CPF ou senha inválidos.")

        return usuario

    def alterar_senha(self, cpf: str, senha_atual: str, nova_senha: str) -> Usuario:
        """Altera a senha do usuário após validar a senha atual."""
        if not nova_senha or len(str(nova_senha).strip()) < 4:
            raise AutenticacaoException(
                "A nova senha deve ter pelo menos 4 caracteres."
            )

        usuario = self.login(cpf, senha_atual)
        usuario.alterar_senha(str(senha_atual), str(nova_senha))
        return self._usuario_repository.salvar(usuario)

    def verificar_permissao(self, usuario: Usuario, perfil_exigido: str) -> bool:
        """Verifica se o usuário possui o perfil exigido para executar a operação."""
        if usuario is None:
            raise AutenticacaoException("Usuário não autenticado.")

        if not usuario.ativo:
            raise AutenticacaoException("Conta de usuário inativa.")

        perfil_esperado = _normalizar_perfil(perfil_exigido)
        perfil_atual = _normalizar_perfil(type(usuario).__name__)

        if perfil_atual != perfil_esperado:
            raise AutenticacaoException(
                f"Acesso negado: esta operação exige perfil '{perfil_exigido}'."
            )
        return True