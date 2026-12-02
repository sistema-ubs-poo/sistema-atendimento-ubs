"""Fábrica para instanciação desacoplada dos diferentes perfis de usuário."""

import unicodedata
from typing import Any
from uuid import uuid4

from src.exceptions.sru_exception import SRUException
from src.models.usuarios.atendente import Atendente
from src.models.usuarios.enfermeiro import Enfermeiro
from src.models.usuarios.medico import Medico
from src.models.usuarios.paciente import Paciente
from src.models.usuarios.usuario import Usuario


def _normalizar_tipo(tipo: str) -> str:
    """Remove acentos, espaços extras e converte o tipo para minúsculo."""
    sem_acento = unicodedata.normalize("NFD", str(tipo))
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.strip().lower()


class UsuarioFactory:
    """Factory Method responsável por instanciar usuários a partir do tipo e dados."""

    TIPOS_VALIDOS = ("paciente", "atendente", "medico", "enfermeiro")

    @classmethod
    def criar(cls, tipo: str, dados: dict[str, Any]) -> Usuario:
        """Cria e retorna o objeto concreto correspondente ao tipo de usuário informado."""
        if not tipo or not str(tipo).strip():
            raise SRUException(
                f"Tipo de usuário não informado. Tipos aceitos: {', '.join(cls.TIPOS_VALIDOS)}."
            )

        if not isinstance(dados, dict):
            raise SRUException("Os dados do usuário devem ser fornecidos em um dicionário.")

        tipo_normalizado = _normalizar_tipo(tipo)
        if tipo_normalizado not in cls.TIPOS_VALIDOS:
            raise SRUException(
                f"Tipo de usuário desconhecido: '{tipo}'. "
                f"Tipos aceitos: {', '.join(cls.TIPOS_VALIDOS)}."
            )

        payload = dict(dados)
        payload.setdefault("id", str(uuid4()))

        try:
            if tipo_normalizado == "paciente":
                return cls._criar_paciente(payload)
            if tipo_normalizado == "atendente":
                return cls._criar_atendente(payload)
            if tipo_normalizado == "medico":
                return cls._criar_medico(payload)
            return cls._criar_enfermeiro(payload)
        except KeyError as erro:
            campo = erro.args[0]
            raise SRUException(
                f"Campo obrigatório ausente para cadastro de '{tipo_normalizado}': '{campo}'."
            ) from erro

    @staticmethod
    def _criar_paciente(dados: dict[str, Any]) -> Paciente:
        return Paciente(
            id=dados["id"],
            cpf=dados["cpf"],
            nome=dados["nome"],
            telefone=dados["telefone"],
            cartao_sus=dados["cartao_sus"],
            data_nascimento=dados["data_nascimento"],
            endereco=dados["endereco"],
            mobilidade_reduzida=dados.get("mobilidade_reduzida", False),
            senha=dados.get("senha"),
            senha_hash=dados.get("senha_hash"),
            ativo=dados.get("ativo", True),
            prontuario=dados.get("prontuario"),
        )

    @staticmethod
    def _criar_atendente(dados: dict[str, Any]) -> Atendente:
        return Atendente(
            id=dados["id"],
            cpf=dados["cpf"],
            nome=dados["nome"],
            telefone=dados["telefone"],
            matricula=dados["matricula"],
            setor=dados["setor"],
            senha=dados.get("senha"),
            senha_hash=dados.get("senha_hash"),
            ativo=dados.get("ativo", True),
        )

    @staticmethod
    def _criar_medico(dados: dict[str, Any]) -> Medico:
        return Medico(
            id=dados["id"],
            cpf=dados["cpf"],
            nome=dados["nome"],
            telefone=dados["telefone"],
            crm=dados["crm"],
            especialidade=dados["especialidade"],
            turno_atendimento=dados["turno_atendimento"],
            senha=dados.get("senha"),
            senha_hash=dados.get("senha_hash"),
            ativo=dados.get("ativo", True),
        )

    @staticmethod
    def _criar_enfermeiro(dados: dict[str, Any]) -> Enfermeiro:
        return Enfermeiro(
            id=dados["id"],
            cpf=dados["cpf"],
            nome=dados["nome"],
            telefone=dados["telefone"],
            coren=dados["coren"],
            especialidade=dados["especialidade"],
            turno_atendimento=dados["turno_atendimento"],
            senha=dados.get("senha"),
            senha_hash=dados.get("senha_hash"),
            ativo=dados.get("ativo", True),
        )