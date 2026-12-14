
from datetime import date, timedelta

from .documento_clinico import DocumentoClinico


class ReceitaMedica(DocumentoClinico):
    """
    Representa uma receita médica emitida por um profissional de saúde.
    """

    def __init__(
        self,
        id: int,
        data_emissao: date,
        observacoes: str,
        profissional_emissor,
        medicamentos_prescritos: list,
        posologia: str,
        validade_dias: int,
        uso_continuo: bool = False
    ):
        """
        Inicializa uma receita médica.

        Args:
            medicamentos_prescritos: Lista de medicamentos prescritos.
            posologia: Orientações de uso dos medicamentos.
            validade_dias: Quantidade de dias de validade da receita.
            uso_continuo: Indica se o medicamento é de uso contínuo.

        Raises:
            ValueError: Se os dados específicos da receita forem inválidos.
        """
        super().__init__(
            id,
            data_emissao,
            observacoes,
            profissional_emissor
        )

        if not isinstance(medicamentos_prescritos, list) or not medicamentos_prescritos:
            raise ValueError("A receita deve possuir pelo menos um medicamento.")

        if not isinstance(posologia, str) or not posologia.strip():
            raise ValueError("A posologia não pode ser vazia.")

        if not isinstance(validade_dias, int) or validade_dias <= 0:
            raise ValueError("A validade deve ser um número inteiro positivo.")

        if not isinstance(uso_continuo, bool):
            raise ValueError("Uso contínuo deve ser um valor booleano.")

        self._medicamentos_prescritos = medicamentos_prescritos.copy()
        self._posologia = posologia
        self._validade_dias = validade_dias
        self._uso_continuo = uso_continuo

    @property
    def medicamentos_prescritos(self):
        """Retorna a lista de medicamentos prescritos."""
        return self._medicamentos_prescritos.copy()

    @property
    def posologia(self):
        """Retorna as orientações de uso dos medicamentos."""
        return self._posologia

    @property
    def validade_dias(self):
        """Retorna a validade da receita em dias."""
        return self._validade_dias

    @property
    def uso_continuo(self):
        """Indica se a receita é de uso contínuo."""
        return self._uso_continuo

    def esta_dentro_da_validade(self) -> bool:
        """
        Verifica se a receita ainda está dentro do prazo de validade.

        Returns:
            bool: True se a receita ainda estiver válida.
        """
        data_limite = self._data_emissao + timedelta(
            days=self._validade_dias
        )

        return date.today() <= data_limite

    def gerar_resumo(self) -> str:
        """
        Gera um resumo textual da receita médica.

        Returns:
            str: Resumo com as informações principais da receita.
        """
        medicamentos = ", ".join(
            str(medicamento)
            for medicamento in self._medicamentos_prescritos
        )

        tipo_uso = "Uso contínuo" if self._uso_continuo else "Uso não contínuo"

        return (
            f"Receita Médica #{self._id} | "
            f"Emissão: {self._data_emissao} | "
            f"Medicamentos: {medicamentos} | "
            f"Posologia: {self._posologia} | "
            f"Validade: {self._validade_dias} dias | "
            f"{tipo_uso}"
        )
