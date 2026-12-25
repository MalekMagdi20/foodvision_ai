import time

import pandas as pd
import requests

from src.nutrition import FOOD_CATALOG, NUTRIENT_COLUMNS, TABLE_PATH, fallback_table, get_api_key, search_usda_candidates

# Run once: python build_nutrition_table.py
# It asks the USDA API for the 20 classes, picks the best match of each one and saves the values per 100 g
# in data/nutrition_table.csv. The 10 best matches of every class are saved in data/usda_candidates.csv,
# so you can check the choice and see the other options.

api_key = get_api_key()
print("Using API key:", "DEMO_KEY" if api_key == "DEMO_KEY" else api_key[:4] + "...")

table = fallback_table()
candidate_rows = []
for class_name, (display_name, query, _, prefer, avoid) in FOOD_CATALOG.items():
    try:
        candidates = search_usda_candidates(query, api_key, prefer, avoid)
    except (requests.RequestException, LookupError) as error:
        print(f"{class_name:20s} FAILED, keeping the fallback values | {error.__class__.__name__}: {str(error)[:150]}")
        continue

    best = candidates[0]
    for column in NUTRIENT_COLUMNS + ["fdc_id", "usda_description"]:
        table.loc[class_name, column] = best[column]
    table.loc[class_name, "source"] = "usda"
    print(f"{class_name:20s} {best['calories']:6.1f} kcal | P {best['protein']:5.1f} | C {best['carbs']:5.1f} | F {best['fat']:5.1f} | {best['usda_description']}")

    for rank, candidate in enumerate(candidates[:10], 1):
        candidate_rows.append({"class_name": class_name, "rank": rank, **candidate})
    time.sleep(1)

TABLE_PATH.parent.mkdir(exist_ok=True)
table.to_csv(TABLE_PATH)
pd.DataFrame(candidate_rows).round(2).to_csv(TABLE_PATH.parent / "usda_candidates.csv", index=False)
print("\nSaved", TABLE_PATH, "| rows from USDA:", (table["source"] == "usda").sum(), "of", len(table))
print("Check the usda_description column. To change a match, edit the query, prefer or avoid words of that class in src/nutrition.py and run again.")
