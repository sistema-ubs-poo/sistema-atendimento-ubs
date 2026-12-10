"""Módulo que define a classe abstrata ProfissionalSaude."""

from abc import abstractmethod
from datetime import datetime
from typing import Any

from src.exceptions.autenticacao_exception import AutenticacaoException
from src.models.usuarios.usuario import Usuario


class ProfissionalSaude(Usuario):
    """Classe abstrata que representa um profissional de saúde da equipe clínica da UBS."""

    TURNOS_VALIDOS: dict[str, tuple[int, int]] = {
        "manha": (7, 13),   # 07:00 às 12:59
        "tarde": (13, 19),  # 13:00 às 18:59
        "noite": (19, 23),  # 19:00 às 22:59
    }

    def __init__(
        self,
        id: str,
        cpf: str,
        nome: str,
        telefone: str,
        registro_conselho: str,
        especialidade: str,
        turno_atendimento: str,
        senha: str | None = None,
        senha_hash: str | None = None,
        ativo: bool = True,
    ) -> None:
        """Inicializa um profissional de saúde validando seus atributos específicos."""
        super().__init__(
            id=id,
            cpf=cpf,
            nome=nome,
            telefone=telefone,
            senha=senha,
            senha_hash=senha_hash,
            ativo=ativo,
        )
        self.registro_conselho = registro_conselho
        self.especialidade = especialidade
        self.turno_atendimento = turno_atendimento

    @property
    def registro_conselho(self) -> str:
        """Retorna o número de registro no conselho profissional (CRM ou COREN)."""
        return self._registro_conselho

    @registro_conselho.setter
    def registro_conselho(self, valor: str) -> None:
        if not valor or not str(valor).strip():
            raise ValueError("O registro no conselho profissional não pode ser vazio.")
        self._registro_conselho = str(valor).strip().upper()

    @property
    def especialidade(self) -> str:
        """Retorna a especialidade clínica do profissional."""
        return self._especialidade

    @especialidade.setter
    def especialidade(self, valor: str) -> None:
        if not valor or not str(valor).strip():
            raise ValueError("A especialidade do profissional não pode ser vazia.")
        self._especialidade = str(valor).strip()

    @property
    def turno_atendimento(self) -> str:
        """Retorna o turno de atendimento normalizado ('manha', 'tarde' ou 'noite')."""
        return self._turno_atendimento

    @turno_atendimento.setter
    def turno_atendimento(self, valor: str) -> None:
        if not valor or not str(valor).strip():
            raise ValueError("O turno de atendimento não pode ser vazio.")
        turno_normalizado = str(valor).strip().lower().replace("ã", "a")
        if turno_normalizado not in self.TURNOS_VALIDOS:
            raise ValueError(
                f"Turno inválido: '{valor}'. Valores aceitos: manhã, tarde ou noite."
            )
        self._turno_atendimento = turno_normalizado

    def validar_horario_atendimento(self, data_hora: datetime) -> bool:
        """Verifica se a data/hora informada está dentro do turno do profissional."""
        if not isinstance(data_hora, datetime):
            raise TypeError("O parâmetro data_hora deve ser uma instância de datetime.")
        hora_inicio, hora_fim = self.TURNOS_VALIDOS[self._turno_atendimento]
        return hora_inicio <= data_hora.hour < hora_fim

    def registrar_triagem(
        self,
        agendamento: Any,
        pa: Any = None,
        temp: Any = None,
        saturacao: Any = None,
        sintomas: Any = None,
        classificacao_risco: Any = None,
        **kwargs: Any,
    ) -> Any:
        """Recusa o registro de triagem por profissionais sem essa atribuição."""
        del pa, temp, saturacao, sintomas, classificacao_risco, kwargs
        raise AutenticacaoException(
            "Acesso não autorizado: somente enfermeiros registram triagem "
            f"do agendamento {getattr(agendamento, 'id', 'informado')}."
        )

    @abstractmethod
    def realizar_procedimento(self, agendamento: Any) -> str:
        """Executa o procedimento clínico específico de cada subclasse."""
        raise NotImplementedError