"""Cliente da API NASA POWER (daily point endpoint) com cache em disco.

Endpoint: https://power.larc.nasa.gov/api/temporal/daily/point

Uso direto:
    python -m src.nasa_power

Persiste JSON bruto em data/raw/<slug>.json e consolida em data/processed/consolidated.csv.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests

logger = logging.getLogger("nasa_power")

API_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
COMMUNITY = "RE"
PARAMETERS = [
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
START_DATE = "20140101"
END_DATE = "20241231"
MISSING_SENTINEL = -999.0
REQUEST_TIMEOUT = 60
MAX_RETRIES = 3
BACKOFF_BASE = 2.0

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CONSOLIDATED_CSV = PROCESSED_DIR / "consolidated.csv"


@dataclass(frozen=True)
class City:
    slug: str
    name: str
    state: str
    latitude: float
    longitude: float


CITIES: tuple[City, ...] = (
    City("manaus", "Manaus", "AM", -3.119, -60.022),
    City("recife", "Recife", "PE", -8.047, -34.877),
    City("petrolina", "Petrolina", "PE", -9.389, -40.503),
    City("salvador", "Salvador", "BA", -12.971, -38.501),
    City("brasilia", "Brasilia", "DF", -15.793, -47.882),
    City("cuiaba", "Cuiaba", "MT", -15.601, -56.097),
    City("belo-horizonte", "Belo Horizonte", "MG", -19.917, -43.934),
    City("sao-paulo", "Sao Paulo", "SP", -23.550, -46.633),
    City("florianopolis", "Florianopolis", "SC", -27.595, -48.548),
    City("porto-alegre", "Porto Alegre", "RS", -30.034, -51.217),
)


def fetch_city_data(city: City, use_cache: bool = True) -> dict:
    """Busca o JSON bruto da NASA POWER para uma cidade. Usa cache se disponivel."""
    cache_path = RAW_DIR / f"{city.slug}.json"
    if use_cache and cache_path.exists():
        with cache_path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    params = {
        "parameters": ",".join(PARAMETERS),
        "community": COMMUNITY,
        "longitude": city.longitude,
        "latitude": city.latitude,
        "start": START_DATE,
        "end": END_DATE,
        "format": "JSON",
    }

    last_exc: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info("Buscando %s (tentativa %d)", city.name, attempt)
            response = requests.get(API_URL, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            with cache_path.open("w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_exc = exc
            wait = BACKOFF_BASE ** attempt
            logger.warning("Falha em %s (tentativa %d): %s. Aguardando %.1fs", city.name, attempt, exc, wait)
            time.sleep(wait)

    raise RuntimeError(f"Falha ao buscar dados de {city.name}") from last_exc


def payload_to_frame(payload: dict, city: City) -> pd.DataFrame:
    """Converte o JSON da API em DataFrame longo (uma linha por dia)."""
    parameters = payload["properties"]["parameter"]
    frames = {}
    for name, series in parameters.items():
        frames[name] = pd.Series(series, dtype="float64", name=name)
    frame = pd.concat(frames.values(), axis=1)
    frame.index = pd.to_datetime(frame.index, format="%Y%m%d")
    frame.index.name = "date"
    frame = frame.reset_index()
    frame.insert(0, "city_slug", city.slug)
    frame.insert(1, "city", city.name)
    frame.insert(2, "state", city.state)
    frame.insert(3, "latitude", city.latitude)
    frame.insert(4, "longitude", city.longitude)
    frame = frame.replace(MISSING_SENTINEL, pd.NA)
    return frame


def build_consolidated(cities: Iterable[City] = CITIES, use_cache: bool = True) -> pd.DataFrame:
    """Busca todas as cidades e consolida em um unico DataFrame."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    frames: list[pd.DataFrame] = []
    for city in cities:
        payload = fetch_city_data(city, use_cache=use_cache)
        frames.append(payload_to_frame(payload, city))
    consolidated = pd.concat(frames, axis=0, ignore_index=True)
    consolidated = consolidated.sort_values(["city_slug", "date"]).reset_index(drop=True)
    consolidated.to_csv(CONSOLIDATED_CSV, index=False)
    logger.info("CSV consolidado salvo em %s (%d linhas)", CONSOLIDATED_CSV, len(consolidated))
    return consolidated


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    frame = build_consolidated()
    logger.info(
        "Cidades: %d | Linhas: %d | Periodo: %s a %s",
        frame["city_slug"].nunique(),
        len(frame),
        frame["date"].min().date(),
        frame["date"].max().date(),
    )


if __name__ == "__main__":
    main()
