# AI Food Calorie Estimator

A modern, green-and-white **Streamlit** web application that identifies meals from food photos using a real pretrained **Vision Transformer (`nateraw/food`)** trained on Food-101, estimates approximate calories and macronutrients by serving weight in grams, and stores your meal history in a local **SQLite** database.

## Features

- **🏠 Home Dashboard**: Project introduction, daily calorie budget tracker, today's macro summary, and recent meals.
- **📸 Food Image Upload & AI Recognition**: Upload JPG/PNG/WEBP meal photos and classify them with a real pretrained Hugging Face Vision Transformer (`nateraw/food`), with top-5 confidence scores and instant manual selection fallback.
- **🧮 Calorie & Macro Calculator**: Enter serving sizes in grams (with quick presets) to calculate estimated calories, protein, carbohydrates, fats, and fiber, plus clear estimate disclaimers.
- **🗂️ Food History (SQLite)**: Persistent local meal logs with search, meal-type & date filtering, CSV export, and delete/clear controls.
- **📊 Nutrition Dashboard**: Interactive Altair charts for daily calorie trends vs. goal, macronutrient calorie split, calories by meal type, and top calorie contributors.

## Project Structure

```text
ai-food-calorie-estimator/
├── .streamlit/
│   └── config.toml          # Green & white Streamlit theme
├── data/
│   └── food_history.db      # Created automatically on first run
├── src/
│   ├── __init__.py
│   ├── ai_model.py          # Pretrained Food-101 Vision Transformer inference
│   ├── database.py          # SQLite persistence layer
│   ├── nutrition_db.py      # 113-food reference nutrition database
│   └── styles.py            # Custom responsive green/white CSS
├── tests/
│   └── test_app.py          # Unit & integration tests
├── app.py                   # Main Streamlit web application
├── requirements.txt
├── run_app.bat              # Windows quick launcher
└── README.md
```

## How to Run

1. Open a terminal in the project folder:
   ```powershell
   cd C:\Users\dell\.gemini\antigravity\scratch\ai-food-calorie-estimator
   ```
2. Install dependencies (or activate `.venv` if already created):
   ```powershell
   pip install -r requirements.txt
   ```
3. Launch the app:
   ```powershell
   streamlit run app.py
   ```
   Or double-click `run_app.bat`.

> **Note:** On your first image recognition, the pretrained AI model (`nateraw/food`, ~343 MB) downloads automatically from Hugging Face and caches locally for fast future predictions. All calorie and macronutrient results are approximate estimates.
