"""Helpers de visualizacao para o notebook de IA/ML.

Todas as figuras seguem padrao visual unificado: paleta viridis/cividis, eixos rotulados em PT-BR,
sem decoracao excessiva. Funcoes retornam Path do arquivo salvo.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MaxNLocator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"
MAP_DIR = PROJECT_ROOT / "outputs" / "maps"

PALETTE = "viridis"
DPI = 130
FIGSIZE_WIDE = (11, 5)
FIGSIZE_SQUARE = (8, 6)

sns.set_theme(style="whitegrid", context="notebook")


def _ensure_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _save(fig, path: Path) -> Path:
    _ensure_dir(path)
    fig.tight_layout()
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_irradiance_distribution(frame: pd.DataFrame, path: Path | None = None) -> Path:
    """Boxplot da irradiancia diaria por cidade, ordenado pela mediana."""
    path = path or FIG_DIR / "01-distribuicao-irradiancia-por-cidade.png"
    fig, ax = plt.subplots(figsize=FIGSIZE_WIDE)
    order = frame.groupby("city")["ALLSKY_SFC_SW_DWN"].median().sort_values(ascending=False).index.tolist()
    sns.boxplot(data=frame, x="city", y="ALLSKY_SFC_SW_DWN", order=order, palette=PALETTE, ax=ax)
    ax.set_xlabel("Cidade")
    ax.set_ylabel("Irradiancia solar diaria (kWh/m2)")
    ax.set_title("Distribuicao da irradiancia solar de superficie por cidade (2014-2024)")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    return _save(fig, path)


def plot_time_series(frame: pd.DataFrame, path: Path | None = None) -> Path:
    """Serie temporal mensal (media) da irradiancia por cidade ao longo dos 11 anos."""
    path = path or FIG_DIR / "02-serie-temporal-irradiancia.png"
    monthly = (
        frame.assign(month=frame["date"].values.astype("datetime64[M]"))
        .groupby(["city", "month"])["ALLSKY_SFC_SW_DWN"]
        .mean()
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(13, 6))
    palette = sns.color_palette(PALETTE, n_colors=monthly["city"].nunique())
    for color, (city, group) in zip(palette, monthly.groupby("city")):
        ax.plot(group["month"], group["ALLSKY_SFC_SW_DWN"], label=city, color=color, linewidth=1.1)
    ax.set_xlabel("Mes")
    ax.set_ylabel("Irradiancia media mensal (kWh/m2/dia)")
    ax.set_title("Evolucao mensal da irradiancia por cidade (2014-2024)")
    ax.legend(ncol=2, fontsize=8, loc="lower left")
    return _save(fig, path)


def plot_monthly_heatmap(frame: pd.DataFrame, path: Path | None = None) -> Path:
    """Heatmap mes x cidade com a media climatologica da irradiancia."""
    path = path or FIG_DIR / "03-sazonalidade-mensal.png"
    grid = (
        frame.assign(month=frame["date"].dt.month)
        .groupby(["city", "month"])["ALLSKY_SFC_SW_DWN"]
        .mean()
        .unstack("month")
    )
    grid = grid.loc[grid.mean(axis=1).sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.heatmap(grid, annot=True, fmt=".1f", cmap="cividis", ax=ax, cbar_kws={"label": "kWh/m2/dia"})
    ax.set_xlabel("Mes")
    ax.set_ylabel("Cidade")
    ax.set_title("Sazonalidade da irradiancia: media climatologica por mes (2014-2024)")
    return _save(fig, path)


def plot_correlation(frame: pd.DataFrame, columns: list[str], path: Path | None = None) -> Path:
    """Heatmap de correlacoes de Pearson entre as variaveis numericas."""
    path = path or FIG_DIR / "04-correlacao-variaveis.png"
    corr = frame[columns].corr()
    fig, ax = plt.subplots(figsize=(9, 7))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax)
    ax.set_title("Correlacao de Pearson entre variaveis (alvo + preditoras)")
    return _save(fig, path)


def plot_stl_decomposition(series: pd.Series, period: int = 365, path: Path | None = None, city: str = "") -> Path:
    """Decomposicao STL (tendencia, sazonalidade, residuo) para uma serie diaria."""
    from statsmodels.tsa.seasonal import STL

    path = path or FIG_DIR / "05-decomposicao-stl-exemplo.png"
    stl = STL(series, period=period, robust=True).fit()
    fig, axes = plt.subplots(4, 1, figsize=(12, 9), sharex=True)
    axes[0].plot(series.index, series.values, color="#1f4068", linewidth=0.7)
    axes[0].set_ylabel("Observado")
    axes[1].plot(stl.trend.index, stl.trend.values, color="#e94560", linewidth=1.2)
    axes[1].set_ylabel("Tendencia")
    axes[2].plot(stl.seasonal.index, stl.seasonal.values, color="#16213e", linewidth=0.5)
    axes[2].set_ylabel("Sazonal")
    axes[3].plot(stl.resid.index, stl.resid.values, color="#0f3460", linewidth=0.5)
    axes[3].set_ylabel("Residuo")
    axes[3].set_xlabel("Data")
    title = f"Decomposicao STL da irradiancia diaria{f' ({city})' if city else ''}"
    fig.suptitle(title, y=1.0)
    return _save(fig, path)


def plot_predicted_vs_observed(y_true: pd.Series, y_pred: pd.Series, cities: pd.Series, path: Path | None = None) -> Path:
    """Scatter de previsto vs observado, colorido por cidade, com reta y=x."""
    path = path or FIG_DIR / "06-predito-vs-observado.png"
    fig, ax = plt.subplots(figsize=FIGSIZE_SQUARE)
    unique_cities = sorted(cities.unique())
    palette = sns.color_palette(PALETTE, n_colors=len(unique_cities))
    for color, city in zip(palette, unique_cities):
        mask = cities == city
        ax.scatter(y_true[mask], y_pred[mask], s=4, alpha=0.35, color=color, label=city)
    lo = float(min(y_true.min(), y_pred.min()))
    hi = float(max(y_true.max(), y_pred.max()))
    ax.plot([lo, hi], [lo, hi], color="black", linestyle="--", linewidth=1, label="y = x")
    ax.set_xlabel("Irradiancia observada (kWh/m2/dia)")
    ax.set_ylabel("Irradiancia prevista (kWh/m2/dia)")
    ax.set_title("Previsto vs observado no conjunto de teste (2024)")
    ax.legend(ncol=2, fontsize=7, loc="upper left")
    return _save(fig, path)


def plot_feature_importance(importances: pd.Series, path: Path | None = None, top: int = 15) -> Path:
    """Barras horizontais das principais importancias de variavel."""
    path = path or FIG_DIR / "07-feature-importance.png"
    head = importances.head(top).sort_values()
    fig, ax = plt.subplots(figsize=FIGSIZE_WIDE)
    ax.barh(head.index, head.values, color=sns.color_palette(PALETTE, n_colors=len(head)))
    ax.set_xlabel("Importancia")
    ax.set_title(f"Importancia das variaveis (top {top}) - Gradient Boosting")
    return _save(fig, path)


def plot_residuals_per_city(y_true: pd.Series, y_pred: pd.Series, cities: pd.Series, path: Path | None = None) -> Path:
    """Boxplot dos residuos (predito - observado) por cidade."""
    path = path or FIG_DIR / "08-residuos-por-cidade.png"
    residuals = pd.DataFrame({"city": cities.values, "residual": (y_pred - y_true).values})
    order = residuals.groupby("city")["residual"].median().sort_values().index.tolist()
    fig, ax = plt.subplots(figsize=FIGSIZE_WIDE)
    sns.boxplot(data=residuals, x="city", y="residual", order=order, palette=PALETTE, ax=ax)
    ax.axhline(0, color="black", linewidth=1, linestyle="--")
    ax.set_xlabel("Cidade")
    ax.set_ylabel("Residuo (previsto - observado) [kWh/m2/dia]")
    ax.set_title("Residuos do Gradient Boosting por cidade (teste 2024)")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    return _save(fig, path)


def plot_solar_ranking(potential: pd.DataFrame, path: Path | None = None) -> Path:
    """Barras horizontais do potencial fotovoltaico anual por cidade."""
    path = path or FIG_DIR / "09-ranking-potencial-solar.png"
    ranked = potential.sort_values("kwh_per_m2_year", ascending=True)
    fig, ax = plt.subplots(figsize=FIGSIZE_WIDE)
    bars = ax.barh(ranked["city"], ranked["kwh_per_m2_year"], color=sns.color_palette(PALETTE, n_colors=len(ranked)))
    ax.set_xlabel("Potencial anual (kWh/m2/ano)")
    ax.set_title("Ranking do potencial fotovoltaico anual medio (2014-2024)")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    for bar, value in zip(bars, ranked["kwh_per_m2_year"]):
        ax.text(value + 8, bar.get_y() + bar.get_height() / 2, f"{value:.0f}", va="center", fontsize=9)
    return _save(fig, path)


def plot_interactive_map(potential: pd.DataFrame, path: Path | None = None) -> Path:
    """Mapa interativo Plotly Mapbox com pinos coloridos por potencial e tamanho por estabilidade."""
    import plotly.express as px

    path = path or MAP_DIR / "10-mapa-interativo.html"
    _ensure_dir(path)
    fig = px.scatter_mapbox(
        potential,
        lat="latitude",
        lon="longitude",
        color="kwh_per_m2_year",
        size="stability_score",
        hover_name="city",
        hover_data={
            "kwh_per_m2_year": ":.0f",
            "cv_annual": ":.3f",
            "stability_score": ":.2f",
            "latitude": False,
            "longitude": False,
        },
        color_continuous_scale="Viridis",
        size_max=28,
        zoom=3.2,
        center={"lat": -14.0, "lon": -51.0},
        title="Potencial fotovoltaico anual medio e estabilidade interanual (2014-2024)",
    )
    fig.update_layout(mapbox_style="open-street-map", margin={"r": 10, "t": 60, "l": 10, "b": 10})
    fig.write_html(path, include_plotlyjs="cdn")
    return path
