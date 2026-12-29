from pathlib import Path

import pandas as pd

TABLE_PATH = Path(__file__).resolve().parent.parent / "data" / "nutrition_table.csv"
NUTRIENT_COLUMNS = ("calories", "protein", "carbs", "fat")


def load_nutrition_table(path=TABLE_PATH):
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
    return {col: float(row[col]) for col in NUTRIENT_COLUMNS}


def calculate_nutrition(per_100g, grams):
    return {col: round(per_100g[col] * grams / 100, 1) for col in NUTRIENT_COLUMNS}
