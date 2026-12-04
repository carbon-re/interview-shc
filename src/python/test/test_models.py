import io
from datetime import datetime

import pandas as pd
import pytest
from pydantic import ValidationError

from src.python.shc_compute import Fuel
from src.python.soft_sensors.models import Event, Reading, Response, read_readings

COAL_HEADER = "timestamp,s_ph_sil_tput,f_k_coal_tput,f_k_coal_ncv"
FIRST_ROW = "2023-01-01 00:00:00,160,13,6000"


def readings_from_csv(*lines: str) -> list[Reading]:
    return read_readings(pd.read_csv(io.StringIO("\n".join(lines))))


def timestamps(readings: list[Reading]) -> list[datetime]:
    return [reading.timestamp for reading in readings]


@pytest.mark.parametrize("plant", ["abc", "AB1", "123", "a"])
def test_event_accepts_letters_and_numbers(plant):
    assert Event.model_validate({"plant": plant}).plant == plant


@pytest.mark.parametrize(
    "event, error_type",
    [
        ({}, "missing"),
        ({"plant": None}, "string_type"),
        ({"plant": 123}, "string_type"),
        ({"plant": ""}, "string_pattern_mismatch"),
        ({"plant": "abcd"}, "string_too_long"),
        ({"plant": "a-c"}, "string_pattern_mismatch"),
        ({"plant": "a_c"}, "string_pattern_mismatch"),
        ({"plant": "../"}, "string_pattern_mismatch"),
        ({"plant": "ab "}, "string_pattern_mismatch"),
        ({"plant": "ab\n"}, "string_pattern_mismatch"),
        ({"plant": "é"}, "string_pattern_mismatch"),
    ],
)
def test_event_rejects_invalid_plant(event, error_type):
    with pytest.raises(ValidationError) as error:
        Event.model_validate(event)

    assert error.value.errors()[0]["type"] == error_type


def test_response_parses_timestamps():
    response = Response.model_validate({"2023-03-01 17:00:00": 812})

    assert response.root == {datetime(2023, 3, 1, 17): 812}


def test_response_keeps_the_output_format():
    output = {
        "2023-03-01 17:00:00": 812,
        "2023-03-01 18:00:00": 801,
        "2023-03-01 19:00:00": 780,
    }

    assert Response.model_validate(output).model_dump(mode="json") == output


def test_response_accepts_no_timestamps():
    assert Response.model_validate({}).root == {}


@pytest.mark.parametrize(
    "output",
    [
        None,
        {"not a timestamp": 812},
        {"2023-13-01 17:00:00": 812},
        {"2023-03-01 17:00:00": None},
        {"2023-03-01 17:00:00": -1},
        {"2023-03-01 17:00:00": 812.5},
        {"2023-03-01 17:00:00": "high"},
    ],
)
def test_response_rejects_invalid_output(output):
    with pytest.raises(ValidationError):
        Response.model_validate(output)


def test_read_readings_reads_each_row():
    assert readings_from_csv(COAL_HEADER, FIRST_ROW) == [
        Reading(
            timestamp=datetime(2023, 1, 1),
            raw_meal_mass=160,
            fuels=[Fuel(mass=13, net_calorific_value=6000)],
        )
    ]


def test_read_readings_reads_every_fuel():
    readings = readings_from_csv(
        "timestamp,s_ph_sil_tput,f_k_rdf_tput,f_k_rdf_ncv,f_k_coal_tput,f_k_coal_ncv",
        "2023-01-01 00:00:00,155,10,5400,4,5500",
    )

    assert readings[0].fuels == [
        Fuel(mass=10, net_calorific_value=5400),
        Fuel(mass=4, net_calorific_value=5500),
    ]


def test_read_readings_reads_a_csv_with_no_rows():
    assert readings_from_csv(COAL_HEADER) == []


@pytest.mark.parametrize(
    "header",
    [
        "s_ph_sil_tput,f_k_coal_tput,f_k_coal_ncv",
        "timestamp,f_k_coal_tput,f_k_coal_ncv",
        "timestamp,s_ph_sil_tput,f_k_coal_tput",
        "timestamp,s_ph_sil_tput,f_k_coal_ncv",
        "timestamp,s_ph_sil_tput",
        "timestamp,s_ph_sil_tput,f_k_coal_tpt,f_k_coal_ncv",
        "Timestamp,s_ph_sil_tput,f_k_coal_tput,f_k_coal_ncv",
        "timestamp,s_ph_sil_tput,f_k_coal_tput,f_k_coal_ncv,plant",
        "timestamp,s_ph_sil_tput,f_k_coal_tput,f_k_coal_ncv,f_k_coal_tput",
    ],
)
def test_read_readings_rejects_invalid_columns(header):
    with pytest.raises(ValueError, match="columns"):
        readings_from_csv(header, FIRST_ROW)


@pytest.mark.parametrize(
    "row",
    [
        ",160,13,6000",
        "2023-01-01 01:00:00,,13,6000",
        "2023-01-01 01:00:00,160,,6000",
        "2023-01-01 01:00:00,160",
    ],
)
def test_read_readings_drops_rows_with_missing_values(row):
    readings = readings_from_csv(COAL_HEADER, FIRST_ROW, row)

    assert timestamps(readings) == [datetime(2023, 1, 1)]


@pytest.mark.parametrize("null", ["null", "NULL", "None", "NaN", "N/A"])
def test_read_readings_drops_rows_with_null_values(null):
    readings = readings_from_csv(
        COAL_HEADER,
        FIRST_ROW,
        f"2023-01-01 01:00:00,{null},13,6000",
        f"2023-01-01 02:00:00,160,{null},6000",
    )

    assert timestamps(readings) == [datetime(2023, 1, 1)]


@pytest.mark.parametrize(
    "row",
    [
        "not a timestamp,160,13,6000",
        "2023-01-01 01:00:00,heavy,13,6000",
        "2023-01-01 01:00:00,160,lots,6000",
        "2023-01-01 01:00:00,160,13,hot",
        "2023-01-01 01:00:00,-160,13,6000",
        "2023-01-01 01:00:00,0,13,6000",
        "2023-01-01 01:00:00,160,-13,6000",
        "2023-01-01 01:00:00,160,13,-6000",
    ],
)
def test_read_readings_drops_rows_with_invalid_values(row):
    readings = readings_from_csv(COAL_HEADER, FIRST_ROW, row)

    assert timestamps(readings) == [datetime(2023, 1, 1)]


def test_read_readings_carries_the_last_ncv_forward():
    readings = readings_from_csv(
        COAL_HEADER,
        "2023-01-01 00:00:00,160,13,5500",
        "2023-01-01 01:00:00,158,14,",
        "2023-01-01 02:00:00,165,14,null",
        "2023-01-01 03:00:00,157,13,6000",
        "2023-01-01 04:00:00,165,15,",
    )

    assert [reading.fuels[0].net_calorific_value for reading in readings] == [
        5500,
        5500,
        5500,
        6000,
        6000,
    ]


def test_read_readings_drops_rows_before_the_first_ncv():
    readings = readings_from_csv(
        COAL_HEADER,
        "2023-01-01 00:00:00,160,13,",
        "2023-01-01 01:00:00,158,14,5500",
    )

    assert timestamps(readings) == [datetime(2023, 1, 1, 1)]


def test_read_readings_carries_ncv_through_the_bcd_data(test_data):
    readings = read_readings(test_data("bcd.csv"))

    assert len(readings) == 18
    assert {reading.fuels[0].net_calorific_value for reading in readings} == {5500}
