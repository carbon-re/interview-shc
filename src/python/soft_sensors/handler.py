import os

import awswrangler as wr

from src.python.soft_sensors.shc import ShcSoftSensor


def handle(event, context):
    plant = event["plant"]
    if plant == "hello":
        return {"message": "Hello, world"}

    bucket = os.environ["BUCKET_NAME"]
    raw_data = wr.s3.read_csv(f"s3://{bucket}/{plant}.csv")

    sensor = ShcSoftSensor()
    return sensor.to_response(sensor.calculate(sensor.transform(raw_data)))
