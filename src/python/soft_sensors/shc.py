import math

import pandas as pd

# Tonnes of raw meal consumed per tonne of clinker produced.
CLINKER_RATIO = 1.55


class ShcSoftSensor:
    def transform(self, raw_data: pd.DataFrame) -> pd.DataFrame:
        """Map raw plant columns onto the soft sensor's schema."""
        sil_weight = raw_data["s_ph_sil_tput"].astype("float64")
        transformed = pd.DataFrame(
            {
                "mass_clinker": sil_weight / CLINKER_RATIO,  # clinker, t/h
                "coal_weight": raw_data["f_k_coal_tput"].astype("float64"),  # t/h
                "sil_weight": sil_weight,  # raw meal, t/h
                "coal_ncv": raw_data["f_k_coal_ncv"].astype("float64"),  # kcal/kg
            }
        )
        # Keep the timestamps as the index so they survive into the response.
        transformed.index = raw_data["timestamp"].astype(str)
        return transformed

    def calculate(self, transformed_data: pd.DataFrame) -> pd.DataFrame:
        """Add heat (kcal/h) and shc (kcal/kg of clinker) columns."""
        result = transformed_data.copy()
        result["heat"] = result["coal_weight"] * result["coal_ncv"]
        result["shc"] = result["heat"] / result["mass_clinker"]
        return result

    def to_response(self, result: pd.DataFrame) -> dict[str, int]:
        """Map each timestamp to its SHC, rounded down to the nearest integer."""
        return {
            str(timestamp): math.floor(shc) for timestamp, shc in result["shc"].items()
        }
