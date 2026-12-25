import os
import time
from pathlib import Path

import pandas as pd
import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TABLE_PATH = PROJECT_ROOT / "data" / "nutrition_table.csv"

USDA_SEARCH_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
NUTRIENT_COLUMNS = ["calories", "protein", "carbs", "fat"]

# USDA nutrient numbers (energy in kcal, protein, carbohydrate, total fat) and their ids in the search results
NUTRIENT_NUMBERS = {"208": "calories", "203": "protein", "205": "carbs", "204": "fat"}
NUTRIENT_IDS = {1008: "calories", 1003: "protein", 1005: "carbs", 1004: "fat"}

# class name -> (display name, USDA search query, fallback values per 100 g: calories, protein, carbs, fat,
#                prefer words, avoid words)
# The USDA search returns many foods. We give every result a score: a prefer word in the description adds points,
# an avoid word removes points, and the best score is used.
# The fallback values are rounded estimates, used only when the table or the API is not available.
FOOD_CATALOG = {
    "apple_pie": ("Apple pie", "apple pie", (237, 1.9, 34.0, 11.0),
                  (), ("baby", "filling", "fried")),
    "caesar_salad": ("Caesar salad", "caesar salad", (160, 5.0, 8.0, 12.0),
                     (), ("chicken", "shrimp", "turkey", "baby")),
    "cheesecake": ("Cheesecake", "cheesecake", (321, 5.5, 25.5, 22.5),
                   (), ("chocolate", "fruit", "cherry", "pumpkin", "baby")),
    "chicken_wings": ("Chicken wings", "chicken wings", (290, 27.0, 8.0, 17.0),
                      ("fried", "coated"), ("baby", "soup", "sauce", "dumpling")),
    "chocolate_cake": ("Chocolate cake", "chocolate cake", (371, 4.0, 54.0, 16.0),
                       ("frosting", "icing"), ("doughnut", "white", "snack", "no icing", "no frosting", "without", "batter", "mix", "pudding", "ice cream", "baby")),
    "club_sandwich": ("Club sandwich", "club sandwich", (240, 14.0, 20.0, 12.0),
                      (), ("baby",)),
    "donuts": ("Donuts", "doughnut", (421, 4.9, 51.0, 23.0),
               ("yeast", "glazed"), ("chocolate", "filled", "jelly", "cream", "cake", "baby", "holes")),
    "french_fries": ("French fries", "french fries", (312, 3.4, 41.0, 15.0),
                     ("fast food", "potato"), ("baby", "sweet potato", "cheese", "chili", "mashed")),
    "fried_rice": ("Fried rice", "fried rice", (163, 4.0, 25.0, 5.0),
                   ("pork", "chicken"), ("baby", "meatless", "cake")),
    "hamburger": ("Hamburger", "hamburger", (250, 12.5, 30.0, 9.0),
                  ("bun", "patty"), ("baby", "helper", "soup", "casserole", "turkey", "veggie", "vegetarian", "meatless", "chicken", "dinner", "large", "double", "triple", "wheat")),
    "hot_dog": ("Hot dog", "hot dog", (290, 10.4, 22.0, 18.0),
                ("bun",), ("baby", "chicken", "turkey", "meatless", "corn dog", "chili")),
    "ice_cream": ("Ice cream", "vanilla ice cream", (207, 3.5, 24.0, 11.0),
                  ("vanilla",), ("baby", "sandwich", "cone", "cake", "bar", "low fat", "no sugar", "fat free", "sundae")),
    "lasagna": ("Lasagna", "lasagna with meat", (135, 7.5, 13.0, 5.7),
                ("meat",), ("baby", "vegetable", "spinach", "meatless")),
    "omelette": ("Omelette", "omelet", (154, 10.6, 0.6, 12.0),
                 ("egg", "cheese"), ("egg white", "ingredient", "tomato", "onion", "pepper", "mushroom", "spinach", "baby")),
    "pancakes": ("Pancakes", "pancakes plain", (227, 6.4, 28.0, 9.7),
                 (), ("baby", "gluten", "whole wheat", "mix", "blueberry", "chocolate")),
    "pizza": ("Pizza", "cheese pizza", (266, 11.0, 33.0, 10.0),
              ("restaurant", "fast food", "crust"), ("no cheese", "without cheese", "topping", "baby", "snack", "roll", "bagel", "french bread", "stuffed", "bites")),
    "spaghetti_bolognese": ("Spaghetti bolognese", "spaghetti with meat sauce", (140, 7.0, 17.0, 4.8),
                            ("meat sauce",), ("spaghetti sauce", "baby", "canned", "whole wheat", "meatless", "meatball", "vegetable")),
    "steak": ("Steak", "beef steak", (240, 26.0, 0.0, 15.0),
              ("broiled", "grilled", "cooked"), ("sandwich", "baby", "sauce", "teriyaki", "fried", "breaded", "salad", "soup", "stew", "gravy", "canned", "pie", "kabob")),
    "sushi": ("Sushi", "sushi", (143, 5.0, 28.0, 1.0),
              ("fish",), ("baby", "vegetarian")),
    "tacos": ("Tacos", "taco beef", (226, 9.4, 20.0, 12.0),
              ("beef",), ("baby", "salad", "chicken", "fish", "shell", "chips", "seasoning", "sauce", "pork")),
}


# class name -> (serving description, grams). Rough averages, only a starting point for the weight field
TYPICAL_SERVINGS = {
    "apple_pie": ("1 slice", 125),
    "caesar_salad": ("1 bowl", 200),
    "cheesecake": ("1 slice", 125),
    "chicken_wings": ("6 wings", 200),
    "chocolate_cake": ("1 slice", 100),
    "club_sandwich": ("1 sandwich", 250),
    "donuts": ("1 donut", 60),
    "french_fries": ("1 medium portion", 115),
    "fried_rice": ("1 plate", 250),
    "hamburger": ("1 burger", 200),
    "hot_dog": ("1 hot dog with bun", 100),
    "ice_cream": ("2 scoops", 130),
    "lasagna": ("1 piece", 250),
    "omelette": ("1 omelette (3 eggs)", 150),
    "pancakes": ("3 pancakes", 120),
    "pizza": ("1 slice", 107),
    "spaghetti_bolognese": ("1 plate", 300),
    "steak": ("1 steak", 200),
    "sushi": ("6 pieces", 180),
    "tacos": ("1 taco", 100),
}


def get_api_key():
    return os.environ.get("USDA_API_KEY", "DEMO_KEY")


def fallback_table():
    rows = []
    for class_name, (display_name, query, values, _, _) in FOOD_CATALOG.items():
        row = {"class_name": class_name, "display_name": display_name, "usda_query": query,
               "fdc_id": "", "usda_description": "", "source": "fallback"}
        row.update(dict(zip(NUTRIENT_COLUMNS, values)))
        rows.append(row)
    return pd.DataFrame(rows).set_index("class_name")


def load_nutrition_table(path=TABLE_PATH):
    # The table has one row per class and the values are per 100 g
    if Path(path).exists():
        return pd.read_csv(path, dtype={"fdc_id": str}).fillna("").set_index("class_name")
    return fallback_table()


def display_name(class_name, table):
    if class_name in table.index:
        return table.loc[class_name, "display_name"]
    return class_name.replace("_", " ").capitalize()


def score_description(description, query, prefer, avoid):
    text = description.lower()
    score = 3.0 if text.startswith(query.split()[0].lower()) else 0.0
    query_words = [word for word in query.lower().split() if word not in ("with", "and", "or", "on", "of")]
    score -= 4 * sum(word.rstrip("s") not in text for word in query_words)  # every query word missing from the description
    score += 2 * sum(word in text for word in prefer)
    score -= 5 * sum(word in text for word in avoid)
    return score - 0.02 * len(text)  # a short, simple description wins when the scores are equal


RETRY_STATUS_CODES = (400, 429, 500, 502, 503, 504)  # the USDA API sometimes answers 400 for a valid request


def request_usda(query, api_key, timeout=30, retries=4):
    # POST with a JSON body, so the query and the data type do not need URL encoding.
    # We retry when the problem can disappear later: timeout, lost connection, random 400, rate limit, server error
    body = {"query": query, "dataType": ["Survey (FNDDS)"], "pageSize": 25}
    for attempt in range(retries):
        is_last_attempt = attempt == retries - 1
        try:
            response = requests.post(USDA_SEARCH_URL, params={"api_key": api_key}, json=body, timeout=timeout)
        except (requests.Timeout, requests.ConnectionError):
            if is_last_attempt:
                raise
        else:
            if response.ok:
                return response.json()
            if response.status_code not in RETRY_STATUS_CODES or is_last_attempt:
                raise requests.HTTPError(f"{response.status_code} {response.text[:200]}", response=response)
        time.sleep(2 * (attempt + 1))


def search_usda_candidates(query, api_key=None, prefer=(), avoid=()):
    # Returns every USDA food that has all four nutrients, best score first. Values are per 100 g
    candidates = []
    for food in request_usda(query, api_key or get_api_key()).get("foods", []):
        values = {}
        for nutrient in food.get("foodNutrients", []):
            name = NUTRIENT_NUMBERS.get(str(nutrient.get("nutrientNumber"))) or NUTRIENT_IDS.get(nutrient.get("nutrientId"))
            if name is not None and "value" in nutrient:
                values[name] = float(nutrient["value"])
        if all(column in values for column in NUTRIENT_COLUMNS):
            description = food.get("description", "")
            values.update(fdc_id=str(food.get("fdcId", "")), usda_description=description,
                          score=score_description(description, query, prefer, avoid))
            candidates.append(values)
    if not candidates:
        raise LookupError(f"No USDA food with all four nutrients was found for '{query}'")
    return sorted(candidates, key=lambda candidate: candidate["score"], reverse=True)


def search_usda(query, api_key=None, prefer=(), avoid=()):
    return search_usda_candidates(query, api_key, prefer, avoid)[0]


def get_nutrition_per_100g(class_name, table, use_live_api=False, api_key=None):
    # Returns (values per 100 g, text that says where the values come from)
    row = table.loc[class_name]
    if use_live_api:
        try:
            _, query, _, prefer, avoid = FOOD_CATALOG[class_name]
            values = search_usda(query, api_key, prefer, avoid)
            return {column: values[column] for column in NUTRIENT_COLUMNS}, f"USDA API (live): {values['usda_description']}"
        except (requests.RequestException, LookupError) as error:
            source = f"nutrition table (the USDA API failed: {error.__class__.__name__})"
    else:
        source = "nutrition table" + (f" (USDA: {row['usda_description']})" if row["source"] == "usda" else " (approximate values)")
    return {column: float(row[column]) for column in NUTRIENT_COLUMNS}, source


def calculate_nutrition(per_100g, grams):
    return {column: round(per_100g[column] * grams / 100, 1) for column in NUTRIENT_COLUMNS}
