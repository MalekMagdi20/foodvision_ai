from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TABLE_PATH = PROJECT_ROOT / "data" / "nutrition_table.csv"

NUTRIENT_COLUMNS = ["calories", "protein", "carbs", "fat"]


def load_nutrition_table(path=TABLE_PATH):
    # The table has one row per Food-101 dish with values per 100 g and a typical serving weight
    return pd.read_csv(path).set_index("class_name")


def display_name(class_name, table):
    if class_name in table.index:
        return table.loc[class_name, "display_name"]
    return class_name.replace("_", " ").capitalize()


def get_serving(class_name, table):
    row = table.loc[class_name]
    return row["serving_name"], int(row["serving_grams"])


def get_nutrition_per_100g(class_name, table):
    row = table.loc[class_name]
    return {column: float(row[column]) for column in NUTRIENT_COLUMNS}


def calculate_nutrition(per_100g, grams):
    return {column: round(per_100g[column] * grams / 100, 1) for column in NUTRIENT_COLUMNS}
