import awswrangler as wr
import pandas as pd
import pytest
from pydantic import ValidationError

from src.python.soft_sensors import main


@pytest.fixture
def paths_read(monkeypatch):
    paths = []

    def read_csv(path):
        paths.append(path)
        return pd.DataFrame(
            {
                "timestamp": ["2023-01-01 00:00:00", "2023-01-01 01:00:00"],
                "s_ph_sil_tput": [160.0, 0.0],
                "f_k_coal_tput": [13.0, 13.0],
                "f_k_coal_ncv": [6000, 6000],
            }
        )

    monkeypatch.setenv("BUCKET_NAME", "plant-data")
    monkeypatch.setattr(wr.s3, "read_csv", read_csv)
    return paths


def test_handle_returns_the_shc_for_each_timestamp(paths_read):
    assert main.handle({"plant": "abc"}, None) == {"2023-01-01 00:00:00": 755}


def test_handle_skips_hours_with_no_raw_meal(paths_read):
    assert "2023-01-01 01:00:00" not in main.handle({"plant": "abc"}, None)


def test_handle_reads_the_plant_csv_from_the_bucket(paths_read):
    main.handle({"plant": "abc"}, None)

    assert paths_read == ["s3://plant-data/abc.csv"]


@pytest.mark.parametrize("event", [{}, {"plant": "abcd"}, {"plant": "../"}])
def test_handle_rejects_invalid_events_without_reading_s3(paths_read, event):
    with pytest.raises(ValidationError):
        main.handle(event, None)

    assert paths_read == []


def test_handle_says_hello(paths_read):
    assert main.handle({"plant": "hello"}, None) == {"message": "Hello, world"}
