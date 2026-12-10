from src.services.prioridade.priorizavel import Priorizavel

# Considera pessoa idosa quem tem 60 anos ou mais (Lei nº 10.741/2003).
IDADE_MINIMA_IDOSO = 60
# Bônus sugerido pelo projeto para prioridade da pessoa idosa.
BONUS_IDOSO = 10


class PrioridadeIdoso(Priorizavel):
    """Acrescenta bônus à pessoa com idade igual ou superior a 60 anos."""

    def calcular(self, triagem, paciente) -> int:
        idade = paciente.idade
        if isinstance(idade, bool) or not isinstance(idade, int) or idade < 0:
            raise ValueError("A idade do paciente deve ser um inteiro não negativo.")
        return BONUS_IDOSO if idade >= IDADE_MINIMA_IDOSO else 0
