import math
from pathlib import Path
from zoneinfo import ZoneInfo

import joblib
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

from app.ml.schemas import LAG_NAMES, ForecastInput, ForecastOutput

MODEL_PATH = Path(__file__).with_name("ridge.pkl")
MODEL_VERSION = "ridge-ch3-v1"
BUDAPEST = ZoneInfo("Europe/Budapest")


def build_features(payload: ForecastInput) -> dict[str, float]:
    local = payload.timestamp.astimezone(BUDAPEST)
    # Порядок соответствует индексам таблицы VIF в checkpoint3 (без const).
    return {
        "demand_forecast_mwh": payload.demand_forecast_mwh,
        "wind_forecast_mwh": math.log1p(payload.wind_forecast_mwh),
        "solar_forecast_mwh": payload.solar_forecast_mwh,
        "temperature_forecast_c": payload.temperature_forecast_c,
        "net_exchange_forecast_mwh": payload.net_exchange_forecast_mwh,
        "month": local.month,
        "day_of_week": local.weekday(),
        "day_of_month": local.day,
        "hour": local.hour,
        **{name: payload.lags[name] for name in LAG_NAMES},
        "nuclear_medium": float(1400 < payload.nuclear_forecast_mwh < 1900),
    }


class Predictor:
    def __init__(self, path: Path = MODEL_PATH):
        # Загружать только доверенный артефакт команды.
        pipeline = joblib.load(path)
        if not isinstance(pipeline, Pipeline) or len(pipeline.steps) != 2:
            raise ValueError("Ожидается Pipeline из двух шагов")
        if not isinstance(pipeline[0], RobustScaler) or not isinstance(pipeline[1], Ridge):
            raise ValueError("Ожидается RobustScaler и Ridge")
        if pipeline[1].alpha != 1000:
            raise ValueError("Неверный alpha для ridge-ch3-v1")
        self.columns = tuple(getattr(pipeline, "feature_names_in_", ()))
        if pipeline.n_features_in_ != 60:
            raise ValueError("Ожидается 60 признаков")
        self.pipeline = pipeline

    def predict(self, payload: ForecastInput) -> ForecastOutput:
        row = build_features(payload)
        if self.columns:
            if row.keys() != set(self.columns):
                raise ValueError(f"Расхождение признаков: {row.keys() ^ set(self.columns)}")
            frame = pd.DataFrame([row], columns=self.columns)
        else:
            # В checkpoint3 обучение проводилось на массиве без имён.
            frame = pd.DataFrame([row]).to_numpy()
        return ForecastOutput(
            timestamp=payload.timestamp,
            prediction=float(self.pipeline.predict(frame)[0]),
            model_version=MODEL_VERSION,
        )
