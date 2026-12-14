# Regionalização e desigualdades de sobrevivência em São Paulo

Pesquisa de Vladimir Queiroz Sejas (Fatec Rio Claro Prof. Álvares Gracioli). Projeto em andamento: a comparação entre o mapa oficial e 1.000 mapas sorteados está calculada; falta o artigo.

## Pergunta

As 62 Regiões de Saúde de São Paulo separam as desigualdades de sobrevivência entre os municípios melhor do que mapas alternativos sorteados, contíguos e comparáveis em população?

O estudo não avalia qualidade, acesso ou eficiência dos serviços, nem afirma causalidade.

## Situação

| Etapa | Situação |
|---|---|
| 1. Esperança de vida dos 645 municípios, por sexo | Calculada e auditada (arquivos em `data/processed/`) |
| 2. Lista oficial das 62 Regiões de Saúde (CIB nº 84/2025) | Transcrita e validada (`data/raw/cib84_2025_municipios.csv`) |
| 3. 1.000 mapas sorteados | 1.000 mapas gerados (`scripts/07_sortear_mapas.py`) |
| 4. Comparação estatística | Calculada (`outputs/comparacao_SP.csv`) |
| 5. Análise sem a capital | Calculada; não altera a posição da oficial por construção |

## Resultado principal

Na medida ponderada pela população, o mapa oficial fica no meio dos mapas sorteados (percentis 43 a 61). Com peso igual por município, fica na parte alta (percentis 87 a 100). Leia os limites em [NOTAS_METODOLOGICAS.md](NOTAS_METODOLOGICAS.md#resultados-14122026).

Para reproduzir: `scripts/06_vizinhanca.py` (requer a malha municipal IBGE 2025), `scripts/07_sortear_mapas.py` e `scripts/08_comparar.py`.

Diagnósticos das cadeias: `scripts/09_diagnosticos.py` (requer `arviz==1.3.0`), grava `outputs/diagnosticos_cadeias.csv`. Análises de robustez, definidas depois dos resultados principais: `scripts/10_robustez.py`, grava os arquivos `outputs/robustez_*.csv`.

## Cobertura da esperança de vida (Mosaico-SUS 0.12.2)

| | Homens | Mulheres |
|---|---:|---:|
| Linhas (645 municípios × 5 períodos) | 3.225 | 3.225 |
| Com esperança de vida | 2.165 | 1.891 |
| Em branco (suprimida) | 1.060 | 1.334 |

## Como recalcular a esperança de vida (Windows, PowerShell)

Só é necessário para reproduzir o cálculo. Na pasta do projeto:

```powershell
py -3.12 -m pip install --force-reinstall --no-deps https://github.com/vladimirsejas/mosaico-sus/archive/refs/heads/main.zip
py -3.12 -m pip install pandas numpy
py -3.12 scripts/03_calcular_e0_sp_ambos.py
```

Os dados vêm do DATASUS e a primeira execução pode demorar bastante. Os arquivos saem em `data/processed/`, um CSV e um arquivo de metadados por sexo.

Depois, a auditoria de cada sexo:

```powershell
py -3.12 scripts/05_auditar_e0_municipal.py --entrada data/processed/e0_municipal_SP_2008-2024_sexo1.csv --saida outputs/auditoria_sexo1.json
py -3.12 scripts/05_auditar_e0_municipal.py --entrada data/processed/e0_municipal_SP_2008-2024_sexo2.csv --saida outputs/auditoria_sexo2.json
```

## O que os números querem dizer

- **Períodos:** 2008–2009 (parcial), 2010–2014, 2015–2019, 2020–2021 (pandemia) e 2022–2024.
- **Município pequeno:** com menos de 100 óbitos ou 1.000 pessoas-ano, a esperança de vida fica em branco. Não se preenche por estimativa própria.
- **Município ignorado:** óbitos sem cidade informada ficam fora das linhas municipais. O script atual os conta nos metadados (`reconciliacao_obitos`); os arquivos versionados foram gerados antes desse campo. Somando os dois sexos, de 2008 a 2024, são 4.540 óbitos.

## Pastas

- `scripts/`: etapas, na ordem dos números. `02` confere o mapa do SAD-REG, que é apenas um complemento e não é a divisão oficial.
- `src/regionalizacao/`: funções usadas pelos scripts.
- `data/raw/`: lista dos municípios (IBGE), matriz e fonte oficial das Regiões de Saúde.
- `data/processed/` e `outputs/`: resultados municipais, metadados e auditorias.
- `tests/`: testes automáticos (`py -3.12 -m pytest -q`).

Detalhes do método em [NOTAS_METODOLOGICAS.md](NOTAS_METODOLOGICAS.md).
