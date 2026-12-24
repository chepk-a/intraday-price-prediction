import math
import sys
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock

import joblib
import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.ml.schemas import EXAMPLE, ForecastInput
from app.ml.service import MODEL_PATH, Predictor, build_features
from app.ml.train import prepare
from app.auth.security import create_access_token

@pytest.fixture
def api(monkeypatch):
    # Изолируем только этот экземпляр роутера от модуля БД команды.
    db = Mock(spec=Session)
    repository = ModuleType("app.db.repository")
    repository.save_prediction = Mock()
    session = ModuleType("app.db.session")
    session.get_db = lambda: db
    path = Path(__file__).resolve().parents[1] / "app/api/predictions.py"
    spec = spec_from_file_location("test_predictions_router", path)
    module = module_from_spec(spec)
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, "app.db.repository", repository)
        patch.setitem(sys.modules, "app.db.session", session)
        spec.loader.exec_module(module)
    app = FastAPI()
    app.include_router(module.router)
    with TestClient(app) as client:
        token = create_access_token(user_id=1, is_admin=False)
        client.headers.update({"Authorization": f"Bearer {token}"})
        yield client, db, repository.save_prediction


@pytest.fixture(params=[True, False])
def predictor(tmp_path, request):
    row = build_features(ForecastInput(**EXAMPLE))
    frame = pd.DataFrame([row, {k: v + 1 for k, v in row.items()}])
    data = frame.iloc[:, ::-1] if request.param else frame.to_numpy()
    pipeline = make_pipeline(RobustScaler(), Ridge(alpha=1000)).fit(data, [10, 20])
    path = tmp_path / "test.pkl"
    joblib.dump(pipeline, path)
    model = Predictor(path)
    assert model.predict(ForecastInput(**EXAMPLE)).prediction == pytest.approx(
        pipeline.predict(data[:1])[0]
    )
    return model


def test_info(api):
    client, _, _ = api
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json()["interval_minutes"] == 15
    assert response.json()["model_version"] == "ridge-ch3-v1"
    assert client.get("/openapi.json").status_code == 200


@pytest.mark.parametrize("change", [
    {"timestamp": "2025-07-21T00:00:00"},
    {"timestamp": "2025-07-21T00:10:00Z"},
    {"wind_forecast_mwh": -1},
    {"demand_forecast_mwh": True},
    {"unexpected": 1},
    {"lags": {k: v for k, v in EXAMPLE["lags"].items() if k != "lag_96"}},
    {"lags": {**EXAMPLE["lags"], "lag_1": 10}},
    {"lags": {**EXAMPLE["lags"], "lag_96": "NaN"}},
])
def test_invalid(api, change):
    client, db, save = api
    response = client.post("/forward", json=EXAMPLE | change)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    save.assert_not_called()
    db.commit.assert_not_called()


def test_forward(api, predictor):
    client, db, save = api
    client.app.state.predictor = predictor
    payload = ForecastInput(**EXAMPLE)
    result = predictor.predict(payload)
    response = client.post("/forward", json=EXAMPLE)
    assert response.status_code == 200
    assert response.json() == result.model_dump(mode="json")
    save.assert_called_once_with(db, payload, result)
    db.commit.assert_called_once_with()
    db.rollback.assert_not_called()


@pytest.mark.parametrize("stage", ["save", "commit"])
def test_rollback(api, predictor, stage):
    client, db, save = api
    client.app.state.predictor = predictor
    failing = save if stage == "save" else db.commit
    failing.side_effect = SQLAlchemyError("failure")
    assert client.post("/forward", json=EXAMPLE).status_code == 503
    db.rollback.assert_called_once_with()
    if stage == "save":
        db.commit.assert_not_called()


def test_unavailable(api):
    client, db, save = api
    assert client.post("/forward", json=EXAMPLE).status_code == 503
    save.assert_not_called()
    db.commit.assert_not_called()


@pytest.mark.parametrize("power, expected", [(1400, 0), (1500, 1), (1900, 0)])
def test_features(power, expected):
    data = deepcopy(EXAMPLE)
    data["nuclear_forecast_mwh"] = power
    data["lags"] = dict(reversed(data["lags"].items()))
    row = build_features(ForecastInput(**data))
    assert len(row) == 60
    assert list(row.values())[:9] == pytest.approx(
        [3883.6, math.log1p(36.6), 0, 20.51, -1114.7, 7, 0, 21, 2]
    )
    assert list(row.values())[9:59] == list(EXAMPLE["lags"].values())
    assert list(row.values())[-1] == expected


def test_training_matches_inference():
    raw = pd.DataFrame([EXAMPLE] * 673).drop(columns="lags")
    raw["timestamp"] = pd.date_range(end=EXAMPLE["timestamp"], periods=673, freq="15min")
    raw["QH WAP"] = 0.0
    for name, value in EXAMPLE["lags"].items():
        raw.loc[672 - int(name[4:]), "QH WAP"] = value
    row = build_features(ForecastInput(**EXAMPLE))
    assert prepare(raw).iloc[0][list(row)].to_dict() == pytest.approx(row)


def test_reference_price(api):
    client, db, save = api
    client.app.state.predictor = Predictor(MODEL_PATH)
    response = client.post("/forward", json=EXAMPLE)
    assert response.status_code == 200
    assert response.json()["timestamp"] == EXAMPLE["timestamp"]
    assert response.json()["model_version"] == "ridge-ch3-v1"
    save.assert_called_once()
    db.commit.assert_called_once_with()
    assert response.json()["prediction"] == pytest.approx(119.70022341192913, abs=1e-6, rel=0)
