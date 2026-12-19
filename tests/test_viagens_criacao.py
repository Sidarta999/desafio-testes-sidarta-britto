"""Testes de criação e consulta de viagens, janela de data e MOPP (RF02, RF03, RN08, RN11)."""
from datetime import datetime, timezone

import pytest

from app import relogio
from tests.helpers import CPF_1, CPF_2, assert_erro_padrao, payload_viagem


def test_criar_viagem_valida_retorna_201_e_equivalencia_com_cotacao(client, relogio_fixo):
    dados = payload_viagem(placa="ABC-1234", motorista_cpf="100.000.002-80")
    cotacao = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": dados["tipo_veiculo"],
        "distancia_km": dados["distancia_km"],
        "peso_carga_kg": dados["peso_carga_kg"],
        "carga_perigosa": dados["carga_perigosa"],
        "pracas_pedagio": dados["pracas_pedagio"],
    }).json()

    r = client.post("/api/v1/viagens", json=dados)
    assert r.status_code == 201
    corpo = r.json()
    assert isinstance(corpo["id"], int) and corpo["id"] > 0
    assert corpo["status"] == "AGENDADA"
    assert corpo["placa"] == "ABC1234"
    assert corpo["motorista_cpf"] == CPF_1
    assert corpo["frete_minimo"] == cotacao["frete_minimo"]
    assert corpo["pedagio"] == cotacao["pedagio"]
    assert corpo["valor_total"] == cotacao["valor_total"]
    # AMB-02: timestamp ISO 8601 válido com fuso horário
    criada_em = datetime.fromisoformat(corpo["criada_em"])
    assert criada_em.tzinfo is not None


def test_criar_viagem_ids_sequenciais_crescentes(client, relogio_fixo):
    r1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1))
    r2 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_2))
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r2.json()["id"] > r1.json()["id"]


def test_consultar_viagem_existente_retorna_200(client, relogio_fixo):
    criada = client.post("/api/v1/viagens", json=payload_viagem()).json()
    r = client.get(f"/api/v1/viagens/{criada['id']}")
    assert r.status_code == 200
    assert r.json() == criada


def test_consultar_viagem_inexistente_retorna_404(client):
    r = client.get("/api/v1/viagens/9999")
    assert r.status_code == 404


@pytest.mark.xfail(reason="DEF-17: resposta 404 em GET /viagens/{id} não segue o formato padrão de erro")
def test_consultar_viagem_inexistente_formato_erro_padrao(client):
    r = client.get("/api/v1/viagens/9999")
    assert_erro_padrao(r, 404)


@pytest.mark.xfail(reason="DEF-01: cálculo de frete com carga perigosa no agendamento aplica 20% sobre carga e descarga")
def test_criar_viagem_carga_perigosa_com_mopp_valor_correto(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=payload_viagem(
        tipo_veiculo="CARRETA",
        distancia_km=100,
        peso_carga_kg=10000,
        carga_perigosa=True,
        motorista_mopp=True,
        pracas_pedagio=0,
    ))
    assert r.status_code == 201
    # (4,90 * 100) * 1,20 + 260,00 = 848,00
    assert r.json()["frete_minimo"] == "848.00"


@pytest.mark.parametrize("carga_perigosa,mopp,status_esp", [
    (False, False, 201),
    (False, True, 201),
    (False, "OMITIR", 201),
    (True, True, 201),
    (True, False, 422),
])
def test_mopp_tabela_decisao_casos_conformes(client, relogio_fixo, carga_perigosa, mopp, status_esp):
    dados = payload_viagem(carga_perigosa=carga_perigosa)
    if mopp == "OMITIR":
        dados.pop("motorista_mopp", None)
    else:
        dados["motorista_mopp"] = mopp
    r = client.post("/api/v1/viagens", json=dados)
    if status_esp == 422:
        assert_erro_padrao(r, 422, campos_aceitos={"motorista_mopp", "carga_perigosa"})
    else:
        assert r.status_code == 201


@pytest.mark.xfail(reason="DEF-06: carga perigosa com motorista_mopp omitido é aceita em vez de retornar 422")
def test_carga_perigosa_sem_informar_mopp_retorna_422(client, relogio_fixo):
    dados = payload_viagem(carga_perigosa=True)
    dados.pop("motorista_mopp", None)
    r = client.post("/api/v1/viagens", json=dados)
    assert_erro_padrao(r, 422, campos_aceitos={"motorista_mopp", "carga_perigosa"})


def test_data_partida_hoje_aceita(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=payload_viagem(data_partida="2026-06-10"))
    assert r.status_code == 201


def test_data_partida_89_dias_aceita(client, relogio_fixo):
    # 2026-06-10 + 89 dias = 2026-09-07
    r = client.post("/api/v1/viagens", json=payload_viagem(data_partida="2026-09-07"))
    assert r.status_code == 201


@pytest.mark.xfail(reason="DEF-11: data_partida exatamente a 90 dias de hoje é rejeitada")
def test_data_partida_exatamente_90_dias_aceita(client, relogio_fixo):
    # 2026-06-10 + 90 dias = 2026-09-08
    r = client.post("/api/v1/viagens", json=payload_viagem(data_partida="2026-09-08"))
    assert r.status_code == 201


def test_data_partida_ontem_rejeitada(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=payload_viagem(data_partida="2026-06-09"))
    assert_erro_padrao(r, 422, campo="data_partida")


def test_data_partida_91_dias_rejeitada(client, relogio_fixo):
    # 2026-06-10 + 91 dias = 2026-09-09
    r = client.post("/api/v1/viagens", json=payload_viagem(data_partida="2026-09-09"))
    assert_erro_padrao(r, 422, campo="data_partida")


@pytest.mark.xfail(reason="DEF-10: data 'hoje' é calculada em UTC em vez de America/Recife")
def test_data_partida_hoje_em_recife_durante_madrugada_utc_aceita(client, monkeypatch):
    # 2026-06-11 01:30 UTC == 2026-06-10 22:30 America/Recife (UTC-3)
    madrugada_utc = datetime(2026, 6, 11, 1, 30, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(relogio, "agora_utc", lambda: madrugada_utc)
    r = client.post("/api/v1/viagens", json=payload_viagem(data_partida="2026-06-10"))
    assert r.status_code == 201
