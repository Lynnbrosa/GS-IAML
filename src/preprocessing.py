"""Pre-processamento e feature engineering para o dataset consolidado da NASA POWER."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONSOLIDATED_CSV = PROJECT_ROOT / "data" / "processed" / "consolidated.csv"

TARGET = "ALLSKY_SFC_SW_DWN"

NUMERIC_COLUMNS = [
    "ALLSKY_SFC_SW_DWN",
    "CLRSKY_SFC_SW_DWN",
    "ALLSKY_KT",
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "RH2M",
    "WS2M",
    "PRECTOTCORR",
    "CLOUD_AMT",
]


def load_consolidated(path: Path = CONSOLIDATED_CSV) -> pd.DataFrame:
    """Carrega o CSV consolidado com tipos corretos e ordenado."""
    frame = pd.read_csv(path, parse_dates=["date"])
    frame = frame.sort_values(["city_slug", "date"]).reset_index(drop=True)
    return frame


def _season_southern(month: int) -> str:
    if month in (12, 1, 2):
        return "verao"
    if month in (3, 4, 5):
        return "outono"
    if month in (6, 7, 8):
        return "inverno"
    return "primavera"


def add_temporal_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Adiciona dia do ano (sin/cos), mes, estacao do hemisferio sul, ano, dia da semana."""
    out = frame.copy()
    doy = out["date"].dt.dayofyear
    out["doy"] = doy
    out["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    out["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    out["month"] = out["date"].dt.month
    out["year"] = out["date"].dt.year
    out["weekday"] = out["date"].dt.weekday
    out["season"] = out["month"].map(_season_southern)
    return out


def add_physical_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Adiciona amplitude termica diaria (T2M_MAX - T2M_MIN)."""
    out = frame.copy()
    out["thermal_amplitude"] = out["T2M_MAX"] - out["T2M_MIN"]
    return out


def add_rolling_features(frame: pd.DataFrame, window: int = 7) -> pd.DataFrame:
    """Media movel da irradiancia dos dias anteriores como feature de inercia atmosferica.

    O shift de 1 garante que o valor do dia atual nao entra no calculo, evitando vazamento.
    O rolling e feito dentro de cada cidade para nao misturar series temporais distintas.
    """
    out = frame.copy().sort_values(["city_slug", "date"]).reset_index(drop=True)

    def _previous_window_mean(series: pd.Series) -> pd.Series:
        return series.shift(1).rolling(window=window, min_periods=1).mean()

    out[f"target_roll{window}"] = out.groupby("city_slug")[TARGET].transform(_previous_window_mean)
    return out


def encode_cities_onehot(frame: pd.DataFrame) -> pd.DataFrame:
    """Codificacao one-hot das cidades. Usa prefixo 'cityoh_' para nao colidir com 'city_slug'."""
    dummies = pd.get_dummies(frame["city_slug"], prefix="cityoh", dtype="int8")
    return pd.concat([frame, dummies], axis=1)


def temporal_split(
    frame: pd.DataFrame,
    train_end: str = "2022-12-31",
    val_end: str = "2023-12-31",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Divide cronologicamente em treino, validacao e teste."""
    train_cutoff = pd.Timestamp(train_end)
    val_cutoff = pd.Timestamp(val_end)
    train = frame[frame["date"] <= train_cutoff].copy()
    val = frame[(frame["date"] > train_cutoff) & (frame["date"] <= val_cutoff)].copy()
    test = frame[frame["date"] > val_cutoff].copy()
    return train, val, test


def detect_outliers_iqr(series: pd.Series, k: float = 3.0) -> pd.Series:
    """Marca outliers fora de [Q1 - k*IQR, Q3 + k*IQR]. k=3 e conservador."""
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    lower, upper = q1 - k * iqr, q3 + k * iqr
    return (series < lower) | (series > upper)


def build_feature_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Pipeline completo: temporal + fisico + rolling + one-hot."""
    out = add_temporal_features(frame)
    out = add_physical_features(out)
    out = add_rolling_features(out, window=7)
    out = encode_cities_onehot(out)
    out = out.dropna(subset=[f"target_roll7"]).reset_index(drop=True)
    return out


def feature_columns(frame: pd.DataFrame, city_encoding: str = "onehot") -> list[str]:
    """Lista de colunas usadas como preditoras."""
    meteo = ["T2M", "T2M_MAX", "T2M_MIN", "RH2M", "WS2M", "PRECTOTCORR", "CLOUD_AMT"]
    temporal = ["doy_sin", "doy_cos", "month", "weekday"]
    physical = ["thermal_amplitude"]
    inertia = ["target_roll7"]
    base = meteo + temporal + physical + inertia
    if city_encoding == "onehot":
        city_cols = [col for col in frame.columns if col.startswith("cityoh_")]
        return base + city_cols
    if city_encoding == "coords":
        return base + ["latitude", "longitude"]
    return base
