---
title: "OrbittAPI IA/ML: previsao de irradiancia solar diaria no Brasil com dados NASA POWER"
subtitle: "Global Solution 2026.1 - FIAP - 3ESPX"
author:
  - "Giovanne Charelli Zaniboni Silva (RM 556223)"
  - "Leonardo Pasquini Baldaia (RM 557416)"
  - "Gustavo Oliveira de Moura (RM 555827)"
  - "Lynn Bueno Rosa (RM 551102)"
date: "Maio de 2026"
lang: pt-BR
documentclass: article
geometry: margin=2cm
mainfont: Arial
fontsize: 11pt
linestretch: 1.15
colorlinks: true
toc: true
toc-depth: 2
numbersections: true
---

\newpage

# Resumo executivo

Este relatorio investiga a possibilidade de estimar a irradiancia solar diaria em localidades brasileiras a partir de variaveis meteorologicas basicas e mapeia o potencial fotovoltaico medio anual em dez capitais e cidades-foco com climas diversos. O estudo utiliza 11 anos (2014-2024) de dados publicos da NASA POWER, totalizando 40.180 observacoes diarias e dez variaveis fisicas por dia.

Tres modelos de regressao foram comparados em divisao temporal estrita (treino 2014-2022, validacao 2023, teste 2024). O Gradient Boosting alcancou RMSE de 0,62 kWh/m2/dia e R2 de 0,85 no conjunto de teste, mais que dobrando o desempenho do baseline ingenuo (R2 de 0,38). A cobertura de nuvens emergiu como variavel dominante, responsavel por aproximadamente 41% da importancia preditiva.

A analise geografica confirma o padrao conhecido do parque solar brasileiro: Recife (2.201 kWh/m2/ano) e Petrolina (2.156 kWh/m2/ano) lideram em potencial; Florianopolis (1.561) e Porto Alegre (1.648) representam a cauda inferior, ainda assim em patamar atrativo para padroes internacionais. Mesmo a pior cidade brasileira da amostra supera a media da Alemanha.

O estudo demonstra a viabilidade tecnica de incorporar um endpoint de potencial solar a OrbittAPI, complementando os indices de vegetacao e uso do solo ja oferecidos pela plataforma.

# 1. Introducao

## 1.1 Contexto

A OrbittAPI e uma plataforma SaaS de inteligencia geoespacial desenvolvida pelo grupo como entrega da Global Solution 2026.1 da FIAP. A plataforma consolida dados satelitais publicos em uma API REST de consumo simples, hoje cobrindo indice de vegetacao por diferenca normalizada (NDVI), distribuicao de uso do solo e expansao urbana. Esta entrega especifica corresponde ao componente analitico de Inteligencia Artificial e Machine Learning da Global Solution e propoe uma quarta dimensao de analise para a plataforma: o potencial fotovoltaico por coordenada.

A escolha do tema atende simultaneamente tres criterios: relevancia para o setor de energia brasileiro, alinhamento com a tematica de dados espaciais exigida pela disciplina e conexao narrativa com os outros componentes da Global Solution (backend SOA, app mobile, playbook de cybersecurity e modelagem ArchiMate).

## 1.2 Pergunta de investigacao

A pergunta central deste estudo eh:

> **Como estimar a irradiancia solar diaria em uma localidade brasileira a partir de variaveis meteorologicas basicas (temperatura, umidade, vento, precipitacao, nuvens), e como o potencial fotovoltaico se distribui geograficamente no pais?**

A pergunta articula tres dimensoes analiticas complementares:

1. **Predicao**: regressao supervisionada da irradiancia diaria em funcao das condicoes meteorologicas.
2. **Analise temporal**: caracterizacao da serie de 11 anos para identificar sazonalidade, tendencias e regimes regionais.
3. **Analise espacial**: comparacao entre dez cidades brasileiras com climas diversos, traduzida em ranking de potencial fotovoltaico.

## 1.3 Relevancia e conexao com Objetivos de Desenvolvimento Sustentavel

O Brasil tem um dos maiores potenciais solares do mundo, mas a expansao da matriz fotovoltaica esbarra na heterogeneidade climatica regional e na falta de dados acessiveis em granularidade adequada. Conhecer com precisao a irradiancia diaria por localidade eh essencial para dimensionar usinas fotovoltaicas, planejar geracao distribuida residencial e comercial, apoiar politicas publicas alinhadas ao **ODS 7 (Energia Acessivel e Limpa)** e ao **ODS 13 (Acao Climatica)**, e suportar decisoes no mercado livre de energia eletrica.

A OrbittAPI ja entrega dados de vegetacao e uso do solo via API REST. Um indice de potencial solar por coordenada complementa o portfolio analitico da plataforma e eh o caso de uso que motiva tecnicamente este estudo.

## 1.4 Premissas e limitacoes assumidas a priori

Antes da analise, declaramos as principais premissas para que o leitor avalie o escopo:

- O alvo do modelo eh a irradiancia incidente em ceu total na superficie (ALLSKY_SFC_SW_DWN), em kWh/m2/dia. Esta eh a quantidade efetivamente disponivel para conversao fotovoltaica, ja descontada a atenuacao por nuvens e particulado.
- A resolucao espacial nativa do NASA POWER eh de aproximadamente 0,5 graus de latitude por 0,625 graus de longitude, o que equivale a celulas de cerca de 55 km. Microclimas urbanos ou de relevo nao sao capturados.
- O periodo de 2014 a 2024 cobre variabilidade climatica de curto e medio prazo, mas eh insuficiente para inferir tendencias de mudanca climatica de longo prazo.
- O estudo trata o problema como regressao supervisionada com horizonte de previsao zero (now-cast condicional). Previsao para horizontes futuros (forecasting) exigiria meteorologia prevista, nao observada, o que eh fora do escopo desta entrega.

# 2. Dataset NASA POWER

## 2.1 Origem e arquitetura dos dados

O conjunto de dados utilizado eh o **NASA POWER (Prediction Of Worldwide Energy Resources)**, mantido pelo Langley Research Center da NASA. A versao corrente do servico eh **POWER Release 10**, com pipeline de processamento integralmente em nuvem. Os campos diarios sao derivados da combinacao de tres fontes primarias:

- **Reanalise atmosferica MERRA-2** (Modern-Era Retrospective analysis for Research and Applications, version 2), que cobre o periodo de 1981 ate poucos meses do tempo real, fornecendo campos consistentes de temperatura, umidade, vento e precipitacao.
- **Sistema operacional GEOS 5.12.4** (Goddard Earth Observing System), que estende a serie do MERRA-2 ate poucos dias do tempo real.
- **Produtos radiativos** SRB Release 4 (Surface Radiation Budget), CERES SYN1deg (Clouds and the Earth's Radiant Energy System, syndicated 1-degree) e FLASHFlux Version 4A, que fornecem os fluxos solares de superficie.

A API publica do NASA POWER eh gratuita, sem necessidade de chave, e expoe os dados por meio do endpoint REST `https://power.larc.nasa.gov/api/temporal/daily/point`. O servico organiza as variaveis em tres comunidades tematicas: **RE** (Renewable Energy / Surface Meteorology and Solar Energy), **AG** (Agroclimatology) e **SB** (Sustainable Buildings). Este estudo utiliza a comunidade RE, que reune as variaveis de interesse para aplicacoes em energia renovavel.

## 2.2 Variaveis coletadas

Foram coletadas 10 variaveis para cada cidade ao longo de 11 anos (2014-2024):

| Codigo | Descricao | Unidade | Papel |
|---|---|---|---|
| ALLSKY_SFC_SW_DWN | Irradiancia solar de ceu total na superficie | kWh/m2/dia | **Variavel-alvo** |
| CLRSKY_SFC_SW_DWN | Irradiancia solar de ceu limpo (maximo teorico) | kWh/m2/dia | Referencia |
| ALLSKY_KT | Indice de claridade (clearness index) | adimensional | Preditora |
| T2M | Temperatura media a 2 metros | C | Preditora |
| T2M_MAX | Temperatura maxima diaria a 2 metros | C | Preditora |
| T2M_MIN | Temperatura minima diaria a 2 metros | C | Preditora |
| RH2M | Umidade relativa media a 2 metros | % | Preditora |
| WS2M | Velocidade do vento a 2 metros | m/s | Preditora |
| PRECTOTCORR | Precipitacao total corrigida | mm/dia | Preditora |
| CLOUD_AMT | Cobertura de nuvens | % | Preditora |

A escolha das variaveis cobre as tres dimensoes que afetam a irradiancia incidente: (i) o fluxo de entrada no topo da atmosfera, capturado por ALLSKY_KT e CLRSKY_SFC_SW_DWN; (ii) as condicoes oticas da atmosfera, capturadas por CLOUD_AMT e RH2M; e (iii) o regime termico local, capturado por T2M, T2M_MAX, T2M_MIN e PRECTOTCORR.

## 2.3 Cidades amostradas

A amostra de dez cidades foi construida para cobrir a diversidade climatica brasileira em uma selecao parcimoniosa.

| Cidade | UF | Latitude | Longitude | Justificativa climatica |
|---|---|---|---|---|
| Manaus | AM | -3,119 | -60,022 | Equatorial umido, alta nebulosidade |
| Recife | PE | -8,047 | -34,877 | Tropical litoraneo |
| Petrolina | PE | -9,389 | -40,503 | Semiarido nordestino |
| Salvador | BA | -12,971 | -38,501 | Tropical litoraneo leste |
| Brasilia | DF | -15,793 | -47,882 | Cerrado, planalto central |
| Cuiaba | MT | -15,601 | -56,097 | Pantanal, seca pronunciada |
| Belo Horizonte | MG | -19,917 | -43,934 | Sudeste, transicao |
| Sao Paulo | SP | -23,550 | -46,633 | Centro urbano, alta nebulosidade |
| Florianopolis | SC | -27,595 | -48,548 | Subtropical litoraneo |
| Porto Alegre | RS | -30,034 | -51,217 | Subtropical, forte sazonalidade |

A amplitude de latitudes (de aproximadamente 3 a 30 graus sul) garante que o estudo cubra tanto regimes equatoriais quanto subtropicais.

## 2.4 Volume e qualidade

O conjunto consolidado contem **40.180 linhas** (10 cidades x 4.018 dias) e **16 colunas** (5 metadados + data + 10 variaveis numericas). Nao foram observados valores faltantes em nenhuma celula. O dataset bruto ocupa cerca de 60 MB em JSON e o CSV consolidado ocupa aproximadamente 5 MB.

## 2.5 Limitacoes conhecidas

- A resolucao espacial de 0,5 graus impede capturar microclimas urbanos ou efeitos de relevo abrupto.
- Em areas de alta nebulosidade persistente (Amazonia em estacao chuvosa), a inversao radiativa de satelite tem incerteza maior. Isto sera visivel nos residuos por cidade.
- Eventos extremos breves (queimadas com fumaca densa, tempestades severas) podem nao estar perfeitamente representados nas medias diarias.

Apesar dessas limitacoes, o NASA POWER eh a melhor referencia publica disponivel para estudos hemisfericos de irradiancia solar, sendo amplamente utilizado pela IRENA, IEA e pelo setor fotovoltaico privado.

# 3. Metodologia

## 3.1 Aquisicao e consolidacao

A aquisicao foi implementada em Python no modulo `src/nasa_power.py`, com tres garantias praticas: (1) cache em disco para evitar requisicoes redundantes; (2) retry com backoff exponencial para resiliencia a falhas transitorias; e (3) timeout maximo de 60 segundos por requisicao. Cada cidade gera um arquivo JSON em `data/raw/<slug>.json` e a consolidacao final eh persistida em `data/processed/consolidated.csv`.

O fluxo de aquisicao roda independente do notebook (`python -m src.nasa_power`), garantindo separacao entre coleta e analise.

## 3.2 Analise exploratoria

A analise exploratoria seguiu cinco etapas, cada uma documentada por uma figura no notebook:

1. **Distribuicao por cidade** (boxplot) para caracterizar a faixa tipica de irradiancia e identificar outliers.
2. **Serie temporal mensal** para visualizar sazonalidade e tendencias.
3. **Heatmap mes x cidade** para condensar o ciclo anual em uma figura comparativa.
4. **Matriz de correlacao** para identificar relacoes lineares entre o alvo e preditoras.
5. **Decomposicao STL** (Seasonal Trend Loess) para uma cidade representativa, separando tendencia, sazonalidade e residuo.

## 3.3 Feature engineering

A partir do dataset bruto, derivamos features adicionais:

- **Temporais circulares**: `doy_sin = sin(2*pi*doy/365.25)` e `doy_cos = cos(2*pi*doy/365.25)`, onde `doy` eh o dia do ano. Esta codificacao preserva a continuidade circular do calendario (1 de janeiro proximo de 31 de dezembro).
- **Fisicas**: amplitude termica diaria `thermal_amplitude = T2M_MAX - T2M_MIN`, indicador robusto de transparencia atmosferica.
- **Inercia atmosferica**: media movel da irradiancia dos 7 dias anteriores ao dia corrente, calculada dentro de cada cidade para nao misturar series. O `shift(1)` garante que o dia atual nao entra no calculo, evitando vazamento de informacao.
- **Localidade**: codificacao one-hot da cidade, permitindo que o modelo aprenda um intercepto especifico por localidade sem assumir distribuicao espacial continua.

## 3.4 Divisao temporal estrita

A divisao em conjuntos de treino, validacao e teste foi feita por **corte temporal**, nao por amostragem aleatoria:

- Treino: 1 de janeiro de 2014 a 31 de dezembro de 2022 (32.860 linhas).
- Validacao: 1 de janeiro a 31 de dezembro de 2023 (3.650 linhas).
- Teste: 1 de janeiro a 31 de dezembro de 2024 (3.660 linhas).

A divisao aleatoria seria metodologicamente incorreta neste contexto: dias proximos no calendario sao fortemente correlacionados, e amostragem aleatoria permitiria ao modelo "ver" a vizinhanca temporal das amostras de teste, inflando artificialmente as metricas.

## 3.5 Modelos

Treinamos tres modelos do mais simples ao mais expressivo, justificando a progressao.

**Regressao Linear Multipla com padronizacao**. Baseline interpretavel. Coeficientes mostram a contribuicao linear de cada variavel a irradiancia. Util para validar que o sinal eh capturavel por modelos simples e como referencia contra modelos mais complexos.

**Random Forest Regressor**. Ensemble de arvores que captura interacoes nao-lineares e eh robusto a outliers. Configuracao: 200 estimadores, profundidade maxima 18, minimo 4 amostras por folha. Exposicao direta de feature importance via reducao de impureza.

**Gradient Boosting Regressor**. Ensemble sequencial onde cada arvore aprende a corrigir os residuos da anterior. Configuracao: 400 estimadores, profundidade 4, taxa de aprendizado 0,05, subsample 0,85. Tipicamente entrega o melhor desempenho em problemas tabulares de regressao.

## 3.6 Metricas e baseline

Avaliamos os tres modelos com tres metricas complementares:

- **RMSE (Root Mean Squared Error)**: penaliza erros grandes desproporcionalmente; sensivel a outliers; mesma unidade do alvo.
- **MAE (Mean Absolute Error)**: erro tipico; mesma unidade do alvo; mais robusto a outliers.
- **R2 (coeficiente de determinacao)**: proporcao da variancia explicada; adimensional; permite comparacao entre cidades de magnitudes diferentes.

Como baseline ingenuo, calculamos a media historica de irradiancia por cidade e mes do treino, e aplicamos essa media como predicao para o conjunto de teste. Este baseline permite verificar se os modelos aprendem algo alem do ciclo sazonal climatologico, que eh o sinal mais obvio.

# 4. Resultados

## 4.1 Caracterizacao exploratoria

A Figura 1 mostra a distribuicao da irradiancia diaria por cidade ao longo dos 11 anos. Recife (mediana 6,2 kWh/m2/dia) e Petrolina (5,9) lideram, refletindo o clima semiarido e tropical seco do Nordeste. Florianopolis (4,1) e Porto Alegre (4,2) fecham a lista, com caixas longas que indicam alta variabilidade entre o verao subtropical (irradiancia proxima de 8 kWh/m2/dia) e o inverno (perto de 2). Manaus eh um caso interessante: apesar de estar na faixa equatorial, sua mediana (4,9) eh inferior a varias cidades em latitudes maiores, por causa da cobertura de nuvens persistente sobre a floresta amazonica.

![Figura 1. Distribuicao da irradiancia diaria por cidade (2014-2024).](outputs/figures/01-distribuicao-irradiancia-por-cidade.png)

A serie temporal mensal (Figura 2) revela a heterogeneidade dos regimes sazonais. Petrolina e Recife oscilam dentro de uma faixa estreita o ano inteiro, mostrando a estabilidade do recurso solar do Nordeste. Porto Alegre e Florianopolis, no extremo Sul, tem amplitude superior a 4 kWh/m2/dia entre verao e inverno.

![Figura 2. Serie temporal mensal da irradiancia por cidade (2014-2024).](outputs/figures/02-serie-temporal-irradiancia.png)

O heatmap mes x cidade (Figura 3) condensa a climatologia em uma unica imagem. Cores claras (alta irradiancia) concentram-se em janeiro e fevereiro para o Sul e em setembro e outubro para o Centro-Oeste e Nordeste. Petrolina mantem irradiancia acima de 5 kWh/m2/dia em todos os meses do ano, o que explica sua posicao estrategica no parque solar brasileiro.

![Figura 3. Climatologia mensal media por cidade (2014-2024).](outputs/figures/03-sazonalidade-mensal.png)

A matriz de correlacao (Figura 4) confirma a fisica esperada do problema. ALLSKY_KT e CLRSKY_SFC_SW_DWN sao fortemente correlacionados ao alvo, o que era esperado por construcao matematica. Entre as variaveis meteorologicas basicas, CLOUD_AMT exibe a correlacao negativa mais expressiva (r aproximadamente -0,7), seguida por RH2M. WS2M e PRECTOTCORR tem correlacoes lineares fracas, indicando que sua contribuicao, se houver, eh nao-linear.

![Figura 4. Matriz de correlacao de Pearson entre as variaveis.](outputs/figures/04-correlacao-variaveis.png)

A decomposicao STL de Sao Paulo (Figura 5) separa a observacao em tendencia (essencialmente plana ao longo dos 11 anos), sazonalidade (amplitude proxima de 2 kWh/m2/dia entre pico e vale anuais) e residuo (variabilidade meteorologica diaria). A constancia da tendencia eh consistente com a literatura: a irradiancia incidente nao mostra deriva sistematica em escalas decadais no Brasil.

![Figura 5. Decomposicao STL da serie diaria de Sao Paulo.](outputs/figures/05-decomposicao-stl-exemplo.png)

## 4.2 Desempenho dos modelos

A Tabela 1 reune as metricas dos tres modelos em validacao (2023) e teste (2024).

**Tabela 1. Comparativo de desempenho dos tres modelos.**

| Modelo | RMSE val | MAE val | R2 val | RMSE test | MAE test | R2 test |
|---|---:|---:|---:|---:|---:|---:|
| Regressao Linear | 0,758 | 0,587 | 0,777 | 0,803 | 0,621 | 0,749 |
| Random Forest | 0,580 | 0,423 | 0,869 | 0,631 | 0,456 | 0,845 |
| **Gradient Boosting** | **0,565** | **0,415** | **0,876** | **0,617** | **0,450** | **0,852** |

O Gradient Boosting venceu em todas as metricas, tanto em validacao quanto em teste. A diferenca para o Random Forest eh consistente mas modesta (cerca de 2 a 3% de melhoria relativa em R2). A regressao linear ja entrega R2 superior a 0,75, sugerindo que parte importante do sinal eh linear, principalmente as contribuicoes do indice de claridade e da cobertura de nuvens. Os ganhos do Random Forest e do Gradient Boosting vem das interacoes entre variaveis e do tratamento nao-linear da sazonalidade.

A comparacao com o baseline ingenuo confirma o valor agregado dos modelos: a media mensal por cidade calculada no treino e aplicada ao teste de 2024 produz RMSE de 1,266 kWh/m2/dia e R2 de 0,376. O Gradient Boosting reduz o RMSE pela metade e mais que dobra o R2, demonstrando que o modelo aprendeu algo substantivo alem do ciclo sazonal climatologico.

# 5. Interpretacao do modelo

## 5.1 Previsto versus observado

A Figura 6 mostra a dispersao previsto-observado no conjunto de teste, colorida por cidade. A nuvem se distribui simetricamente em torno da reta y = x sem padrao de vies sistematico. As cidades de irradiancia mais alta (Petrolina, Recife) concentram-se na regiao superior direita com baixa dispersao, enquanto as do Sul (Porto Alegre, Florianopolis) mostram mais espalhamento por terem amplitude maior. Em nenhuma cidade observa-se tendencia clara de sub ou superestimacao; o modelo apenas tem mais incerteza onde a variabilidade natural eh maior.

![Figura 6. Previsto vs observado no conjunto de teste (2024).](outputs/figures/06-predito-vs-observado.png)

## 5.2 Importancia das variaveis

A Figura 7 ordena as 15 variaveis mais importantes do Gradient Boosting. CLOUD_AMT lidera com aproximadamente 41% da importancia total, seguida pelas duas componentes do dia do ano (doy_cos com 23%, doy_sin com 1%) e pela media movel de 7 dias (target_roll7 com 16%). T2M_MAX e T2M aparecem em seguida com 7% e 4%. As dummies de cidade individualmente contribuem pouco (cada uma abaixo de 1%), sinalizando que o modelo nao depende fortemente de saber em qual cidade esta - ele aprendeu relacoes fisicas gerais.

![Figura 7. Importancia das variaveis do Gradient Boosting (top 15).](outputs/figures/07-feature-importance.png)

Este eh um resultado conceitualmente importante. Implica que o modelo poderia ser estendido a cidades nao vistas no treino com perda de qualidade limitada, desde que as faixas das variaveis meteorologicas se mantenham dentro da distribuicao de treino. Em outras palavras, o aprendizado eh predominantemente fisico, nao mnemonico.

## 5.3 Analise de residuos

A Figura 8 mostra a distribuicao dos residuos (previsto menos observado) por cidade. Em todas as dez localidades, os residuos estao centrados em zero, sem vies sistematico. As caixas mais altas (Florianopolis, Porto Alegre, Sao Paulo) coincidem com os climas mais variaveis. Manaus tem caixa relativamente compacta mas cauda longa, padrao tipico do regime equatorial: dias parecidos na maior parte do tempo, mas eventos extremos pontuais (tempestades convectivas) que o modelo nao consegue antecipar a partir das variaveis disponiveis.

![Figura 8. Distribuicao dos residuos por cidade no teste 2024.](outputs/figures/08-residuos-por-cidade.png)

A Tabela 2 quantifica o desempenho do Gradient Boosting separadamente por cidade, ordenada por RMSE crescente.

**Tabela 2. Erro do Gradient Boosting segmentado por cidade no teste 2024.**

| Cidade | RMSE | MAE | R2 |
|---|---:|---:|---:|
| Recife | 0,433 | 0,297 | 0,842 |
| Brasilia | 0,479 | 0,347 | 0,818 |
| Petrolina | 0,526 | 0,380 | 0,812 |
| Salvador | 0,528 | 0,417 | 0,835 |
| Belo Horizonte | 0,578 | 0,424 | 0,785 |
| Cuiaba | 0,661 | 0,475 | 0,660 |
| Sao Paulo | 0,695 | 0,520 | 0,792 |
| Manaus | 0,720 | 0,543 | 0,651 |
| Florianopolis | 0,722 | 0,547 | 0,866 |
| Porto Alegre | 0,732 | 0,549 | 0,902 |

Observa-se um padrao contraintuitivo: as cidades com maior R2 (Porto Alegre 0,902, Florianopolis 0,866) tem RMSE maior em valor absoluto. A razao eh que o R2 mede a fracao da variancia explicada, e essas cidades tem variancia total muito alta. O modelo captura bem essa amplitude, mas continua errando em valor absoluto mais do que em uma cidade de irradiancia estavel como Recife. Manaus, no extremo oposto, tem o segundo maior RMSE e o menor R2, confirmando que regimes equatoriais com cobertura de nuvens persistente sao os mais dificeis de modelar a partir apenas de meteorologia basica.

Este eh um insight relevante para o produto: em cidades equatoriais, qualquer servico que dependa da irradiancia prevista precisa carregar um intervalo de confianca maior. Em cidades do Sul ou do Nordeste, a previsao eh confiavel o suficiente para suportar decisoes operacionais.

# 6. Analise geografica e potencial fotovoltaico

## 6.1 Metrica de potencial anual

Para traduzir os dados diarios em uma metrica comparavel entre cidades, calculamos o **potencial fotovoltaico anual medio** como a soma da irradiancia diaria em um ano completo, em kWh/m2/ano, agregada como media simples dos 11 anos disponiveis. Adicionalmente, calculamos a **estabilidade interanual** como o complemento do coeficiente de variacao das somas anuais (1 menos a razao entre desvio padrao e media). Cidades com alta media e alta estabilidade sao as mais atrativas para instalacao de usina fotovoltaica.

A Tabela 3 resume os resultados.

**Tabela 3. Potencial fotovoltaico anual medio e estabilidade interanual.**

| Cidade | Potencial (kWh/m2/ano) | Desvio anual (kWh/m2) | CV interanual | Score estabilidade |
|---|---:|---:|---:|---:|
| Recife | 2.201 | 23,1 | 0,010 | 0,990 |
| Petrolina | 2.156 | 56,1 | 0,026 | 0,974 |
| Brasilia | 2.051 | 29,3 | 0,014 | 0,986 |
| Cuiaba | 1.947 | 44,1 | 0,023 | 0,977 |
| Salvador | 1.930 | 66,0 | 0,034 | 0,966 |
| Belo Horizonte | 1.871 | 46,6 | 0,025 | 0,975 |
| Manaus | 1.712 | 23,0 | 0,013 | 0,987 |
| Sao Paulo | 1.673 | 50,9 | 0,030 | 0,970 |
| Porto Alegre | 1.648 | 68,6 | 0,042 | 0,958 |
| Florianopolis | 1.561 | 56,6 | 0,036 | 0,964 |

## 6.2 Ranking visual

A Figura 9 apresenta o ranking em barras horizontais ordenadas. Recife (2.201) e Petrolina (2.156) lideram, enquanto Florianopolis (1.561) eh a cauda inferior. O intervalo entre o melhor e o pior caso da amostra eh de aproximadamente 640 kWh/m2/ano, equivalente a 41% de diferenca relativa.

![Figura 9. Ranking do potencial fotovoltaico anual medio por cidade.](outputs/figures/09-ranking-potencial-solar.png)

Mesmo a cidade brasileira de menor potencial na amostra (Florianopolis, 1.561) supera a media da Alemanha (aproximadamente 1.100 kWh/m2/ano), pais lider em capacidade instalada de fotovoltaico. Recife, no topo, supera a Italia (cerca de 1.600 kWh/m2/ano) e se aproxima dos melhores desertos do mundo. Esta eh uma evidencia quantitativa do potencial estrategico do recurso solar brasileiro.

## 6.3 Mapa interativo

O mapa interativo (`outputs/maps/10-mapa-interativo.html`) permite ao leitor navegar pela geografia do potencial solar. Cor codifica o potencial anual (verde escuro = baixo, amarelo = alto) e o tamanho codifica o score de estabilidade. Petrolina aparece como a melhor combinacao: alto potencial e alta estabilidade. Cidades como Manaus e Belo Horizonte tem potencial intermediario com estabilidade alta. Porto Alegre e Florianopolis tem o pior conjunto na amostra: irradiancia menor e maior variabilidade interanual.

# 7. Conclusao

## 7.1 Resposta a pergunta de investigacao

**Sim, eh possivel estimar a irradiancia solar diaria com qualidade adequada para aplicacao analitica a partir de variaveis meteorologicas basicas.** O modelo Gradient Boosting alcancou RMSE de 0,62 kWh/m2/dia e R2 de 0,85 no conjunto de teste de 2024, generalizando para um ano nao visto no treino. A combinacao de cobertura de nuvens, sazonalidade circular e inercia atmosferica explica a maior parte do sinal.

Quanto a distribuicao geografica, o potencial fotovoltaico brasileiro varia em 41% entre a melhor e a pior cidade da amostra, com Recife e Petrolina liderando e Florianopolis ao final. Ainda assim, mesmo a pior cidade da amostra brasileira supera a media solar da Alemanha.

## 7.2 Tres descobertas relevantes

1. **A cobertura de nuvens domina.** CLOUD_AMT sozinha responde por aproximadamente 41% da capacidade preditiva do modelo. Qualquer aplicacao downstream que dependa da irradiancia precisa investir em estimativa confiavel dessa variavel, seja por satelite ou por observacao em solo.
2. **O modelo aprende generalizacao espacial.** A contribuicao individual de cada cidade no esquema one-hot eh pequena (abaixo de 1%). Isso indica que o modelo poderia ser estendido a cidades nao vistas treinadas com avaliacao leave-one-city-out, sustentando a viabilidade de um endpoint `/solar/{lat}/{lng}` na OrbittAPI.
3. **Regimes equatoriais sao mais dificeis.** Manaus tem R2 de 0,65, significativamente menor que cidades subtropicais como Porto Alegre (0,90). A baixa sazonalidade do clima equatorial diminui o sinal que o modelo pode explorar, deixando uma fracao maior da variancia em ruido de curto prazo.

## 7.3 Conexao com a OrbittAPI

A pipeline aqui demonstrada eh diretamente integravel ao backend SOA Java da OrbittAPI como um novo endpoint `/solar/{lat}/{lng}` que retorna o potencial fotovoltaico estimado e o intervalo de confianca. O modelo Gradient Boosting serializado (pickle de aproximadamente 5 MB) responde em milissegundos por requisicao apos carregado em memoria. Esse endpoint complementa os indices de NDVI e uso do solo ja oferecidos pela plataforma, fechando o ciclo de inteligencia geoespacial: vegetacao, urbanizacao e energia.

# 8. Limitacoes

- **Resolucao espacial.** A grade de 0,5 graus do NASA POWER nao captura microclimas urbanos nem efeitos de relevo abrupto. Em projetos de engenharia especifica, recomenda-se complementar com medicao em solo.
- **Aerossol e queimadas.** O modelo nao usa variaveis de aerossol, que podem ser determinantes em episodios de queimada na Amazonia ou no Pantanal. Servicos como Copernicus CAMS oferecem esses dados e poderiam ser integrados.
- **Janela de teste curta.** O conjunto de teste cobre apenas 2024. Um teste mais robusto exigiria validacao cruzada temporal (TimeSeriesSplit ou expanding window).
- **Horizonte de previsao zero.** O modelo eh um now-cast condicional: ele estima a irradiancia conhecendo a meteorologia do mesmo dia. Para previsao futura (forecasting), seria necessario combinar o modelo com saidas de modelos de previsao numerica do tempo (GFS, ECMWF).
- **Amostra de cidades.** Dez cidades representam bem a diversidade climatica, mas nao a totalidade do territorio. Regioes como o Sertao do Pajeu, o Pantanal interior ou o Norte do Amazonas merecem inclusao em trabalhos futuros.

# 9. Trabalhos futuros

1. **Validacao contra solo**: comparar as estimativas com dados de estacoes da rede INMET para quantificar o desvio sistematico do dataset NASA POWER em diferentes regioes.
2. **Variaveis de aerossol**: incorporar dados do Copernicus CAMS para capturar episodios de queimada e seu impacto na irradiancia incidente.
3. **Deep learning**: testar modelos de serie temporal (LSTM, Temporal Fusion Transformer) que aproveitem melhor a estrutura sequencial dos dados.
4. **Generalizacao espacial**: avaliacao leave-one-city-out para quantificar o quanto o modelo generaliza a cidades nao vistas e identificar onde falha.
5. **Forecasting**: combinar o modelo com saidas de previsao numerica do tempo para estimar irradiancia de horizontes futuros (1 a 7 dias).
6. **Ampliacao da amostra**: cobrir todas as capitais brasileiras e principais municipios para construir uma base nacional de potencial solar de referencia.

# 10. Referencias

- NASA POWER Project. *Prediction Of Worldwide Energy Resources, Release 10*. NASA Langley Research Center. Disponivel em <https://power.larc.nasa.gov>. Acesso em maio de 2026. Documentacao da API em <https://power.larc.nasa.gov/docs/services/api/temporal/daily/>. Metodologia em <https://power.larc.nasa.gov/docs/methodology/>.
- Stackhouse, P. W. et al. *NASA Surface Meteorology and Solar Energy (SSE) Release 10*. NASA POWER Project, comunidade Renewable Energy.
- Gelaro, R. et al. (2017). *The Modern-Era Retrospective Analysis for Research and Applications, Version 2 (MERRA-2)*. Journal of Climate, 30(14), 5419-5454.
- Pedregosa, F. et al. (2011). *Scikit-learn: Machine Learning in Python*. Journal of Machine Learning Research, 12, 2825-2830.
- Cleveland, R. B., Cleveland, W. S., McRae, J. E., Terpenning, I. (1990). *STL: A Seasonal-Trend Decomposition Procedure Based on Loess*. Journal of Official Statistics.
- IRENA (2023). *Renewable Capacity Statistics 2023*. International Renewable Energy Agency.
- IEA (2023). *World Energy Outlook 2023*. International Energy Agency.
- Pereira, E. B., Martins, F. R., Goncalves, A. R., Costa, R. S., et al. (2017). *Atlas Brasileiro de Energia Solar*. 2a edicao. INPE.
- OrbittAPI. Repositorios Global Solution 2026.1, FIAP 3ESPX.

# Anexo A. Reproducao

```bash
# clonar o repositorio
git clone <link-do-repo-iaml>
cd orbittapi-iaml

# ambiente virtual
python -m venv venv
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# instalar dependencias
pip install -r requirements.txt

# (opcional) baixar dados da NASA POWER do zero
python -m src.nasa_power

# abrir o notebook
jupyter notebook orbittapi-iaml.ipynb
```

O notebook executa de ponta a ponta em aproximadamente 90 segundos em uma maquina contemporanea, dos quais cerca de 55 segundos sao gastos no treino do Gradient Boosting com 400 estimadores. Todas as figuras sao regeneradas a cada execucao em `outputs/figures/` e o mapa interativo em `outputs/maps/`.

# Anexo B. Estrutura de arquivos

```
orbittapi-iaml/
  README.md
  requirements.txt
  orbittapi-iaml.ipynb         notebook principal
  relatorio.md                 fonte do relatorio
  relatorio.pdf                relatorio compilado
  data/
    raw/                       JSON bruto da NASA POWER por cidade
    processed/
      consolidated.csv         CSV consolidado, 40.180 linhas
  outputs/
    figures/                   9 PNGs gerados pelo notebook
    tables/                    CSVs auxiliares
    maps/
      10-mapa-interativo.html  mapa Plotly Mapbox
    orbittapi-iaml.html        notebook exportado como HTML estatico
  src/
    nasa_power.py              cliente da API com cache e retry
    preprocessing.py           limpeza e feature engineering
    models.py                  treino e avaliacao dos 3 modelos
    visualization.py           helpers de plot
```
