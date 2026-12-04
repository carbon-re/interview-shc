from datetime import datetime
from typing import Annotated, Any

import pandas as pd
from pydantic import (
    BaseModel,
    Field,
    NonNegativeInt,
    PlainSerializer,
    PositiveFloat,
    RootModel,
)

from src.python.shc_compute import Fuel

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
RAW_MEAL_COLUMN = "s_ph_sil_tput"


def format_timestamp(timestamp: datetime) -> str:
    return timestamp.strftime(TIMESTAMP_FORMAT)


Timestamp = Annotated[datetime, PlainSerializer(format_timestamp)]


class Event(BaseModel):
    plant: str = Field(max_length=3, pattern=r"^[A-Za-z0-9]+$")


class Response(RootModel[dict[Timestamp, NonNegativeInt]]):
    pass


class Reading(BaseModel):
    timestamp: datetime
    raw_meal_mass: PositiveFloat
    fuels: list[Fuel]


def fuel_columns(fuel: str) -> tuple[str, str]:
    return f"f_k_{fuel}_tput", f"f_k_{fuel}_ncv"


def fuel_names(columns: list[str]) -> list[str]:
    fuels = [
        column.removeprefix("f_k_").removesuffix("_tput")
        for column in columns
        if column.startswith("f_k_") and column.endswith("_tput")
    ]
    if not fuels:
        raise ValueError(f"No fuel columns in {columns}")
    expected = {"timestamp", RAW_MEAL_COLUMN}.union(*map(fuel_columns, fuels))
    missing = expected - set(columns)
    unexpected = set(columns) - expected
    if missing or unexpected:
        raise ValueError(
            f"Missing columns {sorted(missing)}, unexpected columns {sorted(unexpected)}"
        )
    return fuels


def reading_fields(row: dict[Any, Any], fuels: list[str]) -> dict[str, Any]:
    return {
        "timestamp": row["timestamp"],
        "raw_meal_mass": row[RAW_MEAL_COLUMN],
        "fuels": [
            {"mass": row[mass_column], "net_calorific_value": row[ncv_column]}
            for mass_column, ncv_column in map(fuel_columns, fuels)
        ],
    }


def read_readings(raw_data: pd.DataFrame) -> list[Reading]:
    fuels = fuel_names([str(column) for column in raw_data.columns])
    filled = raw_data.assign(
        **{
            fuel_columns(fuel)[1]: raw_data[fuel_columns(fuel)[1]].ffill()
            for fuel in fuels
        }
    )
    rows = filled.astype(object).where(filled.notna(), None).to_dict("records")
    readings = []
    for row in rows:
        try:
            readings.append(Reading.model_validate(reading_fields(row, fuels)))
        except ValueError:
            continue
    return readings
