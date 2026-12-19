"""Testes de disponibilidade do motorista na mesma data (RN10)."""
import pytest

from tests.helpers import CPF_1, CPF_2, assert_erro_padrao, payload_viagem


def test_motorista_com_viagem_agendada_mesma_data_retorna_409(client, relogio_fixo):
    r1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-15"))
    assert r1.status_code == 201
    # Mesma pessoa com CPF pontuado na mesma data
    r2 = client.post("/api/v1/viagens", json=payload_viagem(
        motorista_cpf="100.000.002-80",
        data_partida="2026-06-15",
        placa="QWE4R56",
    ))
    assert_erro_padrao(r2, 409, campo="motorista_cpf")


@pytest.mark.xfail(reason="DEF-13: motorista com viagem EM_TRANSITO na mesma data não é bloqueado com 409")
def test_motorista_com_viagem_em_transito_mesma_data_retorna_409(client, relogio_fixo):
    v1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-15")).json()
    p = client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"})
    assert p.status_code == 200

    r2 = client.post("/api/v1/viagens", json=payload_viagem(
        motorista_cpf=CPF_1,
        data_partida="2026-06-15",
        placa="QWE4R56",
    ))
    assert_erro_padrao(r2, 409, campo="motorista_cpf")


@pytest.mark.parametrize("status_final", ["CANCELADA", "ENTREGUE"])
def test_motorista_apos_cancelada_ou_entregue_pode_agendar_mesma_data(client, relogio_fixo, status_final):
    v1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-15")).json()
    if status_final == "ENTREGUE":
        assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200
    assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": status_final}).status_code == 200

    r2 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-15"))
    assert r2.status_code == 201


def test_mesmo_motorista_em_datas_diferentes_aceito(client, relogio_fixo):
    assert client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-15")).status_code == 201
    assert client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-16")).status_code == 201


def test_motoristas_diferentes_mesma_data_e_mesma_placa_aceito(client, relogio_fixo):
    # AMB-09: RN10 restringe apenas o motorista, não o veículo
    assert client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, placa="ABC1234", data_partida="2026-06-15")).status_code == 201
    assert client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_2, placa="ABC1234", data_partida="2026-06-15")).status_code == 201


def test_validacoes_422_precedem_conflito_409(client, relogio_fixo):
    assert client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-15")).status_code == 201
    # Motorista já ocupado na data, porém com placa inválida -> deve retornar 422, não 409
    r = client.post("/api/v1/viagens", json=payload_viagem(
        motorista_cpf=CPF_1,
        data_partida="2026-06-15",
        placa="INVALIDA",
    ))
    assert_erro_padrao(r, 422, campo="placa")
