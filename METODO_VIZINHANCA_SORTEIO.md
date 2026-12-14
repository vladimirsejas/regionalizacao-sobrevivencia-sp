# Vizinhança e sorteio de partições territoriais

Este documento descreve os módulos `regionalizacao.vizinhanca` e
`regionalizacao.sorteio`. Eles foram concebidos para serem reutilizáveis em
estudos que comparem uma regionalização observada com partições alternativas.

## 1. Vizinhança geográfica

`construir_grafo_vizinhanca(municipios, coluna_codigo, tipo, tolerancia)`
recebe um GeoDataFrame de polígonos municipais e devolve um grafo NetworkX
não direcionado e um diagnóstico.

- **rook**: dois municípios são vizinhos quando compartilham um segmento de
  fronteira. Exige CRS projetado. A tolerância é expressa na unidade linear
  desse CRS.
- **queen**: dois municípios são vizinhos quando suas geometrias se tocam,
  inclusive em um vértice.

O módulo não baixa nem altera a malha. Rejeita códigos ausentes/duplicados,
geometrias vazias/inválidas e CRS ausente. O diagnóstico registra número de
nós e arestas, componentes conexas, isolados e distribuição de graus.

A definição rook/queen deve ser escolhida antes da análise e relatada. Não se
deve escolher a definição que produza o resultado estatístico mais favorável.

## 2. Sorteio de partições

`gerar_particoes_contiguas` recebe:
- grafo municipal;
- população positiva de cada município, com chaves idênticas às do grafo;
- vetor com os totais populacionais dos grupos oficiais;
- quantidade de partições;
- tolerância relativa máxima;
- semente aleatória e limite de tentativas.

O algoritmo realiza crescimento multi-origem: cada grupo começa em um
município-semente e só incorpora municípios que compartilham uma aresta com
sua área já atribuída. Portanto, cada grupo permanece conectado durante o
crescimento. A escolha entre fronteiras é aleatorizada e favorece grupos que
ainda estão abaixo de sua população-alvo.

Ao final de cada tentativa, os totais populacionais dos grupos gerados são
ordenados e comparados aos totais oficiais também ordenados. A partição só é
aceita se o maior desvio relativo pareado não ultrapassar
`tolerancia_relativa_maxima`. Partições repetidas são rejeitadas.

O método não consulta desfechos (por exemplo, esperança de vida), evitando
usar a variável analisada para construir os mapas de referência.

## 3. Validação e diagnóstico

`validar_particao_contigua` verifica:
- cobertura exata dos nós do grafo;
- número esperado de grupos, quando informado;
- conectividade interna de cada grupo.

O gerador informa quantidade solicitada/aceita, tentativas, rejeições por
população e duplicidade, semente, tolerância e taxa de aceitação. Se não
conseguir gerar a quantidade solicitada dentro do limite, interrompe com
erro e diagnóstico; não entrega silenciosamente uma amostra incompleta.

## 4. Decisões que precisam ser fixadas para a análise paulista

O código deliberadamente não escolhe sozinho:
1. rook ou queen;
2. fonte e ano da população municipal;
3. tolerância populacional aceitável;
4. semente e número máximo de tentativas.

Essas escolhas devem ser justificadas e congeladas antes de calcular a
comparação com a esperança de vida. A malha e a população precisam cobrir
exatamente os 645 municípios da matriz CIB. Os totais populacionais oficiais
devem ser calculados a partir da mesma fonte municipal usada nos sorteios.

## 5. Limites atuais

O crescimento aleatorizado é um gerador heurístico com rejeição, não um
amostrador uniforme de todas as partições contíguas possíveis. A distribuição
de mapas resultante é condicional ao algoritmo, à semente, à tolerância e às
regras de crescimento. A taxa de aceitação e a diversidade dos mapas devem
ser avaliadas empiricamente; mil mapas aceitos não garantem, por si só,
diversidade suficiente nem inferência independente do mecanismo de sorteio.

Antes de usar resultados no artigo, validar o comportamento na malha real,
inspecionar mapas, medir diversidade, avaliar sensibilidade à semente e à
tolerância e documentar versões das bibliotecas e fontes territoriais.
