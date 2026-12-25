import json
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

from src.model_utils import MODEL_PATH, load_model, predict
from src.nutrition import TYPICAL_SERVINGS, calculate_nutrition, display_name, get_nutrition_per_100g, load_nutrition_table
from src.ui import comparison_table, hero, inject_style, macro_bar, nutrient_cards, result_card, steps, top_predictions

ASSETS_PATH = Path(__file__).resolve().parent / "assets"
CONFIDENCE_THRESHOLD = 0.5

st.set_page_config(page_title="FoodVision AI", page_icon="🍽️", layout="wide", initial_sidebar_state="collapsed")
inject_style()


@st.cache_resource
def get_model():
    return load_model()


@st.cache_data
def get_table():
    return load_nutrition_table()


def show_asset_image(file_name, caption):
    path = ASSETS_PATH / file_name
    if path.exists():
        st.image(str(path), caption=caption)
    else:
        st.caption(f"Missing file: assets/{file_name}")


def load_json(file_name):
    path = ASSETS_PATH / file_name
    return json.loads(path.read_text()) if path.exists() else None


def show_resnet_performance(metrics, table):
    st.header(f"Pretrained ResNet50 ({metrics['classes']} classes)")

    accuracy_column, second_column, validation_column, test_column = st.columns(4)
    accuracy_column.metric("Test accuracy (Top-1)", f"{metrics['resnet_test_accuracy']:.2f}%")
    if metrics.get("resnet_top5_accuracy") is not None:
        second_column.metric("Test accuracy (Top-5)", f"{metrics['resnet_top5_accuracy']:.2f}%")
    else:
        second_column.metric("Classes", f"{metrics['classes']}")
    validation_column.metric("Best validation accuracy", f"{metrics['best_validation_accuracy']:.2f}%")
    test_column.metric("Test images", f"{metrics['test_images']:,}")

    st.markdown(
        f"""
**How the model was built**

- **Data:** {metrics['classes']} classes of Food-101 with the official split. {metrics['train_images']:,} images for training, {metrics['validation_images']:,} for validation and {metrics['test_images']:,} for testing.
- **Augmentation:** random crop, flip, rotation and color jitter on the training images only.
- **Model:** {metrics['architecture']}. First only the new classification layer is trained, then all layers are fine-tuned with a small learning rate and cosine annealing.
- **Result:** {metrics['resnet_test_accuracy']:.2f}% on the test set. The test set is cleaner than the training set of Food-101, which is why it is higher than the validation accuracy.
"""
    )

    st.subheader("Training curves")
    show_asset_image("training_curves.png", "Training and validation loss and validation accuracy of ResNet50")

    left_column, right_column = st.columns(2)
    with left_column:
        st.subheader("Confusion matrix")
        show_asset_image("confusion_matrix.png", "Row: true class, column: predicted class (test set)")
    with right_column:
        st.subheader("Most confused dishes")
        for confusion in metrics["top_confusions"]:
            true_name = display_name(confusion["true"], table)
            predicted_name = display_name(confusion["predicted"], table)
            st.write(f"**{true_name}** predicted as **{predicted_name}**: {confusion['images']} images")
        st.caption("The mistakes are between dishes that look alike, for example a chocolate cake and a cheesecake.")

        st.subheader("Accuracy of each dish")
        per_class = pd.DataFrame({
            "Dish": [display_name(name, table) for name in metrics["per_class_accuracy"]],
            "Accuracy (%)": list(metrics["per_class_accuracy"].values()),
        }).sort_values("Accuracy (%)")
        st.dataframe(
            per_class, hide_index=True,
            column_config={"Accuracy (%)": st.column_config.ProgressColumn("Accuracy (%)", min_value=0, max_value=100, format="%.1f")},
        )

    st.subheader("Examples of predictions")
    show_asset_image("sample_predictions.png", "Predicted dish with confidence, and the true dish")
    show_asset_image("wrong_predictions.png", "Images that the model got wrong")

    with st.expander("Sample classes and data augmentation"):
        show_asset_image("class_examples.png", "Sample images from the dataset")
        show_asset_image("augmentation_examples.png", "The same image loaded 6 times with random augmentation")


def show_baseline_performance(baseline, table):
    st.header(f"Baseline CNN from scratch ({baseline['classes']} classes)")

    accuracy_column, second_column, validation_column, test_column = st.columns(4)
    accuracy_column.metric("Test accuracy (Top-1)", f"{baseline['test_accuracy']:.2f}%")
    if baseline.get("top5_accuracy") is not None:
        second_column.metric("Test accuracy (Top-5)", f"{baseline['top5_accuracy']:.2f}%")
    else:
        second_column.metric("Classes", f"{baseline['classes']}")
    validation_column.metric("Best validation accuracy", f"{baseline['best_validation_accuracy']:.2f}%")
    test_column.metric("Test images", f"{baseline['test_images']:,}")

    st.markdown(
        f"""
**How the baseline model was built**

- **Data:** {baseline['classes']} classes of Food-101 with the official split. {baseline['train_images']:,} images for training, {baseline['validation_images']:,} for validation and {baseline['test_images']:,} for testing.
- **Architecture:** {baseline['architecture']} (4 blocks of Conv, BatchNorm, ReLU and MaxPool followed by AdaptiveAvgPool and Dropout).
- **Result:** {baseline['test_accuracy']:.2f}% on the test set, showing the gap between training a small CNN from scratch and using transfer learning with ResNet50.
"""
    )

    st.subheader("Training curves")
    show_asset_image("baseline_training_curves.png", "Loss and validation accuracy of the baseline CNN")

    left_column, right_column = st.columns(2)
    with left_column:
        st.subheader("Confusion matrix")
        show_asset_image("baseline_confusion_matrix.png", "Row: true class, column: predicted class (test set)")
    with right_column:
        st.subheader("Most confused dishes")
        for confusion in baseline["top_confusions"]:
            true_name = display_name(confusion["true"], table)
            predicted_name = display_name(confusion["predicted"], table)
            st.write(f"**{true_name}** predicted as **{predicted_name}**: {confusion['images']} images")

        st.subheader("Accuracy of each dish")
        per_class = pd.DataFrame({
            "Dish": [display_name(name, table) for name in baseline["per_class_accuracy"]],
            "Accuracy (%)": list(baseline["per_class_accuracy"].values()),
        }).sort_values("Accuracy (%)")
        st.dataframe(
            per_class, hide_index=True,
            column_config={"Accuracy (%)": st.column_config.ProgressColumn("Accuracy (%)", min_value=0, max_value=100, format="%.1f")},
        )

    st.subheader("Examples of predictions")
    show_asset_image("baseline_sample_predictions.png", "Predicted dish with confidence, and the true dish")
    show_asset_image("baseline_wrong_predictions.png", "Images that the baseline CNN got wrong")

    with st.expander("Sample classes and data augmentation"):
        show_asset_image("baseline_class_examples.png", "Sample images from the dataset")
        show_asset_image("baseline_augmentation_examples.png", "The same image loaded 6 times with random augmentation")


def show_model_performance(table):
    metrics = load_json("metrics.json")
    baseline = load_json("baseline_metrics.json")

    if not metrics and not baseline:
        st.info("Put `metrics.json` (from the ResNet50 notebook) and `baseline_metrics.json` (from the baseline CNN notebook) in the `assets` folder to see the results here.")
        return

    if metrics:
        show_resnet_performance(metrics, table)
    else:
        st.info("Run `notebooks/foodvision_resnet50.ipynb` and put `metrics.json` and its PNG files in `assets/` to see the ResNet50 results here.")

    st.divider()

    if baseline:
        show_baseline_performance(baseline, table)
    elif metrics and "baseline_test_accuracy" in metrics:
        st.header("Baseline CNN from scratch (20 classes)")
        st.metric("Baseline CNN test accuracy", f"{metrics['baseline_test_accuracy']:.2f}%")
        st.info("Run `notebooks/foodvision_baseline_cnn.ipynb` and put `baseline_metrics.json` and its PNG files in `assets/` to see the full baseline CNN evaluation here.")
    else:
        st.info("Run `notebooks/foodvision_baseline_cnn.ipynb` and put `baseline_metrics.json` and its PNG files in `assets/` to see the baseline CNN results here.")


def show_recognition(uploaded_file, model, class_names, transform, table):
    image = ImageOps.exif_transpose(Image.open(uploaded_file)).convert("RGB")
    predictions = predict(model, class_names, transform, image, top_k=3)
    best_class, best_confidence = predictions[0]

    image_column, result_column = st.columns([2, 3])

    with image_column:
        st.image(image, caption=uploaded_file.name)

    with result_column:
        unsure = best_confidence < CONFIDENCE_THRESHOLD
        result_card(display_name(best_class, table), best_confidence, unsure)
        if unsure:
            st.warning("The model is not sure about this image. The dish may not be clear, or you can choose the correct dish below.")

        top_predictions(predictions, table)

        def format_option(name):
            label = display_name(name, table)
            if len(class_names) > len(table) and name in table.index:
                return f"{label} (nutrition)"
            return label

        selected_class = st.selectbox(
            "Wrong prediction? Choose the correct dish:",
            class_names,
            index=class_names.index(best_class),
            format_func=format_option,
            key=f"dish-{uploaded_file.name}-{uploaded_file.size}",
        )

    st.markdown("### 🥗 Nutrition calculator")

    if selected_class not in table.index:
        supported = ", ".join(table.loc[name, "display_name"] for name in table.index)
        st.info(
            f"**{display_name(selected_class, table)}** was classified by the model, "
            f"but calorie and nutrient calculation is available only for the {len(table)} dishes in our USDA nutrition table: {supported}."
        )
        return

    if "grams" not in st.session_state:
        st.session_state["grams"] = 100.0

    def set_grams(grams):
        st.session_state["grams"] = float(grams)

    serving_name, serving_grams = TYPICAL_SERVINGS[selected_class]
    weight_column, typical_column, small_column, medium_column, large_column = st.columns([2, 3, 1, 1, 1])
    weight_column.number_input("Serving weight (grams)", min_value=1.0, max_value=5000.0, step=10.0, key="grams")
    typical_column.write("")
    typical_column.button(f"Typical serving: {serving_name} (~{serving_grams} g)", on_click=set_grams, args=(serving_grams,), use_container_width=True)
    for column, quick_grams in zip((small_column, medium_column, large_column), (100, 250, 500)):
        column.write("")
        column.button(f"{quick_grams} g", on_click=set_grams, args=(quick_grams,), use_container_width=True, key=f"quick-{quick_grams}")

    grams = st.session_state["grams"]
    per_100g, source = get_nutrition_per_100g(selected_class, table)
    serving = calculate_nutrition(per_100g, grams)

    nutrient_cards(serving)
    macro_column, table_column = st.columns(2)
    with macro_column:
        macro_bar(serving)
    with table_column:
        st.caption(f"{display_name(selected_class, table)}: values per 100 g and for your serving")
        comparison_table(per_100g, serving, grams)

    st.caption(f"Source: {source}. The values are estimates for a typical serving of this dish and depend on the recipe. Typical serving weights are rough averages.")
    if "no dressing" in source.lower():
        st.info("The USDA value is for the salad without dressing. Dressing adds a lot of calories, so the real value is higher.")


if not MODEL_PATH.exists():
    st.error(f"Model file not found: `{MODEL_PATH}`. Train the ResNet50 model with `notebooks/foodvision_resnet50.ipynb` and put `foodvision_model.pth` in the `models` folder.")
    st.stop()

model, class_names, transform, model_info = get_model()
table = get_table()
hero(model_info, len(class_names), len(table))

recognition_tab, performance_tab = st.tabs(["Food recognition", "Model performance"])

with performance_tab:
    show_model_performance(table)

with recognition_tab:
    uploaded_file = st.file_uploader("Food image", type=["jpg", "jpeg", "png"])
    if uploaded_file is None:
        steps()
    else:
        show_recognition(uploaded_file, model, class_names, transform, table)
