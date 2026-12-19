"""Testes de validação e normalização de placa, CPF e textos (RN01, RN02, RN03)."""
import pytest

from tests.helpers import CPF_RESTO10_D1, CPF_RESTO10_D2, assert_erro_padrao, payload_viagem


@pytest.mark.parametrize("placa_entrada,placa_esperada", [
    ("ABC1234", "ABC1234"),
    ("ABC-1234", "ABC1234"),
    ("  ABC-1234  ", "ABC1234"),
    ("QWE4R56", "QWE4R56"),
    ("  QWE4R56  ", "QWE4R56"),
])
def test_placas_validas_maiusculas_normalizadas(client, relogio_fixo, placa_entrada, placa_esperada):
    r = client.post("/api/v1/viagens", json=payload_viagem(placa=placa_entrada))
    assert r.status_code == 201
    assert r.json()["placa"] == placa_esperada


@pytest.mark.xfail(reason="DEF-07: normalizar_placa não converte letras minúsculas para maiúsculas")
@pytest.mark.parametrize("placa_entrada,placa_esperada", [
    ("abc-1234", "ABC1234"),
    ("abc1d23", "ABC1D23"),
    (" AbC1d23 ", "ABC1D23"),
])
def test_placas_validas_minusculas_normalizadas(client, relogio_fixo, placa_entrada, placa_esperada):
    r = client.post("/api/v1/viagens", json=payload_viagem(placa=placa_entrada))
    assert r.status_code == 201
    assert r.json()["placa"] == placa_esperada


@pytest.mark.parametrize("placa_invalida", [
    "",
    "   ",
    "AB12345",
    "ABCD123",
    "1234567",
    "ABC123",
    "ABC12345",
    "ABC1DE2",
])
def test_placas_invalidas_rejeitadas(client, relogio_fixo, placa_invalida):
    r = client.post("/api/v1/viagens", json=payload_viagem(placa=placa_invalida))
    assert_erro_padrao(r, 422, campo="placa")


@pytest.mark.parametrize("cpf_entrada,cpf_esperado", [
    ("10000000280", "10000000280"),
    ("100.000.002-80", "10000000280"),
])
def test_cpf_valido_com_e_sem_pontuacao_normalizado(client, relogio_fixo, cpf_entrada, cpf_esperado):
    r = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_entrada))
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.xfail(reason="DEF-08: CPF com os 11 dígitos iguais é aceito indevidamente")
@pytest.mark.parametrize("cpf_repetido", [
    "111.111.111-11",
    "00000000000",
    "999.999.999-99",
])
def test_cpf_onze_digitos_iguais_rejeitado(client, relogio_fixo, cpf_repetido):
    r = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_repetido))
    assert_erro_padrao(r, 422, campo="motorista_cpf")


@pytest.mark.xfail(reason="DEF-09: CPF válido com resto 10 (dígito verificador 0) é rejeitado")
@pytest.mark.parametrize("cpf_entrada,cpf_esperado", [
    ("100.000.001-08", CPF_RESTO10_D1),
    (CPF_RESTO10_D2, CPF_RESTO10_D2),
])
def test_cpf_valido_com_digito_verificador_zero_resto_10_aceito(client, relogio_fixo, cpf_entrada, cpf_esperado):
    r = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_entrada))
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.parametrize("cpf_invalido", [
    "10000000281",
    "100.000.002-90",
    "1234567890",
    "123456789012",
    "",
])
def test_cpf_invalido_tamanho_ou_dv_incorreto(client, relogio_fixo, cpf_invalido):
    r = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_invalido))
    assert_erro_padrao(r, 422, campo="motorista_cpf")


@pytest.mark.parametrize("nome_entrada,nome_esperado", [
    ("A", "A"),
    ("  A  ", "A"),
    ("X" * 100, "X" * 100),
    ("  " + "X" * 100 + "  ", "X" * 100),
])
def test_motorista_nome_limites_validos(client, relogio_fixo, nome_entrada, nome_esperado):
    r = client.post("/api/v1/viagens", json=payload_viagem(motorista_nome=nome_entrada))
    assert r.status_code == 201
    assert r.json()["motorista_nome"] == nome_esperado


@pytest.mark.parametrize("nome_invalido", ["", "   ", "X" * 101])
def test_motorista_nome_limites_invalidos(client, relogio_fixo, nome_invalido):
    r = client.post("/api/v1/viagens", json=payload_viagem(motorista_nome=nome_invalido))
    assert_erro_padrao(r, 422, campo="motorista_nome")


@pytest.mark.parametrize("origem,destino,origem_esp,destino_esp", [
    ("  Recife  ", "  Olinda  ", "Recife", "Olinda"),
    ("Maceio", "Maceió", "Maceio", "Maceió"),
])
def test_origem_e_destino_validos(client, relogio_fixo, origem, destino, origem_esp, destino_esp):
    r = client.post("/api/v1/viagens", json=payload_viagem(origem=origem, destino=destino))
    assert r.status_code == 201
    assert r.json()["origem"] == origem_esp
    assert r.json()["destino"] == destino_esp


@pytest.mark.parametrize("origem,destino,campo_erro", [
    ("", "Olinda", "origem"),
    ("   ", "Olinda", "origem"),
    ("Recife", "", "destino"),
    ("Recife", "   ", "destino"),
    ("Recife", "recife", "destino"),
    (" Recife ", "RECIFE", "destino"),
])
def test_origem_e_destino_invalidos(client, relogio_fixo, origem, destino, campo_erro):
    r = client.post("/api/v1/viagens", json=payload_viagem(origem=origem, destino=destino))
    assert_erro_padrao(r, 422, campo=campo_erro)
