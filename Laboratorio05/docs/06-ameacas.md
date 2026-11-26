# 06 — Ameaças à validade

Classificação de Wohlin et al. (conclusão, interna, construto, externa). Cada ameaça tem impacto, mitigação e status:

- **mitigada:** a mitigação já está no código ou no protocolo e foi testada;
- **parcial:** a mitigação reduz a ameaça, mas não a elimina, e por isso ela é relatada nos resultados;
- **aberta:** ainda não há mitigação implementada, e ela precisa ser resolvida antes da coleta completa (B-2.1);
- **aceita:** é limitação do desenho e vai para o [08](08-impacto.md) como "o que não podemos afirmar".

As linhas marcadas com 🔎 foram encontradas na revisão do piloto (`pilot-v1`, 2026-11-26) e não estavam previstas no [04](04-plano-coleta-analise.md).

## Resumo

| Tipo | Ameaças | Mitigação principal |
|---|---|---|
| **Conclusão** | n pequeno por célula; muitas comparações; timeouts censurados; piloto incompleto | simulação de poder, Holm, censura conservadora e relatada, relatório que marca "insuficiente" |
| **Interna** | cache do SO e ordem; temperatura; tradução de consulta diferente; isolamento entre blocos | ordem sorteada, aquecimento igual, teste de tendência, `result_hash`, container novo por bloco |
| **Construto** | TPC-H ≠ carga real; tempo de parede ≠ experiência do usuário; índices escolhidos por nós; RSS final ≠ pico | dois workloads, dois sf, índices documentados, métricas relatadas com o que medem de fato |
| **Externa** | uma máquina; versões específicas; sem concorrência entre processos; dados até 1 GB | `env.json`, versões fixadas no `requirements.lock`, limites explícitos no 08 |

## 1. Validade de conclusão

*As conclusões estatísticas estão corretas?*

| # | Ameaça | Impacto | Mitigação | Status |
|---|---|---|---|---|
| C-1 | **n pequeno por célula** (10 rodadas na coleta completa, 3 no piloto) | Baixo poder para efeitos médios, que vira um falso "não rejeita". | Poder simulado por célula a partir do piloto (`simulate_power`, critério do 04 § 7). Cliff's δ e IC do speedup são relatados mesmo sem significância, para não confundir "sem evidência" com "sem efeito". | parcial |
| C-2 | **Muitas comparações** (3 famílias × 2 sf × 22 consultas = 132 testes OLAP, mais 12 OLTP) | Inflação do erro tipo I. Com α = 0,05, cerca de 6 falsos positivos são esperados sem correção. | Holm dentro de cada família × sf (`holm`, testado com valores conhecidos). As hipóteses principais (H₁–H₃) usam um único teste por sf (Wilcoxon sobre as 22 medianas), não as 22 células. | mitigada |
| C-3 | **Timeouts censurados** | Descartar timeouts faria o SQLite parecer mais rápido. Usar o limite subestima o tempo real. | `elapsed_ms` = `timeout_ms` (censura **conservadora**: o speedup relatado é um limite inferior). Contagem `n_timeout` por célula em todas as tabelas. Teste `test_compare_with_censored`. Célula com todos os valores no limite vira "insuficiente" (variância zero), em vez de produzir um p artificial. | mitigada |
| C-4 | **Escolha do teste depende do Shapiro-Wilk** | Com n = 10, o Shapiro tem pouco poder e pode aceitar normalidade indevidamente. | O Welch é aplicado em `log` (tempos são aproximadamente log-normais). O Mann-Whitney é o padrão quando a normalidade falha. Os dois testes são relatados por célula (coluna `test`), o que permite conferir a sensibilidade à escolha. | parcial |
| C-5 | **Unidade de análise entre consultas** | Tratar as 22 × 10 medições como independentes inflaria o n. | O teste principal usa uma mediana por consulta (n = 22), pareado por consulta (Wilcoxon), e o bootstrap reamostra **consultas**, não medições. | mitigada |
| C-6 🔎 | **Piloto incompleto:** 11 de 36 blocos e **nenhum bloco OLAP do SQLite** | Nenhuma das comparações C1–C3 em OLAP é testável no piloto. A simulação de poder (04 § 7) não pode ser feita para C1, e o tamanho da coleta completa fica sem base empírica. | O relatório marca "Coleta incompleta" e "dados insuficientes" automaticamente, em vez de quebrar ou inventar números. **Ação (B):** completar o piloto (`make pilot` com `--resume`) antes de decidir `repetitions.full`. | aberta |
| C-7 🔎 | **`validate` ainda não implementa** a contagem por célula, a checagem de hash, o teste de tendência (Spearman) e os outliers por IQR previstos no 04 § 4 | Problemas de coleta passam sem alerta. | Enquanto isso, o carregador da análise (`normalize_results`) recalcula `valid` comparando o hash com a referência DuckDB, e o relatório mostra a cobertura por engine × sf × workload. **Ação (B):** completar `validate` conforme B-1.4. | parcial |

## 2. Validade interna

*A diferença observada é causada pelo tratamento (engine) e não por outra coisa?*

| # | Ameaça | Impacto | Mitigação | Status |
|---|---|---|---|---|
| I-1 | **Cache do SO e efeito de ordem:** o bloco seguinte encontra o arquivo já em cache | O tratamento rodado depois fica mais rápido. | Ordem dos blocos sorteada (`build_schedule`, seed fixa) e ordem dos itens sorteada dentro do bloco (`items_for`). Aquecimento igual em todos os blocos (`count(*)` em cada tabela), o que deixa todos os tratamentos em "cache quente". | mitigada |
| I-2 | **Deriva térmica e processos de fundo** (notebook) | Tendência temporal que se confunde com o tratamento se a ordem não for aleatória. | Ordem sorteada, coleta na tomada, em alto desempenho e sem outros programas. Teste de tendência (Spearman `order` × `elapsed_ms` por célula, \|ρ\| > 0,3 com p < 0,05). A coluna `order` já é preenchida pelo carregador a partir da agenda. | parcial (teste de tendência pendente em `validate`, ver C-7) |
| I-3 | **Tradução de consulta diferente** entre os dialetos | Comparar consultas diferentes invalida o speedup daquela consulta. | `result_hash` canônico, 22/22 hashes iguais em sf 0,01 (`test_results_match_across_engines`). Na análise, uma linha com hash divergente da referência DuckDB vira `valid = False` e sai da comparação. | mitigada |
| I-4 🔎 | **Blocos não isolados:** `run_matrix.execute_block` chama `run_block` **no mesmo processo** do orquestrador, sem `docker run` | Sem container novo: não há os limites `--cpus=4 --memory=8g` (o host tem 12 núcleos), o cache de processo e a memória do Python passam de um bloco para o outro, e o DuckDB 4t pode usar núcleos que o SQLite não usa. Isso quebra a premissa "cada bloco roda num container novo" do protocolo. | **Ação (B):** executar cada bloco via `docker run --rm --cpus --memory` (ou, no mínimo, num subprocesso novo) antes da coleta completa. Registrar em `05-piloto.md` qual modo foi usado. | aberta |
| I-5 🔎 | **Timeout registrado como erro:** no runner, `timeout=True` só é marcado dentro do `except` (exceção com `elapsed_ms ≥ 0,8 × timeout_ms`), e o mesmo bloco grava a mensagem da interrupção em `error` | Pela regra do 04 § 4 ("`error` vazio"), toda linha com timeout seria **inválida** e sairia da análise. As consultas mais lentas do SQLite sumiriam e ele pareceria mais rápido (ponto de atenção nº 2 do planejamento). O `validate` atual também reporta essas linhas como "PROBLEMA: resultado com erro". Além disso, a regra dos 0,8 confunde com timeout qualquer outra exceção que aconteça depois de 96 s. | Na análise, `normalize_results` trata `timeout=True` como válido antes de olhar `error` (teste `test_load_raw_builds_contract_columns_and_validity`), e `compare_pair` usa `elapsed_ms = timeout_ms`. **Ação (B):** usar uma flag setada pelo próprio watchdog para marcar o timeout, deixar `error` vazio nesse caso e ajustar `run_is_valid`/`validate`. | parcial |
| I-6 | **Uma única máquina, um único operador** | Sem replicação independente. | Tudo é scriptado (`make pilot`/`make run`), com seed fixa e manifest SHA-256 dos bancos. Qualquer pessoa reexecuta o experimento. | parcial |

## 3. Validade de construto

*As métricas medem o que dizemos que medem?*

| # | Ameaça | Impacto | Mitigação | Status |
|---|---|---|---|---|
| K-1 | **TPC-H é carga sintética** (distribuições uniformes, sem assimetria realista) | O speedup pode ser diferente em dados reais com distribuições enviesadas e outros padrões de consulta. | Benchmark padrão da indústria, com 22 consultas de perfis variados (scan, join, subconsulta). Dois workloads (OLAP e OLTP) e dois volumes. Limitação explícita no 08. | aceita |
| K-2 | **Tempo de parede ≠ experiência do usuário** | O usuário também percebe tempo de carga, de conexão e de transferência do resultado, que não medimos. | Medimos só a execução da consulta (`perf_counter_ns`), o que é deliberado. O 08 usa essa medida apenas para estimar o tempo de consulta e declara a hipótese. | aceita |
| K-3 | **Índices escolhidos por nós** (Goodhart: o benchmark pode ser "jogado" deixando o SQLite sem índices) | Um SQLite sem índice favorece artificialmente o DuckDB, e índices demais o favorecem em OLTP. | Índices em todas as FKs do TPC-H, lista fixa em `datagen.SQLITE_INDEXES` e documentada como "configuração típica de produção". | parcial (ver K-4) |
| K-4 🔎 | **Faltam as PKs no SQLite.** `SQLITE_INDEXES` cria só os índices de FK. A tabela `orders` não tem índice em `o_orderkey`, e `point_select`/`update` fazem **varredura completa**. | No piloto, o SQLite em sf 1 faz **17,6 ops/s** em `point_select` e **13,9 ops/s** em `update` (p99 ≈ 140 ms), contra cerca de 10⁴ ops/s esperados com índice. Isso inverte artificialmente o resultado de H₄ a favor do DuckDB. É exatamente a armadilha de Goodhart descrita no 02, e contraria o próprio config (`indexes: true # PKs + índices nas FKs`). | **Ação (B), bloqueante para a coleta completa:** criar as PKs/índices únicos (`o_orderkey`, `l_orderkey+l_linenumber`, `p_partkey`, `s_suppkey`, `c_custkey`, `ps_partkey+ps_suppkey`, `n_nationkey`, `r_regionkey`), regenerar os bancos (`make data`), atualizar o manifest e descartar os blocos OLTP do SQLite já coletados. Sugestão de teste: `test_sqlite_has_pk_indexes` com `EXPLAIN QUERY PLAN` de um point select mostrando `USING INDEX`. | aberta |
| K-5 🔎 | **`peak_rss_mb` não é pico:** o runner grava `memory_info().rss` ao **fim** do bloco, e um valor por bloco (não por item) | Q5 (custo de memória) subestima o pico real, sobretudo no DuckDB, que libera buffers. | A análise trata a métrica como "RSS ao final do bloco" e descreve por bloco (não por item). **Ação (B):** amostrar o RSS numa thread durante o bloco (ou usar `peak_wset` no Windows / `ru_maxrss` no Linux). | aberta |
| K-6 | **OLTP com autocommit por operação** | Mede o custo de transação de uma linha, que é o cenário de app embarcado, mas não lotes nem concorrência. | Declarado no 02 (Campbell/McNamara: o que não medimos). | aceita |
| K-7 | **Speedup como razão de medianas** | É uma razão, então a média aritmética seria enviesada. | Média **geométrica** entre consultas e IC por bootstrap. Escala de razão respeitada (02). | mitigada |

## 4. Validade externa

*Até onde os resultados se generalizam?*

| # | Ameaça | Impacto | Mitigação | Status |
|---|---|---|---|---|
| E-1 | **Uma máquina x86** (`env.json`: host `FRANKY`, Windows 11, 12 núcleos lógicos, 15,7 GB de RAM) | ARM/celular (onde o SQLite domina), servidores com muitos núcleos e discos diferentes podem dar outros números. | `env.json` publicado. O 08 traz "o que não podemos afirmar". | aceita |
| E-2 | **Versões específicas** (DuckDB 2.0.0, SQLite 3.54.1) | Os dois motores evoluem rápido, e versões futuras podem mudar o resultado. | Versões fixadas no `requirements.lock` e gravadas em cada linha (`engine_version`). | aceita |
| E-3 | **Sem concorrência entre processos** | O SQLite (WAL) e o DuckDB (um único escritor) se comportam muito diferente com vários processos. | Fora do escopo, declarado no 02 e no 08. | aceita |
| E-4 | **Dados até 1 GB** (sf ≤ 1), sempre menores que a RAM | Não se pode afirmar nada sobre dados maiores que a memória (spill para disco). | H₅ compara apenas 2 volumes. A extrapolação é proibida no 08. | aceita |
| E-5 | **Configuração do SQLite** (WAL, `synchronous=NORMAL`, 256 MiB de cache) | Apps reais usam outras configurações (ex.: `synchronous=FULL`, cache padrão de 2 MiB), e o OLTP mudaria. | Configuração documentada no `config.yaml` como "comum de produção". | aceita |
| E-6 🔎 | **Docker Desktop no Windows (WSL2) com bind mount de `data/db`** | Se a coleta completa usar containers, o I/O pelo bind mount de um disco Windows é bem mais lento que um disco nativo, e penaliza mais o motor que faz mais I/O aleatório (SQLite). | Ao ativar o Docker (I-4), copiar os bancos para dentro do filesystem do WSL2/volume Docker em vez de montar `C:\`. Registrar o modo em `env.json`. | aberta |

## Ações pendentes antes da coleta completa (B-2.1)

Em ordem de prioridade:

1. **K-4:** criar PKs/índices únicos no SQLite, regenerar os bancos e refazer os blocos OLTP do SQLite.
2. **C-6:** completar o piloto (36/36 blocos) e rodar `make analyze PHASE=pilot` para ter o poder simulado de C1.
3. **I-4 / E-6:** isolar cada bloco (container ou subprocesso novo) com os limites de CPU/memória.
4. **I-5:** marcar `timeout` pela flag do watchdog, sem preencher `error`, e aceitar timeouts como válidos em `validate`.
5. **C-7 / K-5:** completar `validate` (n por célula, hash, tendência, IQR) e medir o pico real de RSS.
