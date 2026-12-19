# Relatórios de Defeitos — RotaCerta API (v1.3.0)

Todos os **17 defeitos** abaixo foram reproduzidos na versão `1.3.0`, com evidências obtidas via execução automatizada (`pytest --runxfail --tb=short` em `Python 3.12.10`, `pytest 8.3.4`) e validadas contra [docs/ESPECIFICACAO.md](../docs/ESPECIFICACAO.md). Na execução padrão de `pytest`, cada defeito está isolado com `@pytest.mark.xfail(reason="DEF-NN: ...")` (`xfail_strict = true`).

## Resumo por severidade

| Severidade | Quantidade | IDs |
|---|---|---|
| **Crítica** | 4 | `DEF-01`, `DEF-04`, `DEF-06`, `DEF-12` |
| **Alta** | 8 | `DEF-02`, `DEF-05`, `DEF-08`, `DEF-09`, `DEF-10`, `DEF-13`, `DEF-15`, `DEF-16` |
| **Média** | 5 | `DEF-03`, `DEF-07`, `DEF-11`, `DEF-14`, `DEF-17` |
| **Baixa** | 0 | — |
| **Total** | **17** | `DEF-01` a `DEF-17` |

---

## DEF-01 — Adicional de 20% de carga perigosa incide também sobre carga e descarga

| Campo | Valor |
|---|---|
| Regra violada | `RN06` (e impacto em `RF01`/`RF02`) |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_frete_carga_perigosa_abaixo_de_1000_km` (e `test_frete_carga_perigosa_acima_de_1000_km`, `test_frete_carga_perigosa_exatamente_1000_km`, `tests/test_viagens_criacao.py::test_criar_viagem_carga_perigosa_com_mopp_valor_correto`) |

**Pré-condições**
Nenhuma (cotação sem estado).

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":true}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_cotacoes.py -k "test_frete_carga_perigosa" --runxfail --tb=short
```

**Resultado esperado** (`RN06`, itens 2 e 3: acréscimo de 20% sobre o *componente de distância*, depois soma carga e descarga)
- Componente de distância = `4,90 × 100 = 490,00`
- Com carga perigosa = `490,00 × 1,20 = 588,00`
- Frete mínimo = `588,00 + 260,00 = "848.00"`

**Resultado obtido**
`frete_minimo = "900.00"` (acréscimo aplicado após somar carga e descarga: `(490 + 260) × 1,20 = 900,00`). Também afeta `> 1000 km` (`"6631.20"` em vez de `"6584.40"`) e o agendamento `POST /api/v1/viagens`.

**Evidência**
`AssertionError: assert '900.00' == '848.00'` (e `assert '6631.20' == '6584.40'` para `1200 km`).

**Justificativa da severidade e da prioridade**
Erro financeiro direto em todas as cotações e viagens com carga perigosa (cobrança a maior de 20% sobre a parcela fixa de carga e descarga). Afeta receita, faturamento e conformidade comercial.

**Causa provável**
`app/calculo.py`, linhas 12–14: `carga_descarga` é somada antes da multiplicação por `(1 + ADICIONAL_CARGA_PERIGOSA)`.

---

## DEF-02 — Desconto de 10% não é aplicado para distância exatamente igual a 1.000 km

| Campo | Valor |
|---|---|
| Regra violada | `RN06` (item 4) |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_frete_desconto_no_limite_exato_1000_km` (e `test_frete_carga_perigosa_exatamente_1000_km`) |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":1000,"peso_carga_kg":1000,"carga_perigosa":false}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_cotacoes.py -k "limite_exato_1000" --runxfail --tb=short
```

**Resultado esperado** (`RN06`: "Viagens **a partir de** 1.000 km recebem desconto de 10% sobre o frete")
- `(2,10 × 1000 + 80,00) × 0,90 = 2180,00 × 0,90 = "1962.00"`.

**Resultado obtido**
`frete_minimo = "2180.00"` (sem desconto). Combinado com `DEF-01` para `TRUCK 1000 km` com carga perigosa, retorna `"4416.00"` em vez de `"3942.00"`.

**Evidência**
`AssertionError: assert '2180.00' == '1962.00'` (e `assert '4416.00' == '3942.00'`).

**Justificativa da severidade e da prioridade**
Cobrança 11,1% maior (ausência do desconto prometido de 10%) exatamente no limite contratual de 1.000 km.

**Causa provável**
`app/calculo.py`, linha 15: usa comparação estrita `>` (`if distancia > config.DISTANCIA_DESCONTO_KM:`) em vez de `>=`.

---

## DEF-03 — Arredondamento do frete mínimo usa `float`/`round` bancário em vez de meio para cima

| Campo | Valor |
|---|---|
| Regra violada | `RN06` (item 5) |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_frete_arredondamento_meio_para_cima` |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"peso_carga_kg":5000,"carga_perigosa":false}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_cotacoes.py -k "arredondamento" --runxfail --tb=short
```

**Resultado esperado** (`RN06`: arredondamento "meio para cima", `0,005 → 0,01`, sem arredondar intermediários)
- `TRUCK`, `1000.3 km`: `(3,50 × 1000,3 + 180,00) × 0,90 = 3681,05 × 0,90 = 3312,945` → `"3312.95"`.
- `VUC`, `1007.5 km`: `(2,10 × 1007,5 + 80,00) × 0,90 = 2195,75 × 0,90 = 1976,175` → `"1976.18"`.

**Resultado obtido**
- `TRUCK`, `1000.3 km`: `"3312.94"`.
- `VUC`, `1007.5 km`: `"1976.17"`.

**Evidência**
`AssertionError: assert '3312.94' == '3312.95'` e `AssertionError: assert '1976.17' == '1976.18'`.

**Justificativa da severidade e da prioridade**
Divergência de R$ 0,01 em casos específicos de meio centavo (`*.xx5`). Impacto unitário baixo, mas gera inconsistência financeira recorrente e quebra auditoria contábil.

**Causa provável**
`app/calculo.py`, linhas 9–17: converte valores `Decimal` para `float` binário e usa `round(frete, 2)` (arredondamento *half-to-even* com imprecisão binária) em vez de `Decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.

---

## DEF-04 — Pedágio do `BITREM` é calculado com 6 eixos em vez de 7

| Campo | Valor |
|---|---|
| Regra violada | `RN04`, `RN07` |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_bitrem_pedagio_sete_eixos` |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"BITREM","distancia_km":100,"peso_carga_kg":10000,"pracas_pedagio":1}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_cotacoes.py -k "bitrem_pedagio" --runxfail --tb=short
```

**Resultado esperado** (`RN04`: `BITREM` possui **7 eixos**; `RN07`: `7,40 × 7 × praças`)
- `1` praça: `pedagio = "51.80"`, `valor_total = "1011.80"`.
- `50` praças: `pedagio = "2590.00"`, `valor_total = "3550.00"`.

**Resultado obtido**
- `1` praça: `pedagio = "44.40"` (`7,40 × 6 × 1`).
- `50` praças: `pedagio = "2220.00"` (`7,40 × 6 × 50`).

**Evidência**
`AssertionError: assert '44.40' == '51.80'` e `AssertionError: assert '2220.00' == '2590.00'`.

**Justificativa da severidade e da prioridade**
Subfaturamento sistemático de 1 eixo em toda viagem de `BITREM` (até R$ 370,00 de prejuízo em uma única viagem com 50 praças).

**Causa provável**
`app/config.py`, linha 13: dicionário `EIXOS_PEDAGIO` define `"BITREM": 6` em vez de `7`, divergindo de `TIPOS_VEICULO["BITREM"]["eixos"] = 7` (linha 9). `app/calculo.py`, linha 19, consulta `EIXOS_PEDAGIO`.

---

## DEF-05 — Peso exatamente igual à carga máxima do veículo é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | `RN04` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_cotacao_peso_igual_carga_maxima_aceito` |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":10,"peso_carga_kg":33000}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_cotacoes.py -k "peso_igual_carga_maxima" --runxfail --tb=short
```

**Resultado esperado** (`RN04`: "maior que zero e **menor ou igual** à carga máxima do tipo")
HTTP `200` para `VUC=3000`, `TOCO=6000`, `TRUCK=14000`, `CARRETA=33000`, `BITREM=45000`.

**Resultado obtido**
HTTP `422` para todos os 5 tipos de veículo no limite exato da capacidade.

**Evidência**
`assert 422 == 200` em `VUC-3000`, `TOCO-6000`, `TRUCK-14000`, `CARRETA-33000` e `BITREM-45000`.

**Justificativa da severidade e da prioridade**
Bloqueia cotações e agendamentos legítimos com capacidade plena de carga em todos os tipos de veículo da frota.

**Causa provável**
`app/regras.py`, linha 36: condição usa `>=` (`elif tipo is not None and dados.peso_carga_kg >= tipo["carga_max_kg"]:`) em vez de `>`.

---

## DEF-06 — Carga perigosa com `motorista_mopp` omitido é aceita em vez de retornar `422`

| Campo | Valor |
|---|---|
| Regra violada | `RN11`, `RF02` |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens_criacao.py::test_carga_perigosa_sem_informar_mopp_retorna_422` |

**Pré-condições**
Nenhuma (relógio fixo em `2026-06-10`).

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"carga_perigosa":true,"pracas_pedagio":2,"placa":"ABC1234","motorista_nome":"Joao da Silva","motorista_cpf":"10000000280","origem":"Recife","destino":"Caruaru","data_partida":"2026-06-15"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_viagens_criacao.py -k "sem_informar_mopp" --runxfail --tb=short
```

**Resultado esperado** (`RF02`: `motorista_mopp` tem padrão `false`; `RN11`: carga perigosa exige `motorista_mopp = true`, caso contrário `422`)
HTTP `422` no formato padrão de erro.

**Resultado obtido**
HTTP `201`, criando a viagem com `motorista_mopp: false` na resposta.

**Evidência**
`AssertionError: Esperado status 422, obtido 201: {"id":1,...,"motorista_mopp":false,...,"carga_perigosa":true,...}`.

**Justificativa da severidade e da prioridade**
Violação grave de segurança operacional e conformidade legal: permite despachar carga perigosa com motorista sem curso MOPP sempre que o cliente omite o campo opcional.

**Causa provável**
`app/modelos.py`, linha 29 define `motorista_mopp: Optional[bool] = None` (em vez de `bool = False`), e `app/regras.py`, linha 69 testa `dados.motorista_mopp is False`, deixando `None` passar sem erro. Em `app/main.py`, linha 73, `bool(None)` grava `false`.

---

## DEF-07 — `normalizar_placa` não converte letras minúsculas para maiúsculas

| Campo | Valor |
|---|---|
| Regra violada | `RN01` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_placas_validas_minusculas_normalizadas` (e combinado com `DEF-14` em `tests/test_listagem.py::test_listar_viagens_filtro_placa_normaliza_minusculas`) |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"abc-1234","motorista_nome":"Joao da Silva","motorista_cpf":"10000000280","origem":"Recife","destino":"Caruaru","data_partida":"2026-06-15"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_validacoes_viagem.py -k "minusculas" --runxfail --tb=short
```

**Resultado esperado** (`RN01`: "Antes de validar, o sistema remove espaços nas pontas, **converte as letras para maiúsculas** e remove o hífen")
HTTP `201` com `placa` normalizada em maiúsculas (`"ABC1234"` / `"ABC1D23"`).

**Resultado obtido**
HTTP `422` rejeitando `"abc-1234"`, `"abc1d23"` e `" AbC1d23 "`.

**Evidência**
`assert 422 == 201` para os 3 casos parametrizados em `test_placas_validas_minusculas_normalizadas`.

**Justificativa da severidade e da prioridade**
Rejeita entradas válidas de usuários/integrações que digitam placas em minúsculas ou caixa mista, degradando usabilidade sem impedir contorno manual.

**Causa provável**
`app/validacoes.py`, linha 9: `return placa.strip().replace("-", "")` omite `.upper()`.

---

## DEF-08 — CPF com os 11 dígitos iguais é aceito indevidamente

| Campo | Valor |
|---|---|
| Regra violada | `RN02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_cpf_onze_digitos_iguais_rejeitado` |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao da Silva","motorista_cpf":"111.111.111-11","origem":"Recife","destino":"Caruaru","data_partida":"2026-06-15"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_validacoes_viagem.py -k "onze_digitos_iguais" --runxfail --tb=short
```

**Resultado esperado** (`RN02`: "CPFs com os 11 dígitos iguais (por exemplo, `111.111.111-11`) são inválidos")
HTTP `422` com erro no campo `motorista_cpf`.

**Resultado obtido**
HTTP `201` aceitando `"111.111.111-11"`, `"00000000000"` e `"999.999.999-99"`.

**Evidência**
`AssertionError: Esperado status 422, obtido 201: {"id":1,...,"motorista_cpf":"11111111111",...}` (e o mesmo para `"00000000000"` e `"99999999999"`).

**Justificativa da severidade e da prioridade**
Permite cadastro de viagens com CPFs claramente fictícios/inválidos, quebrando rastreabilidade fiscal/cadastral e comprometendo a regra de disponibilidade (`RN10`).

**Causa provável**
`app/validacoes.py`, linhas 27–33: `cpf_valido()` não verifica se todos os 11 dígitos são iguais (ex.: `len(set(c)) == 1`).

---

## DEF-09 — CPF válido cujo cálculo gera resto 10 (dígito verificador `0`) é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | `RN02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_cpf_valido_com_digito_verificador_zero_resto_10_aceito` |

**Pré-condições**
Nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Joao da Silva","motorista_cpf":"100.000.001-08","origem":"Recife","destino":"Caruaru","data_partida":"2026-06-15"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_validacoes_viagem.py -k "resto_10" --runxfail --tb=short
```

**Resultado esperado** (`RN02`: algoritmo da Receita Federal — quando `(soma × 10) % 11 == 10`, o dígito verificador é `0`)
HTTP `201` para `"100.000.001-08"` (`r1=10 → d1=0, r2=8 → d2=8`) e `"10000002810"` (`r1=1 → d1=1, r2=10 → d2=0`).

**Resultado obtido**
HTTP `422` rejeitando ambos os CPFs válidos.

**Evidência**
`assert 422 == 201` para `100.000.001-08` (1º DV = 0 via resto 10) e `10000002810` (2º DV = 0 via resto 10).

**Justificativa da severidade e da prioridade**
Bloqueia o agendamento de cerca de ~17% dos motoristas com CPFs reais válidos (qualquer CPF em que o 1º ou 2º cálculo resulte em resto `10`).

**Causa provável**
`app/validacoes.py`, linha 24: `return (soma * 10) % 11` retorna `10` em vez de `0` quando o resto é `10` (`r if r < 10 else 0`).

---

## DEF-10 — Data "hoje" é calculada em UTC em vez de `America/Recife`

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 ("Fuso horário de referência: `America/Recife`"), `RN08` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens_criacao.py::test_data_partida_hoje_em_recife_durante_madrugada_utc_aceita` |

**Pré-condições**
Relógio da aplicação entre `00:00` e `02:59 UTC` (`21:00` a `23:59` do dia anterior em `America/Recife`, `UTC-3`).

**Passos para reproduzir**
Via `pytest` (determinístico, com `monkeypatch` em `app.relogio.agora_utc` para `2026-06-11T01:30:00+00:00` = `2026-06-10 22:30` em Recife):
```powershell
.\.venv\Scripts\pytest.exe tests/test_viagens_criacao.py -k "madrugada_utc" --runxfail --tb=short
```
*(Em produção/manual, ocorre diariamente entre `21:00` e `23:59` no horário de Recife ao agendar uma viagem para a data corrente.)*

**Resultado esperado** (Seção 2 e `RN08`)
HTTP `201`, pois em `America/Recife` ainda é `2026-06-10`.

**Resultado obtido**
HTTP `422` rejeitando `data_partida="2026-06-10"` como se estivesse no passado.

**Evidência**
`assert 422 == 201` em `test_data_partida_hoje_em_recife_durante_madrugada_utc_aceita`.

**Justificativa da severidade e da prioridade**
Impede agendamentos para o mesmo dia durante 3 horas todas as noites (21h–23h59 em Recife) e desloca também o limite superior da janela de 90 dias nesse período.

**Causa provável**
`app/regras.py`, linha 63: `hoje = relogio.agora_utc().date()` não converte para `ZoneInfo(config.FUSO_HORARIO)` antes de extrair `.date()`.

---

## DEF-11 — `data_partida` exatamente a 90 dias de hoje é rejeitada

| Campo | Valor |
|---|---|
| Regra violada | `RN08` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens_criacao.py::test_data_partida_exatamente_90_dias_aceita` |

**Pré-condições**
Relógio fixo em `2026-06-10`.

**Passos para reproduzir**
Via `pytest` (determinístico):
```powershell
.\.venv\Scripts\pytest.exe tests/test_viagens_criacao.py -k "exatamente_90_dias" --runxfail --tb=short
```
*(Ou via `curl` enviando `data_partida` igual à data corrente em `America/Recife` + 90 dias.)*

**Resultado esperado** (`RN08`: "no máximo 90 dias de hoje, **inclusive**")
HTTP `201` para `2026-09-08` (`2026-06-10 + 90 dias`).

**Resultado obtido**
HTTP `422` rejeitando o 90º dia.

**Evidência**
`assert 422 == 201` em `test_data_partida_exatamente_90_dias_aceita`.

**Justificativa da severidade e da prioridade**
Erro clássico de limite (*off-by-one*): reduz a janela máxima de agendamento de 90 para 89 dias.

**Causa provável**
`app/regras.py`, linha 66: usa `>=` (`elif (dados.data_partida - hoje).days >= config.JANELA_AGENDAMENTO_DIAS:`) em vez de `>`.

---

## DEF-12 — Viagem `EM_TRANSITO` pode ser cancelada (`200` em vez de `409`)

| Campo | Valor |
|---|---|
| Regra violada | `RN09`, `RF05` |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_transicao_em_transito_para_cancelada_proibida` |

**Pré-condições**
Viagem criada e transicionada de `AGENDADA` para `EM_TRANSITO`.

**Passos para reproduzir**
```bash
# Substitua <ID> pelo id retornado na criação da viagem
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/<ID>/status \
  -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/<ID>/status \
  -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_status.py -k "em_transito_para_cancelada" --runxfail --tb=short
```

**Resultado esperado** (`RN09`: "Só viagens `AGENDADA` podem ser canceladas. Qualquer outra transição... é rejeitada com 409")
HTTP `409` no formato padrão com erro em `status`.

**Resultado obtido**
HTTP `200`, alterando o status da viagem em trânsito para `CANCELADA`.

**Evidência**
`AssertionError: Esperado status 409, obtido 200: {"id":1,...,"status":"CANCELADA",...}`.

**Justificativa da severidade e da prioridade**
Quebra grave do ciclo de vida operacional: permite cancelar uma viagem com carga já na estrada, corrompendo acompanhamento, faturamento e auditoria de entregas.

**Causa provável**
`app/regras.py`, linha 10: `StatusViagem.EM_TRANSITO: {StatusViagem.ENTREGUE, StatusViagem.CANCELADA}` inclui `CANCELADA` indevidamente.

---

## DEF-13 — Motorista com viagem `EM_TRANSITO` na mesma data não é bloqueado com `409`

| Campo | Valor |
|---|---|
| Regra violada | `RN10` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_disponibilidade.py::test_motorista_com_viagem_em_transito_mesma_data_retorna_409` |

**Pré-condições**
Motorista (`CPF_1`) possui viagem em `EM_TRANSITO` para `2026-06-15`.

**Passos para reproduzir**
```bash
# 1. Criar viagem para CPF 10000000280 em data futura D
# 2. PATCH /api/v1/viagens/<ID>/status {"status":"EM_TRANSITO"}
# 3. POST /api/v1/viagens novamente com CPF 10000000280 na mesma data D e outra placa
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_disponibilidade.py -k "em_transito_mesma_data" --runxfail --tb=short
```

**Resultado esperado** (`RN10`: motorista não pode ter mais de uma viagem **ativa** — `AGENDADA` **ou `EM_TRANSITO`** — com a mesma data de partida)
HTTP `409` no formato padrão com erro em `motorista_cpf`.

**Resultado obtido**
HTTP `201`, permitindo dupla alocação simultânea do mesmo motorista.

**Evidência**
`AssertionError: Esperado status 409, obtido 201: {"id":2,"placa":"QWE4R56",...,"motorista_cpf":"10000000280",...,"status":"AGENDADA",...}`.

**Justificativa da severidade e da prioridade**
Risco operacional direto de alocar um motorista que já está em trânsito em outra viagem no mesmo dia.

**Causa provável**
`app/regras.py`, linha 15: `STATUS_ATIVOS = {StatusViagem.AGENDADA}` omite `StatusViagem.EM_TRANSITO`.

---

## DEF-14 — Filtro `placa` em `GET /api/v1/viagens` não normaliza hífen, espaços e minúsculas

| Campo | Valor |
|---|---|
| Regra violada | `RF04`, `RN01` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem.py::test_listar_viagens_filtro_placa_normaliza_hifen_e_espacos` e `tests/test_listagem.py::test_listar_viagens_filtro_placa_normaliza_minusculas` |

**Pré-condições**
Uma viagem cadastrada com `placa="ABC1234"`.

**Passos para reproduzir**
```bash
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=ABC-1234"
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=abc-1234"
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_listagem.py -k "filtro_placa_normaliza" --runxfail --tb=short
```

**Resultado esperado** (`RF04`: "a placa informada é normalizada como em RN01")
HTTP `200` com `total_itens = 1` para `"ABC-1234"`, `" ABC1234 "`, `"abc-1234"` e `"abc1234"`.

**Resultado obtido**
HTTP `200` com `total_itens = 0` em todos os 4 formatos.

**Evidência**
`assert 0 == 1` nos 4 casos parametrizados de `test_listar_viagens_filtro_placa_normaliza_*`.

**Justificativa da severidade e da prioridade**
Consultas por placa falham silenciosamente (retornam vazio em vez de erro) sempre que o usuário digita hífen, espaços ou minúsculas.

**Causa provável**
`app/main.py`, linha 108: compara `v["placa"] == placa` diretamente sem chamar `normalizar_placa(placa)` (que, por sua vez, também precisa de `.upper()` devido a `DEF-07` em `app/validacoes.py`, linha 9).

---

## DEF-15 — `total_paginas` usa divisão inteira truncada em vez de arredondar para cima

| Campo | Valor |
|---|---|
| Regra violada | `RF04` |
| Severidade | Alta |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem.py::test_listar_viagens_total_paginas_divisao_nao_exata` |

**Pré-condições**
Existirem `1`, `11` ou `23` viagens cadastradas.

**Passos para reproduzir**
```bash
# Com 1 viagem cadastrada:
curl -s "http://127.0.0.1:8000/api/v1/viagens?pagina=1&tamanho=10"
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_listagem.py -k "total_paginas_divisao_nao_exata" --runxfail --tb=short
```

**Resultado esperado** (`RF04`: "`total_paginas` é o número de páginas necessárias para exibir todos os itens filtrados")
- `1` item, `tamanho=10` → `total_paginas = 1`.
- `11` itens, `tamanho=10` → `total_paginas = 2`.
- `23` itens, `tamanho=10` → `total_paginas = 3`.

**Resultado obtido**
- `1` item → `total_paginas = 0` (com 1 item visível em `itens`!).
- `11` itens → `total_paginas = 1`.
- `23` itens → `total_paginas = 2`.

**Evidência**
`assert 0 == 1`, `assert 1 == 2` e `assert 2 == 3` em `test_listar_viagens_total_paginas_divisao_nao_exata`.

**Justificativa da severidade e da prioridade**
Quebra a navegação paginada em qualquer cliente/UI: registros da última página ficam inacessíveis e com 1–9 viagens o sistema anuncia `0` páginas.

**Causa provável**
`app/main.py`, linha 118: `"total_paginas": total // tamanho` em vez de `math.ceil(total / tamanho)` (ou `(total + tamanho - 1) // tamanho` quando `total > 0`).

---

## DEF-16 — Status inexistente em `PATCH /api/v1/viagens/{id}/status` gera erro `500` em vez de `422`

| Campo | Valor |
|---|---|
| Regra violada | `RF05`, Seção 2 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_alterar_status_inexistente_retorna_422` |

**Pré-condições**
Existir uma viagem criada (`id`).

**Passos para reproduzir**
```bash
curl -s -i -X PATCH http://127.0.0.1:8000/api/v1/viagens/<ID>/status \
  -H "Content-Type: application/json" -d '{"status":"INEXISTENTE"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe tests/test_status.py -k "status_inexistente" --runxfail --tb=short
```

**Resultado esperado** (`RF05`: "422 quando o status informado não existe", no formato padrão de erro)
HTTP `422` com `{"erros": [{"campo": "status", "mensagem": "..."}]}`.

**Resultado obtido**
HTTP `500 Internal Server Error` (exceção não tratada `KeyError`).

**Evidência**
`AssertionError: Esperado status 422, obtido 500: Internal Server Error` para `"INEXISTENTE"` e `"agendada"`.

**Justificativa da severidade e da prioridade**
Erro de servidor (`5xx`) acionável por entrada simples de cliente, poluindo logs/alertas e quebrando o contrato HTTP da API.

**Causa provável**
`app/modelos.py`, linha 36 tipa `status: str` (em vez de `StatusViagem`), e `app/main.py`, linha 127 executa `StatusViagem[entrada.status]` sem tratamento de `KeyError`.

---

## DEF-17 — Resposta `404` em `GET` e `PATCH /api/v1/viagens/{id}` não segue o formato padrão de erro

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 ("Formato padrão de erro"), `RF03`, `RF05` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens_criacao.py::test_consultar_viagem_inexistente_formato_erro_padrao` e `tests/test_status.py::test_alterar_status_viagem_inexistente_formato_erro_padrao` |

**Pré-condições**
Nenhuma viagem com `id = 9999`.

**Passos para reproduzir**
```bash
curl -s http://127.0.0.1:8000/api/v1/viagens/9999
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/9999/status \
  -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
```
Ou via `pytest`:
```powershell
.\.venv\Scripts\pytest.exe -k "formato_erro_padrao" --runxfail --tb=short
```

**Resultado esperado** (Seção 2: "Toda resposta **404**, 409 ou 422 tem o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`")
HTTP `404` contendo a lista `erros` com `campo` e `mensagem`.

**Resultado obtido**
HTTP `404` com corpo padrão do FastAPI: `{"detail": "Viagem não encontrada"}`.

**Evidência**
`AssertionError: Chave 'erros' ausente no corpo: {'detail': 'Viagem não encontrada'}` tanto em `GET` quanto em `PATCH`.

**Justificativa da severidade e da prioridade**
Quebra o contrato uniforme de erros entre endpoints; consumidores que sempre leem `resposta.erros` não conseguem exibir ou tratar mensagens de `404`.

**Causa provável**
`app/main.py`, linhas 93 e 126 lançam `HTTPException(status_code=404, detail="Viagem não encontrada")` sem um *exception handler* customizado (ao contrário de `RequestValidationError` na linha 16) ou sem retornar `JSONResponse(status_code=404, content={"erros": [...]})`.
