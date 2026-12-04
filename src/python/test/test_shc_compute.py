import pytest

from src.python.shc_compute import Fuel, specific_heat_consumption


@pytest.mark.parametrize("mass, net_calorific_value", [(None, 6000), (10, None)])
def test_fuel_rejects_null(mass, net_calorific_value):
    with pytest.raises(TypeError):
        Fuel(mass=mass, net_calorific_value=net_calorific_value)


@pytest.mark.parametrize("mass, net_calorific_value", [(-1, 6000), (10, -1)])
def test_fuel_rejects_negative_values(mass, net_calorific_value):
    with pytest.raises(ValueError):
        Fuel(mass=mass, net_calorific_value=net_calorific_value)


def test_specific_heat_consumption_is_rounded_down():
    fuels = [
        Fuel(mass=10, net_calorific_value=6000),
        Fuel(mass=2.5, net_calorific_value=3230),
    ]

    assert specific_heat_consumption(fuels, raw_meal_mass=200, clinker_ratio=2) == 680


@pytest.mark.parametrize(
    "fuels, raw_meal_mass, clinker_ratio",
    [
        (None, 200, 2),
        ([Fuel(mass=10, net_calorific_value=6000)], None, 2),
        ([Fuel(mass=10, net_calorific_value=6000)], 200, None),
    ],
)
def test_specific_heat_consumption_rejects_null(fuels, raw_meal_mass, clinker_ratio):
    with pytest.raises(TypeError):
        specific_heat_consumption(fuels, raw_meal_mass, clinker_ratio)


@pytest.mark.parametrize("raw_meal_mass, clinker_ratio", [(-200, 2), (200, -2)])
def test_specific_heat_consumption_rejects_negative_values(
    raw_meal_mass, clinker_ratio
):
    fuels = [Fuel(mass=10, net_calorific_value=6000)]

    with pytest.raises(ValueError):
        specific_heat_consumption(fuels, raw_meal_mass, clinker_ratio)


@pytest.mark.parametrize("raw_meal_mass, clinker_ratio", [(0, 2), (200, 0)])
def test_specific_heat_consumption_divides_by_zero(raw_meal_mass, clinker_ratio):
    fuels = [Fuel(mass=10, net_calorific_value=6000)]

    with pytest.raises(ZeroDivisionError):
        specific_heat_consumption(fuels, raw_meal_mass, clinker_ratio)
