from src.services.prioridade.priorizavel import Priorizavel

# Bônus sugerido pelo projeto para pacientes com mobilidade reduzida.
BONUS_MOBILIDADE_REDUZIDA = 10


class PrioridadeMobilidadeReduzida(Priorizavel):
    """Acrescenta bônus ao paciente com mobilidade reduzida."""

    def calcular(self, triagem, paciente) -> int:
        mobilidade_reduzida = paciente.mobilidade_reduzida
        if not isinstance(mobilidade_reduzida, bool):
            raise ValueError("A mobilidade reduzida deve ser informada como booleano.")
        return BONUS_MOBILIDADE_REDUZIDA if mobilidade_reduzida else 0
