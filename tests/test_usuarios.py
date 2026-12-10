import unittest
from datetime import date, datetime

from src.exceptions.sru_exception import SRUException
from src.exceptions.autenticacao_exception import AutenticacaoException
from src.exceptions.agendamento_exception import AgendamentoException
from src.models.clinica.agendamento import Agendamento
from src.models.clinica.triagem import ClassificacaoRisco
from src.models.usuarios.atendente import Atendente
from src.models.usuarios.enfermeiro import Enfermeiro
from src.models.usuarios.medico import Medico
from src.models.usuarios.paciente import Paciente
from src.models.usuarios.profissional_saude import ProfissionalSaude
from src.models.usuarios.usuario import Usuario
from src.services.usuario_factory import UsuarioFactory


def novo_paciente(**extra):
    dados = dict(id=1, cpf="123.456.789-09", nome="Ana", telefone="88999999999",
                 cartao_sus="123456789012345", data_nascimento=date(2000, 5, 10),
                 endereco="Rua A, 1", senha="segredo")
    dados.update(extra)
    return Paciente(**dados)


def novo_atendente(**extra):
    dados = dict(id=2, cpf="98765432100", nome="Bia", telefone="88988888888",
                 matricula="A-001", setor="recepção", senha="segredo")
    dados.update(extra)
    return Atendente(**dados)


def novo_medico(**extra):
    dados = dict(id=3, cpf="11122233344", nome="Dra. Helena", telefone="88999990001",
                 crm="CRM-CE 12345", especialidade="Clínica Geral",
                 turno_atendimento="manha", senha="segredo")
    dados.update(extra)
    return Medico(**dados)


def novo_enfermeiro(**extra):
    dados = dict(id=4, cpf="22233344455", nome="Enf. Carlos", telefone="88999990002",
                 coren="COREN-CE 654321", especialidade="Atenção Básica",
                 turno_atendimento="tarde", senha="segredo")
    dados.update(extra)
    return Enfermeiro(**dados)


class TestUsuario(unittest.TestCase):
    def test_usuario_e_abstrata(self):
        with self.assertRaises(TypeError):
            Usuario(1, "12345678909", "Ana", "8899", "123")

    def test_cpf_guarda_so_digitos(self):
        self.assertEqual(novo_paciente().cpf, "12345678909")

    def test_cpf_invalido(self):
        with self.assertRaises(ValueError):
            novo_paciente(cpf="123")

    def test_nome_vazio(self):
        with self.assertRaises(ValueError):
            novo_paciente(nome="  ")

    def test_setter_valida(self):
        p = novo_paciente()
        with self.assertRaises(ValueError):
            p.cpf = "abc"
        with self.assertRaises(ValueError):
            p.nome = ""

    def test_senha_nao_fica_em_texto_puro(self):
        p = novo_paciente()
        self.assertNotIn("segredo", p.senha_hash)

    def test_autenticar(self):
        p = novo_paciente()
        self.assertTrue(p.autenticar("segredo"))
        self.assertFalse(p.autenticar("errada"))

    def test_conta_inativa_nao_autentica(self):
        p = novo_paciente()
        p.inativar_conta()
        self.assertFalse(p.ativo)
        self.assertFalse(p.autenticar("segredo"))

    def test_alterar_senha(self):
        p = novo_paciente()
        with self.assertRaises(ValueError):
            p.alterar_senha("errada", "nova")
        p.alterar_senha("segredo", "nova")
        self.assertTrue(p.autenticar("nova"))
        self.assertFalse(p.autenticar("segredo"))

    def test_recarregar_com_hash(self):
        p = novo_paciente()
        copia = novo_paciente(senha=None, senha_hash=p.senha_hash)
        self.assertTrue(copia.autenticar("segredo"))


class TestPaciente(unittest.TestCase):
    def test_cartao_sus_invalido(self):
        with self.assertRaises(ValueError):
            novo_paciente(cartao_sus="123")

    def test_data_no_futuro(self):
        with self.assertRaises(ValueError):
            novo_paciente(data_nascimento=date(2999, 1, 1))

    def test_data_em_texto(self):
        self.assertEqual(novo_paciente(data_nascimento="2000-05-10")
                         .data_nascimento, date(2000, 5, 10))

    def test_idade_antes_do_aniversario(self):
        p = novo_paciente(data_nascimento=date(2000, 5, 10))
        self.assertEqual(p.calcular_idade(date(2026, 5, 9)), 25)

    def test_idade_no_aniversario(self):
        p = novo_paciente(data_nascimento=date(2000, 5, 10))
        self.assertEqual(p.calcular_idade(date(2026, 5, 10)), 26)

    def test_mobilidade_exposta(self):
        self.assertFalse(novo_paciente().mobilidade_reduzida)
        self.assertTrue(novo_paciente(mobilidade_reduzida=True).mobilidade_reduzida)

    def test_nao_tem_metodos_do_atendente(self):
        self.assertFalse(hasattr(novo_paciente(), "dar_baixa_reserva"))


class TestAtendente(unittest.TestCase):
    def test_setor_normalizado(self):
        self.assertEqual(novo_atendente(setor="Farmácia").setor, "farmacia")

    def test_setor_invalido(self):
        with self.assertRaises(ValueError):
            novo_atendente(setor="financeiro")

    def test_matricula_vazia(self):
        with self.assertRaises(ValueError):
            novo_atendente(matricula="")

    def test_nao_tem_metodos_do_paciente(self):
        self.assertFalse(hasattr(novo_atendente(), "reservar_medicamento"))

    def test_paineis_diferentes(self):
        self.assertNotEqual(novo_paciente().exibir_painel(),
                            novo_atendente().exibir_painel())


class TestProfissionalSaude(unittest.TestCase):
    def test_profissional_saude_e_abstrata_e_heranca(self):
        with self.assertRaises(TypeError):
            ProfissionalSaude(
                10, "11122233344", "Teste", "8899",
                "CRM-CE 12345", "Geral", "manha", "123"
            )
        medico = novo_medico()
        enfermeiro = novo_enfermeiro()
        self.assertIsInstance(medico, ProfissionalSaude)
        self.assertIsInstance(medico, Usuario)
        self.assertIsInstance(enfermeiro, ProfissionalSaude)
        self.assertIsInstance(enfermeiro, Usuario)

    def test_validacao_crm_e_coren(self):
        with self.assertRaises(ValueError):
            novo_medico(crm="")
        with self.assertRaises(ValueError):
            novo_medico(crm="INVALIDO")
        with self.assertRaises(ValueError):
            novo_enfermeiro(coren="")
        with self.assertRaises(ValueError):
            novo_enfermeiro(coren="123")

    def test_validar_horario_atendimento(self):
        medico_manha = novo_medico(turno_atendimento="manha")
        enfermeiro_tarde = novo_enfermeiro(turno_atendimento="tarde")

        self.assertTrue(medico_manha.validar_horario_atendimento(datetime(2026, 12, 2, 8, 30)))
        self.assertFalse(medico_manha.validar_horario_atendimento(datetime(2026, 12, 2, 14, 0)))
        self.assertTrue(enfermeiro_tarde.validar_horario_atendimento(datetime(2026, 12, 2, 15, 0)))
        self.assertFalse(enfermeiro_tarde.validar_horario_atendimento(datetime(2026, 12, 2, 9, 0)))

    def test_polimorfismo_procedimento_e_paineis_unicos(self):
        paciente = novo_paciente()
        atendente = novo_atendente()
        medico = novo_medico()
        enfermeiro = novo_enfermeiro()

        paineis = {
            paciente.exibir_painel(),
            atendente.exibir_painel(),
            medico.exibir_painel(),
            enfermeiro.exibir_painel(),
        }
        self.assertEqual(len(paineis), 4)

        profissionais: list[ProfissionalSaude] = [medico, enfermeiro]
        resultados = [p.realizar_procedimento("AGD-10") for p in profissionais]
        self.assertIn("Consulta médica", resultados[0])
        self.assertIn("Procedimento de enfermagem", resultados[1])

    def test_enfermeiro_registra_triagem_em_agendamento_confirmado(self):
        paciente = novo_paciente()
        medico = novo_medico()
        enfermeiro = novo_enfermeiro()
        agendamento = Agendamento(
            id=1,
            paciente=paciente,
            profissional=medico,
            unidade=object(),
            data_hora=datetime(2026, 12, 15, 9, 0),
            tipo_atendimento="consulta",
        )
        agendamento.confirmar()

        triagem = enfermeiro.registrar_triagem(
            agendamento,
            "120/80",
            36.5,
            98,
            "Febre",
            ClassificacaoRisco.AMARELO,
        )

        self.assertIs(agendamento.triagem, triagem)
        self.assertIs(triagem.classificacao_risco, ClassificacaoRisco.AMARELO)
        self.assertIn("Acolhimento", enfermeiro.realizar_procedimento(agendamento))

    def test_triagem_exige_agendamento_confirmado_e_perfil_enfermeiro(self):
        paciente = novo_paciente()
        medico = novo_medico()
        enfermeiro = novo_enfermeiro()
        agendamento = Agendamento(
            id=2,
            paciente=paciente,
            profissional=medico,
            unidade=object(),
            data_hora=datetime(2026, 12, 15, 10, 0),
            tipo_atendimento="consulta",
        )

        with self.assertRaises(AgendamentoException):
            enfermeiro.registrar_triagem(
                agendamento, "120/80", 36.5, 98, "Dor",
                ClassificacaoRisco.VERDE,
            )
        with self.assertRaises(AutenticacaoException):
            medico.registrar_triagem(
                agendamento, "120/80", 36.5, 98, "Dor",
                ClassificacaoRisco.VERDE,
            )


class TestUsuarioFactory(unittest.TestCase):
    def test_cria_todos_os_tipos_e_rejeita_invalido(self):
        pac = UsuarioFactory.criar("paciente", dict(
            id=1, cpf="12345678909", nome="Ana", telefone="88999999999",
            cartao_sus="123456789012345", data_nascimento="2000-05-10",
            endereco="Rua A, 1", senha="segredo"
        ))
        atd = UsuarioFactory.criar("atendente", dict(
            id=2, cpf="98765432100", nome="Bia", telefone="88988888888",
            matricula="A-001", setor="recepcao", senha="segredo"
        ))
        med = UsuarioFactory.criar("medico", dict(
            id=3, cpf="11122233344", nome="Dra. Helena", telefone="88999990001",
            crm="CRM-CE 12345", especialidade="Clínica Geral",
            turno_atendimento="manha", senha="segredo"
        ))
        enf = UsuarioFactory.criar("enfermeiro", dict(
            id=4, cpf="22233344455", nome="Enf. Carlos", telefone="88999990002",
            coren="COREN-CE 654321", especialidade="Atenção Básica",
            turno_atendimento="tarde", senha="segredo"
        ))

        self.assertIsInstance(pac, Paciente)
        self.assertIsInstance(atd, Atendente)
        self.assertIsInstance(med, Medico)
        self.assertIsInstance(enf, Enfermeiro)

        with self.assertRaises(SRUException):
            UsuarioFactory.criar("diretor", {"cpf": "55566677788"})


if __name__ == "__main__":
    unittest.main()