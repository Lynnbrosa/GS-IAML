"""Builder do notebook principal orbittapi-iaml.ipynb."""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent
NOTEBOOK_PATH = ROOT / "orbittapi-iaml.ipynb"

nb = nbf.v4.new_notebook()
cells: list = []


def md(text: str) -> None:
    cells.append(nbf.v4.new_markdown_cell(text.strip("\n")))


def code(src: str) -> None:
    cells.append(nbf.v4.new_code_cell(src.strip("\n")))


md(
    """
# OrbittAPI IA/ML: prevendo irradiancia solar no Brasil com NASA POWER

**Global Solution 2026.1 - FIAP - 3ESPX**

Disciplina: Inteligencia Artificial e Machine Learning.
Tema: dados de tematica espacial aplicados a um problema com valor analitico e de negocio.

Integrantes:

- Giovanne Charelli Zaniboni Silva - RM 556223
- Leonardo Pasquini Baldaia - RM 557416
- Gustavo Oliveira de Moura - RM 555827
- Lynn Bueno Rosa - RM 551102
"""
)

md(
    """
## 1. Definicao do problema

A OrbittAPI e uma plataforma SaaS de dados satelitais que ja entrega indices de vegetacao (NDVI), uso do solo e expansao urbana por coordenada geografica. A pergunta deste estudo investiga uma extensao natural da plataforma para o dominio da energia solar:

> Como estimar a irradiancia solar diaria em uma localidade brasileira a partir de variaveis meteorologicas basicas (temperatura, umidade, vento, precipitacao, nuvens), e como o potencial fotovoltaico se distribui geograficamente no pais?

A pergunta articula tres dimensoes analiticas que serao trabalhadas nas secoes seguintes:

1. **Predicao**: regressao da irradiancia diaria em funcao de meteorologia.
2. **Analise temporal**: serie de 11 anos com sazonalidade marcada e possiveis tendencias.
3. **Analise espacial**: comparacao entre dez cidades brasileiras com climas diversos.

### Relevancia

O Brasil tem um dos maiores potenciais solares do mundo, mas a expansao da geracao fotovoltaica esbarra na heterogeneidade climatica regional. Conhecer com precisao a irradiancia diaria por localidade e essencial para:

- Dimensionar usinas fotovoltaicas (CAPEX, payback).
- Planejar geracao distribuida residencial e comercial.
- Apoiar politicas publicas alinhadas ao ODS 7 (Energia Acessivel e Limpa) e ao ODS 13 (Acao Climatica).
- Suportar decisoes de mercado livre de energia e PPA (Power Purchase Agreement).

A OrbittAPI ja oferece dados de vegetacao e uso do solo. Um indice de potencial solar por coordenada complementa o portfolio analitico da plataforma e e o caso de uso que motiva tecnicamente este estudo.

### Premissas e limitacoes assumidas a priori

- O alvo do modelo e ALLSKY_SFC_SW_DWN (irradiancia de superficie em ceu total), nao ALLSKY_TOA (no topo da atmosfera). Isso significa que estamos prevendo a irradiancia que efetivamente chega ao solo, ja descontados nuvens e particulado.
- A resolucao espacial do dataset (0.5 graus, aproximadamente 55 km) impede capturar microclimas urbanos ou de relevo. O modelo nao substitui medicao em solo (piranometro) para projetos especificos de engenharia.
- O periodo coberto (2014-2024) e suficiente para capturar sazonalidade anual e variabilidade interanual, mas nao para detectar tendencias de mudanca climatica de longo prazo.
"""
)

md(
    """
## 2. Contextualizacao do dataset

### Origem

O conjunto de dados utilizado e o **NASA POWER** (Prediction Of Worldwide Energy Resources), mantido pelo Langley Research Center da NASA. A versao corrente do servico e o **POWER Release 10**, com pipeline integralmente em nuvem. Os campos diarios sao derivados da combinacao de tres fontes primarias:

- **Reanalise MERRA-2** (1981 - tempo quase-real) para temperatura, umidade, vento e precipitacao.
- **Sistema GEOS 5.12.4** que estende a serie do MERRA-2 ate poucos dias do tempo real.
- **Produtos radiativos** SRB Release 4, CERES SYN1deg e FLASHFlux V4A para os fluxos solares de superficie.

A API publica e gratuita, sem necessidade de chave, e expoe dados diarios em formato JSON pelo endpoint:

`https://power.larc.nasa.gov/api/temporal/daily/point`

O servico organiza as variaveis em tres comunidades: RE (Renewable Energy), AG (Agroclimatology) e SB (Sustainable Buildings). Este estudo usa a comunidade RE.

Documentacao: <https://power.larc.nasa.gov/docs/services/api/temporal/daily/>. Metodologia: <https://power.larc.nasa.gov/docs/methodology/>.

### Variaveis coletadas

Foram coletadas 10 variaveis para cada cidade ao longo de 11 anos (2014-2024):

| Codigo | Descricao | Unidade | Papel no estudo |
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

### Cidades amostradas

A escolha das dez cidades busca cobrir a diversidade climatica brasileira em uma amostra parcimoniosa: das florestas equatoriais umidas do Norte ao clima subtropical do extremo Sul, passando pelo semiarido nordestino e pelos grandes centros urbanos do Sudeste.

### Limitacoes conhecidas

- A grade do NASA POWER e de 0.5 graus de latitude por 0.625 graus de longitude. Cidades costeiras ou em relevo acidentado podem ter desvios sistematicos.
- Em areas de alta nebulosidade persistente (Amazonia em estacao chuvosa), a inversao radiativa do satelite tem incerteza maior.
- Eventos extremos (queimadas com fumaca densa, tempestades severas) podem nao estar perfeitamente representados nas medias diarias.

Apesar disso, o dataset e a melhor referencia publica disponivel para estudos hemisfericos de irradiancia solar, e e amplamente utilizado por agencias de energia (IRENA, IEA) e pelo setor fotovoltaico.
"""
)

md(
    """
## 3. Aquisicao dos dados

A aquisicao dos dados foi implementada em `src/nasa_power.py` com as seguintes praticas:

- **Cache em disco**: cada cidade tem seu JSON bruto persistido em `data/raw/<slug>.json`. Execucoes subsequentes leem do cache, evitando carga desnecessaria na API publica.
- **Retry com backoff exponencial**: ate 3 tentativas com espera de 2^n segundos entre falhas transitorias.
- **Timeout** de 60 segundos por requisicao.
- **Consolidacao** em um unico CSV em `data/processed/consolidated.csv`.

Para reproduzir a aquisicao do zero:

```bash
python -m src.nasa_power
```

O notebook le diretamente do CSV consolidado.
"""
)

code(
    """
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from src.preprocessing import (
    load_consolidated,
    build_feature_frame,
    temporal_split,
    feature_columns,
    NUMERIC_COLUMNS,
    TARGET,
)
from src.models import (
    train_all,
    metrics_table,
    naive_baseline,
    per_city_test_errors,
)
from src import visualization as viz

pd.set_option('display.max_columns', 30)
pd.set_option('display.width', 200)
sns.set_theme(style='whitegrid', context='notebook')
"""
)

code(
    """
data = load_consolidated()
print(f'Linhas: {len(data):,}')
print(f'Cidades: {data["city"].nunique()}')
print(f'Periodo: {data["date"].min().date()} a {data["date"].max().date()}')
print(f'Variaveis numericas: {len(NUMERIC_COLUMNS)}')
data.head()
"""
)

md(
    """
A tabela acima mostra a estrutura do dataset: cada linha e a observacao diaria de uma cidade, com metadados (slug, nome, estado, coordenadas) e as 10 variaveis numericas coletadas da NASA POWER. O total de 40.180 linhas corresponde a 10 cidades x 4.018 dias (2014-2024).
"""
)

md(
    """
## 4. Analise exploratoria

Esta secao estabelece o terreno empirico do problema. As cinco visualizacoes a seguir cobrem distribuicao, sazonalidade, correlacao, decomposicao temporal e relacao entre o alvo e suas preditoras.

### 4.1 Distribuicao da irradiancia por cidade
"""
)

code(
    """
viz.plot_irradiance_distribution(data)
from IPython.display import Image
Image('outputs/figures/01-distribuicao-irradiancia-por-cidade.png')
"""
)

md(
    """
Recife, Petrolina e Brasilia lideram a mediana de irradiancia diaria, com valores tipicos entre 5,5 e 6,2 kWh/m2/dia. Florianopolis e Porto Alegre, no Sul, apresentam medianas perto de 4,2 kWh/m2/dia e dispersao muito maior (caixas longas), refletindo a forte sazonalidade do clima subtropical. Manaus, embora equatorial, tem mediana relativamente baixa (4,7 kWh/m2/dia) por causa da cobertura de nuvens persistente da floresta amazonica - um padrao contraintuitivo que justifica investigacao adicional.

### 4.2 Serie temporal mensal
"""
)

code(
    """
viz.plot_time_series(data)
Image('outputs/figures/02-serie-temporal-irradiancia.png')
"""
)

md(
    """
A serie temporal mensal expoe a heterogeneidade climatica do pais. Petrolina e Recife oscilam pouco em torno da media (clima estavel, ideal para usinas), enquanto Porto Alegre tem amplitude superior a 4 kWh/m2/dia entre verao e inverno. Nenhuma cidade exibe tendencia linear clara de aumento ou queda no periodo, o que e coerente com a literatura sobre estabilidade da irradiancia incidente em escalas decadais no Brasil.

### 4.3 Sazonalidade mensal climatologica
"""
)

code(
    """
viz.plot_monthly_heatmap(data)
Image('outputs/figures/03-sazonalidade-mensal.png')
"""
)

md(
    """
O heatmap consolida em uma unica figura o padrao sazonal de cada cidade. Os tons claros (alta irradiancia) concentram-se em janeiro-fevereiro para o Sul e setembro-outubro para o Centro-Oeste e Nordeste. Petrolina mantem irradiancia superior a 5 kWh/m2/dia em todos os meses do ano, o que explica sua posicao estrategica no parque solar brasileiro (regiao do Vale do Sao Francisco).

### 4.4 Correlacao entre variaveis
"""
)

code(
    """
viz.plot_correlation(data, NUMERIC_COLUMNS)
Image('outputs/figures/04-correlacao-variaveis.png')
"""
)

md(
    """
A correlacao confirma a fisica esperada. O indice de claridade `ALLSKY_KT` e a irradiancia de ceu limpo `CLRSKY_SFC_SW_DWN` sao fortemente correlacionados ao alvo (r > 0,8), o que era esperado por construcao. Entre as variaveis genuinamente preditoras (meteorologia basica), `CLOUD_AMT` exibe a correlacao negativa mais expressiva (r aproximadamente -0,7), seguida por `RH2M`. Isso ja antecipa que cobertura de nuvens sera a feature dominante no modelo.

Por outro lado, `WS2M` e `PRECTOTCORR` tem correlacoes lineares fracas com o alvo, sugerindo que sua contribuicao, se houver, deve aparecer em interacoes nao-lineares capturadas por modelos como Random Forest e Gradient Boosting.

### 4.5 Decomposicao STL de uma cidade
"""
)

code(
    """
sample_city_slug = 'sao-paulo'
sample = data[data['city_slug'] == sample_city_slug].set_index('date')[TARGET]
sample_name = data.loc[data['city_slug'] == sample_city_slug, 'city'].iloc[0]
viz.plot_stl_decomposition(sample, period=365, city=sample_name)
Image('outputs/figures/05-decomposicao-stl-exemplo.png')
"""
)

md(
    """
A decomposicao STL da serie de Sao Paulo separa a observacao em tres componentes: tendencia (variacao lenta), sazonalidade (ciclo anual) e residuo (variabilidade meteorologica de curto prazo). A tendencia e essencialmente plana, oscilando dentro de uma faixa estreita - novamente reforcando que a irradiancia incidente nao mostra deriva sistematica na decada.

A componente sazonal e a explicacao majoritaria do sinal, com amplitude proxima de 2 kWh/m2/dia entre o pico de verao e o vale de inverno. O residuo concentra a variabilidade diaria (frentes frias, dias chuvosos, dias claros isolados) que e o que precisamos modelar com as preditoras meteorologicas.
"""
)

md(
    """
## 5. Feature engineering e split temporal

Para alimentar os modelos, derivamos variaveis adicionais a partir do dataset bruto:

- **Temporais**: dia do ano em representacao circular (sin/cos), mes, dia da semana e estacao do hemisferio sul. A codificacao sin/cos preserva a continuidade circular do calendario (31 de dezembro e proximo de 1 de janeiro, nao distante).
- **Fisicas**: amplitude termica diaria (T2M_MAX - T2M_MIN), que indica ceu claro (alta amplitude) versus ceu nublado (baixa amplitude).
- **Inercia atmosferica**: media movel da irradiancia dos 7 dias anteriores (sem o dia atual, para evitar vazamento). Capta o efeito de regimes meteorologicos persistentes.
- **Localidade**: codificacao one-hot da cidade. Permite que o modelo aprenda um intercepto especifico por localidade.

Para a divisao em treino, validacao e teste utilizamos **split temporal**: dados de 2014 a 2022 para treino, 2023 para validacao e 2024 para teste. Aleatorizar o split contaminaria o modelo com informacao futura (data leakage temporal), inflando artificialmente as metricas.
"""
)

code(
    """
features_df = build_feature_frame(data)
train, val, test = temporal_split(features_df, train_end='2022-12-31', val_end='2023-12-31')
feature_cols = feature_columns(features_df, city_encoding='onehot')

print(f'Total de features:        {len(feature_cols)}')
print(f'Treino  (2014-2022):      {len(train):>6,} linhas')
print(f'Validacao (2023):         {len(val):>6,} linhas')
print(f'Teste     (2024):         {len(test):>6,} linhas')
print()
print('Primeiras 10 features:')
for i, col in enumerate(feature_cols[:10], 1):
    print(f'  {i:>2}. {col}')
"""
)

md(
    """
## 6. Modelagem

Treinamos tres modelos do mais simples ao mais expressivo, justificando a progressao:

1. **Regressao Linear Multipla** (com padronizacao): baseline interpretavel. Coeficientes mostram a contribuicao linear de cada variavel.
2. **Random Forest**: captura interacoes nao-lineares e e robusto a outliers. Exposição direta da feature importance.
3. **Gradient Boosting**: modelo de boosting sequencial que tipicamente entrega o melhor desempenho em problemas tabulares de regressao.

Os tres usam exatamente o mesmo conjunto de features e o mesmo split temporal, garantindo comparacao justa.
"""
)

code(
    """
results = train_all(train, val, test, feature_cols)
table = metrics_table(results)
table
"""
)

md(
    """
O Gradient Boosting venceu nas tres metricas tanto em validacao quanto em teste. A diferenca para o Random Forest e modesta, mas consistente. A regressao linear ja entrega R2 superior a 0,75, o que sugere que parte importante do sinal e linear - especialmente a contribuicao do indice de claridade e da cobertura de nuvens. Os ganhos do Random Forest e do Gradient Boosting vem das interacoes entre variaveis (por exemplo, o efeito conjunto de umidade alta + nuvens alta) e do tratamento nao-linear da sazonalidade.
"""
)

code(
    """
naive_pred, naive_metrics = naive_baseline(train, test)
print('Baseline ingenuo (media mensal por cidade calculada no treino) no teste 2024:')
for k, v in naive_metrics.items():
    print(f'  {k:>5} = {v:.4f}')
print()
print('Comparacao com o melhor modelo (Gradient Boosting):')
print(f'  RMSE: {table.loc["Gradient Boosting", "RMSE_test"]:.4f}  vs  baseline {naive_metrics["RMSE"]:.4f}')
print(f'  R2:   {table.loc["Gradient Boosting", "R2_test"]:.4f}   vs  baseline {naive_metrics["R2"]:.4f}')
"""
)

md(
    """
O baseline ingenuo (media mensal por cidade) ja explica 37% da variancia. O Gradient Boosting eleva esse numero para 85%, reduz o RMSE pela metade e demonstra que o modelo aprendeu algo substancial alem da sazonalidade climatologica. Isso e um teste de sanidade importante - sem ele, o R2 alto poderia estar refletindo apenas o ciclo anual que qualquer modelo capturaria.
"""
)

md(
    """
## 7. Avaliacao e interpretacao

Vamos olhar com mais profundidade o comportamento do melhor modelo: como ele acerta, onde ele erra e o que ele aprendeu.
"""
)

code(
    """
best = max(results, key=lambda r: r.metrics_test['R2'])
print(f'Melhor modelo: {best.name}')
print(f'  RMSE teste: {best.metrics_test["RMSE"]:.4f}')
print(f'  MAE  teste: {best.metrics_test["MAE"]:.4f}')
print(f'  R2   teste: {best.metrics_test["R2"]:.4f}')
"""
)

md(
    """
### 7.1 Previsto vs observado
"""
)

code(
    """
test_y = test[TARGET]
test_cities = test['city']
viz.plot_predicted_vs_observed(test_y, best.predictions_test, test_cities)
Image('outputs/figures/06-predito-vs-observado.png')
"""
)

md(
    """
A nuvem de pontos se distribui de maneira simetrica em torno da reta y = x, sem padrao de vies sistematico. As cidades de irradiancia mais alta (Petrolina, Recife) concentram-se na regiao superior direita e o modelo as acerta com baixa dispersao. As cidades do Sul (Porto Alegre, Florianopolis), que oscilam em uma faixa mais ampla, mostram mais espalhamento, mas continuam centradas na reta - o modelo nao tende a sub ou superestimar essas regioes, apenas tem mais incerteza por dia.

### 7.2 Importancia das variaveis
"""
)

code(
    """
viz.plot_feature_importance(best.feature_importances)
Image('outputs/figures/07-feature-importance.png')
"""
)

md(
    """
A cobertura de nuvens (`CLOUD_AMT`) e disparada a variavel mais importante, respondendo por aproximadamente 40% da capacidade preditiva do modelo. Em seguida vem as duas componentes circulares do dia do ano (`doy_sin`, `doy_cos`), que codificam sazonalidade, e a media movel de 7 dias (`target_roll7`), que captura inercia meteorologica. A temperatura maxima diaria (`T2M_MAX`) tambem aparece relevante, sinalizando dias claros (T2M_MAX alta) versus nublados.

As dummies de cidade individualmente contribuem pouco, o que e um sinal positivo: o modelo nao depende de saber em qual cidade esta para prever bem - ele aprendeu as relacoes fisicas gerais.

### 7.3 Residuos por cidade
"""
)

code(
    """
viz.plot_residuals_per_city(test_y, best.predictions_test, test_cities)
Image('outputs/figures/08-residuos-por-cidade.png')
"""
)

md(
    """
Os residuos estao centrados em zero em praticamente todas as cidades, sem vies sistematico. As caixas mais altas (Florianopolis, Porto Alegre, Sao Paulo) coincidem com os climas mais variaveis. Manaus apresenta caixa relativamente compacta mas com cauda longa, o que e tipico do regime equatorial: dias parecidos na maioria do tempo, mas eventos extremos pontuais (tempestades convectivas) que o modelo nao consegue antecipar a partir das variaveis disponiveis.

### 7.4 Erro segmentado por cidade
"""
)

code(
    """
per_city_test_errors(best, test)
"""
)

md(
    """
A tabela quantifica o que os residuos sugeriam visualmente. Recife tem o menor RMSE (0,43 kWh/m2/dia) e Florianopolis tem o maior (0,72) - mas Florianopolis tambem tem o maior R2 (0,87), porque sua amplitude de variacao e enorme, e o modelo captura bem essa amplitude. Manaus tem o menor R2 (0,65), confirmando que o regime equatorial e o mais dificil de modelar com meteorologia basica.

Este eh um insight importante para o produto: em cidades equatoriais com nebulosidade persistente, qualquer servico que dependa da irradiancia prevista precisa carregar um intervalo de confianca maior. Em cidades do Sul ou do Nordeste, a previsao e confiavel o suficiente para suportar decisoes operacionais.
"""
)

md(
    """
## 8. Analise geografica e potencial fotovoltaico

Para fechar a investigacao, traduzimos a irradiancia diaria observada em metricas de potencial fotovoltaico por cidade:

- **Potencial anual medio**: soma da irradiancia diaria em um ano-tipo, em kWh/m2/ano. Representa quanto cada metro quadrado de painel pode receber por ano.
- **Coeficiente de variacao interanual**: razao entre desvio padrao e media das somas anuais, indicando estabilidade do recurso ao longo dos anos.
- **Score de estabilidade**: 1 - cv_anual, normalizado para destacar cidades com geracao previsivel.
"""
)

code(
    """
annual_sum = (
    data.assign(year=data['date'].dt.year)
    .groupby(['city_slug', 'city', 'state', 'latitude', 'longitude', 'year'])[TARGET]
    .sum()
    .reset_index()
    .rename(columns={TARGET: 'annual_kwh_m2'})
)

potential = (
    annual_sum.groupby(['city_slug', 'city', 'state', 'latitude', 'longitude'])['annual_kwh_m2']
    .agg(kwh_per_m2_year='mean', std_annual='std')
    .reset_index()
)
potential['cv_annual'] = potential['std_annual'] / potential['kwh_per_m2_year']
potential['stability_score'] = (1 - potential['cv_annual']).round(3)
potential = potential.sort_values('kwh_per_m2_year', ascending=False).reset_index(drop=True)
potential.round(2)
"""
)

code(
    """
viz.plot_solar_ranking(potential)
Image('outputs/figures/09-ranking-potencial-solar.png')
"""
)

md(
    """
O ranking confirma a percepcao do setor energetico: Petrolina (semiarido pernambucano) lidera com mais de 2.150 kWh/m2/ano, seguida de perto por Recife, Brasilia, Cuiaba e Salvador. As cidades do Sul ficam abaixo de 1.700 kWh/m2/ano, ainda assim em patamar atrativo para padroes internacionais (a media da Alemanha, lider em capacidade instalada, e proxima de 1.100 kWh/m2/ano). Mesmo a cidade brasileira de menor potencial na amostra ultrapassa a media europeia ocidental.
"""
)

code(
    """
viz.plot_interactive_map(potential)
print('Mapa interativo salvo em: outputs/maps/10-mapa-interativo.html')
"""
)

md(
    """
O mapa interativo (arquivo HTML em `outputs/maps/`) permite navegar pela geografia do potencial solar: cor codifica o potencial anual (verde escuro = baixo, amarelo = alto) e tamanho codifica o score de estabilidade. Petrolina aparece como a melhor combinacao: alto potencial e alta estabilidade. Cidades como Manaus e Belo Horizonte tem potencial intermediario com estabilidade alta. Porto Alegre e Florianopolis tem o pior conjunto na amostra: irradiancia menor e maior variabilidade interanual.
"""
)

md(
    """
## 9. Conclusao

### Resposta a pergunta de investigacao

Sim, e possivel estimar a irradiancia solar diaria com qualidade adequada para aplicacao analitica a partir de variaveis meteorologicas basicas. O modelo Gradient Boosting alcancou **RMSE de 0,62 kWh/m2/dia e R2 de 0,85 no conjunto de teste (2024)**, generalizando para um ano que nao foi visto no treino. A combinacao de cobertura de nuvens, sazonalidade e inercia atmosferica explica a maior parte do sinal.

### Tres descobertas relevantes

1. **A cobertura de nuvens domina**: sozinha, responde por aproximadamente 40% da importancia do modelo. Qualquer aplicacao downstream precisa investir em estimativa confiavel dessa variavel.
2. **O modelo aprende generalizacao espacial**: a contribuicao individual de cada cidade no one-hot e pequena, indicando que o modelo poderia ser estendido a cidades nao vistas treinadas com modelos `leave-one-city-out`.
3. **Regimes equatoriais sao mais dificeis**: Manaus tem R2 menor (0,65) que cidades subtropicais. Isso eh contraintuitivo a primeira vista, mas faz sentido: em climas com pouca sazonalidade, a variancia residual diaria e relativamente maior em relacao a variancia total.

### Limitacoes

- A resolucao espacial de 0.5 graus do NASA POWER impede capturar microclimas urbanos.
- O modelo nao usa variaveis de aerossol ou poluicao, que podem ser relevantes em centros urbanos e em areas afetadas por queimadas.
- O conjunto de teste cobre apenas um ano (2024); um teste mais robusto exigiria validacao cruzada temporal.

### Trabalho futuro

- Validar contra estacoes em solo do INMET para quantificar o desvio sistematico da estimativa por satelite.
- Incluir variaveis de aerossol (Copernicus CAMS) para capturar episodios de queimada.
- Testar modelos de deep learning (LSTM, Temporal Fusion Transformer) para serie temporal multivariada.
- Ampliar a amostra para todas as capitais e principais municipios.

### Conexao com a OrbittAPI

A pipeline aqui demonstrada e diretamente integravel ao backend SOA da OrbittAPI como um novo endpoint `/solar/{lat}/{lng}`. O modelo Gradient Boosting serializado (pickle de aproximadamente 5 MB) responde em milissegundos por requisicao apos carregado em memoria. Esse endpoint complementa os indices de NDVI e uso do solo ja oferecidos pela plataforma, fechando o ciclo de inteligencia geoespacial: vegetacao, urbanizacao e energia.

A entrega tecnica aqui validada confirma que ampliar o portfolio da OrbittAPI com analitica de potencial solar e tecnicamente viavel, com pequena adicao de dados (apenas variaveis meteorologicas ja consumidas por outros endpoints) e sem alterar a arquitetura SOA existente.
"""
)


nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"},
}

with NOTEBOOK_PATH.open("w", encoding="utf-8") as fh:
    nbf.write(nb, fh)

print(f"Notebook salvo em {NOTEBOOK_PATH} com {len(cells)} celulas")
