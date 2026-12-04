import os

import awswrangler as wr
import pandas as pd

from src.python.shc_compute import specific_heat_consumption
from src.python.soft_sensors.models import Event, Reading, Response, read_readings

CLINKER_RATIO = 1.55


def plant_data(plant: str) -> pd.DataFrame:
    return wr.s3.read_csv(f"s3://{os.environ['BUCKET_NAME']}/{plant}.csv")


def shc_response(readings: list[Reading]) -> Response:
    return Response(
        {
            reading.timestamp: specific_heat_consumption(
                reading.fuels, reading.raw_meal_mass, CLINKER_RATIO
            )
            for reading in readings
        }
    )


def handle(event, context):
    if event.get("plant") == "hello":
        return {"message": "Hello, world"}
    plant = Event.model_validate(event).plant
    return shc_response(read_readings(plant_data(plant))).model_dump(mode="json")
