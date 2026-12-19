# Projeto de Casos de Teste e Rastreabilidade — RotaCerta v1.3

## Resumo quantitativo

- **Total de casos projetados:** `73` (`CT-001` a `CT-073`), todos automatizados (`100%`).
- **Expansão parametrizada no `pytest`:** `166` execuções provenientes dos casos abaixo + `3` testes originais de `tests/test_exemplo.py` = **`169` itens executados** (`131 passed`, `38 xfailed` na versão `1.3.0`, cobertura de **`99%`** sobre `app`).
- **Técnicas aplicadas explicitamente:** Partição de Equivalência (**PE**), Análise de Valor-Limite (**AVL**), Tabela de Decisão (**TD**) e Teste de Transição de Estados (**TE**).
- **Oráculo:** todos os resultados esperados foram calculados diretamente a partir de [docs/ESPECIFICACAO.md](../docs/ESPECIFICACAO.md), independentemente da implementação atual. Os dados (CPFs, placas e nomes) são 100% fictícios/sintéticos.
- **Controle temporal:** nos testes de agendamento, `app.relogio.agora_utc()` é fixado pela fixture `relogio_fixo` em `2026-06-10T15:00:00+00:00` (`12:00` em `America/Recife`, portanto `hoje = 2026-06-10`).

---

## Grupo 1 — Cotação, tipos de veículo, capacidade, distância e pedágio (`tests/test_cotacoes.py`)

### Partição de Equivalência (PE)

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-001 | `RF01`, `RN06`, `RN07`, Seção 2 | PE | — | `VUC`, `50 km`, `1000 kg`, `carga_perigosa=false`, `pracas_pedagio=1` | `200`; exatamente as 7 chaves de RF01 (`AMB-01`); `frete_minimo="185.00"` (`2,10×50+80`), `pedagio="14.80"` (`7,40×2×1`), `valor_total="199.80"`; regex `^\d+\.\d{2}$` | sim | `test_cotacao_campos_resposta_e_formato_monetario` |
| CT-002 | `RF01` | PE | — | `VUC`, `10 km`, `500 kg` (omitindo `carga_perigosa` e `pracas_pedagio`) | `200`; `carga_perigosa=false`, `pracas_pedagio=0`, `frete_minimo="101.00"`, `pedagio="0.00"`, `valor_total="101.00"` | sim | `test_cotacao_valores_padrao_opcionais` |
| CT-003 | `RF01` | PE | Repositório vazio | `TRUCK`, `200 km`, `5000 kg`, `pracas_pedagio=4` | `200`; `GET /api/v1/viagens` mantém `total_itens=0` (sem efeito colateral) | sim | `test_cotacao_nao_cria_viagem_nem_altera_dados` |
| CT-004 | `RF01`, `RN04`, `RN06`, `RN07` | PE | — | `100 km`, `3 praças` para `VUC` (`1000 kg`), `TOCO` (`3000 kg`), `TRUCK` (`8000 kg`), `CARRETA` (`20000 kg`) | `200`; `VUC`: `290.00`/`44.40`/`334.40`; `TOCO`: `400.00`/`44.40`/`444.40`; `TRUCK`: `530.00`/`66.60`/`596.60`; `CARRETA`: `750.00`/`111.00`/`861.00` | sim | `test_cotacao_tipos_veiculo_e_pedagio` |
| CT-005 | `RF01`, `RN04`, `RN06`, `RN07` | PE | — | `BITREM`, `100 km`, `10000 kg`, `pracas_pedagio=0` | `200`; `frete_minimo="960.00"` (`6,20×100+340`), `pedagio="0.00"`, `valor_total="960.00"` | sim | `test_cotacao_bitrem_sem_pedagio` |
| CT-006 | `RN04`, `RN07` | PE | — | `BITREM`, `100 km`, `10000 kg`, `pracas_pedagio` ∈ `{1, 50}` | `200`; `1 praça`: `pedagio="51.80"` (`7,40×7×1`), `valor_total="1011.80"`; `50 praças`: `pedagio="2590.00"` (`7,40×7×50`), `valor_total="3550.00"` (**`xfail`: `DEF-04`**) | sim | `test_cotacao_bitrem_pedagio_sete_eixos` |
| CT-007 | `RN04` | PE | — | `tipo_veiculo` ∈ `{"MOTO", "truck", ""}`, `10 km`, `50 kg` (`AMB-06`) | `422` no formato padrão com erro em `tipo_veiculo` | sim | `test_cotacao_tipo_veiculo_invalido` |

### Análise de Valor-Limite (AVL)

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-008 | `RN04` | AVL | — | `peso_carga_kg` ∈ `{1, carga_max_kg - 1}` para os 5 tipos (`VUC`, `TOCO`, `TRUCK`, `CARRETA`, `BITREM`), `10 km` | `200` para todas as 10 combinações | sim | `test_cotacao_peso_limites_validos` |
| CT-009 | `RN04` | AVL | — | `peso_carga_kg == carga_max_kg`: `VUC=3000`, `TOCO=6000`, `TRUCK=14000`, `CARRETA=33000`, `BITREM=45000` | `200` (regra: "menor ou igual à carga máxima") (**`xfail`: `DEF-05`**) | sim | `test_cotacao_peso_igual_carga_maxima_aceito` |
| CT-010 | `RN04` | AVL | — | `VUC` ∈ `{-1, 0, 3001}`, `TOCO=6001`, `TRUCK=14001`, `CARRETA=33001`, `BITREM=45001` | `422` no formato padrão com erro em `peso_carga_kg` | sim | `test_cotacao_peso_fora_dos_limites` |
| CT-011 | `RN05`, `RN06` | AVL | — | `VUC`, `100 kg`, `0 praças`, `distancia_km` ∈ `{1, 1.5, 999.9, 1000.1, 3000}` | `200`; `1→"82.10"`, `1.5→"83.15"`, `999.9→"2179.79"`, `1000.1→"1962.19"`, `3000→"5742.00"` | sim | `test_cotacao_distancia_limites_validos` |
| CT-012 | `RN05` | AVL | — | `VUC`, `100 kg`, `distancia_km` ∈ `{-5, 0, 0.9, 3000.1, 10.25, 100.01}` | `422` no formato padrão com erro em `distancia_km` | sim | `test_cotacao_distancia_invalida` |
| CT-013 | `RF01`, `RN07` | AVL | — | `VUC`, `10 km`, `100 kg`, `pracas_pedagio` ∈ `{0, 50}` | `200`; `0→"0.00"`, `50→"740.00"` (`7,40×2×50`) | sim | `test_cotacao_pracas_pedagio_limites_validos` |
| CT-014 | `RF01` | AVL | — | `VUC`, `10 km`, `100 kg`, `pracas_pedagio` ∈ `{-1, 51}` | `422` no formato padrão com erro em `pracas_pedagio` | sim | `test_cotacao_pracas_pedagio_invalidas` |

---

## Grupo 2 — Cálculo de frete mínimo e arredondamento (`RN06`, `tests/test_cotacoes.py`)

### Tabela de Decisão — `RN06` (`carga_perigosa × distancia_km`)

| Condição / Regra | R1 (`CT-015`) | R2 (`CT-017`) | R3 (`CT-016`) | R4 (`CT-018`) | R5 (`CT-020`) | R6 (`CT-019`) |
|---|---|---|---|---|---|---|
| `carga_perigosa` | Não | Não | Não | Sim | Sim | Sim |
| `distancia_km` | `< 1000` | `== 1000` | `> 1000` | `< 1000` | `== 1000` | `> 1000` |
| Adicional `+20%` **somente** sobre componente km | — | — | — | Sim | Sim | Sim |
| Desconto `-10%` sobre frete | — | Sim | Sim | — | Sim | Sim |

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-015 | `RN06` | TD + AVL | — | `CARRETA`, `999.9 km`, `10000 kg`, `carga_perigosa=false` | `200`; `4,90×999,9+260 = 5159,51` → `"5159.51"` | sim | `test_frete_sem_carga_perigosa_abaixo_de_1000_km` |
| CT-016 | `RN06` | TD | — | `CARRETA`, `1200 km`, `10000 kg`, `carga_perigosa=false` | `200`; `(4,90×1200+260)×0,9 = 6140×0,9` → `"5526.00"` | sim | `test_frete_sem_carga_perigosa_acima_de_1000_km` |
| CT-017 | `RN06` | TD + AVL | — | `VUC`, `1000 km`, `1000 kg`, `carga_perigosa=false` | `200`; `(2,10×1000+80)×0,9 = 2180×0,9` → `"1962.00"` (**`xfail`: `DEF-02`**) | sim | `test_frete_desconto_no_limite_exato_1000_km` |
| CT-018 | `RN06` | TD | — | `CARRETA`, `100 km`, `10000 kg`, `carga_perigosa=true` | `200`; `(4,90×100)×1,20+260 = 588+260` → `"848.00"` (**`xfail`: `DEF-01`**) | sim | `test_frete_carga_perigosa_abaixo_de_1000_km` |
| CT-019 | `RN06` | TD | — | `CARRETA`, `1200 km`, `10000 kg`, `carga_perigosa=true` | `200`; `((4,90×1200)×1,20+260)×0,90 = 7316×0,90` → `"6584.40"` (**`xfail`: `DEF-01`**) | sim | `test_frete_carga_perigosa_acima_de_1000_km` |
| CT-020 | `RN06` | TD + AVL | — | `TRUCK`, `1000 km`, `5000 kg`, `carga_perigosa=true` | `200`; `((3,50×1000)×1,20+180)×0,90 = 4380×0,90` → `"3942.00"` (**`xfail`: `DEF-01`, `DEF-02`**) | sim | `test_frete_carga_perigosa_exatamente_1000_km` |
| CT-021 | `RN06` | AVL | — | `carga_perigosa=false`: (`TRUCK`, `1000.3 km`, `5000 kg`) e (`VUC`, `1007.5 km`, `1000 kg`) | `200`; `TRUCK`: `3312,945 → "3312.95"`; `VUC`: `1976,175 → "1976.18"` (meio para cima) (**`xfail`: `DEF-03`**) | sim | `test_frete_arredondamento_meio_para_cima` |

---

## Grupo 3 — Agendamento, consulta por ID, MOPP e janela de data (`tests/test_viagens_criacao.py`)

### Tabela de Decisão — `RN11` (`carga_perigosa × motorista_mopp`)

| Condição / Ação | R1 | R2 | R3 | R4 | R5 | R6 (`DEF-06`) |
|---|---|---|---|---|---|---|
| `carga_perigosa` | `false` | `false` | `false` | `true` | `true` | `true` |
| `motorista_mopp` | `false` | `true` | omitido | `true` | `false` | omitido (padrão `false`) |
| Resultado esperado | `201` | `201` | `201` | `201` | `422` | `422` |

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-022 | `RF02`, `RN01`, `RN02`, Seção 2 | PE | `relogio_fixo` | Payload válido com `placa="ABC-1234"`, `motorista_cpf="100.000.002-80"` | `201`; `id > 0`, `status="AGENDADA"`, `placa="ABC1234"`, `motorista_cpf="10000000280"`, valores iguais a `POST /cotacoes`, `criada_em` ISO 8601 com fuso (`AMB-02`) | sim | `test_criar_viagem_valida_retorna_201_e_equivalencia_com_cotacao` |
| CT-023 | `RF02` | PE | `relogio_fixo` | Duas viagens válidas com CPFs distintos (`CPF_1`, `CPF_2`) | `201` em ambas; `id2 > id1` (`AMB-12`) | sim | `test_criar_viagem_ids_sequenciais_crescentes` |
| CT-024 | `RF03` | PE | `relogio_fixo`; 1 viagem criada | `GET /api/v1/viagens/{id}` | `200`; objeto retornado idêntico ao criado | sim | `test_consultar_viagem_existente_retorna_200` |
| CT-025 | `RF03` | PE | Repositório vazio | `GET /api/v1/viagens/9999` | `404` | sim | `test_consultar_viagem_inexistente_retorna_404` |
| CT-026 | `RF03`, Seção 2 | PE | Repositório vazio | `GET /api/v1/viagens/9999` | `404` no formato padrão `{"erros": [{"campo", "mensagem"}]}` (`AMB-10`) (**`xfail`: `DEF-17`**) | sim | `test_consultar_viagem_inexistente_formato_erro_padrao` |
| CT-027 | `RF02`, `RN06`, `RN11` | PE | `relogio_fixo` | `CARRETA`, `100 km`, `10000 kg`, `carga_perigosa=true`, `motorista_mopp=true`, `0 praças` | `201`; `frete_minimo="848.00"` (**`xfail`: `DEF-01`**) | sim | `test_criar_viagem_carga_perigosa_com_mopp_valor_correto` |
| CT-028 | `RN11` | TD | `relogio_fixo` | Pares `(false,false)`, `(false,true)`, `(false,omitido)`, `(true,true)`, `(true,false)` | `201` nos 4 primeiros; `422` no último com campo em `{"motorista_mopp","carga_perigosa"}` (`AMB-10`) | sim | `test_mopp_tabela_decisao_casos_conformes` |
| CT-029 | `RN11`, `RF02` | TD | `relogio_fixo` | `carga_perigosa=true` com chave `motorista_mopp` **omitida** (`AMB-12`) | `422` no formato padrão (padrão de `motorista_mopp` é `false`) (**`xfail`: `DEF-06`**) | sim | `test_carga_perigosa_sem_informar_mopp_retorna_422` |
| CT-030 | `RN08` | AVL | `relogio_fixo` (`2026-06-10`) | `data_partida="2026-06-10"` (`hoje`) | `201` | sim | `test_data_partida_hoje_aceita` |
| CT-031 | `RN08` | AVL | `relogio_fixo` (`2026-06-10`) | `data_partida="2026-09-07"` (`hoje + 89 dias`) | `201` | sim | `test_data_partida_89_dias_aceita` |
| CT-032 | `RN08` | AVL | `relogio_fixo` (`2026-06-10`) | `data_partida="2026-09-08"` (`hoje + 90 dias`) | `201` (regra: "no máximo 90 dias, inclusive") (**`xfail`: `DEF-11`**) | sim | `test_data_partida_exatamente_90_dias_aceita` |
| CT-033 | `RN08` | AVL | `relogio_fixo` (`2026-06-10`) | `data_partida="2026-06-09"` (`hoje - 1 dia`) | `422` no formato padrão com erro em `data_partida` | sim | `test_data_partida_ontem_rejeitada` |
| CT-034 | `RN08` | AVL | `relogio_fixo` (`2026-06-10`) | `data_partida="2026-09-09"` (`hoje + 91 dias`) | `422` no formato padrão com erro em `data_partida` | sim | `test_data_partida_91_dias_rejeitada` |
| CT-035 | Seção 2, `RN08` | AVL | `agora_utc = 2026-06-11T01:30:00+00:00` (`2026-06-10 22:30` em `America/Recife`) | `data_partida="2026-06-10"` | `201` ("hoje" em `America/Recife` ainda é `2026-06-10`) (**`xfail`: `DEF-10`**) | sim | `test_data_partida_hoje_em_recife_durante_madrugada_utc_aceita` |

---

## Grupo 4 — Validação e normalização de placa, CPF e textos (`tests/test_validacoes_viagem.py`)

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-036 | `RN01` | PE | `relogio_fixo` | `placa` ∈ `{"ABC1234", "ABC-1234", "  ABC-1234  ", "QWE4R56", "  QWE4R56  "}` | `201`; armazenada sem espaços e sem hífen (`ABC1234` ou `QWE4R56`) | sim | `test_placas_validas_maiusculas_normalizadas` |
| CT-037 | `RN01` | PE | `relogio_fixo` | `placa` ∈ `{"abc-1234", "abc1d23", " AbC1d23 "}` | `201`; armazenada em maiúsculas e normalizada (`ABC1234` / `ABC1D23`) (**`xfail`: `DEF-07`**) | sim | `test_placas_validas_minusculas_normalizadas` |
| CT-038 | `RN01` | PE | `relogio_fixo` | `placa` ∈ `{"", "   ", "AB12345", "ABCD123", "1234567", "ABC123", "ABC12345", "ABC1DE2"}` | `422` no formato padrão com erro em `placa` | sim | `test_placas_invalidas_rejeitadas` |
| CT-039 | `RN02` | PE | `relogio_fixo` | `motorista_cpf` ∈ `{"10000000280", "100.000.002-80"}` | `201`; armazenado como `"10000000280"` | sim | `test_cpf_valido_com_e_sem_pontuacao_normalizado` |
| CT-040 | `RN02` | PE | `relogio_fixo` | `motorista_cpf` ∈ `{"111.111.111-11", "00000000000", "999.999.999-99"}` | `422` no formato padrão com erro em `motorista_cpf` (**`xfail`: `DEF-08`**) | sim | `test_cpf_onze_digitos_iguais_rejeitado` |
| CT-041 | `RN02` | PE | `relogio_fixo` | `motorista_cpf` ∈ `{"100.000.001-08", "10000002810"}` (resto `10 → DV 0`) | `201`; armazenado só com dígitos (`"10000000108"`, `"10000002810"`) (**`xfail`: `DEF-09`**) | sim | `test_cpf_valido_com_digito_verificador_zero_resto_10_aceito` |
| CT-042 | `RN02` | PE | `relogio_fixo` | `motorista_cpf` ∈ `{"10000000281", "100.000.002-90", "1234567890", "123456789012", ""}` | `422` no formato padrão com erro em `motorista_cpf` | sim | `test_cpf_invalido_tamanho_ou_dv_incorreto` |
| CT-043 | `RN03`, `RF02` | AVL | `relogio_fixo` | `motorista_nome` ∈ `{"A", "  A  ", "X"×100, "  "+"X"×100+"  "}` | `201`; armazenado sem espaços nas pontas | sim | `test_motorista_nome_limites_validos` |
| CT-044 | `RN03`, `RF02` | AVL | `relogio_fixo` | `motorista_nome` ∈ `{"", "   ", "X"×101}` | `422` no formato padrão com erro em `motorista_nome` | sim | `test_motorista_nome_limites_invalidos` |
| CT-045 | `RN03`, `RF02` | PE | `relogio_fixo` | (`"  Recife  "`, `"  Olinda  "`) e (`"Maceio"`, `"Maceió"`) (`AMB-05`) | `201`; espaços removidos nas pontas | sim | `test_origem_e_destino_validos` |
| CT-046 | `RN03`, `RF02` | PE | `relogio_fixo` | `origem` vazia/só espaços; `destino` vazia/só espaços; `origem`/`destino` iguais variando caixa | `422` no formato padrão com erro no campo correspondente (`origem` ou `destino`) | sim | `test_origem_e_destino_invalidos` |

---

## Grupo 5 — Disponibilidade do motorista (`RN10`, `tests/test_disponibilidade.py`)

### Tabela de Decisão — `RN10`

| Condição / Ação | R1 (`CT-047`) | R2 (`CT-048`, `DEF-13`) | R3 (`CT-049`) | R4 (`CT-050`) | R5 (`CT-051`) | R6 (`CT-052`) |
|---|---|---|---|---|---|---|
| Erros prévios (`RN01`–`RN08`, `RN11`) | Não | Não | Não | Não | Não | Sim (`placa` inválida) |
| Mesmo CPF (normalizado) | Sim | Sim | Sim | Sim | Não | Sim |
| Mesma `data_partida` | Sim | Sim | Sim | Não | Sim | Sim |
| Status da viagem existente | `AGENDADA` | `EM_TRANSITO` | `CANCELADA` / `ENTREGUE` | `AGENDADA` | `AGENDADA` | `AGENDADA` |
| Resultado esperado | `409` | `409` | `201` | `201` | `201` | `422` |

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-047 | `RN10` | TD | Viagem `AGENDADA` (`CPF_1`, `2026-06-15`) | Nova viagem com `motorista_cpf="100.000.002-80"`, `2026-06-15`, outra placa | `409` no formato padrão com erro em `motorista_cpf` | sim | `test_motorista_com_viagem_agendada_mesma_data_retorna_409` |
| CT-048 | `RN10` | TD | Viagem `EM_TRANSITO` (`CPF_1`, `2026-06-15`) | Nova viagem com `CPF_1`, `2026-06-15`, outra placa | `409` no formato padrão com erro em `motorista_cpf` (**`xfail`: `DEF-13`**) | sim | `test_motorista_com_viagem_em_transito_mesma_data_retorna_409` |
| CT-049 | `RN10` | TD | Viagem `CANCELADA` ou `ENTREGUE` (`CPF_1`, `2026-06-15`) | Nova viagem com `CPF_1`, `2026-06-15` | `201` | sim | `test_motorista_apos_cancelada_ou_entregue_pode_agendar_mesma_data` |
| CT-050 | `RN10` | TD | Viagem `AGENDADA` (`CPF_1`, `2026-06-15`) | Nova viagem com `CPF_1`, `2026-06-16` | `201` | sim | `test_mesmo_motorista_em_datas_diferentes_aceito` |
| CT-051 | `RN10` | TD | Viagem `AGENDADA` (`CPF_1`, `ABC1234`, `2026-06-15`) | Nova viagem com `CPF_2`, `ABC1234`, `2026-06-15` (`AMB-09`) | `201` | sim | `test_motoristas_diferentes_mesma_data_e_mesma_placa_aceito` |
| CT-052 | `RN10`, Seção 5 | TD | Viagem `AGENDADA` (`CPF_1`, `2026-06-15`) | Nova viagem com `CPF_1`, `2026-06-15`, `placa="INVALIDA"` | `422` no formato padrão com erro em `placa` (precedência sobre `409`) | sim | `test_validacoes_422_precedem_conflito_409` |

---

## Grupo 6 — Listagem, ordenação, filtros e paginação (`RF04`, `tests/test_listagem.py`)

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-053 | `RF04` | PE | Repositório vazio | `GET /api/v1/viagens` | `200`; `itens=[]`, `pagina=1`, `tamanho=10`, `total_itens=0`, `total_paginas=0` | sim | `test_listar_viagens_vazia` |
| CT-054 | `RF04` | PE | Viagens em `2026-06-20`, `2026-06-15` (1ª) e `2026-06-15` (2ª) | `GET /api/v1/viagens` | `200`; ordem crescente de `data_partida` e desempate por `id` crescente | sim | `test_listar_viagens_ordenacao_data_e_desempate_id` |
| CT-055 | `RF04` | PE | 1 `EM_TRANSITO` e 1 `AGENDADA` | `?status=AGENDADA`, `?status=EM_TRANSITO`, `?status=INEXISTENTE`, `?status=agendada` (`AMB-06`) | `200` com `1` item nos válidos; `422` com campo `status` nos inválidos | sim | `test_listar_viagens_filtro_status_valido_e_invalido` |
| CT-056 | `RF04` | PE | `ABC1234` (`EM_TRANSITO`) e `QWE4R56` (`AGENDADA`) | `?placa=ABC1234`, `?placa=ABC1234&status=EM_TRANSITO`, `?placa=ABC1234&status=AGENDADA` | `200`; `total_itens` = `1`, `1`, `0` | sim | `test_listar_viagens_filtro_placa_exata_e_combinado_com_status` |
| CT-057 | `RF04`, `RN01` | PE | 1 viagem com `placa="ABC1234"` | `?placa=ABC-1234` e `?placa= ABC1234 ` | `200`; `total_itens=1` (**`xfail`: `DEF-14`**) | sim | `test_listar_viagens_filtro_placa_normaliza_hifen_e_espacos` |
| CT-058 | `RF04`, `RN01` | PE | 1 viagem com `placa="ABC1234"` | `?placa=abc-1234` e `?placa=abc1234` | `200`; `total_itens=1` (**`xfail`: `DEF-14`, `DEF-07`**) | sim | `test_listar_viagens_filtro_placa_normaliza_minusculas` |
| CT-059 | `RF04` | AVL | 10 viagens cadastradas | `tamanho=5` com `pagina` ∈ `{1, 2, 3}` (`AMB-08`) | `200`; `total_paginas=2`; pág 1 e 2 com 5 itens; pág 3 com `itens=[]` | sim | `test_listar_viagens_paginacao_multiplo_exato_e_pagina_alem_do_total` |
| CT-060 | `RF04` | AVL | `1`, `11` e `23` viagens cadastradas | `pagina=1`, `tamanho=10` | `200`; `total_paginas` = `1` (para `1`), `2` (para `11`), `3` (para `23`) (**`xfail`: `DEF-15`**) | sim | `test_listar_viagens_total_paginas_divisao_nao_exata` |
| CT-061 | `RF04` | AVL | — | `pagina` ∈ `{0, -1}`, `tamanho` ∈ `{0, 51}` | `422` no formato padrão no respectivo parâmetro | sim | `test_listar_viagens_parametros_paginacao_invalidos` |

---

## Grupo 7 — Ciclo de vida e alteração de status (`RF05`, `RN09`, `tests/test_status.py`)

### Matriz de Transição de Estados 4×4 — `RN09`

| Origem \ Destino | `AGENDADA` | `EM_TRANSITO` | `ENTREGUE` | `CANCELADA` |
|---|---|---|---|---|
| `AGENDADA` | `409` (`CT-064`) | **`200`** (`CT-062`) | `409` (`CT-064`) | **`200`** (`CT-062`) |
| `EM_TRANSITO` | `409` (`CT-064`) | `409` (`CT-064`) | **`200`** (`CT-062`) | `409` (`CT-063`, **`DEF-12`**) |
| `ENTREGUE` *(final)* | `409` (`CT-064`) | `409` (`CT-064`) | `409` (`CT-064`) | `409` (`CT-064`) |
| `CANCELADA` *(final)* | `409` (`CT-064`) | `409` (`CT-064`) | `409` (`CT-064`) | `409` (`CT-064`) |

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-062 | `RF05`, `RN09` | TE | `relogio_fixo` | `AGENDADA → EM_TRANSITO → ENTREGUE` e `AGENDADA → CANCELADA` | `200` em todas; `GET /viagens/{id}` confirma persistência do status | sim | `test_transicoes_permitidas_ciclo_de_vida` |
| CT-063 | `RF05`, `RN09` | TE | Viagem `EM_TRANSITO` | `PATCH /api/v1/viagens/{id}/status` `{"status": "CANCELADA"}` | `409` no formato padrão com erro em `status` (**`xfail`: `DEF-12`**) | sim | `test_transicao_em_transito_para_cancelada_proibida` |
| CT-064 | `RF05`, `RN09` | TE | Viagem no status de origem | As outras 12 transições proibidas da matriz 4×4 | `409` no formato padrão com erro em `status`; status anterior preservado | sim | `test_demais_transicoes_proibidas_retornam_409` |
| CT-065 | `RF05` | PE | Repositório vazio | `PATCH /api/v1/viagens/9999/status` `{"status": "EM_TRANSITO"}` | `404` | sim | `test_alterar_status_viagem_inexistente_retorna_404` |
| CT-066 | `RF05`, Seção 2 | PE | Repositório vazio | `PATCH /api/v1/viagens/9999/status` `{"status": "EM_TRANSITO"}` | `404` no formato padrão `{"erros": [{"campo", "mensagem"}]}` (`AMB-10`) (**`xfail`: `DEF-17`**) | sim | `test_alterar_status_viagem_inexistente_formato_erro_padrao` |
| CT-067 | `RF05`, Seção 2 | PE | Viagem `AGENDADA` | `{"status": "INEXISTENTE"}` e `{"status": "agendada"}` (`AMB-06`) | `422` no formato padrão com erro em `status` (**`xfail`: `DEF-16`**) | sim | `test_alterar_status_inexistente_retorna_422` |

---

## Grupo 8 — Rotas de apoio e contratos de validação (`RF06`, Seção 2, Seção 5, `tests/test_contratos_e_apoio.py`)

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Teste pytest |
|---|---|---|---|---|---|---|---|
| CT-068 | `RF06` | PE | — | `GET /health` | `200`; `status="ok"` e `versao` não vazia | sim | `test_health_retorna_status_ok_e_versao` |
| CT-069 | `RF06` | PE | 2 viagens cadastradas | `POST /api/v1/_teste/reset` | `204`; listagem vazia e `GET /viagens/{id}` retorna `404` | sim | `test_reset_apaga_todas_viagens_e_retorna_204` |
| CT-070 | `RF01`, Seção 5 | PE | — | `POST /api/v1/cotacoes` com `{}` | `422` no formato padrão com `tipo_veiculo`, `distancia_km`, `peso_carga_kg` | sim | `test_cotacao_campos_obrigatorios_ausentes_retorna_422` |
| CT-071 | `RF02`, Seção 5 | PE | — | `POST /api/v1/viagens` com `{}` | `422` no formato padrão com todos os 9 campos obrigatórios | sim | `test_viagem_campos_obrigatorios_ausentes_retorna_422` |
| CT-072 | Seção 5 | PE | `relogio_fixo` | `peso_carga_kg="pesado"`, `data_partida="invalida"`, `pracas_pedagio="dois"` | `422` no formato padrão apontando os 3 campos | sim | `test_tipos_incompativeis_retornam_422` |
| CT-073 | Seção 5 | PE | `relogio_fixo` | 6 violações de negócio simultâneas (`placa`, `motorista_cpf`, `motorista_nome`, `destino==origem`, `peso_carga_kg=0`, `distancia_km=3500`) | `422` no formato padrão com entrada para cada um dos 6 campos | sim | `test_multiplos_erros_de_negocio_simultaneos_retornam_uma_entrada_por_campo` |

---

## Matriz de rastreabilidade (`RF01`–`RF06`, `RN01`–`RN11`, Seções 2 e 5)

| Requisito / Regra | Casos de teste (`CT-NNN`) | Módulo(s) `tests/` | Defeitos encontrados |
|---|---|---|---|
| **RF01** — Cotar frete | `CT-001` a `CT-005`, `CT-013`, `CT-014`, `CT-070` | `test_cotacoes.py`, `test_contratos_e_apoio.py` | — |
| **RF02** — Agendar viagem | `CT-022`, `CT-023`, `CT-027`, `CT-029`, `CT-043` a `CT-046`, `CT-071` | `test_viagens_criacao.py`, `test_validacoes_viagem.py`, `test_contratos_e_apoio.py` | `DEF-01`, `DEF-06` |
| **RF03** — Consultar viagem | `CT-024`, `CT-025`, `CT-026` | `test_viagens_criacao.py` | `DEF-17` |
| **RF04** — Listar viagens | `CT-053` a `CT-061` | `test_listagem.py` | `DEF-07`, `DEF-14`, `DEF-15` |
| **RF05** — Alterar status | `CT-062` a `CT-067` | `test_status.py` | `DEF-12`, `DEF-16`, `DEF-17` |
| **RF06** — Rotas de apoio | `CT-068`, `CT-069` (+ `test_health`) | `test_contratos_e_apoio.py`, `test_exemplo.py` | — |
| **RN01** — Placa | `CT-022`, `CT-036`, `CT-037`, `CT-038`, `CT-057`, `CT-058` | `test_validacoes_viagem.py`, `test_listagem.py` | `DEF-07`, `DEF-14` |
| **RN02** — CPF do motorista | `CT-022`, `CT-039`, `CT-040`, `CT-041`, `CT-042` | `test_validacoes_viagem.py` | `DEF-08`, `DEF-09` |
| **RN03** — Nome, origem e destino | `CT-043` a `CT-046` | `test_validacoes_viagem.py` | — |
| **RN04** — Tipos e capacidade | `CT-004` a `CT-010` (+ `test_tipo_de_veiculo_inexistente`) | `test_cotacoes.py`, `test_exemplo.py` | `DEF-04`, `DEF-05` |
| **RN05** — Distância | `CT-011`, `CT-012` | `test_cotacoes.py` | — |
| **RN06** — Frete mínimo | `CT-001`, `CT-004`, `CT-005`, `CT-011`, `CT-015` a `CT-021`, `CT-027` | `test_cotacoes.py`, `test_viagens_criacao.py` | `DEF-01`, `DEF-02`, `DEF-03` |
| **RN07** — Pedágio e total | `CT-001`, `CT-004`, `CT-005`, `CT-006`, `CT-013` | `test_cotacoes.py` | `DEF-04` |
| **RN08** — Data de partida | `CT-030` a `CT-035` | `test_viagens_criacao.py` | `DEF-10`, `DEF-11` |
| **RN09** — Ciclo de vida | `CT-062`, `CT-063`, `CT-064` | `test_status.py` | `DEF-12` |
| **RN10** — Disponibilidade do motorista | `CT-047` a `CT-052` | `test_disponibilidade.py` | `DEF-13` |
| **RN11** — Carga perigosa e MOPP | `CT-027`, `CT-028`, `CT-029` | `test_viagens_criacao.py` | `DEF-06` |
| **Seção 2** — Convenções e erro padrão | `CT-001`, `CT-022`, `CT-026`, `CT-035`, `CT-066`, `CT-067` | todos os módulos | `DEF-10`, `DEF-17` |
| **Seção 5** — Validação | `CT-052`, `CT-070` a `CT-073` | `test_disponibilidade.py`, `test_contratos_e_apoio.py` | — |

**Cobertura de requisitos:** `17/17` (`RF01`–`RF06` e `RN01`–`RN11` = **`100%`**).
