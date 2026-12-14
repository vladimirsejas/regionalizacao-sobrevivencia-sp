# Protocolo metodológico — versão de trabalho

## Pergunta

As 62 Regiões de Saúde de São Paulo separam as desigualdades de sobrevivência entre os municípios melhor do que mapas sorteados?

## Ideia do teste

O computador produzirá muitas partições alternativas dos 645 municípios em exatamente 62 grupos. Os municípios de cada grupo deverão ser contíguos; os grupos não poderão se sobrepor; todos os municípios deverão estar alocados. As partições serão sorteadas sem usar o desfecho de sobrevivência e deverão apresentar distribuição populacional comparável à partição oficial.

Para cada partição será calculada a mesma estatística de separação entre grupos. O valor da partição oficial será localizado na distribuição dos valores obtidos nos mapas sorteados. A inferência será condicional ao algoritmo e às restrições de sorteio, não uma prova universal de superioridade administrativa.

## Desfecho

Esperança de vida ao nascer municipal (e0), calculada pelo Mosaico-SUS a partir de SIM, POPSVS e CADMUN, por sexo e período, para a série solicitada de 2008 a 2024. Na versão 0.12.2, o Mosaico organiza os dados em janelas fixas: 2000–2004, 2005–2009, 2010–2014, 2015–2019, 2020–2021 e 2022–2024. Assim, a extração 2008–2024 inclui 2008–2009 como janela parcial da janela nativa 2005–2009; as demais janelas são completas. A saída deve preservar os anos efetivamente usados e o indicador de completude. O Mosaico calcula intervalos de 95% por simulação de Poisson, condicionais às pessoas-ano observadas, e suprime e0 quando há menos de 100 óbitos ou menos de 1.000 pessoas-ano. A cobertura, a supressão e a instabilidade municipal serão auditadas antes de fixar a amostra analítica.

Óbitos com município de residência ignorado (código 350000 no CADMUN) não entram nas linhas municipais. O script 03 os conta pela diferença entre o total do estado e a soma dos municípios, por período e sexo, e grava o número e o percentual nos metadados (`reconciliacao_obitos`). Eles devem ser informados no manuscrito.

## Estatística

A estatística inicial é a proporção da variância municipal de e0 atribuível às diferenças entre os grupos, distinguindo ponderação igual por município e ponderação populacional. A medida principal e sua direção devem ser fixadas antes da comparação final. Não interpretar maior variância entre regiões como melhor desempenho do SUS: significa apenas maior separação estatística da variável estudada.

## Sorteio dos mapas

Restrições mínimas: 645 municípios; exatamente 62 grupos; contiguidade de cada grupo; partição completa, sem duplicação; nenhuma utilização do desfecho na geração; semelhança explícita à distribuição populacional oficial. Registrar algoritmo, semente, tentativas, mapas aceitos/rejeitados e diversidade entre mapas. A meta inicial de 1.000 mapas é operacional e deverá ser avaliada quanto à taxa de aceitação, diversidade e estabilidade da cauda Monte Carlo.

A distribuição de tamanhos populacionais é essencial: regiões muito desiguais podem alterar a variância entre grupos. A semelhança populacional não deve ser presumida apenas pelo mesmo número de regiões.

## Sensibilidade da capital

Executar análise com e sem o município de São Paulo. A versão sem a capital exige regra explícita para reconstruir a partição e o sorteio, preservando conectividade e comparabilidade; não basta apagar a observação e manter grupos vazios ou desconexos.

## Fontes e limites

- Partição oficial: Anexo I da Deliberação CIB nº 84/2025, a validar por código IBGE.
- Sobrevivência: Mosaico-SUS, com auditoria de cobertura, estabilidade e intervalos.
- Geometria: malha municipal oficial compatível com os códigos e limites do período escolhido.
- SAD-REG: ferramenta complementar; suas soluções não são mapas aleatórios nem substituem a partição oficial.

A esperança de vida municipal não mede diretamente oferta, acesso, qualidade ou desempenho assistencial e não permite inferir causalidade. A associação com o SUS decorre do objeto institucional — as Regiões de Saúde como recorte de planejamento — e precisa ser explicitada no manuscrito sem exagero.

## Janela temporal da execução

A série solicitada para esta etapa é 2008–2024, sem incluir 2025. Como o Mosaico-SUS trabalha com janelas predefinidas, 2008–2009 será identificado como janela parcial (dois anos) e não será apresentado como 2005–2009 completo. As janelas subsequentes são 2010–2014, 2015–2019, 2020–2021 e 2022–2024. O período pandêmico permanece na série e é identificado separadamente pelo próprio Mosaico-SUS.

## Municípios sem estimativa

Regra fixada pelo pesquisador em 14/12/2026, antes de qualquer comparação: em cada sexo e período, a estatística usa somente os municípios com e0 calculada, o mesmo conjunto na partição oficial e em todas as alternativas, sem imputação. Os 645 municípios continuam na formação dos mapas.

## Estado

Em 14/12/2026: e0 municipal, matriz oficial, vizinhança, sorteio e comparação estão concluídos (ver Resultados). Falta o manuscrito.

## Vizinhança municipal

Etapa `scripts/06_vizinhanca.py`, a partir da malha municipal do IBGE 2025 (`data/raw/SP_Municipios_2025.zip`, SHA-256 `3ea8041f69e10e68045ff1275616f01673d94019d8105a00212354b80a067c3c`, não versionada). São vizinhos os municípios que compartilham um segmento de divisa: 1.779 pares. Apenas Ilhabela não tem vizinho por terra, o que também torna descontígua a Região de Saúde Litoral Norte.

## Regras do sorteio e da comparação (fixadas em 14/12/2026, antes de qualquer resultado)

1. Ilhabela é ligada a São Sebastião (travessia por balsa); é o único par acrescentado à vizinhança terrestre.
2. Medida principal: proporção da variância municipal de e0 entre regiões, ponderada por pessoas-ano. Análise secundária: peso igual por município.
3. São Paulo forma sozinha uma região em todos os mapas, como no oficial. Nas outras 61 regiões, a população da k-ésima menor região de cada mapa sorteado fica a no máximo 25% da k-ésima menor região oficial.

O limite de 25% é uma escolha do pesquisador, proposta durante a preparação do estudo; não deriva de norma.

## Resultados (14/12/2026)

1.000 mapas distintos (10 cadeias ReCom de 100 mapas, 5.000 recombinações descartadas, um mapa a cada 200, semente 20261214; execução repetida com arquivo idêntico). Tabela completa em `outputs/comparacao_SP.csv`.

- **Medida principal (ponderada por pessoas-ano):** a partição oficial fica no meio da distribuição nos cinco períodos e nos dois sexos (percentis 43 a 61; p de cauda superior 0,39 a 0,57).
- **Medida secundária (peso igual por município):** a oficial fica na parte alta (percentis 87 a 100; p de 0,001 a 0,13), com p abaixo de 0,05 em quatro dos cinco períodos em cada sexo (a exceção é 2008–2009). São comparações correlacionadas, sem correção para multiplicidade.

### Limites

- **Sem a capital:** como São Paulo é região isolada em todos os mapas, sua retirada não altera a variância dentro das regiões e não pode mudar a posição da oficial. Essa análise não funciona como teste de sensibilidade neste desenho.
- Todas as cadeias partem do mapa oficial. Os mapas mantêm, em média, cerca de 70% das duplas de municípios vizinhos que estão na mesma região oficial. As conclusões são condicionais a este mecanismo de sorteio.
- Os intervalos de cada e0 municipal não são propagados para a comparação.
