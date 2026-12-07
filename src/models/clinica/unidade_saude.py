"""UnidadeSaude: a UBS, que oferece serviços e gerencia medicamentos."""

import re
from datetime import date

# CNES: código de 7 dígitos numéricos, sem pontuação.
_PADRAO_CNES = re.compile(r"\d{7}")


class UnidadeSaude:
    """Representa uma Unidade Básica de Saúde.

    Agregação com `Medicamento`: a unidade apenas referencia os
    medicamentos que gerencia. Eles são criados fora e continuam
    existindo se removidos da unidade.

    Contrato de medicamento (duck typing, a confirmar na Issue 9):
    cada objeto precisa ter `quantidade` (int) e `validade` (date).
    """

    def __init__(self, id, cnes: str, nome: str, endereco: str) -> None:
        """Cria a unidade validando o CNES."""
        self._id = id
        self._cnes = self._validar_cnes(cnes)
        self._nome = nome
        self._endereco = endereco
        self._servicos_disponiveis: list[str] = []
        self._medicamentos: list = []

    # ---------- propriedades ----------
    @property
    def id(self):
        """Identificador da unidade."""
        return self._id

    @property
    def cnes(self) -> str:
        """Código CNES (7 dígitos)."""
        return self._cnes

    @property
    def nome(self):
        """Nome da unidade."""
        return self._nome

    @property
    def endereco(self):
        """Endereço da unidade."""
        return self._endereco

    @property
    def servicos_disponiveis(self) -> tuple[str, ...]:
        """Cópia somente leitura dos serviços oferecidos."""
        return tuple(self._servicos_disponiveis)

    @property
    def medicamentos(self) -> tuple:
        """Cópia somente leitura dos medicamentos gerenciados."""
        return tuple(self._medicamentos)

    # ---------- serviços ----------
    def adicionar_servico(self, servico: str) -> bool:
        """Adiciona um serviço. Devolve False se já existia (sem duplicar)."""
        if not servico or not str(servico).strip():
            raise ValueError("O serviço não pode ser vazio.")
        nome = str(servico).strip()
        if self.possui_servico(nome):
            return False
        self._servicos_disponiveis.append(nome)
        return True

    def possui_servico(self, servico: str) -> bool:
        """Verifica se a unidade oferece o serviço, ignorando maiúsculas."""
        if not servico or not str(servico).strip():
            return False
        alvo = str(servico).strip().casefold()
        return any(s.casefold() == alvo for s in self._servicos_disponiveis)

    # ---------- medicamentos (agregação) ----------
    def adicionar_medicamento(self, medicamento) -> None:
        """Passa a gerenciar um medicamento criado fora da unidade."""
        if medicamento is None:
            raise ValueError("Informe um medicamento para adicionar.")
        if not any(m is medicamento for m in self._medicamentos):
            self._medicamentos.append(medicamento)

    def remover_medicamento(self, medicamento) -> bool:
        """Deixa de gerenciar o medicamento. O objeto continua existindo."""
        for i, m in enumerate(self._medicamentos):
            if m is medicamento:
                del self._medicamentos[i]
                return True
        return False

    def listar_estoque_disponivel(self, hoje: date | None = None) -> list:
        """Medicamentos com quantidade > 0 e validade não vencida."""
        hoje = date.today() if hoje is None else hoje
        return [
            m for m in self._medicamentos
            if m.quantidade > 0 and m.validade >= hoje
        ]

    # ---------- validação ----------
    @staticmethod
    def _validar_cnes(valor) -> str:
        texto = str(valor).strip() if valor is not None else ""
        if not _PADRAO_CNES.fullmatch(texto):
            raise ValueError("CNES deve ter exatamente 7 dígitos numéricos.")
        return texto