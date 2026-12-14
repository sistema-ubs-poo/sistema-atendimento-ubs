
"""Prontuário do paciente.

Composição com Paciente (1 para 1) e agregação com DocumentoClinico (1 para 0..*).
"""

import unicodedata
from typing import TYPE_CHECKING, Optional, Union

from ..documentos.documento_clinico import DocumentoClinico

if TYPE_CHECKING:
    from ..usuarios.paciente import Paciente


TIPOS_SANGUINEOS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")


def _limpar(valor: str, campo: str) -> str:
    """Valida um texto e remove espaços excedentes."""
    if not isinstance(valor, str):
        raise TypeError(f"{campo} deve ser um texto.")

    texto = " ".join(valor.split())

    if not texto:
        raise ValueError(f"{campo} não pode ser vazio.")

    return texto


def _chave(texto: str) -> str:
    """Normaliza texto para comparação, ignorando caixa e acentos."""
    decomposto = unicodedata.normalize("NFKD", " ".join(texto.split()))

    return "".join(
        caractere
        for caractere in decomposto
        if not unicodedata.combining(caractere)
    ).casefold()


class Prontuario:
    """Representa o histórico de saúde de um paciente."""

    def __init__(
        self,
        paciente: "Paciente",
        id: Optional[Union[int, str]] = None,
        tipo_sanguineo: Optional[str] = None,
    ) -> None:
        """
        Inicializa o prontuário e o vincula ao paciente.

        Args:
            paciente: Paciente proprietário do prontuário.
            id: Identificador do prontuário. Se omitido, usa o ID do paciente.
            tipo_sanguineo: Tipo sanguíneo ou None se não informado.
        """
        # Import local para evitar importação circular.
        from ..usuarios.paciente import Paciente

        if not isinstance(paciente, Paciente):
            raise TypeError("Prontuario exige um Paciente válido.")

        atual = paciente.prontuario

        if atual is not None and not atual._esta_vazio():
            raise ValueError("O paciente já possui um prontuário com dados.")

        if id is None:
            id = paciente.id

        if (
            isinstance(id, bool)
            or not isinstance(id, (int, str))
            or (isinstance(id, str) and not id.strip())
            or (isinstance(id, int) and id <= 0)
        ):
            raise ValueError("ID do prontuário inválido.")

        self._id = id
        self._paciente = paciente
        self._tipo_sanguineo = None
        self._alergias = []
        self._vacinas = []
        self._documentos = []
        self._substituido = False

        if tipo_sanguineo is not None:
            self.tipo_sanguineo = tipo_sanguineo

        # O prontuário passa a pertencer ao paciente.
        if atual is not None:
            atual._substituido = True

        paciente._prontuario = self

    @property
    def id(self):
        """Retorna o identificador do prontuário."""
        return self._id

    @property
    def paciente(self):
        """Retorna o paciente proprietário."""
        return self._paciente

    @property
    def substituido(self):
        """Indica se o prontuário foi substituído."""
        return self._substituido

    @property
    def tipo_sanguineo(self):
        """Retorna o tipo sanguíneo."""
        return self._tipo_sanguineo

    @tipo_sanguineo.setter
    def tipo_sanguineo(self, valor):
        """Define o tipo sanguíneo após validação."""
        self._exigir_vinculo()

        if not isinstance(valor, str):
            raise TypeError("O tipo sanguíneo deve ser um texto.")

        valor = valor.strip().upper()

        if valor not in TIPOS_SANGUINEOS:
            raise ValueError("Tipo sanguíneo inválido.")

        self._tipo_sanguineo = valor

    @property
    def alergias(self):
        """Retorna as alergias registradas."""
        return tuple(self._alergias)

    @property
    def vacinas(self):
        """Retorna as vacinas registradas."""
        return tuple(self._vacinas)

    @property
    def documentos(self):
        """Retorna os documentos associados ao prontuário."""
        return tuple(self._documentos)

    def _exigir_vinculo(self):
        """Impede alterações em um prontuário substituído."""
        if self._substituido:
            raise ValueError("Este prontuário foi substituído.")

    def _esta_vazio(self):
        """Verifica se o prontuário ainda não possui dados clínicos."""
        return not (
            self._tipo_sanguineo
            or self._alergias
            or self._vacinas
            or self._documentos
        )

    def adicionar_documento(self, doc: DocumentoClinico) -> bool:
        """
        Adiciona um documento clínico ao prontuário.

        Retorna False caso o mesmo objeto já esteja associado.
        """
        self._exigir_vinculo()

        if not isinstance(doc, DocumentoClinico):
            raise TypeError("Apenas documentos clínicos podem ser adicionados.")

        if any(documento is doc for documento in self._documentos):
            return False

        self._documentos.append(doc)
        return True

    def remover_documento(self, doc: DocumentoClinico) -> bool:
        """
        Remove a associação com um documento.

        O documento continua existindo fora do prontuário.
        """
        self._exigir_vinculo()

        for indice, documento in enumerate(self._documentos):
            if documento is doc:
                del self._documentos[indice]
                return True

        return False

    def _registrar(self, lista, valor, campo):
        """Registra um texto sem permitir duplicatas."""
        self._exigir_vinculo()
        texto = _limpar(valor, campo)

        if any(_chave(item) == _chave(texto) for item in lista):
            return False

        lista.append(texto)
        return True

    def registrar_alergia(self, alergia: str) -> bool:
        """Registra uma alergia, evitando duplicatas."""
        return self._registrar(self._alergias, alergia, "alergia")

    def registrar_vacina(self, vacina: str) -> bool:
        """Registra uma vacina, evitando duplicatas."""
        return self._registrar(self._vacinas, vacina, "vacina")

    def verificar_alerta_alergia(self, medicamento) -> Optional[str]:
        """
        Verifica se o princípio ativo consta nas alergias.

        Aceita uma string ou um objeto com o atributo principio_ativo.
        """
        if isinstance(medicamento, str):
            principio = medicamento
        else:
            principio = getattr(medicamento, "principio_ativo", None)

        principio = _limpar(principio, "principio_ativo")

        for alergia in self._alergias:
            if _chave(alergia) == _chave(principio):
                return (
                    f"ALERTA: paciente com alergia registrada a {alergia}."
                )

        return None

    def consultar_historico_completo(self) -> str:
        """
        Retorna o histórico clínico completo do paciente.

        Utiliza gerar_resumo() de cada documento, aplicando polimorfismo.
        """
        nome = getattr(self._paciente, "nome", "não informado")

        linhas = [
            f"Prontuário #{self._id} - Paciente: {nome}",
            f"Tipo sanguíneo: {self._tipo_sanguineo or 'não informado'}",
            f"Alergias: {', '.join(self._alergias) or 'nenhuma registrada'}",
            f"Vacinas: {', '.join(self._vacinas) or 'nenhuma registrada'}",
            "Documentos clínicos:",
        ]

        if not self._documentos:
            linhas.append("Nenhum documento registrado.")

        for documento in self._documentos:
            linhas.append(documento.gerar_resumo())

        return "\n".join(linhas)
