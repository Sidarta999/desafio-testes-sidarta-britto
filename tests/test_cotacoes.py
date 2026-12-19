"""Testes de cotação de frete e pedágio (RF01, RN04, RN05, RN06, RN07, Seção 2)."""
import re

import pytest

from tests.helpers import assert_erro_padrao

PADRAO_MONETARIO = re.compile(r"^\d+\.\d{2}$")
CHAVES_RESPOSTA_COTACAO = {
    "tipo_veiculo",
    "distancia_km",
    "carga_perigosa",
    "pracas_pedagio",
    "frete_minimo",
    "pedagio",
    "valor_total",
}


def test_cotacao_campos_resposta_e_formato_monetario(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 50,
        "peso_carga_kg": 1000,
        "carga_perigosa": False,
        "pracas_pedagio": 1,
    })
    assert r.status_code == 200
    corpo = r.json()
    # AMB-01: valida exatamente os 7 campos especificados em RF01
    assert set(corpo.keys()) == CHAVES_RESPOSTA_COTACAO
    assert corpo["tipo_veiculo"] == "VUC"
    assert float(corpo["distancia_km"]) == 50.0
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 1
    # RN06: 2,10 * 50 + 80,00 = 185,00 | RN07: 7,40 * 2 * 1 = 14,80
    assert corpo["frete_minimo"] == "185.00"
    assert corpo["pedagio"] == "14.80"
    assert corpo["valor_total"] == "199.80"
    for campo in ("frete_minimo", "pedagio", "valor_total"):
        assert PADRAO_MONETARIO.match(corpo[campo])


def test_cotacao_valores_padrao_opcionais(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 500,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 0
    assert corpo["frete_minimo"] == "101.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "101.00"


def test_cotacao_nao_cria_viagem_nem_altera_dados(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": 200,
        "peso_carga_kg": 5000,
        "pracas_pedagio": 4,
    })
    assert r.status_code == 200
    listagem = client.get("/api/v1/viagens")
    assert listagem.status_code == 200
    assert listagem.json()["total_itens"] == 0


@pytest.mark.parametrize("tipo,peso,frete_esp,pedagio_esp,total_esp", [
    ("VUC", 1000, "290.00", "44.40", "334.40"),
    ("TOCO", 3000, "400.00", "44.40", "444.40"),
    ("TRUCK", 8000, "530.00", "66.60", "596.60"),
    ("CARRETA", 20000, "750.00", "111.00", "861.00"),
])
def test_cotacao_tipos_veiculo_e_pedagio(client, tipo, peso, frete_esp, pedagio_esp, total_esp):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo,
        "distancia_km": 100,
        "peso_carga_kg": peso,
        "pracas_pedagio": 3,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == frete_esp
    assert corpo["pedagio"] == pedagio_esp
    assert corpo["valor_total"] == total_esp


def test_cotacao_bitrem_sem_pedagio(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "BITREM",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "pracas_pedagio": 0,
    })
    assert r.status_code == 200
    corpo = r.json()
    # RN06: 6,20 * 100 + 340,00 = 960,00
    assert corpo["frete_minimo"] == "960.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "960.00"


@pytest.mark.xfail(reason="DEF-04: pedágio do BITREM é calculado com 6 eixos em vez de 7")
@pytest.mark.parametrize("pracas,pedagio_esp,total_esp", [
    (1, "51.80", "1011.80"),     # 7,40 * 7 * 1 = 51,80
    (50, "2590.00", "3550.00"),  # 7,40 * 7 * 50 = 2590,00
])
def test_cotacao_bitrem_pedagio_sete_eixos(client, pracas, pedagio_esp, total_esp):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "BITREM",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "pracas_pedagio": pracas,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["pedagio"] == pedagio_esp
    assert corpo["valor_total"] == total_esp


@pytest.mark.parametrize("tipo_invalido", ["MOTO", "truck", ""])
def test_cotacao_tipo_veiculo_invalido(client, tipo_invalido):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo_invalido,
        "distancia_km": 10,
        "peso_carga_kg": 50,
    })
    assert_erro_padrao(r, 422, campo="tipo_veiculo")


@pytest.mark.parametrize("tipo,peso", [
    ("VUC", 1), ("VUC", 2999),
    ("TOCO", 1), ("TOCO", 5999),
    ("TRUCK", 1), ("TRUCK", 13999),
    ("CARRETA", 1), ("CARRETA", 32999),
    ("BITREM", 1), ("BITREM", 44999),
])
def test_cotacao_peso_limites_validos(client, tipo, peso):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo,
        "distancia_km": 10,
        "peso_carga_kg": peso,
    })
    assert r.status_code == 200


@pytest.mark.xfail(reason="DEF-05: peso exatamente igual à carga máxima do veículo é rejeitado")
@pytest.mark.parametrize("tipo,peso_max", [
    ("VUC", 3000),
    ("TOCO", 6000),
    ("TRUCK", 14000),
    ("CARRETA", 33000),
    ("BITREM", 45000),
])
def test_cotacao_peso_igual_carga_maxima_aceito(client, tipo, peso_max):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo,
        "distancia_km": 10,
        "peso_carga_kg": peso_max,
    })
    assert r.status_code == 200


@pytest.mark.parametrize("tipo,peso_invalido", [
    ("VUC", -1),
    ("VUC", 0),
    ("VUC", 3001),
    ("TOCO", 6001),
    ("TRUCK", 14001),
    ("CARRETA", 33001),
    ("BITREM", 45001),
])
def test_cotacao_peso_fora_dos_limites(client, tipo, peso_invalido):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo,
        "distancia_km": 10,
        "peso_carga_kg": peso_invalido,
    })
    assert_erro_padrao(r, 422, campo="peso_carga_kg")


@pytest.mark.parametrize("distancia,frete_esp", [
    (1, "82.10"),
    (1.5, "83.15"),
    (999.9, "2179.79"),
    (1000.1, "1962.19"),   # (2100,21 + 80) * 0,9 = 1962,189 -> 1962,19
    (3000, "5742.00"),     # (6300 + 80) * 0,9 = 5742,00
])
def test_cotacao_distancia_limites_validos(client, distancia, frete_esp):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": distancia,
        "peso_carga_kg": 100,
        "pracas_pedagio": 0,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == frete_esp


@pytest.mark.parametrize("distancia_invalida", [-5, 0, 0.9, 3000.1, 10.25, 100.01])
def test_cotacao_distancia_invalida(client, distancia_invalida):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": distancia_invalida,
        "peso_carga_kg": 100,
    })
    assert_erro_padrao(r, 422, campo="distancia_km")


@pytest.mark.parametrize("pracas,pedagio_esp", [
    (0, "0.00"),
    (50, "740.00"),  # 7,40 * 2 * 50 = 740,00
])
def test_cotacao_pracas_pedagio_limites_validos(client, pracas, pedagio_esp):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": pracas,
    })
    assert r.status_code == 200
    assert r.json()["pedagio"] == pedagio_esp


@pytest.mark.parametrize("pracas_invalidas", [-1, 51])
def test_cotacao_pracas_pedagio_invalidas(client, pracas_invalidas):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": pracas_invalidas,
    })
    assert_erro_padrao(r, 422, campo="pracas_pedagio")


def test_frete_sem_carga_perigosa_abaixo_de_1000_km(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 999.9,
        "peso_carga_kg": 10000,
        "carga_perigosa": False,
    })
    assert r.status_code == 200
    # 4,90 * 999,9 + 260,00 = 5159,51
    assert r.json()["frete_minimo"] == "5159.51"


def test_frete_sem_carga_perigosa_acima_de_1000_km(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 1200,
        "peso_carga_kg": 10000,
        "carga_perigosa": False,
    })
    assert r.status_code == 200
    # (4,90 * 1200 + 260,00) * 0,9 = 6140,00 * 0,9 = 5526,00
    assert r.json()["frete_minimo"] == "5526.00"


@pytest.mark.xfail(reason="DEF-02: desconto de 10% não é aplicado para distancia_km == 1000")
def test_frete_desconto_no_limite_exato_1000_km(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 1000,
        "peso_carga_kg": 1000,
        "carga_perigosa": False,
    })
    assert r.status_code == 200
    # (2,10 * 1000 + 80,00) * 0,9 = 2180,00 * 0,9 = 1962,00
    assert r.json()["frete_minimo"] == "1962.00"


@pytest.mark.xfail(reason="DEF-01: adicional de 20% de carga perigosa incide também sobre carga e descarga")
def test_frete_carga_perigosa_abaixo_de_1000_km(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    # (4,90 * 100) * 1,20 + 260,00 = 588,00 + 260,00 = 848,00
    assert r.json()["frete_minimo"] == "848.00"


@pytest.mark.xfail(reason="DEF-01: adicional de 20% de carga perigosa incide também sobre carga e descarga")
def test_frete_carga_perigosa_acima_de_1000_km(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 1200,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    # ((4,90 * 1200) * 1,20 + 260,00) * 0,90 = 7316,00 * 0,90 = 6584,40
    assert r.json()["frete_minimo"] == "6584.40"


@pytest.mark.xfail(reason="DEF-01, DEF-02: carga perigosa sobre carga/descarga e desconto ausente em 1000 km")
def test_frete_carga_perigosa_exatamente_1000_km(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": 1000,
        "peso_carga_kg": 5000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    # ((3,50 * 1000) * 1,20 + 180,00) * 0,90 = 4380,00 * 0,90 = 3942,00
    assert r.json()["frete_minimo"] == "3942.00"


@pytest.mark.xfail(reason="DEF-03: arredondamento bancário/float em vez de meio para cima (ROUND_HALF_UP)")
@pytest.mark.parametrize("tipo,distancia,peso,frete_esp", [
    ("TRUCK", 1000.3, 5000, "3312.95"),  # (3501,05 + 180) * 0,9 = 3312,945 -> 3312,95
    ("VUC", 1007.5, 1000, "1976.18"),    # (2115,75 + 80) * 0,9 = 1976,175 -> 1976,18
])
def test_frete_arredondamento_meio_para_cima(client, tipo, distancia, peso, frete_esp):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo,
        "distancia_km": distancia,
        "peso_carga_kg": peso,
        "carga_perigosa": False,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == frete_esp
