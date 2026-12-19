# Relatório de Testes — RotaCerta v1.3

**Para:** Gerente de Produto · **Data:** 18/12/2026 · **Autor(a):** Sidarta Britto · **Versão avaliada:** `1.3.0`

## Resumo

A avaliação da **RotaCerta API v1.3** encontrou **17 defeitos reais e reproduzíveis**, sendo **4 críticos** e **8 altos**, que afetam diretamente faturamento, segurança operacional de cargas perigosas, controle do ciclo de vida das viagens e disponibilidade de motoristas. Todos os requisitos funcionais (`RF01`–`RF06`) e regras de negócio (`RN01`–`RN11`) foram testados, atingindo **99% de cobertura de código** sobre `app/`. **A recomendação é não liberar a versão 1.3 em produção** até a correção e revalidação dos defeitos críticos e altos.

## O que foi testado e como

- **Análise da especificação (T1):** levantamento de **12 ambiguidades/lacunas** (`AMB-01`–`AMB-12`) com premissas documentadas para evitar falsos positivos.
- **Planejamento baseado em risco (T2):** priorização `P0 → P1 → P2` (`R-01`–`R-14`), focando primeiro em cálculos financeiros, segurança (MOPP), capacidade, ciclo de vida e disponibilidade.
- **Projeto e automação (T3/T4):** **73 casos de teste (`CT-001`–`CT-073`)** elaborados com **partição de equivalência, análise de valor-limite, tabela de decisão e transição de estados** (matriz completa `4 × 4`). Todos automatizados em `pytest` com `TestClient` em processo e relógio controlado (`America/Recife`), totalizando **169 execuções** (`131 passed`, `38 xfailed` com `xfail_strict = true`, **zero falhas/erros inesperados**).
- **Revisão de testes herdados (T6) e CI (T7):** auditoria dos 8 testes gerados por IA (`0` aceitos sem mudanças, `6` alterados, `2` removidos/reescritos) e criação de pipeline no GitHub Actions com publicação de cobertura a cada `push`.

## Defeitos encontrados por severidade

| Severidade | Quantidade | IDs | Principais impactos no negócio |
|---|---|---|---|
| **Crítica** | **4** | `DEF-01`, `DEF-04`, `DEF-06`, `DEF-12` | Cobrança errada em carga perigosa (+20% sobre carga/descarga); pedágio de `BITREM` cobrado com 6 eixos em vez de 7; despacho de carga perigosa sem MOPP quando o campo é omitido; cancelamento permitido de viagem já `EM_TRANSITO`. |
| **Alta** | **8** | `DEF-02`, `DEF-05`, `DEF-08`, `DEF-09`, `DEF-10`, `DEF-13`, `DEF-15`, `DEF-16` | Ausência de desconto de 10% em `1.000 km`; rejeição de peso igual à capacidade máxima; aceitação de CPFs com 11 dígitos iguais e rejeição de CPFs válidos com DV `0` (resto 10); fuso em UTC bloqueando agendamentos entre 21h e 23h59 em Recife; dupla alocação de motorista em trânsito; paginação truncada (`total // tamanho`); erro `500` para status inválido em `PATCH`. |
| **Média** | **5** | `DEF-03`, `DEF-07`, `DEF-11`, `DEF-14`, `DEF-17` | Divergência de R$ 0,01 em arredondamentos `.xx5`; rejeição de placas minúsculas; limite de 90 dias tratado como 89; filtro `placa` sem normalização; respostas `404` fora do contrato `{"erros": [...]}`. |
| **Baixa** | **0** | — | — |
| **Total** | **17** | `DEF-01`–`DEF-17` | Todos reproduzidos com evidência em [`entrega/04_defeitos.md`](04_defeitos.md). |

## Cobertura alcançada e o que ficou sem teste

- **Cobertura de requisitos:** `17/17` (**100%** de `RF01`–`RF06` e `RN01`–`RN11`).
- **Cobertura de código (`pytest-cov`):** **`99%` (`221/222` linhas)** — `100%` em `calculo.py`, `config.py`, `main.py`, `modelos.py`, `regras.py`, `repositorio.py` e `validacoes.py`. A única linha não executada é `app/relogio.py:11`, pois o relógio é substituído nos testes para garantir determinismo.
- **Fora do escopo:** testes de carga/estresse (sem SLA definido), autenticação/autorização (inexistentes na v1.3), persistência/migração de banco (dados em memória) e interface gráfica. Também não foram assertados cenários cuja regra ainda é ambígua (ex.: `placa` inválida em querystring de filtro, hífen em placa Mercosul, `null` explícito em campos opcionais).

## Riscos remanescentes

1. **Lacunas de especificação em aberto:** as 12 definições pendentes em [`01_analise_especificacao.md`](01_analise_especificacao.md) precisam de validação do produto — destaque para `AMB-09` (o mesmo veículo/`placa` pode ser agendado em duas viagens no mesmo dia com motoristas diferentes) e `AMB-12` (comportamento para `null` explícito em campos opcionais e campos extras no JSON).
2. **Dados voláteis em memória:** reiniciar o serviço apaga todas as viagens (comportamento conhecido da v1.3, inviável para operação real sem banco persistente).
3. **Governança de testes automatizados:** os testes de `revisao_ia/` mostraram que código de teste incorporado sem revisão pode *mascarar* defeitos críticos (`DEF-01`, `DEF-12`). Recomenda-se exigir revisão humana e CI verde em todo *pull request*.

## Recomendação sobre a liberação

### **NO-GO — Não liberar a versão 1.3 em produção**

A v1.3 **não está pronta para produção**, pois falha em controles essenciais de receita, segurança e operação: permite despachar carga perigosa sem habilitação MOPP (`DEF-06`), cancela cargas já na estrada (`DEF-12`), duplica motoristas em trânsito (`DEF-13`), erra valores financeiros de carga perigosa e pedágio de `BITREM` (`DEF-01`, `DEF-04`), rejeita CPFs válidos (`DEF-09`) e gera erro `500` por entrada inválida (`DEF-16`).

**Critérios para novo ciclo (Go):**
1. Corrigir os **4 defeitos críticos** e os **8 defeitos altos** (recomendando-se também os 5 médios, que têm correção simples).
2. Executar novamente a suíte automatizada (`pytest`) na versão corrigida — os testes `xfail` acusarão automaticamente (`XPASS`) cada defeito efetivamente resolvido.
3. Remover os marcadores `xfail` correspondentes e garantir **100% `passed` sem `xfail` residuais** na CI antes da liberação.
4. Resolver com o time de produto as ambiguidades prioritárias (`AMB-09`, `AMB-10`, `AMB-12`) para a próxima versão.
