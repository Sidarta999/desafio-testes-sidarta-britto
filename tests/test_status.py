"""Testes do ciclo de vida e transições de status (RF05, RN09)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import CPF_1, CPF_2, assert_erro_padrao, payload_viagem


def _criar_viagem_no_status(client, status_alvo: str, cpf: str = CPF_1) -> dict:
    v = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf)).json()
    if status_alvo == "EM_TRANSITO":
        r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "EM_TRANSITO"})
        assert r.status_code == 200
        return r.json()
    if status_alvo == "ENTREGUE":
        assert client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200
        r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "ENTREGUE"})
        assert r.status_code == 200
        return r.json()
    if status_alvo == "CANCELADA":
        r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "CANCELADA"})
        assert r.status_code == 200
        return r.json()
    return v


def test_transicoes_permitidas_ciclo_de_vida(client, relogio_fixo):
    v1 = _criar_viagem_no_status(client, "AGENDADA", CPF_1)
    r_trans = client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"})
    assert r_trans.status_code == 200
    assert r_trans.json()["status"] == "EM_TRANSITO"
    assert client.get(f"/api/v1/viagens/{v1['id']}").json()["status"] == "EM_TRANSITO"

    r_ent = client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "ENTREGUE"})
    assert r_ent.status_code == 200
    assert r_ent.json()["status"] == "ENTREGUE"
    assert client.get(f"/api/v1/viagens/{v1['id']}").json()["status"] == "ENTREGUE"

    v2 = _criar_viagem_no_status(client, "AGENDADA", CPF_2)
    r_canc = client.patch(f"/api/v1/viagens/{v2['id']}/status", json={"status": "CANCELADA"})
    assert r_canc.status_code == 200
    assert r_canc.json()["status"] == "CANCELADA"
    assert client.get(f"/api/v1/viagens/{v2['id']}").json()["status"] == "CANCELADA"


@pytest.mark.xfail(reason="DEF-12: viagem EM_TRANSITO pode ser cancelada (200 em vez de 409)")
def test_transicao_em_transito_para_cancelada_proibida(client, relogio_fixo):
    v = _criar_viagem_no_status(client, "EM_TRANSITO")
    r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "CANCELADA"})
    assert_erro_padrao(r, 409, campo="status")


@pytest.mark.parametrize("origem,destino", [
    ("AGENDADA", "AGENDADA"),
    ("AGENDADA", "ENTREGUE"),
    ("EM_TRANSITO", "AGENDADA"),
    ("EM_TRANSITO", "EM_TRANSITO"),
    ("ENTREGUE", "AGENDADA"),
    ("ENTREGUE", "EM_TRANSITO"),
    ("ENTREGUE", "ENTREGUE"),
    ("ENTREGUE", "CANCELADA"),
    ("CANCELADA", "AGENDADA"),
    ("CANCELADA", "EM_TRANSITO"),
    ("CANCELADA", "ENTREGUE"),
    ("CANCELADA", "CANCELADA"),
])
def test_demais_transicoes_proibidas_retornam_409(client, relogio_fixo, origem, destino):
    v = _criar_viagem_no_status(client, origem)
    r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": destino})
    assert_erro_padrao(r, 409, campo="status")
    assert client.get(f"/api/v1/viagens/{v['id']}").json()["status"] == origem


def test_alterar_status_viagem_inexistente_retorna_404(client):
    r = client.patch("/api/v1/viagens/9999/status", json={"status": "EM_TRANSITO"})
    assert r.status_code == 404


@pytest.mark.xfail(reason="DEF-17: resposta 404 em PATCH /viagens/{id}/status não segue o formato padrão de erro")
def test_alterar_status_viagem_inexistente_formato_erro_padrao(client):
    r = client.patch("/api/v1/viagens/9999/status", json={"status": "EM_TRANSITO"})
    assert_erro_padrao(r, 404)


@pytest.mark.xfail(reason="DEF-16: status inexistente em PATCH gera erro 500 (KeyError) em vez de 422")
@pytest.mark.parametrize("status_invalido", ["INEXISTENTE", "agendada"])
def test_alterar_status_inexistente_retorna_422(client, relogio_fixo, status_invalido):
    v = _criar_viagem_no_status(client, "AGENDADA")
    cliente_sem_excecao = TestClient(app, raise_server_exceptions=False)
    r = cliente_sem_excecao.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": status_invalido})
    assert_erro_padrao(r, 422, campo="status")
