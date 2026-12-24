from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, FiniteFloat, field_validator

LAG_NAMES = tuple(
    f"lag_{i}" for i in (
        *range(96, 105), 124, 144, 164, *range(184, 201),
        220, 240, 260, *range(280, 297), 672,
    )
)
Number = Annotated[FiniteFloat, Field(strict=True)]

EXAMPLE = {
  "timestamp": "2025-07-21T00:00:00Z",
  "demand_forecast_mwh": 3883.6,
  "wind_forecast_mwh": 36.6,
  "solar_forecast_mwh": 0.0,
  "nuclear_forecast_mwh": 1920.0,
  "temperature_forecast_c": 20.51,
  "net_exchange_forecast_mwh": -1114.7,
  "lags": {
    "lag_96": 103.09, "lag_97": 96.7, "lag_98": 105.31, "lag_99": 117.99,
    "lag_100": 130.24, "lag_101": 96.64, "lag_102": 109.9, "lag_103": 130.56,
    "lag_104": 145.34, "lag_124": 103.29, "lag_144": -13.91, "lag_164": 89.25,
    "lag_184": 110.82, "lag_185": 114.52, "lag_186": 116.96, "lag_187": 120.87,
    "lag_188": 129.9, "lag_189": 99.97, "lag_190": 108.08, "lag_191": 117.29,
    "lag_192": 128.68, "lag_193": 99.56, "lag_194": 106.46, "lag_195": 120.23,
    "lag_196": 165.32, "lag_197": 95.33, "lag_198": 114.76, "lag_199": 145.01,
    "lag_200": 260.9, "lag_220": 101.12, "lag_240": 61.84, "lag_260": 105.79,
    "lag_280": 93.25, "lag_281": 98.02, "lag_282": 97.2, "lag_283": 96.12,
    "lag_284": 99.2, "lag_285": 94.47, "lag_286": 95.58, "lag_287": 95.96,
    "lag_288": 101.07, "lag_289": 96.99, "lag_290": 98.77, "lag_291": 97.62,
    "lag_292": 118.58, "lag_293": 84.24, "lag_294": 91.19, "lag_295": 102.09,
    "lag_296": 153.57, "lag_672": 108.64
  }
}


class ForecastInput(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EXAMPLE]})

    timestamp: AwareDatetime = Field(description="Начало четверти часа с часовым поясом")
    demand_forecast_mwh: Number
    wind_forecast_mwh: Number = Field(ge=0)
    solar_forecast_mwh: Number
    nuclear_forecast_mwh: Number
    temperature_forecast_c: Number
    net_exchange_forecast_mwh: Number
    lags: dict[str, Number] = Field(
        description="50 фактических цен. lag_N — цена N четвертей часа назад.",
        min_length=50, max_length=50,
    )

    @field_validator("timestamp")
    @classmethod
    def check_interval(cls, value: AwareDatetime) -> AwareDatetime:
        if value.minute % 15 or value.second or value.microsecond:
            raise ValueError("Ожидается начало 15-минутного интервала")
        return value

    @field_validator("lags")
    @classmethod
    def check_lags(cls, values: dict[str, float]) -> dict[str, float]:
        missing = set(LAG_NAMES) - values.keys()
        if missing:
            raise ValueError("Отсутствуют лаги " + ", ".join(sorted(missing)))
        return values


class ForecastOutput(BaseModel):
    timestamp: AwareDatetime
    prediction: FiniteFloat
    model_version: str


class ServiceInfo(BaseModel):
    description: str
    model: str
    model_version: str
    interval_minutes: int


class ServiceError(BaseModel):
    detail: str
