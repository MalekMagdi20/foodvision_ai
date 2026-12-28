from pathlib import Path

import streamlit as st

from src.model_utils import MODEL_PATH, load_model, predict
from src.nutrition import load_nutrition_table
from src.ui import configure_page, render_app, show_missing_model

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


@st.cache_resource
def get_model():
    return load_model()


@st.cache_data
def get_table():
    return load_nutrition_table()


configure_page()

if not MODEL_PATH.exists():
    show_missing_model(MODEL_PATH)
    st.stop()

model, class_names, transform, model_info = get_model()
render_app(
    model_info=model_info,
    class_names=class_names,
    table=get_table(),
    predict_image=lambda image: predict(model, class_names, transform, image, top_k=3),
    assets_dir=ASSETS_DIR,
)
