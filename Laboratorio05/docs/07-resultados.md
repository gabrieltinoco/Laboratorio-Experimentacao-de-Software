# 07 — Resultados

A parte gerada abaixo é reescrita por `make analyze PHASE=<fase>`. O texto fora dos marcadores é preservado.

<!-- BEGIN GERADO: analysis.lab05.report (não edite à mão; rode `make analyze`) -->

## Resultados gerados — fase `pilot`

Gerado em 2026-11-26 20:32 UTC a partir de `data/raw/pilot` (90 linhas, 11 blocos, 0 timeout(s)). Plano estatístico: [04 § 6](04-plano-coleta-analise.md). α = 0,05, Holm por família × sf, bootstrap 5000 reamostragens (seed 20262).

> ⚠️ **Coleta incompleta:** 12 de 12 combinações engine × sf × workload têm menos blocos que o esperado (3). Comparações sem os dois tratamentos aparecem como "insuficiente" ou ficam de fora; os números abaixo **não** sustentam conclusões.

### 1. Cobertura e validação

| engine | sf | workload | blocos | esperado | status |
|---|---|---|---|---|---|
| sqlite | 0,1 | olap | 0 | 3 | faltando |
| sqlite | 0,1 | oltp | 2 | 3 | parcial |
| sqlite | 1 | olap | 0 | 3 | faltando |
| sqlite | 1 | oltp | 1 | 3 | parcial |
| duckdb_t1 | 0,1 | olap | 0 | 3 | faltando |
| duckdb_t1 | 0,1 | oltp | 0 | 3 | faltando |
| duckdb_t1 | 1 | olap | 2 | 3 | parcial |
| duckdb_t1 | 1 | oltp | 2 | 3 | parcial |
| duckdb_t4 | 0,1 | olap | 1 | 3 | parcial |
| duckdb_t4 | 0,1 | oltp | 1 | 3 | parcial |
| duckdb_t4 | 1 | olap | 0 | 3 | faltando |
| duckdb_t4 | 1 | oltp | 2 | 3 | parcial |

Saída de `validate`:

- nenhum problema ou aviso.

### 2. OLAP — entre consultas (H₁, H₂, H₃)

Speedup = mediana(a) / mediana(b) por consulta; > 1× significa que **b** é mais rápido. Timeouts entram como `elapsed_ms = timeout_ms` (censura conservadora: o speedup real é ≥ o relatado).

| sf | comp. | o que mede | consultas | speedup geomean | IC 2,5% | IC 97,5% | Wilcoxon p | b mais rápido em |
|---|---|---|---|---|---|---|---|---|
| 0,1 | C1 | sqlite × duckdb_t4 (principal: efeito total) | 0 | – | – | – | – | 0 |
| 0,1 | C2 | sqlite × duckdb_t1 (efeito do motor colunar) | 0 | – | – | – | – | 0 |
| 0,1 | C3 | duckdb_t1 × duckdb_t4 (efeito do paralelismo) | 0 | – | – | – | – | 0 |
| 1 | C1 | sqlite × duckdb_t4 (principal: efeito total) | 0 | – | – | – | – | 0 |
| 1 | C2 | sqlite × duckdb_t1 (efeito do motor colunar) | 0 | – | – | – | – | 0 |
| 1 | C3 | duckdb_t1 × duckdb_t4 (efeito do paralelismo) | 0 | – | – | – | – | 0 |

![Decomposição do ganho](../analysis/figures/pilot/decomposition.png)

**H0₁ — sqlite × duckdb_t4 (principal: efeito total)**

- **sf 0,1:** dados insuficientes (0 consulta(s) com os dois tratamentos). Não é possível testar H0₁ (speedup = 1) nesta fase.
- **sf 1:** dados insuficientes (0 consulta(s) com os dois tratamentos). Não é possível testar H0₁ (speedup = 1) nesta fase.
- Por célula: sem células comparáveis.

**H0₂ — sqlite × duckdb_t1 (efeito do motor colunar)**

- **sf 0,1:** dados insuficientes (0 consulta(s) com os dois tratamentos). Não é possível testar H0₂ (colunar sem paralelismo: speedup = 1) nesta fase.
- **sf 1:** dados insuficientes (0 consulta(s) com os dois tratamentos). Não é possível testar H0₂ (colunar sem paralelismo: speedup = 1) nesta fase.
- Por célula: sem células comparáveis.

**H0₃ — duckdb_t1 × duckdb_t4 (efeito do paralelismo)**

- **sf 0,1:** dados insuficientes (0 consulta(s) com os dois tratamentos). Não é possível testar H0₃ (paralelismo: speedup = 1) nesta fase.
- **sf 1:** dados insuficientes (0 consulta(s) com os dois tratamentos). Não é possível testar H0₃ (paralelismo: speedup = 1) nesta fase.
- Por célula: sem células comparáveis.

**H0₅ — o speedup muda com o volume (comparação descritiva dos IC de C1)**

- dados insuficientes para comparar os IC entre sf nesta fase.

### 3. OLAP — por consulta

#### C1: sqlite × duckdb_t4 (principal: efeito total)

![Speedup C1](../analysis/figures/pilot/speedup_C1.png)

_sem dados nesta fase._

#### C2: sqlite × duckdb_t1 (efeito do motor colunar)

![Speedup C2](../analysis/figures/pilot/speedup_C2.png)

_sem dados nesta fase._

#### C3: duckdb_t1 × duckdb_t4 (efeito do paralelismo)

![Speedup C3](../analysis/figures/pilot/speedup_C3.png)

_sem dados nesta fase._

Distribuição das consultas q01, q06, q17:

![Boxplots](../analysis/figures/pilot/boxplot_items.png)

### 4. OLTP (H₄)

Comparação SQLite × DuckDB 4t por operação. Aqui a razão é mediana(SQLite) / mediana(DuckDB): em `ops_sec` (vazão), > 1× significa que o **SQLite** é melhor; em `p99_ms` (latência), > 1× significa que o **DuckDB** é melhor.

![OLTP](../analysis/figures/pilot/oltp.png)

**`ops_sec`:**
  - sf 0,1, `insert`: teste **insuficiente** (n = 2 × 1); mediana SQLite = 10 611,56, DuckDB 4t = 240,09, razão SQLite/DuckDB = 44,20×, δ = 1,00 (grande).
  - sf 0,1, `point_select`: teste **insuficiente** (n = 2 × 1); mediana SQLite = 127,51, DuckDB 4t = 586,33, razão SQLite/DuckDB = 0,22×, δ = -1,00 (grande).
  - sf 0,1, `update`: teste **insuficiente** (n = 2 × 1); mediana SQLite = 121,67, DuckDB 4t = 685,83, razão SQLite/DuckDB = 0,18×, δ = -1,00 (grande).
  - sf 1, `insert`: teste **insuficiente** (n = 1 × 2); mediana SQLite = 17 218,71, DuckDB 4t = 215,63, razão SQLite/DuckDB = 79,85×, δ = 1,00 (grande).
  - sf 1, `point_select`: teste **insuficiente** (n = 1 × 2); mediana SQLite = 17,62, DuckDB 4t = 544,31, razão SQLite/DuckDB = 0,03×, δ = -1,00 (grande).
  - sf 1, `update`: teste **insuficiente** (n = 1 × 2); mediana SQLite = 13,91, DuckDB 4t = 476,06, razão SQLite/DuckDB = 0,03×, δ = -1,00 (grande).

**`p99_ms`:**
  - sf 0,1, `insert`: teste **insuficiente** (n = 2 × 1); mediana SQLite = 0,24, DuckDB 4t = 5,66, razão SQLite/DuckDB = 0,04×, δ = -1,00 (grande).
  - sf 0,1, `point_select`: teste **insuficiente** (n = 2 × 1); mediana SQLite = 16,44, DuckDB 4t = 5,06, razão SQLite/DuckDB = 3,25×, δ = 1,00 (grande).
  - sf 0,1, `update`: teste **insuficiente** (n = 2 × 1); mediana SQLite = 12,31, DuckDB 4t = 5,26, razão SQLite/DuckDB = 2,34×, δ = 1,00 (grande).
  - sf 1, `insert`: teste **insuficiente** (n = 1 × 2); mediana SQLite = 0,10, DuckDB 4t = 8,13, razão SQLite/DuckDB = 0,01×, δ = -1,00 (grande).
  - sf 1, `point_select`: teste **insuficiente** (n = 1 × 2); mediana SQLite = 138,31, DuckDB 4t = 4,32, razão SQLite/DuckDB = 32,02×, δ = 1,00 (grande).
  - sf 1, `update`: teste **insuficiente** (n = 1 × 2); mediana SQLite = 143,68, DuckDB 4t = 6,56, razão SQLite/DuckDB = 21,91×, δ = 1,00 (grande).

| engine | sf | operação | n | mediana ops/s | Q1 | Q3 | CV |
|---|---|---|---|---|---|---|---|
| duckdb_t1 | 1 | insert | 2 | 233,80 | 232,83 | 234,76 | 0,01 |
| duckdb_t1 | 1 | point_select | 2 | 535,27 | 462,84 | 607,70 | 0,38 |
| duckdb_t1 | 1 | update | 2 | 504,13 | 471,64 | 536,62 | 0,18 |
| duckdb_t4 | 0,1 | insert | 1 | 240,09 | 240,09 | 240,09 | – |
| duckdb_t4 | 0,1 | point_select | 1 | 586,33 | 586,33 | 586,33 | – |
| duckdb_t4 | 0,1 | update | 1 | 685,83 | 685,83 | 685,83 | – |
| duckdb_t4 | 1 | insert | 2 | 215,63 | 190,09 | 241,17 | 0,34 |
| duckdb_t4 | 1 | point_select | 2 | 544,31 | 486,24 | 602,38 | 0,30 |
| duckdb_t4 | 1 | update | 2 | 476,06 | 420,50 | 531,63 | 0,33 |
| sqlite | 0,1 | insert | 2 | 10 611,56 | 9 472,13 | 11 750,98 | 0,30 |
| sqlite | 0,1 | point_select | 2 | 127,51 | 118,11 | 136,91 | 0,21 |
| sqlite | 0,1 | update | 2 | 121,67 | 113,78 | 129,57 | 0,18 |
| sqlite | 1 | insert | 1 | 17 218,71 | 17 218,71 | 17 218,71 | – |
| sqlite | 1 | point_select | 1 | 17,62 | 17,62 | 17,62 | – |
| sqlite | 1 | update | 1 | 13,91 | 13,91 | 13,91 | – |

| engine | sf | operação | n | mediana p99 (ms) | Q1 | Q3 |
|---|---|---|---|---|---|---|
| duckdb_t1 | 1 | insert | 2 | 8,16 | 7,67 | 8,64 |
| duckdb_t1 | 1 | point_select | 2 | 5,10 | 4,65 | 5,55 |
| duckdb_t1 | 1 | update | 2 | 5,78 | 5,75 | 5,81 |
| duckdb_t4 | 0,1 | insert | 1 | 5,66 | 5,66 | 5,66 |
| duckdb_t4 | 0,1 | point_select | 1 | 5,06 | 5,06 | 5,06 |
| duckdb_t4 | 0,1 | update | 1 | 5,26 | 5,26 | 5,26 |
| duckdb_t4 | 1 | insert | 2 | 8,13 | 6,82 | 9,44 |
| duckdb_t4 | 1 | point_select | 2 | 4,32 | 4,02 | 4,61 |
| duckdb_t4 | 1 | update | 2 | 6,56 | 5,78 | 7,34 |
| sqlite | 0,1 | insert | 2 | 0,24 | 0,15 | 0,33 |
| sqlite | 0,1 | point_select | 2 | 16,44 | 15,29 | 17,60 |
| sqlite | 0,1 | update | 2 | 12,31 | 10,97 | 13,64 |
| sqlite | 1 | insert | 1 | 0,10 | 0,10 | 0,10 |
| sqlite | 1 | point_select | 1 | 138,31 | 138,31 | 138,31 |
| sqlite | 1 | update | 1 | 143,68 | 143,68 | 143,68 |

### 5. Memória (Q5)

| engine | sf | workload | blocos | mediana RSS (MB) | Q1 | Q3 | máx |
|---|---|---|---|---|---|---|---|
| duckdb_t1 | 1 | olap | 2 | 62,52 | 61,12 | 63,92 | 65,32 |
| duckdb_t1 | 1 | oltp | 2 | 54,35 | 50,88 | 57,83 | 61,30 |
| duckdb_t4 | 0,1 | olap | 1 | 56,98 | 56,98 | 56,98 | 56,98 |
| duckdb_t4 | 0,1 | oltp | 1 | 64,46 | 64,46 | 64,46 | 64,46 |
| duckdb_t4 | 1 | oltp | 2 | 61,02 | 61,01 | 61,04 | 61,05 |
| sqlite | 0,1 | oltp | 2 | 71,57 | 60,19 | 82,94 | 94,31 |
| sqlite | 1 | oltp | 1 | 61,53 | 61,53 | 61,53 | 61,53 |

### 6. Descritiva OLAP por célula (`elapsed_ms`)

<details><summary>Tabela completa</summary>

| engine | sf | item | n | TO | mediana | Q1 | Q3 | IQR | geomean | CV |
|---|---|---|---|---|---|---|---|---|---|---|
| duckdb_t1 | 1 | q01 | 2 | 0 | 379,59 | 332,91 | 426,28 | 93,37 | 367,93 | 0,35 |
| duckdb_t1 | 1 | q02 | 2 | 0 | 34,68 | 29,56 | 39,80 | 10,24 | 33,14 | 0,42 |
| duckdb_t1 | 1 | q03 | 2 | 0 | 251,72 | 162,21 | 341,23 | 179,02 | 176,96 | 1,01 |
| duckdb_t1 | 1 | q04 | 2 | 0 | 104,17 | 84,91 | 123,43 | 38,52 | 96,78 | 0,52 |
| duckdb_t1 | 1 | q05 | 2 | 0 | 207,73 | 167,72 | 247,73 | 80,01 | 191,70 | 0,54 |
| duckdb_t1 | 1 | q06 | 2 | 0 | 58,20 | 51,82 | 64,57 | 12,75 | 56,78 | 0,31 |
| duckdb_t1 | 1 | q07 | 2 | 0 | 99,74 | 86,58 | 112,90 | 26,32 | 96,20 | 0,37 |
| duckdb_t1 | 1 | q08 | 2 | 0 | 120,50 | 106,65 | 134,36 | 27,70 | 117,28 | 0,33 |
| duckdb_t1 | 1 | q09 | 2 | 0 | 493,30 | 404,71 | 581,89 | 177,17 | 460,38 | 0,51 |
| duckdb_t1 | 1 | q10 | 2 | 0 | 437,83 | 272,49 | 603,17 | 330,67 | 286,97 | 1,07 |
| duckdb_t1 | 1 | q11 | 2 | 0 | 48,92 | 36,89 | 60,95 | 24,06 | 42,59 | 0,70 |
| duckdb_t1 | 1 | q12 | 2 | 0 | 146,62 | 116,51 | 176,73 | 60,22 | 133,68 | 0,58 |
| duckdb_t1 | 1 | q13 | 2 | 0 | 643,54 | 513,54 | 773,55 | 260,01 | 588,68 | 0,57 |
| duckdb_t1 | 1 | q14 | 2 | 0 | 135,46 | 115,48 | 155,43 | 39,95 | 129,43 | 0,42 |
| duckdb_t1 | 1 | q15 | 2 | 0 | 134,01 | 92,35 | 175,67 | 83,32 | 104,96 | 0,88 |
| duckdb_t1 | 1 | q16 | 2 | 0 | 121,27 | 100,62 | 141,92 | 41,30 | 114,02 | 0,48 |
| duckdb_t1 | 1 | q17 | 2 | 0 | 324,73 | 237,86 | 411,61 | 173,75 | 274,34 | 0,76 |
| duckdb_t1 | 1 | q18 | 2 | 0 | 1 037,34 | 737,85 | 1 336,83 | 598,98 | 846,93 | 0,82 |
| duckdb_t1 | 1 | q19 | 2 | 0 | 164,37 | 123,24 | 205,50 | 82,26 | 142,31 | 0,71 |
| duckdb_t1 | 1 | q20 | 2 | 0 | 258,65 | 217,84 | 299,45 | 81,61 | 245,44 | 0,45 |
| duckdb_t1 | 1 | q21 | 2 | 0 | 292,19 | 283,33 | 301,05 | 17,72 | 291,65 | 0,09 |
| duckdb_t1 | 1 | q22 | 2 | 0 | 64,09 | 59,48 | 68,70 | 9,22 | 63,43 | 0,20 |
| duckdb_t4 | 0,1 | q01 | 1 | 0 | 12,00 | 12,00 | 12,00 | 0,00 | 12,00 | – |
| duckdb_t4 | 0,1 | q02 | 1 | 0 | 11,79 | 11,79 | 11,79 | 0,00 | 11,79 | – |
| duckdb_t4 | 0,1 | q03 | 1 | 0 | 16,15 | 16,15 | 16,15 | 0,00 | 16,15 | – |
| duckdb_t4 | 0,1 | q04 | 1 | 0 | 7,70 | 7,70 | 7,70 | 0,00 | 7,70 | – |
| duckdb_t4 | 0,1 | q05 | 1 | 0 | 17,40 | 17,40 | 17,40 | 0,00 | 17,40 | – |
| duckdb_t4 | 0,1 | q06 | 1 | 0 | 4,52 | 4,52 | 4,52 | 0,00 | 4,52 | – |
| duckdb_t4 | 0,1 | q07 | 1 | 0 | 48,97 | 48,97 | 48,97 | 0,00 | 48,97 | – |
| duckdb_t4 | 0,1 | q08 | 1 | 0 | 12,47 | 12,47 | 12,47 | 0,00 | 12,47 | – |
| duckdb_t4 | 0,1 | q09 | 1 | 0 | 25,96 | 25,96 | 25,96 | 0,00 | 25,96 | – |
| duckdb_t4 | 0,1 | q10 | 1 | 0 | 21,96 | 21,96 | 21,96 | 0,00 | 21,96 | – |
| duckdb_t4 | 0,1 | q11 | 1 | 0 | 12,44 | 12,44 | 12,44 | 0,00 | 12,44 | – |
| duckdb_t4 | 0,1 | q12 | 1 | 0 | 10,05 | 10,05 | 10,05 | 0,00 | 10,05 | – |
| duckdb_t4 | 0,1 | q13 | 1 | 0 | 32,23 | 32,23 | 32,23 | 0,00 | 32,23 | – |
| duckdb_t4 | 0,1 | q14 | 1 | 0 | 7,80 | 7,80 | 7,80 | 0,00 | 7,80 | – |
| duckdb_t4 | 0,1 | q15 | 1 | 0 | 7,68 | 7,68 | 7,68 | 0,00 | 7,68 | – |
| duckdb_t4 | 0,1 | q16 | 1 | 0 | 16,88 | 16,88 | 16,88 | 0,00 | 16,88 | – |
| duckdb_t4 | 0,1 | q17 | 1 | 0 | 11,70 | 11,70 | 11,70 | 0,00 | 11,70 | – |
| duckdb_t4 | 0,1 | q18 | 1 | 0 | 20,74 | 20,74 | 20,74 | 0,00 | 20,74 | – |
| duckdb_t4 | 0,1 | q19 | 1 | 0 | 16,40 | 16,40 | 16,40 | 0,00 | 16,40 | – |
| duckdb_t4 | 0,1 | q20 | 1 | 0 | 13,36 | 13,36 | 13,36 | 0,00 | 13,36 | – |
| duckdb_t4 | 0,1 | q21 | 1 | 0 | 22,86 | 22,86 | 22,86 | 0,00 | 22,86 | – |
| duckdb_t4 | 0,1 | q22 | 1 | 0 | 15,54 | 15,54 | 15,54 | 0,00 | 15,54 | – |

</details>

<!-- END GERADO -->

## Interpretação

_A preencher em B-2.2 (responder Q1–Q5 do GQM com base na coleta completa)._
