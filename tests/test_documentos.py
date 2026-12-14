
from datetime import date, timedelta

import pytest

from src.exceptions.autenticacao_exception import AutenticacaoException
from src.models.clinica.prontuario import Prontuario
from src.models.documentos.documento_clinico import DocumentoClinico
from src.models.documentos.receita_medica import ReceitaMedica
from src.models.documentos.solicitacao_exame import SolicitacaoExame
from src.models.documentos.encaminhamento import Encaminhamento
from src.models.usuarios.medico import Medico
from src.models.usuarios.paciente import Paciente
from src.services.documento_factory import DocumentoClinicoFactory


def criar_medico():
    return Medico(
        id=1,
        cpf="529.982.247-25",
        nome="Dr. João",
        telefone="88999999999",
        crm="CRM-CE 12345",
        especialidade="Clínica Geral",
        turno_atendimento="Manhã",
        senha="SenhaTeste123",
    )


def criar_paciente():
    return Paciente(
        id=1,
        cpf="111.444.777-35",
        nome="Maria",
        telefone="88988888888",
        cartao_sus="123456789012345",
        data_nascimento=date(2000, 1, 1),
        endereco="Rua de Teste, 100",
        senha="SenhaTeste123",
    )


def criar_receita(medico):
    return ReceitaMedica(
        id=1,
        data_emissao=date.today(),
        observacoes="Receita de teste",
        profissional_emissor=medico,
        medicamentos_prescritos=["Paracetamol"],
        posologia="1 comprimido a cada 8 horas",
        validade_dias=7,
    )


# 1. Testa o resumo polimórfico dos documentos.
def test_gerar_resumo_polimorfico():
    medico = criar_medico()

    documentos = [
        ReceitaMedica(
            id=1,
            data_emissao=date.today(),
            observacoes="Receita",
            profissional_emissor=medico,
            medicamentos_prescritos=["Paracetamol"],
            posologia="1 comprimido ao dia",
            validade_dias=7,
        ),
        SolicitacaoExame(
            id=2,
            data_emissao=date.today(),
            observacoes="Exame",
            profissional_emissor=medico,
            tipo_exame="Hemograma",
            justificativa_clinica="Investigação clínica",
        ),
        Encaminhamento(
            id=3,
            data_emissao=date.today(),
            observacoes="Encaminhamento",
            profissional_emissor=medico,
            especialidade_destino="Cardiologia",
            grau_urgencia="Moderado",
        ),
    ]

    for documento in documentos:
        assert isinstance(documento, DocumentoClinico)
        assert isinstance(documento.gerar_resumo(), str)
        assert documento.gerar_resumo()


# 2. Testa se uma receita vencida é identificada corretamente.
def test_receita_vencida():
    medico = criar_medico()

    receita = ReceitaMedica(
        id=1,
        data_emissao=date.today() - timedelta(days=10),
        observacoes="Receita vencida",
        profissional_emissor=medico,
        medicamentos_prescritos=["Paracetamol"],
        posologia="1 comprimido ao dia",
        validade_dias=5,
    )

    assert receita.esta_dentro_da_validade() is False


# 3. Testa o alerta de alergia no prontuário.
def test_alerta_de_alergia():
    paciente = criar_paciente()
    prontuario = paciente.prontuario

    prontuario.registrar_alergia("Penicilina")

    alerta = prontuario.verificar_alerta_alergia("Penicilina")

    assert alerta is not None
    assert "Penicilina" in alerta


# 4. Testa se a fábrica rejeita um tipo desconhecido.
def test_factory_rejeita_tipo_invalido():
    with pytest.raises(ValueError):
        DocumentoClinicoFactory.criar_documento(
            "documento_inexistente"
        )


# 5. Testa se somente médicos podem emitir documentos.
def test_apenas_medico_pode_emitir_documentos():
    paciente = criar_paciente()

    with pytest.raises(AutenticacaoException):
        paciente.emitir_receita(
            paciente.prontuario,
            ["Paracetamol"],
            posologia="1 comprimido ao dia",
            validade_dias=7,
        )


# 6. Testa a agregação: remover o documento não destrói o objeto.
def test_remover_documento_nao_destroi_objeto():
    paciente = criar_paciente()
    medico = criar_medico()
    prontuario = paciente.prontuario

    receita = criar_receita(medico)

    prontuario.adicionar_documento(receita)
    assert receita in prontuario.documentos

    prontuario.remover_documento(receita)

    assert receita not in prontuario.documentos
    assert receita.id == 1
    assert receita.observacoes == "Receita de teste"


# 7. Testa a composição: prontuário precisa de um paciente.
def test_prontuario_nao_existe_sem_paciente():
    with pytest.raises((TypeError, ValueError)):
        Prontuario(None)


# 8. Testa a emissão de receita pelo médico.
def test_medico_emite_receita():
    medico = criar_medico()
    paciente = criar_paciente()

    receita = medico.emitir_receita(
        paciente.prontuario,
        ["Paracetamol"],
        posologia="1 comprimido a cada 8 horas",
        validade_dias=7,
    )

    assert isinstance(receita, ReceitaMedica)
    assert receita.profissional_emissor is medico
    assert receita.data_emissao == date.today()
    assert receita in paciente.prontuario.documentos


# 9. Testa a solicitação de exame pelo médico.
def test_medico_solicita_exame():
    medico = criar_medico()
    paciente = criar_paciente()

    exame = medico.solicitar_exame(
        paciente.prontuario,
        "Hemograma",
        justificativa_clinica="Investigação clínica",
    )

    assert isinstance(exame, SolicitacaoExame)
    assert exame.profissional_emissor is medico
    assert exame in paciente.prontuario.documentos


# 10. Testa o encaminhamento pelo médico.
def test_medico_encaminha_especialista():
    medico = criar_medico()
    paciente = criar_paciente()

    encaminhamento = medico.encaminhar_especialista(
        paciente.prontuario,
        "Cardiologia",
        grau_urgencia="Moderado",
    )

    assert isinstance(encaminhamento, Encaminhamento)
    assert encaminhamento.profissional_emissor is medico
    assert encaminhamento in paciente.prontuario.documentos
