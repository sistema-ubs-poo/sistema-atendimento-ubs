"""Repositório de acesso a dados para usuários persistidos em JSON."""

from typing import Any

from src.models.usuarios.atendente import Atendente
from src.models.usuarios.enfermeiro import Enfermeiro
from src.models.usuarios.medico import Medico
from src.models.usuarios.paciente import Paciente
from src.models.usuarios.usuario import Usuario
from src.repositories.persistencia_json import RepositorioJson
from src.services.usuario_factory import UsuarioFactory


class UsuarioRepository(RepositorioJson):
    """Repositório responsável por persistir e consultar usuários em JSON."""

    def __init__(self, nome_arquivo: str = "usuarios.json") -> None:
        """Inicializa o repositório apontando para o arquivo JSON em data/."""
        super().__init__(nome_arquivo)

    @staticmethod
    def _limpar_cpf(cpf: str) -> str:
        """Mantém apenas os dígitos do CPF para comparação consistente."""
        return "".join(c for c in str(cpf) if c.isdigit())

    def _para_dict(self, entidade: Usuario) -> dict[str, Any]:
        """Converte qualquer subclasse concreta de Usuario em dicionário serializável."""
        dados: dict[str, Any] = {
            "tipo": type(entidade).__name__.lower(),
            "id": entidade.id,
            "cpf": entidade.cpf,
            "nome": entidade.nome,
            "telefone": entidade.telefone,
            "senha_hash": entidade.senha_hash,
            "ativo": entidade.ativo,
        }

        if isinstance(entidade, Paciente):
            dados.update(
                {
                    "cartao_sus": entidade.cartao_sus,
                    "data_nascimento": entidade.data_nascimento.isoformat(),
                    "endereco": entidade.endereco,
                    "mobilidade_reduzida": entidade.mobilidade_reduzida,
                }
            )
        elif isinstance(entidade, Atendente):
            dados.update(
                {
                    "matricula": entidade.matricula,
                    "setor": entidade.setor,
                }
            )
        elif isinstance(entidade, Medico):
            dados.update(
                {
                    "crm": entidade.crm,
                    "especialidade": entidade.especialidade,
                    "turno_atendimento": entidade.turno_atendimento,
                }
            )
        elif isinstance(entidade, Enfermeiro):
            dados.update(
                {
                    "coren": entidade.coren,
                    "especialidade": entidade.especialidade,
                    "turno_atendimento": entidade.turno_atendimento,
                }
            )

        return dados

    def _de_dict(self, dados: dict[str, Any]) -> Usuario:
        """Reconstrói a subclasse concreta de Usuario a partir do dicionário JSON."""
        payload = dict(dados)
        tipo = payload.pop("tipo")
        return UsuarioFactory.criar(tipo, payload)

    def buscar_por_cpf(self, cpf: str) -> Usuario | None:
        """Devolve o usuário cadastrado com o CPF informado, ou None se não existir."""
        cpf_limpo = self._limpar_cpf(cpf)
        if not cpf_limpo:
            return None
        for usuario in self.listar():
            if self._limpar_cpf(usuario.cpf) == cpf_limpo:
                return usuario
        return None