# OrbittAPI IA/ML com NASA POWER

Componente analitico de Inteligencia Artificial e Machine Learning da Global Solution 2026.1 da FIAP (3ESPX). Esta entrega usa dados de tematica espacial da NASA POWER para investigar o potencial fotovoltaico no Brasil.

## Disciplina e tema

Disciplina: IA e Machine Learning.
Tema: dados de tematica espacial aplicados a um problema com valor analitico e de negocio.

## Pergunta de investigacao

> Como estimar a irradiancia solar diaria em uma localidade brasileira a partir de variaveis meteorologicas basicas (temperatura, umidade, vento, precipitacao, nuvens), e como o potencial fotovoltaico se distribui geograficamente no pais?

## Dataset

NASA POWER (Prediction Of Worldwide Energy Resources), endpoint REST publico em `https://power.larc.nasa.gov/api/temporal/daily/point`.

- Periodo: 1 de janeiro de 2014 a 31 de dezembro de 2024 (11 anos completos)
- Variaveis (10): ALLSKY_SFC_SW_DWN, CLRSKY_SFC_SW_DWN, ALLSKY_KT, T2M, T2M_MAX, T2M_MIN, RH2M, WS2M, PRECTOTCORR, CLOUD_AMT
- Cidades analisadas (10): Manaus, Recife, Petrolina, Salvador, Brasilia, Cuiaba, Belo Horizonte, Sao Paulo, Florianopolis, Porto Alegre
- Volume: 40.180 linhas (10 cidades x 4.018 dias), sem valores faltantes.

## Stack

| Biblioteca | Versao | Uso |
|---|---|---|
| Python | 3.11+ | Runtime |
| requests | 2.32.3 | Cliente HTTP da API NASA POWER |
| pandas | 2.2.3 | Manipulacao de dados |
| numpy | 2.1.3 | Computacao numerica |
| matplotlib | 3.9.2 | Visualizacoes estaticas |
| seaborn | 0.13.2 | Visualizacoes estatisticas |
| plotly | 5.24.1 | Mapas e graficos interativos |
| scikit-learn | 1.5.2 | Modelagem (Linear, RF, GB) |
| scipy | 1.14.1 | Suporte numerico |
| statsmodels | 0.14.4 | Decomposicao STL |
| jupyter | 1.1.1 | Notebook |
| nbconvert | 7.16.4 | Exportacao HTML |

## Como reproduzir

```bash
git clone <este-repo>
cd orbittapi-iaml
python -m venv venv
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
python -m src.nasa_power        # baixa os dados (ou usa cache em data/raw/)
jupyter notebook orbittapi-iaml.ipynb
```

Reproducao do PDF (sem pandoc):

```bash
python build_pdf.py
```

Reproducao do HTML estatico do notebook:

```bash
jupyter nbconvert --to html orbittapi-iaml.ipynb --output outputs/orbittapi-iaml.html
```

## Estrutura

```
orbittapi-iaml/
  README.md
  requirements.txt
  orbittapi-iaml.ipynb         notebook principal
  build_notebook.py            builder do notebook (programatico)
  build_pdf.py                 conversor markdown -> PDF
  relatorio.md                 fonte do relatorio
  relatorio.pdf                relatorio final, 20 paginas
  relatorio.html               HTML intermediario do relatorio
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

## Principais resultados

- O Gradient Boosting alcancou RMSE de 0,62 kWh/m2/dia e R2 de 0,85 no conjunto de teste (2024), mais que dobrando o desempenho do baseline ingenuo (R2 de 0,38).
- A cobertura de nuvens (CLOUD_AMT) eh a variavel mais importante, respondendo sozinha por aproximadamente 41% da capacidade preditiva do modelo.
- O ranking de potencial fotovoltaico anual eh liderado por Recife (2.201 kWh/m2/ano) e Petrolina (2.156), seguidos por Brasilia, Cuiaba e Salvador. A pior cidade da amostra (Florianopolis, 1.561) ainda supera a media solar da Alemanha.

## Tabela de modelos comparados

Split temporal: treino 2014-2022, validacao 2023, teste 2024. Sem aleatorizacao para evitar vazamento.

| Modelo | RMSE val | MAE val | R2 val | RMSE test | MAE test | R2 test |
|---|---:|---:|---:|---:|---:|---:|
| Regressao Linear | 0,758 | 0,587 | 0,777 | 0,803 | 0,621 | 0,749 |
| Random Forest | 0,580 | 0,423 | 0,869 | 0,631 | 0,456 | 0,845 |
| **Gradient Boosting** | **0,565** | **0,415** | **0,876** | **0,617** | **0,450** | **0,852** |
| Baseline naive (media mes x cidade) | - | - | - | 1,266 | 0,971 | 0,376 |

## Limitacoes reconhecidas

- Resolucao espacial nativa do NASA POWER (0,5 graus) impede capturar microclimas urbanos ou efeitos de relevo abrupto.
- O modelo nao usa variaveis de aerossol; episodios de queimada nao sao bem capturados.
- Janela de teste cobre apenas 2024; validacao mais robusta exigiria cross-validation temporal.
- Trata-se de now-cast condicional, nao forecasting. Para previsao futura seria necessario combinar com modelos numericos de previsao do tempo.
- Manaus tem o pior R2 por cidade (0,65) por causa da nebulosidade equatorial persistente.

## Solucao completa (Global Solution 2026.1)

Esta entrega de IA/ML faz parte de uma solucao mais ampla composta por cinco frentes:

| Frente | Repositorio |
|---|---|
| Backend SOA Java (DDD) | `<link-do-repo-soa>` |
| App Mobile React Native | `<link-do-repo-mobile>` |
| Playbook Cybersecurity | `<link-do-repo-cybersec>` |
| ArchiMate e Backlog | `<link-do-repo-qa>` |
| IA / Machine Learning | este repositorio |

Os links acima devem ser substituidos pelas URLs reais dos repositorios das outras frentes apos publicacao.

## Integrantes

- Giovanne Charelli Zaniboni Silva - RM 556223
- Leonardo Pasquini Baldaia - RM 557416
- Gustavo Oliveira de Moura - RM 555827
- Lynn Bueno Rosa - RM 551102
