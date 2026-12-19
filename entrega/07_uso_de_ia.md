# Declaração de Uso de IA

Em conformidade com `REGRAS.md` (seção 3), este documento registra de forma transparente como assistentes de IA foram utilizados durante o desafio, bem como o que foi conferido, ajustado ou descartado antes de compor a entrega final.

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| **Antigravity (Google Gemini)** | Setup, `T1` a `T8` | Apoio na preparação do ambiente (diagnóstico de Python 3.12), estruturação e redação inicial de documentos (`T1`, `T2`, `T3`, `T5`, `T6`, `T8`), geração assistida de casos parametrizados e utilitários sintéticos (`T4`), configuração inicial do workflow GitHub Actions e `README.md` (`T7`), e orientação para execução independente de cada teste no VS Code. |

## Principais pedidos (prompts)

1. Alinhamento do fluxo de trabalho por etapas com revisão crítica e verificação de aderência às regras e prazos do desafio.
2. Contextualização dos requisitos funcionais (`RF01`–`RF06`) e regras de negócio (`RN01`–`RN11`) e discussão crítica de cada item `AMB-01` a `AMB-12` da análise da especificação.
3. Auditoria de lacunas na tabela de riscos do plano de testes (`entrega/02_plano_de_testes.md`) para confirmar que nenhum requisito ou regra ficou descoberto.
4. Geração de instruções passo a passo para executar localmente no VS Code a suíte completa, a cobertura e cada falha real (`--runxfail`) de `DEF-01` a `DEF-17`.
5. Revisão de consistência entre os entregáveis (`AMB-NN`, `CT-NNN`, `DEF-NN`, testes `pytest`, revisão de `T6`, CI `T7` e relatório final `T8`).

## O que conferi, corrigi ou descartei

- **Ambiente Python (descartei alteração em `requirements.txt`):** o ambiente inicialmente só tinha Python 3.14 (32-bit), que falhou ao compilar `pydantic-core==2.27.2`. Em vez de mexer em `requirements.txt` (o que poderia divergir do ambiente da banca), optou-se por instalar o **Python 3.12.10 (64-bit)** e manter o `requirements.txt` original intacto.
- **Análise da especificação (`T1`):** revisei manualmente cada um dos 12 `AMB`s para distinguir lacunas reais de especificação de defeitos de implementação (por exemplo, confirmando que `peso_carga_kg` não entra no cálculo do frete na `RN06`, que `data_partida` já tem formato definido enquanto `criada_em` não, e que `carga_perigosa = true` com `motorista_mopp` ausente/falso é defeito crítico de `RN11`, não ambiguidade). Também sincronizei os códigos `CT-001`–`CT-073` após a consolidação da suíte.
- **Plano de testes (`T2`):** ao revisar os riscos (`R-01`–`R-13`), identifiquei sensação de lacuna de testes e pedi nova auditoria; foram adicionados explicitamente `R-11` (`RN05` e limites de `pracas_pedagio`), equivalência financeira `RF01`/`RF02`, não-efeito-colateral de cotação, consulta `RF03` atualizada e filtros combinados em `RF04` (`R-01`, `R-10` e `R-14`). Também ajustei a redação do cronograma para evitar qualquer ambiguidade com `REGRAS.md` (seção 4.1).
- **Execução e comprovação independente (`T4` e `T5`):** executei pessoalmente no terminal do VS Code a suíte completa (`pytest`, `pytest -v --cov=app --cov-report=term-missing`, `pytest --runxfail --tb=short`) e **reproduzi individualmente todos os 17 defeitos (`DEF-01` a `DEF-17`)**, conferindo que os valores esperados e obtidos (ex.: `848.00` vs. `900.00`, `51.80` vs. `44.40`, `3312.95` vs. `3312.94`, `1962.00` vs. `2180.00`, `500` vs. `422` em `PATCH`) batiam exatamente com a especificação e com `entrega/04_defeitos.md`.
- **Integridade do pacote:** conferi por meio de `git status` e `git diff` que `app/` e `revisao_ia/` permaneceram intactos em relação ao commit original (`038e653`).

## Reflexão: onde a IA ajudou e onde atrapalhou

- **Onde ajudou:** acelerou fortemente o trabalho repetitivo e de precisão algébrica — geração de CPFs sintéticos válidos (inclusive os casos de resto `10 → 0`), localização de valores exatos de meio centavo (`*.xx5`) para testar `ROUND_HALF_UP`, parametrização da matriz `4 × 4` de status e organização clara da rastreabilidade e do workflow de CI.
- **Onde exigiu cuidado / verificação crítica:** a própria tarefa `T6` ilustra o maior risco de confiar em IA sem revisão — testes que passam mesmo validando bugs (`DEF-01`, `DEF-12`), mocam o código sob teste ou engolem exceções. Além disso, durante o trabalho foi necessário parar e revisar pessoalmente os conceitos (como `RF` vs. `RN` e cada `AMB`), completar lacunas do plano de testes e rodar cada defeito no VS Code para assumir responsabilidade técnica real sobre tudo que está sendo entregue.
