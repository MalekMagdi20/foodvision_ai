# FoodVision AI

CNN (pretrained ResNet50, transfer learning) that recognizes all 101 Food-101 dishes in the Streamlit interface, compared with a baseline CNN trained from scratch on the same 101 dishes. Calories, protein, carbohydrates and fat are calculated for 20 core dishes using the USDA FoodData Central API.

## Deep learning parts
- **Baseline CNN (from scratch):** 4-block CNN trained on all 101 Food-101 dishes (`notebooks/foodvision_baseline_cnn.ipynb`)
- **Pretrained ResNet50 (transfer learning):** two-stage fine-tuning on all 101 Food-101 dishes (`notebooks/foodvision_resnet50.ipynb`), loaded by the Streamlit app

## Folders
- `notebooks/foodvision_baseline_cnn.ipynb`: trains and evaluates the baseline CNN from scratch on all 101 dishes, produces `baseline_metrics.json` and its plots
- `notebooks/foodvision_resnet50.ipynb`: trains and evaluates the pretrained ResNet50 on all 101 dishes, produces `foodvision_model.pth`, `metrics.json` and its plots
- `src/model_utils.py`: loads the ResNet50 checkpoint and predicts the top 3 dishes
- `src/nutrition.py`: nutrition table for the 20 core dishes, USDA API, serving weight calculation
- `src/ui.py`: Streamlit styling and UI components
- `build_nutrition_table.py`: builds `data/nutrition_table.csv` from the USDA API
- `app.py`: Streamlit interface
- `assets/`: plots and metrics JSON files shown in the "Model performance" tab

## Run in VS Code
1. `python -m venv .venv` and activate it
2. `pip install -r requirements.txt`
3. Run `notebooks/foodvision_resnet50.ipynb` on Kaggle (GPU) and put `foodvision_model.pth` in `models/`, and `metrics.json` + the PNG plots in `assets/`
4. Run `notebooks/foodvision_baseline_cnn.ipynb` on Kaggle (GPU) and put `baseline_metrics.json` + the `baseline_*.png` plots in `assets/`
5. Copy `.env.example` to `.env` and set `USDA_API_KEY` (free key: https://fdc.nal.usda.gov/api-key-signup.html)
6. `python build_nutrition_table.py` (once, then check the `usda_description` column of the CSV)
7. `streamlit run app.py`
