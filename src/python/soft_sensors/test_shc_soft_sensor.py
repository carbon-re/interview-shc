#!/usr/bin/env python3

import typing

import pandas as pd
import pytest

from src.python.soft_sensors import SoftSensor
from src.python.soft_sensors.shc import ShcSoftSensor


def test_shc():
    data = {
        "timestamp": ["2023-01-01 00:00:00"],
        "s_ph_sil_tput": [160.0],
        "f_k_coal_tput": [12.9],
        "f_k_coal_ncv": [6000],
    }

    df = pd.DataFrame(data)

    sensor = ShcSoftSensor()
    transformed = sensor.transform(df)
    result = sensor.calculate(transformed)

    expected_shape = (1, 4)
    expected_schema = {
        "mass_clinker": "float64",
        "coal_weight": "float64",
        "sil_weight": "float64",
        "coal_ncv": "float64",
    }

    assert transformed.shape == expected_shape
    assert transformed.dtypes.astype(str).to_dict() == expected_schema
    assert result["shc"].iloc[0] == pytest.approx(749.8125)
    assert sensor.to_response(result) == {"2023-01-01 00:00:00": 749}

def test_calculate():
    data = {
        "mass_clinker": [50.0],
        "coal_weight": [30.0],
        "sil_weight": [40.0],
        "coal_ncv": [30.0],
    }

    result = ShcSoftSensor().calculate(pd.DataFrame(data))

    assert result["heat"][0] == 900
    # shc = heat / mass of clinker
    assert result["shc"][0] == 18

    

def test_shc_from_file(test_data):
    df = test_data("abc.csv")
    print(df)
    assert not df.empty 


if typing.TYPE_CHECKING:
    x: SoftSensor = ShcSoftSensor()

