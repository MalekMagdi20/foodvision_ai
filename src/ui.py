import json

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

from src.nutrition import calculate_nutrition, display_name, get_nutrition_per_100g, get_serving

CONFIDENCE_THRESHOLD = 0.5
QUICK_GRAMS = (100, 250, 500)


def configure_page():
    st.set_page_config(page_title="FoodVision AI", page_icon="🍽️", layout="wide", initial_sidebar_state="collapsed")


def show_missing_model(model_path):
    st.error(
        f"Model file not found: `{model_path}`. "
        "Train the ResNet50 notebook and place `foodvision_model.pth` in `models/`."
    )


def load_metrics(assets_dir, file_name):
    path = assets_dir / file_name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def show_image(assets_dir, file_name, caption):
    path = assets_dir / file_name
    if path.exists():
        st.image(str(path), caption=caption)
    else:
        st.caption(f"Missing: assets/{file_name}")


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

    rows = [
        {
            "Portion": "Per 100 g",
            "Calories (kcal)": round(per_100g["calories"]),
            "Protein (g)": round(per_100g["protein"], 1),
            "Carbs (g)": round(per_100g["carbs"], 1),
            "Fat (g)": round(per_100g["fat"], 1),
        },
        {
            "Portion": f"Serving ({grams:.0f} g)",
            "Calories (kcal)": round(serving["calories"]),
            "Protein (g)": round(serving["protein"], 1),
            "Carbs (g)": round(serving["carbs"], 1),
            "Fat (g)": round(serving["fat"], 1),
        },
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption(f"Estimates for {display_name(selected_class, table)} from data/nutrition_table.csv.")


def render_steps():
    steps = [
        ("1. Upload a photo", "Choose a JPG or PNG of any Food-101 dish."),
        ("2. Model predicts", "ResNet50 predicts the top 3 dishes with confidence scores."),
        ("3. Adjust serving", "Set the weight in grams to calculate calories and macros."),
    ]
    for col, (heading, description) in zip(st.columns(3), steps):
        with col.container(border=True):
            st.markdown(f"**{heading}**")
            st.caption(description)


def render_recognition(class_names, table, predict_image):
    uploaded_file = st.file_uploader("Upload a food image", type=["jpg", "jpeg", "png"])
    if uploaded_file is None:
        render_steps()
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


def render_model_report(title, metrics, table, assets_dir, accuracy_key, top5_key, prefix=""):
    st.subheader(title)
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
            {
                "True": display_name(item["true"], table),
                "Predicted": display_name(item["predicted"], table),
                "Images": item["images"],
            }
            for item in metrics["top_confusions"]
        ])
        st.dataframe(confusions, hide_index=True)

        st.markdown("**Per-class accuracy**")
        per_class = pd.DataFrame({
            "Dish": [display_name(name, table) for name in metrics["per_class_accuracy"]],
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
        show_image(assets_dir, f"{prefix}class_examples.png", "Dataset examples")
        show_image(assets_dir, f"{prefix}augmentation_examples.png", "Augmentation examples")


def render_performance(table, assets_dir):
    resnet = load_metrics(assets_dir, "metrics.json")
    baseline = load_metrics(assets_dir, "baseline_metrics.json")

    if not resnet and not baseline:
        st.info("Add `metrics.json` or `baseline_metrics.json` to `assets/` to view results.")
        return

    resnet_tab, baseline_tab = st.tabs(["ResNet50", "Baseline CNN"])

    with resnet_tab:
        if resnet:
            render_model_report(
                f"ResNet50 ({resnet['classes']} classes)",
                resnet,
                table,
                assets_dir,
                "resnet_test_accuracy",
                "resnet_top5_accuracy",
            )
        else:
            st.info("Missing `assets/metrics.json`.")

    with baseline_tab:
        if baseline:
            render_model_report(
                f"Baseline CNN ({baseline['classes']} classes)",
                baseline,
                table,
                assets_dir,
                "test_accuracy",
                "top5_accuracy",
                prefix="baseline_",
            )
        elif resnet and "baseline_test_accuracy" in resnet:
            st.metric("Baseline CNN test accuracy", f"{resnet['baseline_test_accuracy']:.2f}%")
        else:
            st.info("Missing `assets/baseline_metrics.json`.")


def render_app(model_info, class_names, table, predict_image, assets_dir):
    st.title("FoodVision AI")
    st.caption(f"{len(class_names)} dishes · {model_info['test_accuracy']:.1%} test accuracy")

    recognition_tab, performance_tab = st.tabs(["Food recognition", "Model performance"])
    with recognition_tab:
        render_recognition(class_names, table, predict_image)
    with performance_tab:
        render_performance(table, assets_dir)
