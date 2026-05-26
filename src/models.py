"""Treino e avaliacao dos tres modelos de regressao da irradiancia solar."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .preprocessing import TARGET


@dataclass
class ModelResult:
    name: str
    model: Any
    metrics_val: dict[str, float]
    metrics_test: dict[str, float]
    predictions_val: pd.Series
    predictions_test: pd.Series
    feature_importances: pd.Series | None = field(default=None)


def _metrics(y_true: np.ndarray | pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


def _fit_and_evaluate(
    name: str,
    model: Any,
    train: pd.DataFrame,
    val: pd.DataFrame,
    test: pd.DataFrame,
    feature_cols: list[str],
) -> ModelResult:
    x_train, y_train = train[feature_cols].to_numpy(dtype="float64"), train[TARGET].to_numpy(dtype="float64")
    x_val, y_val = val[feature_cols].to_numpy(dtype="float64"), val[TARGET].to_numpy(dtype="float64")
    x_test, y_test = test[feature_cols].to_numpy(dtype="float64"), test[TARGET].to_numpy(dtype="float64")

    model.fit(x_train, y_train)
    pred_val = model.predict(x_val)
    pred_test = model.predict(x_test)

    importances: pd.Series | None = None
    estimator = model.steps[-1][1] if isinstance(model, Pipeline) else model
    if hasattr(estimator, "feature_importances_"):
        importances = pd.Series(estimator.feature_importances_, index=feature_cols).sort_values(ascending=False)
    elif hasattr(estimator, "coef_"):
        importances = pd.Series(np.abs(estimator.coef_), index=feature_cols).sort_values(ascending=False)

    return ModelResult(
        name=name,
        model=model,
        metrics_val=_metrics(y_val, pred_val),
        metrics_test=_metrics(y_test, pred_test),
        predictions_val=pd.Series(pred_val, index=val.index, name=f"pred_{name}"),
        predictions_test=pd.Series(pred_test, index=test.index, name=f"pred_{name}"),
        feature_importances=importances,
    )


def train_linear(train, val, test, feature_cols) -> ModelResult:
    pipeline = Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())])
    return _fit_and_evaluate("Regressao Linear", pipeline, train, val, test, feature_cols)


def train_random_forest(train, val, test, feature_cols, random_state: int = 42) -> ModelResult:
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=18,
        min_samples_leaf=4,
        n_jobs=-1,
        random_state=random_state,
    )
    return _fit_and_evaluate("Random Forest", model, train, val, test, feature_cols)


def train_gradient_boosting(train, val, test, feature_cols, random_state: int = 42) -> ModelResult:
    model = GradientBoostingRegressor(
        n_estimators=400,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.85,
        random_state=random_state,
    )
    return _fit_and_evaluate("Gradient Boosting", model, train, val, test, feature_cols)


def train_all(train, val, test, feature_cols) -> list[ModelResult]:
    return [
        train_linear(train, val, test, feature_cols),
        train_random_forest(train, val, test, feature_cols),
        train_gradient_boosting(train, val, test, feature_cols),
    ]


def metrics_table(results: list[ModelResult]) -> pd.DataFrame:
    rows = []
    for r in results:
        rows.append({
            "Modelo": r.name,
            "RMSE_val": r.metrics_val["RMSE"],
            "MAE_val": r.metrics_val["MAE"],
            "R2_val": r.metrics_val["R2"],
            "RMSE_test": r.metrics_test["RMSE"],
            "MAE_test": r.metrics_test["MAE"],
            "R2_test": r.metrics_test["R2"],
        })
    return pd.DataFrame(rows).set_index("Modelo").round(4)


def naive_baseline(train: pd.DataFrame, eval_frame: pd.DataFrame) -> tuple[np.ndarray, dict[str, float]]:
    """Baseline ingenuo: media historica de irradiancia por cidade e mes (calculada no treino)."""
    monthly = train.assign(month=train["date"].dt.month).groupby(["city_slug", "month"])[TARGET].mean()
    monthly = monthly.rename("naive_pred")
    eval_with_month = eval_frame.assign(month=eval_frame["date"].dt.month)
    merged = eval_with_month.merge(monthly, on=["city_slug", "month"], how="left")
    return merged["naive_pred"].to_numpy(), _metrics(eval_frame[TARGET].to_numpy(), merged["naive_pred"].to_numpy())


def per_city_test_errors(result: ModelResult, test: pd.DataFrame) -> pd.DataFrame:
    """RMSE, MAE e R2 do modelo segmentados por cidade no conjunto de teste."""
    eval_frame = test.copy()
    eval_frame["pred"] = result.predictions_test.values
    rows = []
    for city_slug, group in eval_frame.groupby("city_slug"):
        rows.append({
            "city_slug": city_slug,
            "city": group["city"].iloc[0],
            "RMSE": float(np.sqrt(mean_squared_error(group[TARGET], group["pred"]))),
            "MAE": float(mean_absolute_error(group[TARGET], group["pred"])),
            "R2": float(r2_score(group[TARGET], group["pred"])),
        })
    return pd.DataFrame(rows).set_index("city_slug").round(4)
