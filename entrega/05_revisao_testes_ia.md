# Revisão de Testes Gerados por IA — Pull Request (`revisao_ia/test_gerado_por_ia.py`)

Esta revisão avalia os **8 testes** presentes em [revisao_ia/test_gerado_por_ia.py](../revisao_ia/test_gerado_por_ia.py) como em um *pull request*, analisando **oráculo, isolamento, determinismo e qualidade das asserções** frente a [docs/ESPECIFICACAO.md](../docs/ESPECIFICACAO.md). O arquivo original **não foi alterado**; as versões corrigidas estão integradas na suíte oficial em `tests/`.

## 1. Resumo executivo

| # | Teste | Decisão | Principais problemas |
|---|---|---|---|
| 1 | `test_frete_carreta_carga_perigosa` | **Mudar** | Oráculo errado (`DEF-01`), isolamento, asserção incompleta |
| 2 | `test_criar_viagem` | **Mudar** | Asserção permissiva (`200/201/422`), isolamento, determinismo |
| 3 | `test_listar_viagens_retorna_a_viagem_criada` | **Mudar** | Acoplamento de ordem, isolamento, asserção rasa (ignora `DEF-15`) |
| 4 | `test_cancelar_viagem_em_transito` | **Mudar** | Oráculo invertido (`DEF-12`), pré-condições sem verificação, isolamento |
| 5 | `test_placas_validas` | **Remover e reescrever** | Endpoint errado (não envia `placa`), `except AssertionError: pass`, dado inválido misturado |
| 6 | `test_cpf_valido_e_aceito` | **Remover e reescrever** | Mock da própria regra testada, CPF inválido, asserção frágil |
| 7 | `test_peso_maximo_carreta` | **Mudar** | Data fixa (`2026-12-20`), asserção sem checar campo, falta limite `33000` (`DEF-05`) |
| 8 | `test_tipo_veiculo_invalido` | **Mudar** | Isolamento (client global), indexação rígida `erros[0]` sem validar contrato |

**Total:** `0` Aceitar sem mudanças · `6` Mudar · `2` Remover e reescrever.

### Problemas transversais do arquivo (linhas 15–27)
- **Isolamento quebrado (linha 15):** `client = TestClient(app)` é global no módulo e o repositório em memória **nunca é limpo** entre os testes. Os testes interferem uns nos outros e o resultado depende da ordem de execução.
- **Determinismo quebrado (linha 26):** `VIAGEM_BASE["data_partida"]` usa `date.today() + timedelta(days=10)` sem passar por `app.relogio.agora_utc()` nem considerar o fuso `America/Recife`.
- **Vício de oráculo:** o fato de a suíte passar na v1.3 dá falsa sensação de segurança, pois dois testes (`#1` e `#4`) **validam bugs reais** (`DEF-01` e `DEF-12`) como se fossem requisitos, e outros (`#2`, `#5`, `#6`) passariam mesmo se a API estivesse completamente quebrada.

---

## 2. Revisão detalhada teste a teste

### 1. `test_frete_carreta_carga_perigosa` (linhas 30–35)
- **Decisão:** **Mudar**
- **Problemas:**
  - **Oráculo:** espera `"900.00"`, que é o resultado **defeituoso** (`(490 + 260) × 1,20 = 900,00`, `DEF-01`). Pela `RN06`, o acréscimo de 20% incide *apenas sobre o componente de distância*: `(4,90 × 100) × 1,20 + 260,00 = "848.00"`.
  - **Asserções:** não valida `pedagio` (`"0.00"`) nem `valor_total` (`"848.00"`).
  - **Isolamento:** usa `client` global em vez da fixture isolada.
- **Como deveria ficar:**
  ```python
  @pytest.mark.xfail(reason="DEF-01: adicional de 20% de carga perigosa incide também sobre carga e descarga")
  def test_frete_carreta_carga_perigosa(client):
      r = client.post("/api/v1/cotacoes", json={
          "tipo_veiculo": "CARRETA",
          "distancia_km": 100,
          "peso_carga_kg": 10000,
          "carga_perigosa": True,
      })
      assert r.status_code == 200
      corpo = r.json()
      assert corpo["frete_minimo"] == "848.00"
      assert corpo["pedagio"] == "0.00"
      assert corpo["valor_total"] == "848.00"
  ```
- **Versão na suíte oficial:** `tests/test_cotacoes.py::test_frete_carga_perigosa_abaixo_de_1000_km`.

### 2. `test_criar_viagem` (linhas 38–40)
- **Decisão:** **Mudar**
- **Problemas:**
  - **Asserções:** `assert r.status_code in (200, 201, 422)` aceita tanto `200` (errado; `RF02` exige `201`) quanto `422` (erro de validação!) como sucesso. Não valida nenhum campo do corpo retornado (`id`, `status`, normalização de placa/CPF, valores calculados, `criada_em`).
  - **Isolamento:** deixa uma viagem gravada no repositório global para os testes seguintes.
  - **Determinismo:** depende de `date.today()` em `VIAGEM_BASE`.
- **Como deveria ficar:**
  ```python
  def test_criar_viagem(client, relogio_fixo):
      r = client.post("/api/v1/viagens", json=payload_viagem(placa="QWE4R56"))
      assert r.status_code == 201
      corpo = r.json()
      assert isinstance(corpo["id"], int) and corpo["id"] > 0
      assert corpo["status"] == "AGENDADA"
      assert corpo["placa"] == "QWE4R56"
      assert datetime.fromisoformat(corpo["criada_em"]).tzinfo is not None
  ```
- **Versão na suíte oficial:** `tests/test_viagens_criacao.py::test_criar_viagem_valida_retorna_201_e_equivalencia_com_cotacao`.

### 3. `test_listar_viagens_retorna_a_viagem_criada` (linhas 43–46)
- **Decisão:** **Mudar**
- **Problemas:**
  - **Isolamento:** não cria nenhuma viagem! Só passa se `test_criar_viagem` tiver rodado imediatamente antes e tiver conseguido gravar um registro. Executado sozinho (`pytest -k test_listar_viagens`), falha com `0 == 1`.
  - **Asserções:** não verifica `itens`, `pagina`, `tamanho` nem `total_paginas` — deixando passar `DEF-15` (que retorna `total_paginas = 0` para 1 item!).
- **Como deveria ficar:**
  ```python
  def test_listar_viagens_retorna_a_viagem_criada(client, relogio_fixo):
      criada = client.post("/api/v1/viagens", json=payload_viagem()).json()
      r = client.get("/api/v1/viagens")
      assert r.status_code == 200
      corpo = r.json()
      assert corpo["total_itens"] == 1
      assert corpo["total_paginas"] == 1
      assert [item["id"] for item in corpo["itens"]] == [criada["id"]]
  ```
- **Versão na suíte oficial:** coberto em `tests/test_listagem.py` (incluindo `test_listar_viagens_total_paginas_divisao_nao_exata` com `xfail` para `DEF-15`).

### 4. `test_cancelar_viagem_em_transito` (linhas 49–54)
- **Decisão:** **Mudar**
- **Problemas:**
  - **Oráculo:** espera `200` e `status == "CANCELADA"`, contradizendo diretamente a `RN09` ("Só viagens `AGENDADA` podem ser canceladas. Qualquer outra transição... é rejeitada com `409`"). Esse teste consolida `DEF-12` e vai **quebrar quando a API for corrigida**.
  - **Asserções:** não verifica o status HTTP do `POST` inicial nem do primeiro `PATCH` para `EM_TRANSITO`; um erro neles geraria `KeyError: 'id'` em vez de falha clara de pré-condição.
  - **Isolamento:** usa `client` global.
- **Como deveria ficar:**
  ```python
  @pytest.mark.xfail(reason="DEF-12: viagem EM_TRANSITO pode ser cancelada (200 em vez de 409)")
  def test_cancelar_viagem_em_transito(client, relogio_fixo):
      r_criacao = client.post("/api/v1/viagens", json=payload_viagem())
      assert r_criacao.status_code == 201
      viagem_id = r_criacao.json()["id"]
      assert client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "EM_TRANSITO"}).status_code == 200

      r = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "CANCELADA"})
      assert_erro_padrao(r, 409, campo="status")
  ```
- **Versão na suíte oficial:** `tests/test_status.py::test_transicao_em_transito_para_cancelada_proibida`.

### 5. `test_placas_validas` (linhas 57–65)
- **Decisão:** **Remover e reescrever**
- **Problemas:**
  - **Oráculo / Endpoint errado:** itera sobre a variável `placa`, mas **nunca a usa** e chama `POST /api/v1/cotacoes`, que sequer recebe placa!
  - **Asserções:** o bloco `try: ... except AssertionError: pass` **engole silenciosamente qualquer falha**, tornando o teste incapaz de falhar.
  - **Massa de dados:** mistura `"AB12345"` (placa **inválida** — 2 letras e 5 dígitos) na lista de placas "válidas" e inclui `"abc1d23"` (que sofre `DEF-07`).
  - **Isolamento:** usa `client` global.
- **Como deveria ficar:** separar em testes parametrizados independentes em `POST /api/v1/viagens`: placas maiúsculas válidas (`201` + normalização), placas minúsculas (`201` + `xfail` `DEF-07`) e placas inválidas como `"AB12345"` (`422` + campo `placa`).
- **Versão na suíte oficial:** `tests/test_validacoes_viagem.py::test_placas_validas_maiusculas_normalizadas`, `test_placas_validas_minusculas_normalizadas` e `test_placas_invalidas_rejeitadas`.

### 6. `test_cpf_valido_e_aceito` (linhas 68–71)
- **Decisão:** **Remover e reescrever**
- **Problemas:**
  - **Oráculo / Mock indevido:** usa `patch("app.regras.cpf_valido", return_value=True)` — ou seja, **mocka exatamente a função sob teste** e envia um CPF **inválido** (`"123.456.789-00"`). Não testa nada da validação real!
  - **Asserções:** `assert r.status_code != 422 or "motorista_cpf" not in str(r.json())` aceitaria `500`, `409` ou `422` por outro campo como sucesso, e faz busca textual ingênua em `str(r.json())` em vez de inspecionar o JSON.
  - **Isolamento / Determinismo:** `client` global e `VIAGEM_BASE` com `date.today()`.
- **Como deveria ficar:** remover o `patch`, usar um CPF sintético matematicamente válido (com e sem pontuação), exigir `201` e confirmar normalização para 11 dígitos — além de testar casos com resto `10 → 0` (`DEF-09`) e 11 dígitos iguais (`DEF-08`).
- **Versão na suíte oficial:** `tests/test_validacoes_viagem.py::test_cpf_valido_com_e_sem_pontuacao_normalizado`, `test_cpf_onze_digitos_iguais_rejeitado` e `test_cpf_valido_com_digito_verificador_zero_resto_10_aceito`.

### 7. `test_peso_maximo_carreta` (linhas 74–78)
- **Decisão:** **Mudar**
- **Problemas:**
  - **Determinismo:** fixa `"data_partida": "2026-12-20"` sem fixar o relógio. A partir de `2026-12-21`, o teste **passaria por um motivo errado** (`422` por data no passado, não por peso!).
  - **Asserções:** verifica apenas `r.status_code == 422`, sem checar o formato padrão nem que o erro é no campo `peso_carga_kg`.
  - **Cobertura de limite:** testa só `33001` e ignora `33000` (o limite inclusivo onde existe `DEF-05`).
  - **Isolamento:** usa `client` global.
- **Como deveria ficar:** usar fixture `client` e `relogio_fixo`, checar `assert_erro_padrao(r, 422, campo="peso_carga_kg")` e adicionar teste para o limite inclusivo `33000` (`200`, `xfail` `DEF-05`).
- **Versão na suíte oficial:** `tests/test_cotacoes.py::test_cotacao_peso_fora_dos_limites` e `test_cotacao_peso_igual_carga_maxima_aceito`.

### 8. `test_tipo_veiculo_invalido` (linhas 81–86)
- **Decisão:** **Mudar**
- **Problemas:**
  - **Isolamento:** usa `client` global.
  - **Asserções:** acessa diretamente `erros[0]["campo"]` (frágil caso a ordem da lista mude) e não valida que `"mensagem"` existe e não está vazia, conforme a Seção 2.
  - **Observação positiva:** é o **único** teste do arquivo cujo oráculo principal está alinhado à especificação.
- **Como deveria ficar:**
  ```python
  @pytest.mark.parametrize("tipo_invalido", ["MOTO", "truck", ""])
  def test_tipo_veiculo_invalido(client, tipo_invalido):
      r = client.post("/api/v1/cotacoes", json={
          "tipo_veiculo": tipo_invalido,
          "distancia_km": 10,
          "peso_carga_kg": 50,
      })
      assert_erro_padrao(r, 422, campo="tipo_veiculo")
  ```
- **Versão na suíte oficial:** `tests/test_cotacoes.py::test_cotacao_tipo_veiculo_invalido`.
