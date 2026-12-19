"""Testes de listagem, ordenação, filtros e paginação de viagens (RF04)."""
import pytest

from tests.helpers import (
    CPF_1,
    CPF_2,
    CPF_3,
    assert_erro_padrao,
    gerar_cpf_sintetico,
    payload_viagem,
)


def _criar_n_viagens(client, quantidade: int):
    for i in range(quantidade):
        r = client.post("/api/v1/viagens", json=payload_viagem(
            motorista_cpf=gerar_cpf_sintetico(i),
            data_partida="2026-06-20",
        ))
        assert r.status_code == 201


def test_listar_viagens_vazia(client):
    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    assert r.json() == {
        "itens": [],
        "pagina": 1,
        "tamanho": 10,
        "total_itens": 0,
        "total_paginas": 0,
    }


def test_listar_viagens_ordenacao_data_e_desempate_id(client, relogio_fixo):
    v_tarde = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, data_partida="2026-06-20")).json()
    v_cedo_1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_2, data_partida="2026-06-15")).json()
    v_cedo_2 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_3, data_partida="2026-06-15")).json()

    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    ids = [item["id"] for item in r.json()["itens"]]
    assert ids == [v_cedo_1["id"], v_cedo_2["id"], v_tarde["id"]]


def test_listar_viagens_filtro_status_valido_e_invalido(client, relogio_fixo):
    v1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1)).json()
    client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_2))
    assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200

    r_agendada = client.get("/api/v1/viagens", params={"status": "AGENDADA"})
    assert r_agendada.status_code == 200
    assert r_agendada.json()["total_itens"] == 1

    r_transito = client.get("/api/v1/viagens", params={"status": "EM_TRANSITO"})
    assert r_transito.status_code == 200
    assert r_transito.json()["total_itens"] == 1
    assert r_transito.json()["itens"][0]["id"] == v1["id"]

    for invalido in ("INEXISTENTE", "agendada"):
        r_inv = client.get("/api/v1/viagens", params={"status": invalido})
        assert_erro_padrao(r_inv, 422, campo="status")


def test_listar_viagens_filtro_placa_exata_e_combinado_com_status(client, relogio_fixo):
    v1 = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, placa="ABC1234")).json()
    client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_2, placa="QWE4R56"))
    assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200

    r_placa = client.get("/api/v1/viagens", params={"placa": "ABC1234"})
    assert r_placa.status_code == 200
    assert r_placa.json()["total_itens"] == 1

    r_comb = client.get("/api/v1/viagens", params={"placa": "ABC1234", "status": "EM_TRANSITO"})
    assert r_comb.status_code == 200
    assert r_comb.json()["total_itens"] == 1

    r_vazio = client.get("/api/v1/viagens", params={"placa": "ABC1234", "status": "AGENDADA"})
    assert r_vazio.status_code == 200
    assert r_vazio.json()["total_itens"] == 0


@pytest.mark.xfail(reason="DEF-14: filtro placa em GET /viagens não normaliza hífen e espaços")
@pytest.mark.parametrize("filtro_placa", ["ABC-1234", " ABC1234 "])
def test_listar_viagens_filtro_placa_normaliza_hifen_e_espacos(client, relogio_fixo, filtro_placa):
    client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, placa="ABC1234"))
    r = client.get("/api/v1/viagens", params={"placa": filtro_placa})
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1


@pytest.mark.xfail(reason="DEF-14, DEF-07: filtro placa não normaliza letras minúsculas")
@pytest.mark.parametrize("filtro_placa", ["abc-1234", "abc1234"])
def test_listar_viagens_filtro_placa_normaliza_minusculas(client, relogio_fixo, filtro_placa):
    client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=CPF_1, placa="ABC1234"))
    r = client.get("/api/v1/viagens", params={"placa": filtro_placa})
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1


def test_listar_viagens_paginacao_multiplo_exato_e_pagina_alem_do_total(client, relogio_fixo):
    _criar_n_viagens(client, 10)

    p1 = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 5}).json()
    assert len(p1["itens"]) == 5
    assert p1["total_itens"] == 10
    assert p1["total_paginas"] == 2

    p2 = client.get("/api/v1/viagens", params={"pagina": 2, "tamanho": 5}).json()
    assert len(p2["itens"]) == 5
    assert p2["total_itens"] == 10
    assert p2["total_paginas"] == 2

    # AMB-08: pagina além de total_paginas retorna 200 com itens vazios
    p3 = client.get("/api/v1/viagens", params={"pagina": 3, "tamanho": 5})
    assert p3.status_code == 200
    assert p3.json()["itens"] == []
    assert p3.json()["total_itens"] == 10
    assert p3.json()["total_paginas"] == 2


@pytest.mark.xfail(reason="DEF-15: total_paginas usa divisão inteira truncada (total // tamanho) em vez de teto")
@pytest.mark.parametrize("total_itens,tamanho,total_paginas_esp", [
    (1, 10, 1),
    (11, 10, 2),
    (23, 10, 3),
])
def test_listar_viagens_total_paginas_divisao_nao_exata(client, relogio_fixo, total_itens, tamanho, total_paginas_esp):
    _criar_n_viagens(client, total_itens)
    r = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": tamanho})
    assert r.status_code == 200
    assert r.json()["total_itens"] == total_itens
    assert r.json()["total_paginas"] == total_paginas_esp


@pytest.mark.parametrize("params,campo_erro", [
    ({"pagina": 0}, "pagina"),
    ({"pagina": -1}, "pagina"),
    ({"tamanho": 0}, "tamanho"),
    ({"tamanho": 51}, "tamanho"),
])
def test_listar_viagens_parametros_paginacao_invalidos(client, params, campo_erro):
    r = client.get("/api/v1/viagens", params=params)
    assert_erro_padrao(r, 422, campo=campo_erro)
