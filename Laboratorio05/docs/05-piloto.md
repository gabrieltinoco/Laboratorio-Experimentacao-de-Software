# 05 — Piloto

## Ambiente e execução

- Host: `{
  "host_id": "FRANKY",
  "platform": "Windows-11-10.0.26200-SP0",
  "cpu_count": 12,
  "mem_gb": 15.69,
  "free_disk_gb": 182.25,
  "duckdb": "2.0.0",
  "sqlite": "3.54.1",
  "docker": "28.4.0"
}`
- Execução: 36 blocos em containers Docker independentes, com CPU/RAM limitadas conforme `bench/config.yaml`.
- Diretório canônico da coleta: `data/raw/pilot-docker-v3/`. Os JSONs de `data/raw/pilot/` são resultados preliminares executados fora de Docker; `data/raw/pilot-docker/` contém uma tentativa interrompida; e `data/raw/pilot-docker-v2/` contém a coleta completa inicial, excluída porque a coluna `supplier.s_acctbal` foi armazenada como texto no SQLite e invalidou Q02. Esses dados foram preservados como evidência, mas não entram neste relatório.
- Arquivos do piloto Docker completos: 36/36.
- Janela observada pelos horários dos JSONs: 549.6 minutos.
- A janela inclui a repetição corretiva de três blocos e pausas entre execuções; a estimativa abaixo é conservadora, não tempo líquido de CPU.
- Validação: sem problemas bloqueantes.

## Medianas por tratamento, escala e item

| engine | sf | workload | item | mediana elapsed (ms) | mediana ops/s | mediana p99 (ms) | timeouts |
|---|---:|---|---|---:|---:|---:|---:|
| duckdb_t1 | 0.1 | olap | q01 | 29.925 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q02 | 18.992 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q03 | 17.939 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q04 | 16.777 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q05 | 24.846 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q06 | 8.463 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q07 | 58.355 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q08 | 47.282 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q09 | 61.990 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q10 | 44.362 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q11 | 14.035 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q12 | 45.250 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q13 | 84.842 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q14 | 20.454 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q15 | 14.992 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q16 | 22.816 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q17 | 31.891 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q18 | 39.720 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q19 | 38.832 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q20 | 16.434 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q21 | 50.204 | — | — | 0 |
| duckdb_t1 | 0.1 | olap | q22 | 21.806 | — | — | 0 |
| duckdb_t1 | 0.1 | oltp | insert | 13870.025 | 144.196 | 10.435 | 0 |
| duckdb_t1 | 0.1 | oltp | point_select | 3405.708 | 587.249 | 8.556 | 0 |
| duckdb_t1 | 0.1 | oltp | update | 5689.557 | 351.521 | 9.269 | 0 |
| duckdb_t1 | 1 | olap | q01 | 268.514 | — | — | 0 |
| duckdb_t1 | 1 | olap | q02 | 31.629 | — | — | 0 |
| duckdb_t1 | 1 | olap | q03 | 110.468 | — | — | 0 |
| duckdb_t1 | 1 | olap | q04 | 110.383 | — | — | 0 |
| duckdb_t1 | 1 | olap | q05 | 113.578 | — | — | 0 |
| duckdb_t1 | 1 | olap | q06 | 42.871 | — | — | 0 |
| duckdb_t1 | 1 | olap | q07 | 111.877 | — | — | 0 |
| duckdb_t1 | 1 | olap | q08 | 503.776 | — | — | 0 |
| duckdb_t1 | 1 | olap | q09 | 301.734 | — | — | 0 |
| duckdb_t1 | 1 | olap | q10 | 324.744 | — | — | 0 |
| duckdb_t1 | 1 | olap | q11 | 84.424 | — | — | 0 |
| duckdb_t1 | 1 | olap | q12 | 92.468 | — | — | 0 |
| duckdb_t1 | 1 | olap | q13 | 1029.521 | — | — | 0 |
| duckdb_t1 | 1 | olap | q14 | 71.975 | — | — | 0 |
| duckdb_t1 | 1 | olap | q15 | 71.632 | — | — | 0 |
| duckdb_t1 | 1 | olap | q16 | 101.723 | — | — | 0 |
| duckdb_t1 | 1 | olap | q17 | 106.074 | — | — | 0 |
| duckdb_t1 | 1 | olap | q18 | 740.481 | — | — | 0 |
| duckdb_t1 | 1 | olap | q19 | 498.043 | — | — | 0 |
| duckdb_t1 | 1 | olap | q20 | 177.625 | — | — | 0 |
| duckdb_t1 | 1 | olap | q21 | 320.190 | — | — | 0 |
| duckdb_t1 | 1 | olap | q22 | 99.261 | — | — | 0 |
| duckdb_t1 | 1 | oltp | insert | 18884.241 | 105.908 | 16.909 | 0 |
| duckdb_t1 | 1 | oltp | point_select | 4665.944 | 428.638 | 11.231 | 0 |
| duckdb_t1 | 1 | oltp | update | 10524.039 | 190.041 | 19.608 | 0 |
| duckdb_t4 | 0.1 | olap | q01 | 14.938 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q02 | 19.049 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q03 | 20.021 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q04 | 9.881 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q05 | 20.408 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q06 | 5.848 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q07 | 41.408 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q08 | 16.123 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q09 | 26.401 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q10 | 38.960 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q11 | 14.801 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q12 | 20.402 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q13 | 72.730 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q14 | 9.242 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q15 | 9.198 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q16 | 14.753 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q17 | 14.557 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q18 | 29.841 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q19 | 52.039 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q20 | 21.030 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q21 | 20.856 | — | — | 0 |
| duckdb_t4 | 0.1 | olap | q22 | 14.526 | — | — | 0 |
| duckdb_t4 | 0.1 | oltp | insert | 16197.331 | 123.477 | 14.371 | 0 |
| duckdb_t4 | 0.1 | oltp | point_select | 3806.494 | 525.418 | 4.363 | 0 |
| duckdb_t4 | 0.1 | oltp | update | 6893.547 | 290.126 | 10.890 | 0 |
| duckdb_t4 | 1 | olap | q01 | 251.296 | — | — | 0 |
| duckdb_t4 | 1 | olap | q02 | 30.742 | — | — | 0 |
| duckdb_t4 | 1 | olap | q03 | 54.185 | — | — | 0 |
| duckdb_t4 | 1 | olap | q04 | 46.345 | — | — | 0 |
| duckdb_t4 | 1 | olap | q05 | 50.352 | — | — | 0 |
| duckdb_t4 | 1 | olap | q06 | 28.758 | — | — | 0 |
| duckdb_t4 | 1 | olap | q07 | 54.218 | — | — | 0 |
| duckdb_t4 | 1 | olap | q08 | 105.435 | — | — | 0 |
| duckdb_t4 | 1 | olap | q09 | 323.671 | — | — | 0 |
| duckdb_t4 | 1 | olap | q10 | 220.633 | — | — | 0 |
| duckdb_t4 | 1 | olap | q11 | 58.431 | — | — | 0 |
| duckdb_t4 | 1 | olap | q12 | 211.795 | — | — | 0 |
| duckdb_t4 | 1 | olap | q13 | 437.650 | — | — | 0 |
| duckdb_t4 | 1 | olap | q14 | 41.821 | — | — | 0 |
| duckdb_t4 | 1 | olap | q15 | 113.501 | — | — | 0 |
| duckdb_t4 | 1 | olap | q16 | 108.004 | — | — | 0 |
| duckdb_t4 | 1 | olap | q17 | 82.623 | — | — | 0 |
| duckdb_t4 | 1 | olap | q18 | 439.565 | — | — | 0 |
| duckdb_t4 | 1 | olap | q19 | 96.819 | — | — | 0 |
| duckdb_t4 | 1 | olap | q20 | 70.802 | — | — | 0 |
| duckdb_t4 | 1 | olap | q21 | 100.833 | — | — | 0 |
| duckdb_t4 | 1 | olap | q22 | 92.367 | — | — | 0 |
| duckdb_t4 | 1 | oltp | insert | 15246.302 | 131.179 | 12.036 | 0 |
| duckdb_t4 | 1 | oltp | point_select | 3641.427 | 549.235 | 7.558 | 0 |
| duckdb_t4 | 1 | oltp | update | 6507.696 | 307.328 | 10.473 | 0 |
| sqlite | 0.1 | olap | q01 | 380.025 | — | — | 0 |
| sqlite | 0.1 | olap | q02 | 1544.402 | — | — | 0 |
| sqlite | 0.1 | olap | q03 | 118.032 | — | — | 0 |
| sqlite | 0.1 | olap | q04 | 17.457 | — | — | 0 |
| sqlite | 0.1 | olap | q05 | 454.848 | — | — | 0 |
| sqlite | 0.1 | olap | q06 | 74.267 | — | — | 0 |
| sqlite | 0.1 | olap | q07 | 1246.696 | — | — | 0 |
| sqlite | 0.1 | olap | q08 | 1845.536 | — | — | 0 |
| sqlite | 0.1 | olap | q09 | 778.657 | — | — | 0 |
| sqlite | 0.1 | olap | q10 | 223.014 | — | — | 0 |
| sqlite | 0.1 | olap | q11 | 13.971 | — | — | 0 |
| sqlite | 0.1 | olap | q12 | 179.667 | — | — | 0 |
| sqlite | 0.1 | olap | q13 | 199.838 | — | — | 0 |
| sqlite | 0.1 | olap | q14 | 1455.319 | — | — | 0 |
| sqlite | 0.1 | olap | q15 | 719.314 | — | — | 0 |
| sqlite | 0.1 | olap | q16 | 23.706 | — | — | 0 |
| sqlite | 0.1 | olap | q17 | 16.883 | — | — | 0 |
| sqlite | 0.1 | olap | q18 | 70.740 | — | — | 0 |
| sqlite | 0.1 | olap | q19 | 33.976 | — | — | 0 |
| sqlite | 0.1 | olap | q20 | 86.682 | — | — | 0 |
| sqlite | 0.1 | olap | q21 | 77.831 | — | — | 0 |
| sqlite | 0.1 | olap | q22 | 10.722 | — | — | 0 |
| sqlite | 0.1 | oltp | insert | 7238.254 | 276.310 | 7.235 | 0 |
| sqlite | 0.1 | oltp | point_select | 862.483 | 2318.886 | 1.088 | 0 |
| sqlite | 0.1 | oltp | update | 3650.158 | 547.921 | 5.438 | 0 |
| sqlite | 1 | olap | q01 | 61024.820 | — | — | 0 |
| sqlite | 1 | olap | q02 | 21084.573 | — | — | 0 |
| sqlite | 1 | olap | q03 | 119724.565 | — | — | 1 |
| sqlite | 1 | olap | q04 | 33756.389 | — | — | 0 |
| sqlite | 1 | olap | q05 | 120000.000 | — | — | 3 |
| sqlite | 1 | olap | q06 | 55582.308 | — | — | 0 |
| sqlite | 1 | olap | q07 | 120000.000 | — | — | 3 |
| sqlite | 1 | olap | q08 | 108840.615 | — | — | 1 |
| sqlite | 1 | olap | q09 | 120000.000 | — | — | 3 |
| sqlite | 1 | olap | q10 | 83197.595 | — | — | 0 |
| sqlite | 1 | olap | q11 | 6685.839 | — | — | 0 |
| sqlite | 1 | olap | q12 | 78729.560 | — | — | 0 |
| sqlite | 1 | olap | q13 | 15895.431 | — | — | 0 |
| sqlite | 1 | olap | q14 | 120000.000 | — | — | 3 |
| sqlite | 1 | olap | q15 | 120000.000 | — | — | 3 |
| sqlite | 1 | olap | q16 | 3033.262 | — | — | 0 |
| sqlite | 1 | olap | q17 | 3829.452 | — | — | 0 |
| sqlite | 1 | olap | q18 | 66019.373 | — | — | 0 |
| sqlite | 1 | olap | q19 | 7011.947 | — | — | 0 |
| sqlite | 1 | olap | q20 | 22300.310 | — | — | 0 |
| sqlite | 1 | olap | q21 | 91576.345 | — | — | 0 |
| sqlite | 1 | olap | q22 | 2368.558 | — | — | 0 |
| sqlite | 1 | oltp | insert | 7819.381 | 255.775 | 7.254 | 0 |
| sqlite | 1 | oltp | point_select | 1153.410 | 1733.989 | 1.426 | 0 |
| sqlite | 1 | oltp | update | 4101.986 | 487.569 | 6.133 | 0 |

## Timeouts

| engine | sf | item | timeouts / rodadas |
|---|---:|---|---:|
| sqlite | 1 | q03 | 1/3 |
| sqlite | 1 | q05 | 3/3 |
| sqlite | 1 | q07 | 3/3 |
| sqlite | 1 | q08 | 1/3 |
| sqlite | 1 | q09 | 3/3 |
| sqlite | 1 | q14 | 3/3 |
| sqlite | 1 | q15 | 3/3 |

## Avisos de validação

- AVISO tendência: duckdb_t1 sf0.1 olap/q17 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf0.1 olap/q21 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf0.1 olap/q22 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf0.1 oltp/insert rho=-1.000, p=0
- AVISO tendência: duckdb_t1 sf0.1 oltp/point_select rho=-1.000, p=0
- AVISO tendência: duckdb_t1 sf0.1 oltp/update rho=-1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q01 rho=-1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q03 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q04 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q06 rho=-1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q08 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q10 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q12 rho=1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q17 rho=-1.000, p=0
- AVISO tendência: duckdb_t1 sf1.0 olap/q21 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q05 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q09 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q10 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q11 rho=1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q13 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q14 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q16 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q20 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q21 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 olap/q22 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 oltp/insert rho=1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 oltp/point_select rho=1.000, p=0
- AVISO tendência: duckdb_t4 sf0.1 oltp/update rho=1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q02 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q04 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q05 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q06 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q08 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q12 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q16 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 olap/q19 rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 oltp/point_select rho=-1.000, p=0
- AVISO tendência: duckdb_t4 sf1.0 oltp/update rho=-1.000, p=0
- AVISO tendência: sqlite sf0.1 olap/q20 rho=-1.000, p=0
- AVISO tendência: sqlite sf0.1 oltp/point_select rho=1.000, p=0
- AVISO tendência: sqlite sf0.1 oltp/update rho=-1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q03 rho=1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q10 rho=1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q12 rho=1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q13 rho=1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q17 rho=-1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q18 rho=-1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q19 rho=-1.000, p=0
- AVISO tendência: sqlite sf1.0 olap/q20 rho=1.000, p=0
- AVISO tendência: sqlite sf1.0 oltp/point_select rho=1.000, p=0
- AVISO tendência: sqlite sf1.0 oltp/update rho=-1.000, p=0

## Poder estatístico para C1

C1 compara SQLite com DuckDB t4. O poder foi estimado com reamostragem do piloto e teste Mann–Whitney bilateral, α=0,05, efeito alvo |δ|=0,33 e 2.000 simulações por célula. Tamanhos amostrais avaliados: n=10, 15, 20, 30, 40; a tabela mostra n=10 e o n selecionado.

| sf | consulta | poder (n=10, δ=0,33) | poder (n=40, δ=0,33) |
|---:|---|---:|---:|
| 0.1 | q01 | 0.229 | 0.745 |
| 0.1 | q02 | 0.237 | 0.730 |
| 0.1 | q03 | 0.199 | 0.665 |
| 0.1 | q04 | 0.203 | 0.671 |
| 0.1 | q05 | 0.241 | 0.742 |
| 0.1 | q06 | 0.196 | 0.665 |
| 0.1 | q07 | 0.200 | 0.668 |
| 0.1 | q08 | 0.203 | 0.662 |
| 0.1 | q09 | 0.201 | 0.676 |
| 0.1 | q10 | 0.205 | 0.674 |
| 0.1 | q11 | 0.204 | 0.671 |
| 0.1 | q12 | 0.155 | 0.585 |
| 0.1 | q13 | 0.208 | 0.680 |
| 0.1 | q14 | 0.238 | 0.738 |
| 0.1 | q15 | 0.245 | 0.749 |
| 0.1 | q16 | 0.202 | 0.668 |
| 0.1 | q17 | 0.193 | 0.684 |
| 0.1 | q18 | 0.223 | 0.750 |
| 0.1 | q19 | 0.188 | 0.668 |
| 0.1 | q20 | 0.198 | 0.672 |
| 0.1 | q21 | 0.234 | 0.737 |
| 0.1 | q22 | 0.196 | 0.660 |
| 1 | q01 | 0.208 | 0.672 |
| 1 | q02 | 0.239 | 0.750 |
| 1 | q03 | 0.164 | 0.577 |
| 1 | q04 | 0.235 | 0.752 |
| 1 | q05 | 0.050 | 0.093 |
| 1 | q06 | 0.203 | 0.649 |
| 1 | q07 | 0.058 | 0.108 |
| 1 | q08 | 0.226 | 0.757 |
| 1 | q09 | 0.055 | 0.111 |
| 1 | q10 | 0.225 | 0.727 |
| 1 | q11 | 0.189 | 0.680 |
| 1 | q12 | 0.200 | 0.655 |
| 1 | q13 | 0.227 | 0.756 |
| 1 | q14 | 0.060 | 0.105 |
| 1 | q15 | 0.061 | 0.096 |
| 1 | q16 | 0.226 | 0.744 |
| 1 | q17 | 0.188 | 0.674 |
| 1 | q18 | 0.171 | 0.575 |
| 1 | q19 | 0.201 | 0.670 |
| 1 | q20 | 0.213 | 0.751 |
| 1 | q21 | 0.232 | 0.740 |
| 1 | q22 | 0.199 | 0.693 |

Decisão: 44/44 células (100.0%) ficaram abaixo de 0,80 em n=10. Repetições full aumentadas de 10 para 40 pelo critério de poder. Mesmo em n=40, 44/44 células (100.0%) seguem abaixo de 0,80; o alvo de poder não foi atingido no maior n avaliado.

## Censura e parâmetros da coleta completa

Consultas adicionadas a `censored_queries`: q05, q07, q09, q14, q15.

- `repetitions.full`: 40.
- `reps_censored_full`: 3.
- Estimativa da coleta completa: **76.09 horas** (projeção pelos tempos medianos do piloto para a agenda full configurada; inclui escala proporcional da janela observada).
