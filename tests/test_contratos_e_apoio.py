"""Testes de rotas de apoio e contratos de validação (RF06, Seção 2, Seção 5)."""
from tests.helpers import CPF_1, CPF_2, assert_erro_padrao, payload_viagem


def test_health_retorna_status_ok_e_versao(client):
    r = client.get("/health")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "ok"
    assert isinstance(corpo.get("versao"), str) and corpo["versao"]


def test_reset_apaga_todas_viagens_e_retorna_204(client, relogio_fixo):
    v1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1)).json()
    client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_2))
    assert client.get("/api/v1/viagens").json()["total_itens"] == 2

    r_reset = client.post("/api/v1/_teste/reset")
    assert r_reset.status_code == 204
    assert client.get("/api/v1/viagens").json()["total_itens"] == 0
    assert client.get(f"/api/v1/viagens/{v1['id']}").status_code == 404


def test_cotacao_campos_obrigatorios_ausentes_retorna_422(client):
    r = client.post("/api/v1/cotacoes", json={})
    erros = assert_erro_padrao(r, 422)
    campos = {e["campo"] for e in erros}
    assert {"tipo_veiculo", "distancia_km", "peso_carga_kg"}.issubset(campos)


def test_viagem_campos_obrigatorios_ausentes_retorna_422(client):
    r = client.post("/api/v1/viagens", json={})
    erros = assert_erro_padrao(r, 422)
    campos = {e["campo"] for e in erros}
    esperados = {
        "tipo_veiculo",
        "distancia_km",
        "peso_carga_kg",
        "placa",
        "motorista_nome",
        "motorista_cpf",
        "origem",
        "destino",
        "data_partida",
    }
    assert esperados.issubset(campos)


def test_tipos_incompativeis_retornam_422(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=payload_viagem(
        peso_carga_kg="pesado",
        data_partida="invalida",
        pracas_pedagio="dois",
    ))
    erros = assert_erro_padrao(r, 422)
    campos = {e["campo"] for e in erros}
    assert {"peso_carga_kg", "data_partida", "pracas_pedagio"}.issubset(campos)


def test_multiplos_erros_de_negocio_simultaneos_retornam_uma_entrada_por_campo(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=payload_viagem(
        placa="INVALIDA",
        motorista_cpf="00000000001",
        motorista_nome="   ",
        origem="Recife",
        destino="recife",
        peso_carga_kg=0,
        distancia_km=3500,
    ))
    erros = assert_erro_padrao(r, 422)
    campos = {e["campo"] for e in erros}
    assert {
        "placa",
        "motorista_cpf",
        "motorista_nome",
        "destino",
        "peso_carga_kg",
        "distancia_km",
    }.issubset(campos)
