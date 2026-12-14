# Fonte normativa da regionalização paulista de 2025

**Ato:** Deliberação CIB nº 84, de 26/08/2025, republicada no Diário Oficial do Estado de São Paulo em 29/08/2025.

**Anexo:** Anexo I — Regiões de Saúde e Redes Regionais de Atenção à Saúde (RRAS) do Estado de São Paulo, agosto de 2025.

**Conteúdo:** relação nominal dos municípios por Região de Saúde e RRAS; total estadual informado de 645 municípios, 62 Regiões de Saúde e 19 RRAS.

**Fonte oficial (PDF do DOE):** https://do-api-publication-pdf.doe.sp.gov.br/v1/editions/56ba2e05-8280-47bd-a136-cf70568d5b9c

**Cópia da SES-SP:** https://ses.sp.bvs.br/wp-content/uploads/2025/08/E_DL-CIB-84_260825.pdf

A lista deve ser transcrita para `cib84_2025_municipios.csv`, com as colunas `codigo_ibge_7`, `municipio`, `regiao_saude_codigo`, `regiao_saude_nome` e `rras`. Os códigos IBGE devem ser associados pelo nome municipal e conferidos contra `municipios_SP_recortes_IBGE.csv`. Não usar a atribuição do SAD-REG como substituta dessa fonte normativa.

## Matriz transcrita

`cib84_2025_municipios.csv` foi transcrito em 14/12/2026 do Anexo I do documento assinado publicado no Diário Oficial (código de verificação 2025.08.26.1.1.36.7.203.1295201; SHA-256 do PDF usado: `4e44a5ea211147fcbfeb6cabbdbba399c22cd30f39fc1f68375f09c0319782af`).

Conferências: os totais de municípios e de população impressos para cada uma das 62 regiões coincidem com a transcrição, assim como o total geral (645 municípios; 44.411.238 habitantes, Censo 2022); `scripts/04_validar_matriz_cib_2025.py` aprovado. Grafias ajustadas para a tabela do IBGE: Biritiba Mirim, Itaoca, Florínea, Mogi Mirim e São Luiz do Paraitinga.
