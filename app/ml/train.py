"""Запуск из корня проекта: python -m app.ml.train data.csv"""
import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

from app.ml.schemas import EXAMPLE, LAG_NAMES, ForecastInput
from app.ml.service import BUDAPEST, MODEL_PATH, Predictor, build_features

SPLIT = 88804


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    if not df.timestamp.diff().iloc[1:].eq(pd.Timedelta(minutes=15)).all():
        raise ValueError("Проверьте пропуски и дубликаты в сетке времени")
    # Как в ноутбуке, заполняем цены до перехода на местное время.
    slot = df.timestamp.dt.hour * 4 + df.timestamp.dt.minute // 15
    target = df["QH WAP"]
    median = target.groupby(slot).transform(
        lambda group: group.shift(1).rolling(7, min_periods=1).median()
    )
    df["target"] = target.fillna(median)
    local = df.timestamp.dt.tz_convert(BUDAPEST)
    df["month"] = local.dt.month
    df["day_of_week"] = local.dt.dayofweek
    df["day_of_month"] = local.dt.day
    df["hour"] = local.dt.hour
    for name in LAG_NAMES:
        df[name] = df.target.shift(int(name[4:]))
    df["wind_forecast_mwh"] = np.log1p(df.wind_forecast_mwh)
    df["nuclear_medium"] = df.nuclear_forecast_mwh.between(
        1400, 1900, inclusive="neither"
    ).astype(int)
    return df.iloc[672:].reset_index(drop=True)


def train(df: pd.DataFrame, output: Path = MODEL_PATH) -> None:
    data = prepare(df)
    if len(data) < SPLIT:
        raise ValueError("Нужно минимум 89476 строк исходной таблицы")
    columns = list(build_features(ForecastInput(**EXAMPLE)))
    sample = data.iloc[:SPLIT]
    model = make_pipeline(RobustScaler(), Ridge(alpha=1000))
    model.fit(sample[columns], sample.target)
    temp = output.with_suffix(".tmp")
    try:
        joblib.dump(model, temp)
        price = Predictor(temp).predict(ForecastInput(**EXAMPLE)).prediction
        if abs(price - 119.70022341192913) > 1e-6:
            raise ValueError(f"Контрольный прогноз {price} не совпал. Проверьте данные.")
        temp.replace(output)
        print(f"Создан {output}, контрольная цена {price}")
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    path = parser.parse_args().source
    train(pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path))
