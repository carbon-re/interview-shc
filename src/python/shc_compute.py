import math
from dataclasses import dataclass


def ensure_not_negative(name: str, value: float) -> None:
    if value < 0:
        raise ValueError(f"{name} must not be negative, got {value}")


@dataclass(frozen=True)
class Fuel:
    mass: float
    net_calorific_value: float

    def __post_init__(self) -> None:
        ensure_not_negative("mass", self.mass)
        ensure_not_negative("net_calorific_value", self.net_calorific_value)


def heat(fuels: list[Fuel]) -> float:
    return sum(fuel.mass * fuel.net_calorific_value for fuel in fuels)


def clinker_mass(raw_meal_mass: float, clinker_ratio: float) -> float:
    ensure_not_negative("raw_meal_mass", raw_meal_mass)
    ensure_not_negative("clinker_ratio", clinker_ratio)
    return raw_meal_mass / clinker_ratio


def specific_heat_consumption(
    fuels: list[Fuel], raw_meal_mass: float, clinker_ratio: float
) -> int:
    return math.floor(heat(fuels) / clinker_mass(raw_meal_mass, clinker_ratio))
