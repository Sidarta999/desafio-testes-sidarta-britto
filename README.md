# RotaCerta API v1.3 — Suíte de Testes e Entrega de QA

Este repositório contém a avaliação de qualidade, os casos de teste, a suíte automatizada em `pytest`, os relatórios de defeitos e a pipeline de integração contínua da **RotaCerta API v1.3**.

> Os diretórios `app/` e `revisao_ia/` permanecem **inalterados** em relação ao pacote original.

## Pré-requisitos

- **Python 3.11+** (testado e validado em **Python 3.12.10** 64-bit)
- **Git**

## Configuração do ambiente local

### Windows (PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Como executar a suíte automatizada

A suíte principal usa `TestClient` em processo e **não exige servidor rodando**.

### Execução padrão
```powershell
# Windows
.\.venv\Scripts\pytest.exe

# Linux / macOS (ou com .venv ativado)
pytest
```

### Execução detalhada com relatório de cobertura do pacote `app`
```powershell
.\.venv\Scripts\pytest.exe -v --cov=app --cov-report=term-missing
```
Resultado esperado na versão `1.3.0`: **`131 passed, 38 xfailed`** (exit code `0`) e **`99%` de cobertura** em `app` (`221/222` linhas; a única linha não executada é `app/relogio.py:11`, pois o relógio é substituído de forma determinística nos testes).

### Convenção `xfail_strict = true` e como reproduzir as falhas reais
O arquivo `pytest.ini` define `xfail_strict = true`. Todo teste que detecta um defeito confirmado da v1.3 está marcado com `@pytest.mark.xfail(reason="DEF-NN: ...")`. Assim:
- na versão `1.3.0`, a suíte termina verde (apenas `passed` e `xfailed`);
- quando um defeito for corrigido, o teste correspondente passa a acusar `XPASS`, sinalizando que o marcador pode ser removido.

Para visualizar as **38 falhas reais** (esperado × obtido) cobrindo `DEF-01` a `DEF-17`:
```powershell
.\.venv\Scripts\pytest.exe --runxfail --tb=short
```

### Execução opcional (revisão de IA e API manual)
```powershell
# Executar o arquivo original de T6 (não alterado)
.\.venv\Scripts\pytest.exe revisao_ia -v

# Subir a API para testes manuais (Swagger UI em http://127.0.0.1:8000/docs)
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

## Integração contínua (CI)

O workflow [`.github/workflows/testes.yml`](.github/workflows/testes.yml) executa automaticamente a suíte com cobertura em cada `push` e `pull_request` (Ubuntu + Python 3.12), publica o resumo no *Step Summary* e anexa os artefatos `coverage.xml`, `pytest-report.xml` e `pytest-output.txt`.

## Mapa dos entregáveis

| Tarefa | Arquivo / Pasta | Conteúdo |
|---|---|---|
| **T1** | [`entrega/01_analise_especificacao.md`](entrega/01_analise_especificacao.md) | 12 ambiguidades/lacunas (`AMB-01`–`AMB-12`), perguntas e premissas |
| **T2** | [`entrega/02_plano_de_testes.md`](entrega/02_plano_de_testes.md) | Escopo, riscos (`R-01`–`R-14`), estratégia, ambiente, critérios e cronograma |
| **T3** | [`entrega/03_casos_de_teste.md`](entrega/03_casos_de_teste.md) | 73 casos (`CT-001`–`CT-073`) com PE, AVL, TD, TE e matriz de rastreabilidade |
| **T4** | [`tests/`](tests/) | Suíte automatizada `pytest` (169 itens, 99% de cobertura) |
| **T5** | [`entrega/04_defeitos.md`](entrega/04_defeitos.md) | 17 defeitos reproduzidos (`DEF-01`–`DEF-17`) com evidências e causa provável |
| **T6** | [`entrega/05_revisao_testes_ia.md`](entrega/05_revisao_testes_ia.md) | Revisão de código dos 8 testes de `revisao_ia/test_gerado_por_ia.py` |
| **T7** | [`.github/workflows/testes.yml`](.github/workflows/testes.yml) e `README.md` | Pipeline de CI e instruções reproduzíveis |
| **T8** | [`entrega/06_relatorio_final.md`](entrega/06_relatorio_final.md) e [`entrega/07_uso_de_ia.md`](entrega/07_uso_de_ia.md) | Relatório executivo e declaração transparente de uso de IA |
