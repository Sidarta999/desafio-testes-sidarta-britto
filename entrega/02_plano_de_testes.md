# Plano de Testes — RotaCerta v1.3

## 1. Objetivo e escopo

Avaliar a qualidade da **RotaCerta API v1.3** em relação à [especificação de requisitos](../docs/ESPECIFICACAO.md), identificando defeitos reais, validando regras de negócio e contratos HTTP, automatizando uma suíte de regressão confiável e fornecendo recomendação fundamentada sobre a liberação em produção.

### 1.1 Dentro do escopo
- Requisitos funcionais **`RF01` a `RF06`**: cotação de frete, agendamento, consulta por ID, listagem com filtros/paginação/ordenação, alteração de status e rotas de apoio (`/health` e `/api/v1/_teste/reset`).
- Regras de negócio **`RN01` a `RN11`**: placa, CPF, nome/origem/destino, tipos de veículo e capacidade, distância, cálculo de frete mínimo e arredondamento, pedágio e valor total, janela de agendamento no fuso `America/Recife`, ciclo de vida da viagem, disponibilidade do motorista e exigência de MOPP para carga perigosa.
- Convenções gerais (**Seção 2**) e regras de validação (**Seção 5**): prefixo `/api/v1`, JSON UTF-8, formato monetário com duas casas decimais, datas ISO 8601, fuso `America/Recife` e corpo padrão de erro `{"erros": [{"campo": ..., "mensagem": ...}]}` para `404`, `409` e `422`.
- Revisão técnica da suíte gerada por IA em `revisao_ia/test_gerado_por_ia.py` (**T6**).
- Automação de regressão em integração contínua via GitHub Actions e instruções de execução no `README.md` (**T7**).

### 1.2 Fora do escopo (e por quê)
- **Testes de carga, estresse e desempenho:** a especificação não define SLAs/RNF e os dados ficam em memória (sem banco ou infraestrutura de produção).
- **Autenticação, autorização e segurança ofensiva:** a v1.3 não prevê login, tokens ou perfis de acesso.
- **Persistência, migração e recuperação de banco de dados:** conforme a Seção 1, o armazenamento é exclusivamente em memória e reiniciar o servidor apaga tudo.
- **Interface gráfica / frontend:** o sistema sob teste é uma API REST sem camada visual.
- **Correção de defeitos em `app/`:** expressamente vedada por `REGRAS.md` (seção 4.4); o objetivo é testar e evidenciar, não alterar o sistema sob teste.

## 2. Análise de riscos

A priorização **P0 → P1 → P2** combina probabilidade estimada de defeito e impacto no negócio/operação logística da RotaCerta:

| ID | Risco | Regras | Probabilidade | Impacto | Prioridade | Como será tratado |
|---|---|---|---|---|---|---|
| R-01 | Cálculo incorreto de frete mínimo (adicional de carga perigosa aplicado sobre parcela errada, desconto de 10% fora do limite `>= 1000 km`, uso de `float` e arredondamento diferente de meio para cima `ROUND_HALF_UP`), divergência financeira entre cotação e agendamento ou formato monetário fora do padrão de string com 2 casas decimais. | `RF01`, `RF02`, `RN06`, Seção 2 | Alta | Crítico | **P0** | Casos de valor-limite em `999.9`/`1000`/`1000.1`, tabela de decisão para `carga_perigosa × distância ≥ 1000`, teste específico de meio centavo (`0,005 → 0,01`), checagem de equivalência entre `POST /cotacoes` e `POST /viagens` e validação do formato `"0.00"`. |
| R-02 | Pedágio incorreto (contagem errada de eixos ou arredondamento) gerando prejuízo financeiro ou cobrança indevida. | `RN04`, `RN07` | Média | Crítico | **P0** | Testes cobrindo **todos os 5 tipos de veículo** (inclusive `BITREM` com 7 eixos) e limites de `pracas_pedagio` (`0`, `1`, `50`). |
| R-03 | Viagem com carga perigosa agendada sem motorista habilitado (MOPP), inclusive quando `motorista_mopp` é omitido (padrão `false`). | `RN11`, `RF02` | Alta | Crítico | **P0** | Tabela de decisão completa `carga_perigosa × motorista_mopp` (`true`, `false` e **omitido**). |
| R-04 | Rejeição ou aceitação incorreta de peso nos limites de capacidade dos veículos (ex.: `peso == carga_max_kg`). | `RN04` | Alta | Alto | **P0** | Valor-limite em `-1`, `0`, `1`, `carga_max_kg - 1`, `carga_max_kg` e `carga_max_kg + 1` para os veículos da tabela. |
| R-05 | Transições de status inválidas aceitas (ex.: cancelar `EM_TRANSITO`, sair de estado final ou transitar para o mesmo status). | `RN09`, `RF05` | Alta | Alto | **P0** | Matriz completa 4×4 de transição de estados (`16` combinações entre `AGENDADA`, `EM_TRANSITO`, `ENTREGUE` e `CANCELADA`). |
| R-06 | Dupla alocação do mesmo motorista em viagens ativas na mesma data (especialmente quando uma está `EM_TRANSITO`), ou bloqueio indevido após `CANCELADA`/`ENTREGUE`. | `RN10` | Alta | Alto | **P0** | Testes cobrindo todos os 4 status da viagem existente, mesma data vs. data diferente, CPF com/sem pontuação e precedência de `422` sobre `409`. |
| R-07 | Erro de data/janela de agendamento por uso de UTC em vez de `America/Recife` ou exclusão do 90º dia. | Seção 2, `RN08` | Alta | Alto | **P1** | Testes determinísticos com `monkeypatch` em `app.relogio.agora_utc()` simulando horário noturno (`01:00 UTC` = `22:00` do dia anterior em Recife) e limites `hoje-1`, `hoje`, `hoje+90`, `hoje+91`. |
| R-08 | Falha na validação/normalização de CPF (dígitos iguais, resto `10 → 0`, pontuação) ou placa (minúsculas, espaços, hífen, formatos antigo/Mercosul). | `RN01`, `RN02` | Alta | Alto | **P1** | Partições de equivalência cobrindo formatos válidos, normalização armazenada, todos os dígitos repetidos, DVs incorretos e dígito obtido com resto `10 → 0`. |
| R-09 | Quebra do contrato padrão de erro (`404`, `409`, `422`) ou erro interno `500` para entradas inválidas (ex.: status inexistente em `PATCH`). | Seção 2, Seção 5, `RF03`, `RF05` | Média | Alto | **P1** | Verificação explícita do schema `{"erros": [{"campo", "mensagem"}]}` em todos os cenários `404`, `409` e `422`, além de campos ausentes, tipos incompatíveis e múltiplos erros simultâneos. |
| R-10 | Paginação, contagem `total_paginas`, ordenação, filtros combinados ou filtro por placa normalizada incorretos na listagem. | `RF04` | Alta | Médio | **P1** | Testes com `0`, `1`, `10`, `11`, `23` itens, `pagina` acima do total, empate de `data_partida` (desempate por `id`), filtro `placa` com hífen/minúsculas, filtros combinados (`status` + `placa`) e validação de limites inválidos (`pagina=0/-1`, `tamanho=0/51`, `status` inexistente). |
| R-11 | Aceitação ou rejeição incorreta nos limites de distância (`1` a `3.000 km`, máximo 1 casa decimal) ou de praças de pedágio (`0` a `50`). | `RF01`, `RN05` | Média | Alto | **P1** | Análise de valor-limite em `distancia_km` (`0.9`, `1`, `3000`, `3000.1`, `10.25`, `0`, `-5`) e em `pracas_pedagio` (`-1`, `0`, `1`, `50`, `51`). |
| R-12 | Validação inadequada de `motorista_nome`, `origem` e `destino` (espaços nas pontas, limite `100`/`101`, origem = destino variando caixa). | `RN03`, `RF02` | Média | Médio | **P2** | Valor-limite de comprimento (`0`, `1`, `100`, `101`, só espaços) e comparação insensível a maiúsculas/minúsculas. |
| R-13 | Testes herdados de IA com oráculo errado, falta de isolamento ou asserções frágeis mascarando defeitos. | `T6` | Alta | Médio | **P2** | Revisão linha a linha de `revisao_ia/test_gerado_por_ia.py` e criação de versões confiáveis em `tests/`. |
| R-14 | Efeito colateral indevido em cotação, inconsistência na consulta por ID após alterações de status, vazamento de estado entre testes ou regressão nas rotas de apoio (`/health` e `/api/v1/_teste/reset`). | `RF01`, `RF03`, `RF06` | Baixa | Médio | **P2** | Verificar que `POST /cotacoes` não cria/altera viagens, que `GET /viagens/{id}` reflete exatamente o estado criado e atualizado por `PATCH`, além de fixture isolando o repositório e testes dedicados para `/health` (`200`) e `/_teste/reset` (`204`). |

**Critério de priorização:** todos os riscos **P0** recebem cobertura exaustiva e são os primeiros a serem projetados e automatizados; riscos **P1** recebem cobertura completa dos fluxos principais e limites críticos; riscos **P2** recebem cobertura objetiva e limpa.

## 3. Abordagem

### Níveis e tipos de teste
- **Testes de integração de API (caixa-preta):** execução em processo com `FastAPI TestClient` (via `pytest`, sem servidor rodando), guiados estritamente pela especificação.
- **Testes de contrato HTTP e validação de esquema:** verificação de códigos de status (`200`, `201`, `204`, `404`, `409`, `422`), campos obrigatórios, formatação monetária e corpo padrão de erro.
- **Testes funcionais de regras de negócio e cálculos financeiros:** conferência dos resultados contra cálculos independentes feitos pela especificação (usando `Decimal` com `ROUND_HALF_UP` apenas como oráculo de verificação ou valores calculados manualmente).
- **Testes temporais determinísticos:** controle explícito do relógio via `monkeypatch` em `app.relogio.agora_utc()`, garantindo que a suíte produza o mesmo resultado em qualquer data/hora e fuso do runner.
- **Testes de máquina de estados:** cobertura completa das transições permitidas e proibidas em `RN09`.
- **Revisão estática de testes (T6):** análise crítica tipo *code review* de `revisao_ia/test_gerado_por_ia.py` (oráculo, isolamento, determinismo e asserções).
- **Regressão automatizada em CI (T7):** execução automática com relatório de cobertura (`pytest-cov`) a cada `push` no GitHub Actions.

### Técnicas de projeto de casos
- **Partição de Equivalência (PE):** classes válidas e inválidas de `tipo_veiculo`, `placa` (antiga, Mercosul, inválida), `cpf` (válido, pontuação, DV inválido, repetidos), `motorista_nome`/`origem`/`destino`, `status` e campos obrigatórios/tipos.
- **Análise de Valor-Limite (AVL):** `peso_carga_kg` (`-1`, `0`, `1`, `max-1`, `max`, `max+1`), `distancia_km` (`0.9`, `1`, `999.9`, `1000`, `1000.1`, `3000`, `3000.1`, `10.25`), `pracas_pedagio` (`-1`, `0`, `1`, `50`, `51`), `motorista_nome` (`0`, `1`, `100`, `101` chars), `data_partida` (`hoje-1`, `hoje`, `hoje+90`, `hoje+91`), paginação (`pagina=0,1`, `tamanho=0,1,50,51`).
- **Tabela de Decisão (TD):** combinações de cálculo (`carga_perigosa × distancia ≥ 1000`), exigência de habilitação (`carga_perigosa × motorista_mopp ∈ {true, false, omitido}`) e disponibilidade de motorista (`status existente × mesma data × mesmo CPF`, além da precedência `422` vs. `409`).
- **Teste de Transição de Estados (TE):** matriz completa `4 × 4` das transições de `AGENDADA`, `EM_TRANSITO`, `ENTREGUE` e `CANCELADA` (validando `200` nas 3 válidas e `409` nas 13 inválidas), além de checagem de efeito colateral em `RN10`.

### Testes manuais/exploratórios × automatizados
- **Exploratórios/manuais direcionados:** sondagem rápida de bordas sutis (virada de dia `UTC` vs. `America/Recife`, valores que produzem meio centavo exato `.xx5`, omissão de campos opcionais, múltiplos erros simultâneos, `PATCH` com status inválido, paginação com divisão não exata).
- **Automatizados (`pytest`):** todo comportamento validado — seja conforme a especificação ou defeito confirmado — vira teste automatizado. Todo teste que falha devido a um defeito real é marcado com `@pytest.mark.xfail(reason="DEF-NN: ...")` (aproveitando `xfail_strict = true` do `pytest.ini`), de modo que a suíte fique verde na v1.3 e acuse automaticamente (`XPASS`) quando o defeito for corrigido.

## 4. Ambiente e dados de teste

- **Runtime e ferramentas:** Python `3.12.10` (compatível com o requisito `≥ 3.11`), `.venv` isolado com as versões exatas de `requirements.txt` (`fastapi==0.115.6`, `pydantic==2.10.4`, `anyio==4.7.0`, `uvicorn==0.34.0`, `httpx==0.28.1`, `pytest==8.3.4`, `pytest-cov==6.0.0`, `tzdata==2024.2`).
- **Plataformas:** execução local em Windows (PowerShell) e execução contínua em `ubuntu-latest` (GitHub Actions).
- **Isolamento de estado:** fixture `client` em `tests/conftest.py` executando `repositorio.limpar()` antes e depois de cada teste, sem dependência de ordem de execução.
- **Controle temporal:** substituição determinística de `app.relogio.agora_utc()` via `monkeypatch` em todos os testes que dependem de data/hora.
- **Massa de dados:** 100% fictícia (nenhum dado pessoal real, em conformidade com `REGRAS.md`, seção 8). CPFs válidos e inválidos serão gerados/validados por algoritmo, contemplando casos com resto `10 → 0` no dígito verificador e sequências de 11 dígitos iguais. Placas fictícias nos padrões antigo (`AAA9999` / `AAA-9999`) e Mercosul (`AAA9A99`).

## 5. Critérios de entrada, de saída e de suspensão

**Critérios de entrada**
- Especificação (`docs/ESPECIFICACAO.md`) analisada e premissas documentadas (`entrega/01_analise_especificacao.md`).
- Ambiente virtual `.venv` instalado com `requirements.txt` original e suíte de exemplo passando (`3 passed`).
- Primeiro commit do pacote original preservado no histórico Git (`038e653`).

**Critérios de saída**
- `100%` dos requisitos (`RF01`–`RF06`) e regras (`RN01`–`RN11`) cobertos na matriz de rastreabilidade (`entrega/03_casos_de_teste.md` ou `.csv`).
- Execução de `pytest` na raiz encerrando com código `0` (apenas `passed` e `xfailed`, zero `failed`, zero `errors` e zero `xpassed`).
- Cobertura de código sobre o pacote `app` igual ou superior a **90%** (medida com `pytest-cov`).
- Todos os defeitos reportados em `entrega/04_defeitos.md` reproduzidos, com evidência real e vinculados a testes `xfail` correspondentes.
- Zero falsos positivos conhecidos (resultados esperados revisados contra a especificação, nunca ajustados ao comportamento atual).
- Revisão completa de T6, pipeline funcional em `.github/workflows/testes.yml`, `README.md` atualizado, relatório final (T8) e declaração de uso de IA (T8) concluídos.
- Diretórios `app/` e `revisao_ia/` rigorosamente idênticos ao commit inicial.

**Critérios de suspensão e retomada**
- **Suspender** a execução caso ocorra alteração indevida em `app/`/`revisao_ia/`, indisponibilidade do ambiente Python/dependências, ou descoberta de contradição na especificação que invalide um lote de expectativas.
- **Retomar** após restaurar os arquivos/ambiente ou registrar formalmente a nova premissa em `entrega/01_analise_especificacao.md` e recalcular os resultados esperados afetados.

## 6. Cronograma (dentro das 10 horas) e métricas de acompanhamento

| Bloco | Atividade / Entrega | Tempo estimado | Checkpoint Git |
|---|---|---|---|
| 0 | Setup do ambiente, repositório Git e validação inicial | 0h30 | Commit inicial (`038e653`) |
| 1 | **T1** Análise da especificação + **T2** Plano de testes | 1h30 | Commit + revisão conjunta |
| 2 | **T3** Casos de teste (PE, AVL, TD, TE) e matriz de rastreabilidade | 1h30 | Commit incremental |
| 3 | **T4** Automação `pytest` (Riscos P0 → P1 → P2, `xfail` para defeitos) | 2h45 | Commits por módulo de teste |
| 4 | **T5** Relatórios de defeitos reproduzidos com evidências | 1h15 | Commit + revisão cruzada T3/T4/T5 |
| 5 | **T6** Revisão dos testes de IA + **T7** CI GitHub Actions e `README.md` | 1h00 | Commit incremental |
| 6 | **T8** Relatório final + Declaração de uso de IA | 0h45 | Commit incremental |
| 7 | Revisão final conjunta, `pytest` limpo, checagem de estrutura e tag `entrega-final` | 0h45 | Push final + tag |
| **Total** | | **10h00** | |

> *Observação:* os blocos serão executados em ciclos curtos com revisão crítica de cada entrega antes dos commits incrementais, mantendo folga antes do prazo final (`19/12/2026 às 00:00`).

### Métricas de acompanhamento
- **Cobertura de requisitos:** `(RF + RN com ≥ 1 caso automatizado) / 17` (meta: `100%`).
- **Cobertura de código:** `%` de linhas executadas no pacote `app` via `pytest --cov=app --cov-report=term-missing` (meta: `≥ 90%`).
- **Saúde da suíte:** contagem de `passed`, `xfailed`, `xpassed`, `failed` e `errors` (meta na v1.3: `0` falhas/erros/`xpassed`).
- **Defeitos encontrados por severidade:** total confirmado e reproduzido distribuído em `Crítica`, `Alta`, `Média` e `Baixa`, com vínculo para o teste `xfail`.
- **Qualidade de oráculo:** número de falsos positivos identificados na revisão cruzada (meta: `0`).
