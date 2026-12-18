"""AI Food Calorie Estimator — Full-stack Streamlit web application."""

from __future__ import annotations

import hashlib
from datetime import date
from typing import Dict, List, Optional

import altair as alt
import pandas as pd
import streamlit as st
from PIL import Image

from src.ai_model import MODEL_ID, RecognitionResponse, load_food_model, predict_food_from_image
from src.database import FoodDatabase
from src.nutrition_db import (
    NUTRITION_DB,
    calculate_nutrition,
    get_all_foods_sorted,
    get_categories,
    get_food_info,
)
from src.styles import inject_custom_css, metric_card

st.set_page_config(
    page_title="AI Food Calorie Estimator",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_PAGES = [
    "Home",
    "Food Analyzer & Calculator",
    "Food History",
    "Nutrition Dashboard",
]

NAV_ICONS = {
    "Home": "🏠",
    "Food Analyzer & Calculator": "📸",
    "Food History": "🗂️",
    "Nutrition Dashboard": "📊",
}

MEAL_TYPES = ["Breakfast", "Lunch", "Dinner", "Snack"]


@st.cache_resource
def get_database() -> FoodDatabase:
    """Create and cache the SQLite database manager."""
    return FoodDatabase()


@st.cache_resource(show_spinner=False)
def get_cached_ai_pipeline():
    """Preload and cache the Hugging Face Vision Transformer model in memory."""
    return load_food_model(MODEL_ID)


def init_session_state() -> None:
    """Initialize application state defaults safely."""
    defaults = {
        "nav_page": "Home",
        "selected_food_key": "pizza",
        "serving_grams": 200,
        "recognition_source": "Manual Selection",
        "ai_confidence": None,
        "last_image_hash": None,
        "last_recognition": None,
        "meal_saved_banner": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def navigate_to(page: str) -> None:
    """Switch active page cleanly."""
    if page in NAV_PAGES:
        st.session_state.nav_page = page


def set_selected_food(
    food_key: str,
    source: str,
    confidence: Optional[float] = None,
    use_default_serving: bool = True,
) -> None:
    """Update active food selection and optional default serving size."""
    info = get_food_info(food_key)
    if info is None:
        return
    st.session_state.selected_food_key = info.key
    st.session_state.recognition_source = source
    st.session_state.ai_confidence = confidence
    if use_default_serving:
        st.session_state.serving_grams = int(info.default_serving_g)


def set_serving_grams(grams: int) -> None:
    """Callback helper to update serving grams cleanly."""
    st.session_state.serving_grams = max(1, int(grams))


def render_estimate_disclaimer() -> None:
    """Show clear nutrition estimate notice required for user transparency."""
    st.markdown(
        """
        <div class="estimate-banner">
            <strong>ℹ️ Approximate Nutrition Estimate:</strong> Calorie and macronutrient values are
            <strong>estimates</strong> calculated from standard per-100g food reference averages and your
            entered serving weight. Actual nutrition varies by recipe, cooking oil, toppings, and portion size.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(db: FoodDatabase) -> None:
    """Render sidebar navigation, daily calorie goal editor, and today's snapshot."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <h2>🥗 AI Food Calorie Estimator</h2>
                <p>Smart meal recognition, gram-based macro calculator &amp; SQLite nutrition tracker.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("### 🧭 Navigation")
        for page in NAV_PAGES:
            is_active = st.session_state.nav_page == page
            st.button(
                f"{NAV_ICONS[page]}  {page}",
                key=f"nav_btn_{page}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
                on_click=navigate_to,
                args=(page,),
            )

        st.divider()

        st.markdown("### 🎯 Daily Calorie Goal")
        current_goal = db.get_daily_calorie_goal()
        new_goal = st.number_input(
            "Target (kcal / day)",
            min_value=800,
            max_value=6000,
            value=current_goal,
            step=50,
            key="sidebar_goal_input",
        )
        if st.button("Save Goal", use_container_width=True, key="save_goal_btn"):
            db.set_daily_calorie_goal(int(new_goal))
            st.success(f"Daily goal updated to {int(new_goal):,} kcal.")

        today_summary = db.get_daily_summary()
        pct = min(100, int((today_summary["calories"] / max(1, current_goal)) * 100))

        st.markdown("### 📅 Today's Snapshot")
        st.markdown(
            f"""
            <div class="green-card" style="padding: 0.9rem 1rem;">
                <div style="font-size:0.82rem;color:#4D6B59;font-weight:600;">LOGGED TODAY</div>
                <div style="font-size:1.4rem;font-weight:800;color:#14532D;">
                    {today_summary['calories']:,.0f} <span style="font-size:0.85rem;font-weight:600;color:#4D6B59;">/ {current_goal:,} kcal</span>
                </div>
                <div class="goal-track">
                    <div class="goal-fill" style="width:{pct}%;background:{'#1B7F4B' if today_summary['calories'] <= current_goal else '#D97706'};"></div>
                </div>
                <div style="font-size:0.8rem;color:#355945;">
                    🍽️ {today_summary['meal_count']} meal(s) •
                    P: {today_summary['protein_g']:.0f}g •
                    C: {today_summary['carbs_g']:.0f}g •
                    F: {today_summary['fat_g']:.0f}g
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption(
            f"🤖 AI Model: `{MODEL_ID}` (Food-101 ViT)\n\n"
            f"📚 Reference Foods: {len(NUTRITION_DB)} items"
        )


def render_home_page(db: FoodDatabase) -> None:
    """Render the welcome dashboard, introduction, and daily calorie summary."""
    today = db.get_daily_summary()
    goal = db.get_daily_calorie_goal()
    remaining = max(0.0, goal - today["calories"])
    progress_pct = min(100.0, (today["calories"] / max(1, goal)) * 100.0)
    history_df = db.get_history_df()

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-badge">🌿 AI-Powered Nutrition &amp; Meal Tracking</div>
            <div class="hero-title">AI Food Calorie Estimator</div>
            <p class="hero-subtitle">
                Upload a photo of your meal to identify the dish automatically with a pretrained
                Vision Transformer AI model, customize serving size in grams, inspect estimated
                calories and macronutrients, and save your nutrition log to a local SQLite database.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Quick Action Navigation Buttons (All real & functional)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.button(
            "📸 Upload & Recognize Food",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Food Analyzer & Calculator",),
            key="home_cta_analyze",
        )
    with c2:
        st.button(
            "🧮 Open Calorie Calculator",
            use_container_width=True,
            on_click=navigate_to,
            args=("Food Analyzer & Calculator",),
            key="home_cta_calc",
        )
    with c3:
        st.button(
            "🗂️ View Food History",
            use_container_width=True,
            on_click=navigate_to,
            args=("Food History",),
            key="home_cta_history",
        )
    with c4:
        st.button(
            "📊 Nutrition Dashboard",
            use_container_width=True,
            on_click=navigate_to,
            args=("Nutrition Dashboard",),
            key="home_cta_dash",
        )

    st.markdown('<div class="section-heading">📅 Today\'s Calorie & Macro Summary</div>', unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        metric_card(
            "Today's Calories",
            f"{today['calories']:,.0f} kcal",
            f"{progress_pct:.0f}% of {goal:,} kcal goal",
            "🔥",
        )
    with m2:
        metric_card(
            "Remaining Budget",
            f"{remaining:,.0f} kcal",
            f"{today['meal_count']} meal(s) logged today",
            "🎯",
        )
    with m3:
        metric_card(
            "Protein Today",
            f"{today['protein_g']:.1f} g",
            f"Fiber: {today['fiber_g']:.1f} g",
            "💪",
        )
    with m4:
        metric_card(
            "Carbs & Fats",
            f"{today['carbs_g']:.0f}g / {today['fat_g']:.0f}g",
            "Carbohydrates / Fats",
            "🥑",
        )

    st.markdown(
        f"""
        <div class="green-card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.35rem;">
                <span style="font-weight:700;color:#14532D;">Daily Calorie Goal Progress ({today['date']})</span>
                <span style="font-weight:700;color:#1B7F4B;">{today['calories']:,.0f} / {goal:,} kcal</span>
            </div>
            <div class="goal-track">
                <div class="goal-fill" style="width:{progress_pct:.1f}%;background:linear-gradient(90deg,#166534,#22995A);"></div>
            </div>
            <div style="font-size:0.84rem;color:#4D6B59;">
                All displayed calorie and macro figures are approximate nutritional estimates.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1.15, 1])
    with col_left:
        st.markdown('<div class="section-heading">✨ How It Works</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="green-card">
                <p style="margin:0 0 0.65rem 0;"><strong>1. 📸 AI Food Recognition:</strong> Upload a meal image and our pretrained Food-101 Vision Transformer (<code>nateraw/food</code>) identifies the dish with confidence scores.</p>
                <p style="margin:0 0 0.65rem 0;"><strong>2. ⚖️ Gram-Based Calculator:</strong> Fine-tune the serving weight in grams or choose manual food selection anytime from 113 foods.</p>
                <p style="margin:0 0 0.65rem 0;"><strong>3. 🗂️ Persistent SQLite Log:</strong> Save meals with timestamps, meal types, and notes into local SQLite storage.</p>
                <p style="margin:0;"><strong>4. 📊 Visual Nutrition Analytics:</strong> Track daily calorie trends, macro ratios, and meal breakdowns.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_right:
        st.markdown('<div class="section-heading">🕒 Recent Saved Meals</div>', unsafe_allow_html=True)
        if history_df.empty:
            st.markdown(
                """
                <div class="green-card">
                    <p style="margin:0;color:#4D6B59;">
                        No meals saved yet. Click <strong>Upload &amp; Recognize Food</strong> above to analyze your first meal!
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            recent = history_df.head(4)
            for _, row in recent.iterrows():
                st.markdown(
                    f"""
                    <div class="history-card">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div>
                                <span class="meal-tag">{row['meal_type']}</span>
                                <strong>{row['food_name']}</strong>
                            </div>
                            <strong style="color:#1B7F4B;">{row['calories']:,.0f} kcal</strong>
                        </div>
                        <div style="font-size:0.8rem;color:#4D6B59;margin-top:0.3rem;">
                            {row['meal_date']} • {row['serving_grams']:.0f}g •
                            P: {row['protein_g']:.1f}g • C: {row['carbs_g']:.1f}g • F: {row['fat_g']:.1f}g
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_analyzer_and_calculator(db: FoodDatabase) -> None:
    """Render food image upload, AI recognition, manual fallback, and calorie calculator."""
    st.markdown(
        '<div class="section-heading">📸 Food Image Recognition & Calorie Calculator</div>',
        unsafe_allow_html=True,
    )
    render_estimate_disclaimer()

    if st.session_state.meal_saved_banner:
        st.success(st.session_state.meal_saved_banner)
        st.session_state.meal_saved_banner = None

    left_col, right_col = st.columns([1.02, 1.12], gap="large")

    # ---------------- LEFT COLUMN: IMAGE UPLOAD + AI + MANUAL SELECTION ----------------
    with left_col:
        st.markdown("#### 1. Upload Food Photo (AI Recognition)")
        uploaded_file = st.file_uploader(
            "Choose a food image (JPG, JPEG, PNG, WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            help="The pretrained Vision Transformer classifies 101 common dishes automatically.",
        )

        if uploaded_file is not None:
            raw_bytes = uploaded_file.getvalue()
            img_hash = hashlib.sha256(raw_bytes).hexdigest()
            image = Image.open(uploaded_file)

            st.image(
                image,
                caption=f"Uploaded: {uploaded_file.name}",
                use_container_width=True,
            )

            col_re_run, col_model_note = st.columns([1, 1.4])
            with col_re_run:
                rerun_clicked = st.button("🔍 Re-run AI Recognition", use_container_width=True)
            with col_model_note:
                st.caption(f"Model: `{MODEL_ID}`")

            if st.session_state.last_image_hash != img_hash or rerun_clicked:
                with st.spinner("Loading AI model & analyzing food image..."):
                    result = _run_ai_pipeline_safe(image)
                st.session_state.last_image_hash = img_hash
                st.session_state.last_recognition = result

                if result.success and result.predictions:
                    top_pred = result.predictions[0]
                    if top_pred.food_key:
                        set_selected_food(
                            top_pred.food_key,
                            source="AI Recognition",
                            confidence=round(top_pred.confidence * 100.0, 1),
                            use_default_serving=True,
                        )

            rec: Optional[RecognitionResponse] = st.session_state.last_recognition
            if rec is not None:
                if not rec.success:
                    st.error(rec.error_message)
                else:
                    if rec.low_confidence:
                        st.warning(
                            "AI confidence is low for this image. Please verify the predictions "
                            "below or choose the exact food manually."
                        )
                    st.markdown("**Top AI Predictions (click one to select):**")
                    for idx, pred in enumerate(rec.predictions):
                        pct = pred.confidence * 100.0
                        pcol1, pcol2 = st.columns([2.4, 1])
                        with pcol1:
                            badge = "Top Match" if idx == 0 else f"#{idx + 1}"
                            st.markdown(
                                f"""
                                <div class="pred-row">
                                    <span class="pred-name">{badge}: {pred.display_name}</span>
                                    <span class="pred-conf">{pct:.1f}%</span>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                        with pcol2:
                            if pred.food_key:
                                is_selected = st.session_state.selected_food_key == pred.food_key
                                st.button(
                                    "Selected ✓" if is_selected else "Use This",
                                    key=f"pick_pred_{idx}_{pred.food_key}",
                                    use_container_width=True,
                                    type="primary" if is_selected else "secondary",
                                    on_click=set_selected_food,
                                    args=(pred.food_key, "AI Recognition", round(pct, 1), True),
                                )
                            else:
                                st.caption("Not in DB")
        else:
            st.markdown(
                """
                <div class="green-card" style="text-align:center;padding:1.6rem 1rem;">
                    <div style="font-size:2rem;margin-bottom:0.35rem;">🥗📸</div>
                    <strong>Upload a food photo above</strong>
                    <p style="margin:0.35rem 0 0 0;font-size:0.88rem;color:#4D6B59;">
                        Or skip photo upload and use Manual Food Selection below to calculate calories anytime.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("#### 2. Manual Food Selection (Fallback / Override)")
        all_foods = get_all_foods_sorted()
        categories = ["All Categories"] + get_categories()

        selected_category = st.selectbox(
            "Filter by category",
            categories,
            key="manual_category_filter",
        )
        filtered_foods = (
            all_foods
            if selected_category == "All Categories"
            else [f for f in all_foods if f.category == selected_category]
        )

        food_keys = [f.key for f in filtered_foods]
        current_key = st.session_state.selected_food_key
        default_idx = food_keys.index(current_key) if current_key in food_keys else 0

        manual_key = st.selectbox(
            "Choose a food item",
            options=food_keys,
            index=default_idx,
            format_func=lambda k: f"{NUTRITION_DB[k].name} ({NUTRITION_DB[k].calories_per_100g:.0f} kcal / 100g)",
            key="manual_food_selectbox",
        )

        if st.button("Apply Manual Selection", use_container_width=True, key="apply_manual_btn"):
            set_selected_food(manual_key, source="Manual Selection", confidence=None, use_default_serving=True)
            st.rerun()

    # ---------------- RIGHT COLUMN: CALORIE CALCULATOR + SAVE TO SQLITE ----------------
    with right_col:
        st.markdown("#### 3. Calorie & Macronutrient Calculator")
        active_food = get_food_info(st.session_state.selected_food_key)
        if active_food is None:
            st.error("Please select a valid food item.")
            return

        source_badge = st.session_state.recognition_source
        if st.session_state.ai_confidence is not None and source_badge == "AI Recognition":
            source_text = f"🤖 AI Recognition ({st.session_state.ai_confidence:.1f}% confidence)"
        else:
            source_text = "✍️ Manual Selection"

        st.markdown(
            f"""
            <div class="green-card">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.75rem;flex-wrap:wrap;">
                    <div>
                        <span class="meal-tag">{active_food.category}</span>
                        <span class="meal-tag" style="background:#EEF2FF;color:#1E40AF;">{source_text}</span>
                        <h3 style="margin:0.45rem 0 0.25rem 0;color:#14532D;">{active_food.name}</h3>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size:0.78rem;color:#4D6B59;font-weight:600;">PER 100g REFERENCE</div>
                        <div style="font-size:1.15rem;font-weight:800;color:#1B7F4B;">{active_food.calories_per_100g:.0f} kcal</div>
                    </div>
                </div>
                <p style="margin:0.25rem 0 0 0;font-size:0.88rem;color:#355945;">{active_food.description}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**Serving Size (grams)**")
        grams = st.number_input(
            "Enter portion weight in grams",
            min_value=1,
            max_value=3000,
            step=10,
            key="serving_grams",
        )

        # Quick serving presets
        p1, p2, p3, p4, p5 = st.columns(5)
        presets = [
            (p1, "100g", 100),
            (p2, "150g", 150),
            (p3, "200g", 200),
            (p4, f"Std ({active_food.default_serving_g}g)", active_food.default_serving_g),
            (p5, "300g", 300),
        ]
        for idx, (col, label, val) in enumerate(presets):
            with col:
                st.button(
                    label,
                    key=f"preset_g_{idx}",
                    use_container_width=True,
                    on_click=set_serving_grams,
                    args=(val,),
                )

        calc = calculate_nutrition(active_food.key, float(grams))

        k1, k2 = st.columns(2)
        with k1:
            metric_card(
                "Estimated Calories",
                f"{calc['calories']:,.1f} kcal",
                f"For {calc['serving_grams']:.0f} g serving (estimate)",
                "🔥",
            )
        with k2:
            metric_card(
                "Protein",
                f"{calc['protein_g']:.1f} g",
                f"Fiber: {calc['fiber_g']:.1f} g",
                "🥩",
            )

        k3, k4 = st.columns(2)
        with k3:
            metric_card(
                "Carbohydrates",
                f"{calc['carbs_g']:.1f} g",
                f"~{calc['carbs_g'] * 4:.0f} kcal from carbs",
                "🌾",
            )
        with k4:
            metric_card(
                "Fats",
                f"{calc['fat_g']:.1f} g",
                f"~{calc['fat_g'] * 9:.0f} kcal from fats",
                "🫒",
            )

        macro_chart_df = pd.DataFrame(
            [
                {"Macro": "Protein (g)", "Grams": float(calc["protein_g"]), "Color": "#166534"},
                {"Macro": "Carbohydrates (g)", "Grams": float(calc["carbs_g"]), "Color": "#22995A"},
                {"Macro": "Fats (g)", "Grams": float(calc["fat_g"]), "Color": "#6EE7B7"},
                {"Macro": "Fiber (g)", "Grams": float(calc["fiber_g"]), "Color": "#10B981"},
            ]
        )

        bar_chart = (
            alt.Chart(macro_chart_df)
            .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6)
            .encode(
                x=alt.X("Grams:Q", title="Grams (g)"),
                y=alt.Y("Macro:N", sort=None, title=""),
                color=alt.Color(
                    "Macro:N",
                    scale=alt.Scale(
                        domain=["Protein (g)", "Carbohydrates (g)", "Fats (g)", "Fiber (g)"],
                        range=["#14532D", "#1B7F4B", "#4ADE80", "#86EFAC"],
                    ),
                    legend=None,
                ),
                tooltip=["Macro", alt.Tooltip("Grams:Q", format=".1f")],
            )
            .properties(height=180, title="Estimated Macronutrient Profile")
        )
        st.altair_chart(bar_chart, use_container_width=True)

        st.divider()
        st.markdown("#### 4. Save Meal to SQLite History")
        with st.form("save_meal_form", clear_on_submit=False):
            f1, f2 = st.columns(2)
            with f1:
                meal_type = st.selectbox("Meal Type", MEAL_TYPES, index=1)
            with f2:
                meal_date = st.date_input("Meal Date", value=date.today())

            notes = st.text_input(
                "Notes (optional)",
                placeholder="e.g., Homemade lunch, extra sauce, post-workout...",
            )
            submitted = st.form_submit_button(
                "💾 Save Meal to History",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                row_id = db.add_meal(
                    food_key=str(calc["food_key"]),
                    food_name=str(calc["food_name"]),
                    category=str(calc["category"]),
                    serving_grams=float(calc["serving_grams"]),
                    calories=float(calc["calories"]),
                    protein_g=float(calc["protein_g"]),
                    carbs_g=float(calc["carbs_g"]),
                    fat_g=float(calc["fat_g"]),
                    fiber_g=float(calc["fiber_g"]),
                    meal_type=meal_type,
                    meal_date=meal_date.isoformat(),
                    recognition_source=st.session_state.recognition_source,
                    ai_confidence=st.session_state.ai_confidence,
                    notes=notes,
                )
                st.session_state.meal_saved_banner = (
                    f"Saved #{row_id}: {calc['food_name']} ({calc['serving_grams']:.0f}g, "
                    f"~{calc['calories']:,.0f} kcal) to Food History!"
                )
                st.rerun()


def _run_ai_pipeline_safe(image: Image.Image) -> RecognitionResponse:
    """Load the pretrained model once with @st.cache_resource and run inference."""
    try:
        model_bundle = get_cached_ai_pipeline()
    except Exception as exc:
        return RecognitionResponse(
            success=False,
            predictions=[],
            model_id=MODEL_ID,
            low_confidence=False,
            error_message=(
                f"AI model failed to load ({type(exc).__name__}: {exc}). "
                "Please verify your PyTorch/Transformers installation or select the food manually below."
            ),
        )
    return predict_food_from_image(image, top_k=5, model_bundle=model_bundle)


def render_history_page(db: FoodDatabase) -> None:
    """Render persistent SQLite meal history with filtering, CSV export, and deletion."""
    st.markdown('<div class="section-heading">🗂️ Saved Food & Calorie History</div>', unsafe_allow_html=True)
    render_estimate_disclaimer()

    df = db.get_history_df()
    if df.empty:
        st.markdown(
            """
            <div class="green-card" style="text-align:center;padding:2rem;">
                <h3>No Meals Recorded Yet</h3>
                <p style="color:#4D6B59;">
                    Analyze a food image or calculate a meal's calories to start building your SQLite history.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "📸 Go to Food Analyzer & Calculator",
            type="primary",
            on_click=navigate_to,
            args=("Food Analyzer & Calculator",),
        )
        return

    # Filter Controls
    f1, f2, f3 = st.columns([1.4, 1.2, 1.2])
    with f1:
        search_text = st.text_input("Search food or notes", placeholder="e.g., Pizza, Salmon, Lunch...")
    with f2:
        selected_meals = st.multiselect("Filter by meal type", MEAL_TYPES, default=MEAL_TYPES)
    with f3:
        min_d = pd.to_datetime(df["meal_date"]).min().date()
        max_d = pd.to_datetime(df["meal_date"]).max().date()
        date_range = st.date_input("Date range", value=(min_d, max_d))

    filtered = df.copy()
    if selected_meals:
        filtered = filtered[filtered["meal_type"].isin(selected_meals)]
    else:
        filtered = filtered.iloc[0:0]

    if search_text.strip():
        q = search_text.strip().lower()
        filtered = filtered[
            filtered["food_name"].str.lower().str.contains(q, na=False)
            | filtered["notes"].fillna("").str.lower().str.contains(q, na=False)
            | filtered["category"].str.lower().str.contains(q, na=False)
        ]

    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_d, end_d = date_range[0].isoformat(), date_range[1].isoformat()
        filtered = filtered[(filtered["meal_date"] >= start_d) & (filtered["meal_date"] <= end_d)]

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        metric_card("Matching Meals", f"{len(filtered)}", f"Out of {len(df)} total", "🍽️")
    with s2:
        metric_card("Total Calories", f"{filtered['calories'].sum():,.0f} kcal", "Filtered selection", "🔥")
    with s3:
        avg_kcal = filtered["calories"].mean() if not filtered.empty else 0.0
        metric_card("Avg / Meal", f"{avg_kcal:,.0f} kcal", "Estimated average", "⚖️")
    with s4:
        metric_card("Total Protein", f"{filtered['protein_g'].sum():,.1f} g", "Filtered selection", "💪")

    # Export & Clear Controls
    act1, act2 = st.columns([1, 1.4])
    with act1:
        csv_bytes = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Filtered History (CSV)",
            data=csv_bytes,
            file_name="food_calorie_history.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with act2:
        with st.popover("🗑️ Clear All History", use_container_width=True):
            st.warning("This permanently deletes all saved meals from SQLite.")
            confirm_clear = st.checkbox("I understand, delete all records", key="confirm_clear_all")
            if st.button("Confirm Delete All", type="primary", disabled=not confirm_clear, key="clear_all_btn"):
                deleted_count = db.clear_history()
                st.success(f"Deleted {deleted_count} meal record(s).")
                st.rerun()

    st.markdown("### Saved Meal Records")
    if filtered.empty:
        st.info("No records match your current filters.")
        return

    for _, row in filtered.iterrows():
        conf_txt = (
            f" • AI {row['ai_confidence']:.1f}%"
            if pd.notna(row["ai_confidence"]) and row["recognition_source"] == "AI Recognition"
            else ""
        )
        notes_txt = f" • 📝 {row['notes']}" if str(row["notes"]).strip() else ""
        c_info, c_del = st.columns([5.2, 1])
        with c_info:
            st.markdown(
                f"""
                <div class="history-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
                        <div>
                            <span class="meal-tag">{row['meal_type']}</span>
                            <span class="meal-tag" style="background:#F0FDF4;color:#15803D;">{row['category']}</span>
                            <strong style="font-size:1.02rem;">{row['food_name']}</strong>
                            <span style="font-size:0.82rem;color:#4D6B59;">({row['serving_grams']:.0f} g)</span>
                        </div>
                        <div style="font-size:1.08rem;font-weight:800;color:#1B7F4B;">
                            ~{row['calories']:,.0f} kcal
                        </div>
                    </div>
                    <div style="font-size:0.82rem;color:#4D6B59;margin-top:0.35rem;">
                        📅 {row['meal_date']} ({row['created_at']}) •
                        Protein: <strong>{row['protein_g']:.1f}g</strong> •
                        Carbs: <strong>{row['carbs_g']:.1f}g</strong> •
                        Fat: <strong>{row['fat_g']:.1f}g</strong> •
                        Source: {row['recognition_source']}{conf_txt}{notes_txt}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_del:
            st.write("")
            if st.button("🗑️ Delete", key=f"del_meal_{int(row['id'])}", use_container_width=True):
                db.delete_meal(int(row["id"]))
                st.rerun()

    with st.expander("📋 View Full Table"):
        display_cols = [
            "id",
            "meal_date",
            "meal_type",
            "food_name",
            "serving_grams",
            "calories",
            "protein_g",
            "carbs_g",
            "fat_g",
            "recognition_source",
            "notes",
        ]
        st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)


def render_nutrition_dashboard(db: FoodDatabase) -> None:
    """Render comprehensive analytics, totals, charts, and meal summaries."""
    st.markdown('<div class="section-heading">📊 Nutrition Analytics Dashboard</div>', unsafe_allow_html=True)
    render_estimate_disclaimer()

    df = db.get_history_df()
    goal = db.get_daily_calorie_goal()

    if df.empty:
        st.markdown(
            """
            <div class="green-card" style="text-align:center;padding:2rem;">
                <h3>No Nutrition Data to Visualize Yet</h3>
                <p style="color:#4D6B59;">
                    Log at least one meal in the Food Analyzer &amp; Calculator to unlock interactive charts and summaries.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "📸 Analyze Your First Meal",
            type="primary",
            on_click=navigate_to,
            args=("Food Analyzer & Calculator",),
        )
        return

    total_calories = float(df["calories"].sum())
    total_meals = int(len(df))
    unique_days = max(1, int(df["meal_date"].nunique()))
    avg_daily_kcal = total_calories / unique_days
    total_protein = float(df["protein_g"].sum())
    total_carbs = float(df["carbs_g"].sum())
    total_fat = float(df["fat_g"].sum())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        metric_card("Total Recorded Calories", f"{total_calories:,.0f} kcal", f"Across {total_meals} meal(s)", "🔥")
    with k2:
        metric_card("Daily Average", f"{avg_daily_kcal:,.0f} kcal", f"Over {unique_days} active day(s)", "📈")
    with k3:
        metric_card("Total Protein", f"{total_protein:,.1f} g", f"~{total_protein * 4:,.0f} kcal", "💪")
    with k4:
        metric_card("Total Carbs / Fat", f"{total_carbs:,.0f}g / {total_fat:,.0f}g", "Combined recorded macros", "🥗")

    # Charts Row 1: Daily Trend + Macro Distribution
    c_left, c_right = st.columns([1.45, 1])

    with c_left:
        daily_df = (
            df.groupby("meal_date", as_index=False)
            .agg(
                Calories=("calories", "sum"),
                Meals=("id", "count"),
                Protein=("protein_g", "sum"),
                Carbs=("carbs_g", "sum"),
                Fat=("fat_g", "sum"),
            )
            .sort_values("meal_date")
        )

        bars = (
            alt.Chart(daily_df)
            .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#1B7F4B")
            .encode(
                x=alt.X("meal_date:N", title="Date"),
                y=alt.Y("Calories:Q", title="Estimated Calories (kcal)"),
                tooltip=[
                    alt.Tooltip("meal_date:N", title="Date"),
                    alt.Tooltip("Calories:Q", format=",.0f", title="Calories (kcal)"),
                    alt.Tooltip("Meals:Q", title="Meals Logged"),
                ],
            )
        )
        goal_rule = (
            alt.Chart(pd.DataFrame({"goal": [goal]}))
            .mark_rule(color="#D97706", strokeDash=[6, 4], strokeWidth=2)
            .encode(y="goal:Q")
        )
        trend_chart = (bars + goal_rule).properties(
            height=320,
            title=f"Daily Calories vs. Goal ({goal:,} kcal dashed line)",
        )
        st.altair_chart(trend_chart, use_container_width=True)

    with c_right:
        macro_cal_df = pd.DataFrame(
            [
                {"Macro": "Protein", "Grams": total_protein, "Calories": total_protein * 4.0},
                {"Macro": "Carbohydrates", "Grams": total_carbs, "Calories": total_carbs * 4.0},
                {"Macro": "Fats", "Grams": total_fat, "Calories": total_fat * 9.0},
            ]
        )
        donut = (
            alt.Chart(macro_cal_df)
            .mark_arc(innerRadius=58, outerRadius=108)
            .encode(
                theta=alt.Theta("Calories:Q"),
                color=alt.Color(
                    "Macro:N",
                    scale=alt.Scale(
                        domain=["Protein", "Carbohydrates", "Fats"],
                        range=["#14532D", "#22995A", "#86EFAC"],
                    ),
                ),
                tooltip=[
                    "Macro:N",
                    alt.Tooltip("Grams:Q", format=",.1f", title="Total Grams"),
                    alt.Tooltip("Calories:Q", format=",.0f", title="Est. Calories"),
                ],
            )
            .properties(height=320, title="Calorie Share by Macronutrient")
        )
        st.altair_chart(donut, use_container_width=True)

    # Charts Row 2: Calories by Meal Type + Top Foods
    c2_left, c2_right = st.columns(2)

    with c2_left:
        meal_summary_df = (
            df.groupby("meal_type", as_index=False)
            .agg(
                Meals=("id", "count"),
                Total_Calories=("calories", "sum"),
                Avg_Calories=("calories", "mean"),
            )
            .sort_values("Total_Calories", ascending=False)
        )
        meal_chart = (
            alt.Chart(meal_summary_df)
            .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6, color="#22995A")
            .encode(
                x=alt.X("Total_Calories:Q", title="Total Estimated Calories (kcal)"),
                y=alt.Y("meal_type:N", sort="-x", title="Meal Type"),
                tooltip=[
                    alt.Tooltip("meal_type:N", title="Meal Type"),
                    alt.Tooltip("Meals:Q", title="Meals"),
                    alt.Tooltip("Total_Calories:Q", format=",.0f", title="Total kcal"),
                    alt.Tooltip("Avg_Calories:Q", format=",.0f", title="Avg kcal"),
                ],
            )
            .properties(height=270, title="Calories by Meal Type")
        )
        st.altair_chart(meal_chart, use_container_width=True)

    with c2_right:
        top_foods_df = (
            df.groupby("food_name", as_index=False)
            .agg(Times_Logged=("id", "count"), Total_Calories=("calories", "sum"))
            .sort_values("Total_Calories", ascending=False)
            .head(8)
        )
        foods_chart = (
            alt.Chart(top_foods_df)
            .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6, color="#14532D")
            .encode(
                x=alt.X("Total_Calories:Q", title="Total Estimated Calories (kcal)"),
                y=alt.Y("food_name:N", sort="-x", title="Food"),
                tooltip=[
                    alt.Tooltip("food_name:N", title="Food"),
                    alt.Tooltip("Times_Logged:Q", title="Times Logged"),
                    alt.Tooltip("Total_Calories:Q", format=",.0f", title="Total kcal"),
                ],
            )
            .properties(height=270, title="Top Calorie Contributors")
        )
        st.altair_chart(foods_chart, use_container_width=True)

    # Meal Summaries Tables
    st.markdown('<div class="section-heading">📋 Meal Summaries</div>', unsafe_allow_html=True)
    t1, t2 = st.columns(2)
    with t1:
        st.markdown("**Daily Summary**")
        daily_display = daily_df.sort_values("meal_date", ascending=False).rename(
            columns={
                "meal_date": "Date",
                "Meals": "Meals",
                "Calories": "Calories (kcal)",
                "Protein": "Protein (g)",
                "Carbs": "Carbs (g)",
                "Fat": "Fat (g)",
            }
        )
        st.dataframe(daily_display.round(1), use_container_width=True, hide_index=True)

    with t2:
        st.markdown("**Meal Type Breakdown**")
        meal_display = meal_summary_df.rename(
            columns={
                "meal_type": "Meal Type",
                "Meals": "Count",
                "Total_Calories": "Total Calories (kcal)",
                "Avg_Calories": "Avg Calories (kcal)",
            }
        )
        st.dataframe(meal_display.round(1), use_container_width=True, hide_index=True)


def main() -> None:
    """Application entrypoint."""
    inject_custom_css()
    init_session_state()
    db = get_database()
    render_sidebar(db)

    page = st.session_state.nav_page
    if page == "Home":
        render_home_page(db)
    elif page == "Food Analyzer & Calculator":
        render_analyzer_and_calculator(db)
    elif page == "Food History":
        render_history_page(db)
    elif page == "Nutrition Dashboard":
        render_nutrition_dashboard(db)


if __name__ == "__main__":
    main()
