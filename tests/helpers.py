"""Utilitários e dados sintéticos compartilhados pelos testes da RotaCerta API."""
from datetime import date, datetime, timedelta, timezone

# 15:00 UTC = 12:00 America/Recife (mesma data nos dois fusos)
DATA_BASE_UTC = datetime(2026, 6, 10, 15, 0, 0, tzinfo=timezone.utc)
HOJE_BASE = date(2026, 6, 10)

# CPFs 100% sintéticos (gerados algoritmicamente; r1 < 10 e r2 < 10)
CPF_1 = "10000000280"
CPF_2 = "10000000361"
CPF_3 = "10000000442"
CPF_4 = "10000000523"
CPF_5 = "10000000604"

# CPFs sintéticos válidos segundo a Receita Federal cujo resto (soma*10)%11 == 10 -> DV 0
CPF_RESTO10_D1 = "10000000108"  # r1 = 10 -> d1 = 0, r2 = 8 -> d2 = 8
CPF_RESTO10_D2 = "10000002810"  # r1 = 1 -> d1 = 1, r2 = 10 -> d2 = 0


def gerar_cpf_sintetico(indice: int) -> str:
    """Gera um CPF fictício válido com dígitos verificadores < 10 e não repetidos.

    Útil para testes de paginação que precisam de vários motoristas distintos
    sem depender do tratamento de resto 10 -> 0.
    """
    encontrados = 0
    candidato = 100000002
    while True:
        base9 = str(candidato)
        s1 = sum(int(ch) * (10 - i) for i, ch in enumerate(base9))
        r1 = (s1 * 10) % 11
        if r1 < 10:
            b10 = base9 + str(r1)
            s2 = sum(int(ch) * (11 - i) for i, ch in enumerate(b10))
            r2 = (s2 * 10) % 11
            if r2 < 10:
                cpf = b10 + str(r2)
                if len(set(cpf)) > 1:
                    if encontrados == indice:
                        return cpf
                    encontrados += 1
        candidato += 1


def payload_viagem(**sobrescrever) -> dict:
    """Retorna um payload válido padrão para POST /api/v1/viagens."""
    base = {
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 8000,
        "carga_perigosa": False,
        "pracas_pedagio": 2,
        "placa": "ABC1234",
        "motorista_nome": "Joao da Silva",
        "motorista_cpf": CPF_1,
        "motorista_mopp": False,
        "origem": "Recife",
        "destino": "Caruaru",
        "data_partida": (HOJE_BASE + timedelta(days=5)).isoformat(),
    }
    base.update(sobrescrever)
    return base


def assert_erro_padrao(
    resp,
    status_esperado: int,
    campo: str | None = None,
    campos_aceitos: set[str] | None = None,
) -> list[dict]:
    """Valida status HTTP e corpo padrão de erro da Seção 2 da especificação."""
    assert resp.status_code == status_esperado, (
        f"Esperado status {status_esperado}, obtido {resp.status_code}: {resp.text}"
    )
    corpo = resp.json()
    assert isinstance(corpo, dict), f"Corpo esperado como objeto JSON, obtido: {corpo!r}"
    assert "erros" in corpo, f"Chave 'erros' ausente no corpo: {corpo!r}"
    erros = corpo["erros"]
    assert isinstance(erros, list) and len(erros) > 0, f"'erros' deve ser lista não vazia: {corpo!r}"
    for item in erros:
        assert isinstance(item, dict), f"Item de erro inválido: {item!r}"
        assert isinstance(item.get("campo"), str), f"'campo' ausente ou não string: {item!r}"
        assert isinstance(item.get("mensagem"), str) and item["mensagem"].strip(), (
            f"'mensagem' ausente ou vazia: {item!r}"
        )
    if campo is not None:
        assert any(e["campo"] == campo for e in erros), (
            f"Campo '{campo}' não encontrado em erros: {erros!r}"
        )
    if campos_aceitos is not None:
        assert any(e["campo"] in campos_aceitos for e in erros), (
            f"Nenhum campo em {sorted(campos_aceitos)} encontrado em erros: {erros!r}"
        )
    return erros
