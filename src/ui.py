import streamlit as st

from src.nutrition import display_name

# Look and feel of the app. The colors are also set in .streamlit/config.toml
TOMATO, GREEN, AMBER, BLUE = "#E4572E", "#2E9E6B", "#F2A33A", "#4F6BED"
DAILY_CALORIES = 2000

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea { font-family: 'Plus Jakarta Sans', sans-serif; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1180px; }
#MainMenu, footer { visibility: hidden; }

/* Hero */
.fv-hero { background: linear-gradient(120deg, #E4572E 0%, #F2813B 55%, #F2A33A 100%); border-radius: 24px; padding: 34px 38px; color: #fff;
  box-shadow: 0 14px 34px rgba(228, 87, 46, 0.28); margin-bottom: 22px; position: relative; overflow: hidden; }
.fv-hero:after { content: "🍽️"; position: absolute; right: 28px; top: 6px; font-size: 130px; opacity: 0.16; transform: rotate(-12deg); }
.fv-hero h1 { color: #fff; font-size: 2.5rem; font-weight: 800; margin: 0; padding: 0; letter-spacing: -0.02em; }
.fv-hero p { color: rgba(255,255,255,0.93); font-size: 1.05rem; margin: 8px 0 18px 0; max-width: 640px; }
.fv-chip { display: inline-block; background: rgba(255,255,255,0.22); border: 1px solid rgba(255,255,255,0.38); color: #fff; border-radius: 999px;
  padding: 5px 14px; font-size: 0.84rem; font-weight: 600; margin: 0 8px 6px 0; }

/* Cards */
.fv-card { background: #fff; border: 1px solid #F1E3D3; border-radius: 20px; padding: 22px 24px; box-shadow: 0 6px 20px rgba(80, 40, 10, 0.06); margin-bottom: 14px; }
.fv-label { font-size: 0.78rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #9A7B62; margin-bottom: 4px; }
.fv-dish { font-size: 2.1rem; font-weight: 800; color: #2B2118; line-height: 1.15; margin: 2px 0 10px 0; letter-spacing: -0.02em; }
.fv-badge { display: inline-block; border-radius: 999px; padding: 4px 14px; font-size: 0.85rem; font-weight: 700; }
.fv-badge.high { background: #E3F5EC; color: #1C7A50; }
.fv-badge.medium { background: #FFF1D9; color: #A56A0B; }
.fv-badge.low { background: #FDE4DD; color: #B63A1B; }

/* Top predictions */
.fv-pred { display: flex; align-items: center; gap: 12px; margin: 9px 0; }
.fv-pred-name { width: 170px; font-weight: 600; color: #2B2118; font-size: 0.95rem; }
.fv-pred-track { flex: 1; height: 12px; background: #F6EADD; border-radius: 999px; overflow: hidden; }
.fv-pred-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #F2A33A, #E4572E); }
.fv-pred.rest .fv-pred-fill { background: #D9C3AE; }
.fv-pred-value { width: 56px; text-align: right; font-weight: 700; color: #2B2118; font-size: 0.92rem; }

/* Nutrient cards */
.fv-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin: 8px 0 16px 0; }
.fv-nutrient { background: #fff; border: 1px solid #F1E3D3; border-top: 5px solid var(--accent); border-radius: 18px; padding: 16px 18px;
  box-shadow: 0 6px 18px rgba(80, 40, 10, 0.06); }
.fv-nutrient .icon { font-size: 1.5rem; }
.fv-nutrient .name { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase; color: #9A7B62; margin-top: 2px; }
.fv-nutrient .value { font-size: 2.1rem; font-weight: 800; color: var(--accent); line-height: 1.1; margin-top: 4px; }
.fv-nutrient .value small { font-size: 0.95rem; font-weight: 600; color: #9A7B62; margin-left: 4px; }
.fv-nutrient .note { font-size: 0.78rem; color: #9A7B62; margin-top: 4px; }

/* Macro bar */
.fv-macro { display: flex; height: 22px; border-radius: 999px; overflow: hidden; background: #F6EADD; margin: 6px 0 10px 0; }
.fv-macro div { height: 100%; }
.fv-legend { display: flex; flex-wrap: wrap; gap: 8px 22px; font-size: 0.88rem; color: #2B2118; }
.fv-dot { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 7px; }

/* Comparison table */
.fv-table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.95rem; overflow: hidden; border-radius: 16px; border: 1px solid #F1E3D3; background: #fff; }
.fv-table th { background: #FFEFE0; color: #7A5A42; font-weight: 700; padding: 11px 14px; text-align: right; font-size: 0.82rem; letter-spacing: 0.04em; text-transform: uppercase; }
.fv-table th:first-child, .fv-table td:first-child { text-align: left; }
.fv-table td { padding: 12px 14px; text-align: right; border-top: 1px solid #F6EADD; color: #2B2118; font-weight: 500; }
.fv-table tr.serving td { background: #FFF8F1; font-weight: 800; color: #E4572E; }

/* Steps shown before an image is uploaded */
.fv-steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-top: 14px; }
.fv-step { background: #fff; border: 1px solid #F1E3D3; border-radius: 18px; padding: 20px; box-shadow: 0 6px 18px rgba(80, 40, 10, 0.05); }
.fv-step .number { width: 34px; height: 34px; border-radius: 50%; background: #E4572E; color: #fff; font-weight: 800; display: flex; align-items: center; justify-content: center; margin-bottom: 10px; }
.fv-step h4 { margin: 0 0 4px 0; font-size: 1.05rem; color: #2B2118; }
.fv-step p { margin: 0; color: #7A5A42; font-size: 0.9rem; }

/* Streamlit parts */
[data-testid="stMetric"] { background: #fff; border: 1px solid #F1E3D3; border-radius: 16px; padding: 14px 18px; box-shadow: 0 4px 14px rgba(80, 40, 10, 0.05); }
[data-testid="stMetricValue"] { font-weight: 800; }
button[data-baseweb="tab"] { font-weight: 700; font-size: 1rem; padding: 10px 20px; }
.stButton > button { border-radius: 999px; border: 1.5px solid #E4572E; color: #E4572E; background: #fff; font-weight: 600; padding: 6px 16px; }
.stButton > button:hover { background: #E4572E; color: #fff; border-color: #E4572E; }
[data-testid="stFileUploaderDropzone"] { border: 2px dashed #E4572E; background: #fff; border-radius: 20px; padding: 26px; }
[data-testid="stImage"] img { border-radius: 18px; }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; }
h2, h3 { font-weight: 800; letter-spacing: -0.01em; }
"""


def inject_style():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def hero(model_info, class_count, nutrition_count):
    chips = [
        f"🎯 {model_info['test_accuracy']:.1%} test accuracy",
        f"🍕 {class_count} dishes classified",
        f"🥗 USDA nutrition for {nutrition_count} dishes",
    ]
    chip_html = "".join(f'<span class="fv-chip">{chip}</span>' for chip in chips)
    st.markdown(
        '<div class="fv-hero"><h1>FoodVision AI</h1>'
        "<p>Take a photo of your meal. A pretrained ResNet50 recognizes the dish, and calculates calories and nutrients for the 20 dishes in our USDA nutrition table.</p>"
        f"{chip_html}</div>",
        unsafe_allow_html=True,
    )


def steps():
    cards = [("1", "Upload a photo", "A JPG or PNG of any Food-101 dish."),
             ("2", "The CNN recognizes it", "ResNet50 gives the top 3 dishes with their confidence."),
             ("3", "Enter the weight", "Get calories, protein, carbs and fat for the 20 dishes with nutrition data.")]
    html = "".join(f'<div class="fv-step"><div class="number">{number}</div><h4>{title}</h4><p>{text}</p></div>' for number, title, text in cards)
    st.markdown(f'<div class="fv-steps">{html}</div>', unsafe_allow_html=True)


def result_card(dish_name, confidence, unsure):
    if unsure:
        level, text = "low", f"Not sure · {confidence:.0%}"
    elif confidence >= 0.8:
        level, text = "high", f"{confidence:.0%} confident"
    else:
        level, text = "medium", f"{confidence:.0%} confident"
    st.markdown(
        f'<div class="fv-card"><div class="fv-label">Recognized dish</div><div class="fv-dish">{dish_name}</div>'
        f'<span class="fv-badge {level}">{text}</span></div>',
        unsafe_allow_html=True,
    )


def top_predictions(predictions, table):
    rows = ""
    for position, (name, probability) in enumerate(predictions):
        css_class = "fv-pred" if position == 0 else "fv-pred rest"
        rows += (f'<div class="{css_class}"><div class="fv-pred-name">{display_name(name, table)}</div>'
                 f'<div class="fv-pred-track"><div class="fv-pred-fill" style="width:{probability * 100:.1f}%"></div></div>'
                 f'<div class="fv-pred-value">{probability:.1%}</div></div>')
    st.markdown(f'<div class="fv-card"><div class="fv-label">Top 3 predictions</div>{rows}</div>', unsafe_allow_html=True)


def nutrient_cards(serving):
    daily_share = serving["calories"] / DAILY_CALORIES
    items = [
        ("🔥", "Calories", f"{serving['calories']:.0f}", "kcal", TOMATO, f"{daily_share:.0%} of a {DAILY_CALORIES} kcal day"),
        ("💪", "Protein", f"{serving['protein']:.1f}", "g", GREEN, "builds and repairs muscle"),
        ("🌾", "Carbohydrates", f"{serving['carbs']:.1f}", "g", AMBER, "main source of energy"),
        ("🥑", "Fat", f"{serving['fat']:.1f}", "g", BLUE, "9 kcal per gram"),
    ]
    html = "".join(
        f'<div class="fv-nutrient" style="--accent:{color}"><div class="icon">{icon}</div><div class="name">{name}</div>'
        f'<div class="value">{value}<small>{unit}</small></div><div class="note">{note}</div></div>'
        for icon, name, value, unit, color, note in items)
    st.markdown(f'<div class="fv-grid">{html}</div>', unsafe_allow_html=True)


def macro_bar(serving):
    # Energy of each nutrient: protein 4 kcal/g, carbohydrates 4 kcal/g, fat 9 kcal/g
    energy = [("Protein", serving["protein"] * 4, GREEN), ("Carbohydrates", serving["carbs"] * 4, AMBER), ("Fat", serving["fat"] * 9, BLUE)]
    total = sum(kcal for _, kcal, _ in energy)
    if total <= 0:
        return
    bar = "".join(f'<div style="width:{kcal / total * 100:.1f}%;background:{color}"></div>' for _, kcal, color in energy)
    legend = "".join(f'<span><span class="fv-dot" style="background:{color}"></span>{name} {kcal / total:.0%} ({kcal:.0f} kcal)</span>' for name, kcal, color in energy)
    st.markdown(
        f'<div class="fv-card"><div class="fv-label">Where the calories come from</div><div class="fv-macro">{bar}</div><div class="fv-legend">{legend}</div></div>',
        unsafe_allow_html=True,
    )


def comparison_table(per_100g, serving, grams):
    def row(label, values, css_class=""):
        cells = "".join(f"<td>{value}</td>" for value in values)
        return f'<tr class="{css_class}"><td>{label}</td>{cells}</tr>'

    header = "<tr><th></th><th>Calories (kcal)</th><th>Protein (g)</th><th>Carbs (g)</th><th>Fat (g)</th></tr>"
    body = row("Per 100 g", [f"{per_100g['calories']:.0f}", f"{per_100g['protein']:.1f}", f"{per_100g['carbs']:.1f}", f"{per_100g['fat']:.1f}"])
    body += row(f"Your serving ({grams:.0f} g)", [f"{serving['calories']:.0f}", f"{serving['protein']:.1f}", f"{serving['carbs']:.1f}", f"{serving['fat']:.1f}"], "serving")
    st.markdown(f'<table class="fv-table">{header}{body}</table>', unsafe_allow_html=True)
