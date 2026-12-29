import json

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

from src.nutrition import calculate_nutrition, display_name, get_nutrition_per_100g, get_serving

CONFIDENCE_THRESHOLD = 0.5
QUICK_GRAMS = (100, 250, 500)
STEPS = (
    ("1. Upload a photo", "Choose a JPG or PNG of any Food-101 dish."),
    ("2. Model predicts", "ResNet50 predicts the top 3 dishes with confidence scores."),
    ("3. Adjust serving", "Set the weight in grams to calculate calories and macros."),
)
MODEL_REPORTS = (
    ("ResNet50", "metrics.json", "resnet_test_accuracy", "resnet_top5_accuracy", ""),
    ("Baseline CNN", "baseline_metrics.json", "test_accuracy", "top5_accuracy", "baseline_"),
)


def configure_page():
    st.set_page_config(page_title="FoodVision AI", page_icon="🍽️", layout="wide", initial_sidebar_state="collapsed")


def show_missing_model(model_path):
    st.error(f"Model file not found: `{model_path}`. Place `foodvision_model.pth` in `models/`.")


def load_metrics(assets_dir, file_name):
    path = assets_dir / file_name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def show_image(assets_dir, file_name, caption):
    path = assets_dir / file_name
    if path.exists():
        st.image(str(path), caption=caption)
    else:
        st.caption(f"Missing: assets/{file_name}")


def nutrition_row(label, values):
    return {
        "Portion": label,
        "Calories (kcal)": round(values["calories"]),
        "Protein (g)": round(values["protein"], 1),
        "Carbs (g)": round(values["carbs"], 1),
        "Fat (g)": round(values["fat"], 1),
    }


def render_nutrition(selected_class, table):
    st.subheader("Nutrition")
    st.session_state.setdefault("grams", 100.0)
    def set_grams(value):
        st.session_state["grams"] = float(value)

    serving_name, serving_grams = get_serving(selected_class, table)
    cols = st.columns([2, 3, 1, 1, 1], vertical_alignment="bottom")
    cols[0].number_input("Weight (g)", min_value=1.0, max_value=5000.0, step=10.0, key="grams")
    cols[1].button(f"{serving_name} ({serving_grams} g)", on_click=set_grams, args=(serving_grams,))
    for col, value in zip(cols[2:], QUICK_GRAMS):
        col.button(f"{value} g", on_click=set_grams, args=(value,), key=f"grams-{value}")

    grams = st.session_state["grams"]
    per_100g = get_nutrition_per_100g(selected_class, table)
    serving = calculate_nutrition(per_100g, grams)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Calories", f"{serving['calories']:.0f} kcal")
    m2.metric("Protein", f"{serving['protein']:.1f} g")
    m3.metric("Carbs", f"{serving['carbs']:.1f} g")
    m4.metric("Fat", f"{serving['fat']:.1f} g")

    rows = [nutrition_row("Per 100 g", per_100g), nutrition_row(f"Serving ({grams:.0f} g)", serving)]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption(f"Estimates for {display_name(selected_class, table)} from data/nutrition_table.csv.")


def render_recognition(class_names, table, predict_image):
    uploaded_file = st.file_uploader("Upload a food image", type=["jpg", "jpeg", "png"])
    if uploaded_file is None:
        for col, (heading, description) in zip(st.columns(3), STEPS):
            with col.container(border=True):
                st.markdown(f"**{heading}**")
                st.caption(description)
        return

    image = ImageOps.exif_transpose(Image.open(uploaded_file)).convert("RGB")
    file_key = getattr(uploaded_file, "file_id", None) or f"{uploaded_file.name}-{uploaded_file.size}"
    if st.session_state.get("last_file_key") != file_key:
        st.session_state["last_file_key"] = file_key
        st.session_state["last_predictions"] = predict_image(image)
    predictions = st.session_state["last_predictions"]
    best_class, best_confidence = predictions[0]

    image_col, result_col = st.columns([2, 3])
    image_col.image(image, caption=uploaded_file.name)

    with result_col:
        st.subheader(display_name(best_class, table))
        if best_confidence < CONFIDENCE_THRESHOLD:
            st.warning("Low confidence. You can choose the correct dish below.")

        for name, prob in predictions:
            st.progress(min(max(prob, 0.0), 1.0), text=f"{display_name(name, table)} ({prob:.1%})")

        selected_class = st.selectbox(
            "Dish",
            class_names,
            index=class_names.index(best_class),
            format_func=lambda name: display_name(name, table),
            key=f"dish-{file_key}",
        )

    st.divider()
    render_nutrition(selected_class, table)


def render_model_report(name, metrics, table, assets_dir, accuracy_key, top5_key, prefix=""):
    st.subheader(f"{name} ({metrics['classes']} classes)")
    st.caption(
        f"{metrics['architecture']} · "
        f"{metrics['train_images']:,} train / {metrics['validation_images']:,} val / {metrics['test_images']:,} test images"
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Top-1 accuracy", f"{metrics[accuracy_key]:.2f}%")
    if metrics.get(top5_key) is not None:
        c2.metric("Top-5 accuracy", f"{metrics[top5_key]:.2f}%")
    else:
        c2.metric("Classes", str(metrics["classes"]))
    c3.metric("Best val accuracy", f"{metrics['best_validation_accuracy']:.2f}%")
    c4.metric("Test images", f"{metrics['test_images']:,}")

    show_image(assets_dir, f"{prefix}training_curves.png", "Training curves")

    left_col, right_col = st.columns(2)
    with left_col:
        st.markdown("**Confusion matrix**")
        show_image(assets_dir, f"{prefix}confusion_matrix.png", "Row: true class, column: predicted class (test set)")

    with right_col:
        st.markdown("**Most confused dishes**")
        confusions = pd.DataFrame([
            {"True": display_name(c["true"], table), "Predicted": display_name(c["predicted"], table), "Images": c["images"]}
            for c in metrics["top_confusions"]
        ])
        st.dataframe(confusions, hide_index=True)

        st.markdown("**Per-class accuracy**")
        per_class = pd.DataFrame({
            "Dish": [display_name(n, table) for n in metrics["per_class_accuracy"]],
            "Accuracy (%)": list(metrics["per_class_accuracy"].values()),
        }).sort_values("Accuracy (%)")
        st.dataframe(
            per_class,
            hide_index=True,
            column_config={"Accuracy (%)": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f")},
        )

    with st.expander("Examples & plots"):
        show_image(assets_dir, f"{prefix}sample_predictions.png", "Sample predictions")
        show_image(assets_dir, f"{prefix}wrong_predictions.png", "Wrong predictions")
        show_image(assets_dir, "class_examples.png", "Dataset examples")
        show_image(assets_dir, "augmentation_examples.png", "Augmentation examples")


def render_performance(table, assets_dir):
    reports = [(spec, load_metrics(assets_dir, spec[1])) for spec in MODEL_REPORTS]
    if not any(metrics for _, metrics in reports):
        st.info("Add `metrics.json` or `baseline_metrics.json` to `assets/` to view results.")
        return

    tabs = st.tabs([spec[0] for spec, _ in reports])
    for tab, ((name, file_name, acc_key, top5_key, prefix), metrics) in zip(tabs, reports):
        with tab:
            if metrics:
                render_model_report(name, metrics, table, assets_dir, acc_key, top5_key, prefix)
            else:
                st.info(f"Missing `assets/{file_name}`.")


def render_app(model_info, class_names, table, predict_image, assets_dir):
    st.title("FoodVision AI")
    st.caption(f"{len(class_names)} dishes · {model_info['test_accuracy']:.1%} test accuracy")

    recognition_tab, performance_tab = st.tabs(["Food recognition", "Model performance"])
    with recognition_tab:
        render_recognition(class_names, table, predict_image)
    with performance_tab:
        render_performance(table, assets_dir)
