"""Modern green-and-white custom styling for AI Food Calorie Estimator."""

from __future__ import annotations

import streamlit as st


def inject_custom_css() -> None:
    """Inject responsive green-and-white card, badge, and dashboard CSS."""
    st.markdown(
        """
        <style>
        /* Root & Page Layout */
        .stApp {
            background: linear-gradient(180deg, #F4FAF6 0%, #FFFFFF 48%, #F6FBF8 100%);
            color: #12261C;
        }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 3rem;
            max-width: 1200px;
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #EAF6EE 0%, #F7FBF8 100%);
            border-right: 1px solid #D3E9DA;
        }

        .sidebar-brand {
            background: linear-gradient(135deg, #166534 0%, #1B7F4B 60%, #22995A 100%);
            color: #FFFFFF;
            padding: 1.1rem 1rem;
            border-radius: 16px;
            margin-bottom: 1rem;
            box-shadow: 0 8px 20px rgba(22, 101, 52, 0.16);
        }

        .sidebar-brand h2 {
            color: #FFFFFF !important;
            margin: 0;
            font-size: 1.18rem;
            font-weight: 700;
            letter-spacing: -0.01em;
        }

        .sidebar-brand p {
            color: #DCFCE7;
            margin: 0.3rem 0 0 0;
            font-size: 0.82rem;
            line-height: 1.35;
        }

        /* Hero Banner */
        .hero-card {
            background: linear-gradient(135deg, #14532D 0%, #1B7F4B 55%, #2E9E63 100%);
            color: #FFFFFF;
            padding: 2rem 2.1rem;
            border-radius: 22px;
            box-shadow: 0 14px 30px rgba(20, 83, 45, 0.16);
            margin-bottom: 1.4rem;
            position: relative;
            overflow: hidden;
        }

        .hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #ECFDF5;
            padding: 0.28rem 0.75rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-bottom: 0.75rem;
        }

        .hero-title {
            font-size: 2.05rem;
            font-weight: 800;
            line-height: 1.18;
            margin: 0 0 0.55rem 0;
            color: #FFFFFF;
        }

        .hero-subtitle {
            font-size: 1rem;
            line-height: 1.55;
            color: #E2F8EC;
            margin: 0;
            max-width: 760px;
        }

        /* White Metric & Feature Cards */
        .green-card {
            background: #FFFFFF;
            border: 1px solid #D7EBDD;
            border-radius: 18px;
            padding: 1.2rem 1.3rem;
            box-shadow: 0 6px 18px rgba(18, 38, 28, 0.04);
            margin-bottom: 1rem;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }

        .green-card:hover {
            box-shadow: 0 10px 24px rgba(27, 127, 75, 0.09);
        }

        .metric-card {
            background: #FFFFFF;
            border: 1px solid #D5EADC;
            border-top: 4px solid #1B7F4B;
            border-radius: 16px;
            padding: 1.05rem 1.15rem;
            box-shadow: 0 4px 14px rgba(18, 38, 28, 0.04);
            margin-bottom: 0.85rem;
        }

        .metric-label {
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #4D6B59;
            margin-bottom: 0.35rem;
        }

        .metric-value {
            font-size: 1.75rem;
            font-weight: 800;
            color: #12261C;
            line-height: 1.15;
        }

        .metric-sub {
            font-size: 0.82rem;
            color: #1B7F4B;
            margin-top: 0.3rem;
            font-weight: 500;
        }

        /* Section Title */
        .section-heading {
            font-size: 1.25rem;
            font-weight: 700;
            color: #14532D;
            margin: 0.4rem 0 0.85rem 0;
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }

        /* Estimate Disclaimer Banner */
        .estimate-banner {
            background: #ECFDF3;
            border: 1px solid #A7E3BE;
            border-left: 5px solid #1B7F4B;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            color: #14532D;
            font-size: 0.9rem;
            line-height: 1.45;
            margin: 0.75rem 0 1rem 0;
        }

        /* Prediction Pill */
        .pred-row {
            background: #F4FAF6;
            border: 1px solid #D3E9DA;
            border-radius: 12px;
            padding: 0.65rem 0.9rem;
            margin-bottom: 0.45rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .pred-name {
            font-weight: 700;
            color: #12261C;
            font-size: 0.95rem;
        }

        .pred-conf {
            background: #1B7F4B;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 0.78rem;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
        }

        /* Progress Bar */
        .goal-track {
            width: 100%;
            height: 12px;
            background: #E2F2E7;
            border-radius: 999px;
            overflow: hidden;
            margin: 0.55rem 0;
        }

        .goal-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.3s ease;
        }

        /* Buttons */
        .stButton > button {
            border-radius: 11px;
            font-weight: 600;
            border: 1px solid #C6E3D0;
            transition: all 0.15s ease;
        }

        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #166534 0%, #1B7F4B 100%);
            border: none;
            color: #FFFFFF;
            box-shadow: 0 4px 12px rgba(27, 127, 75, 0.22);
        }

        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #14532D 0%, #166534 100%);
            box-shadow: 0 6px 16px rgba(27, 127, 75, 0.28);
        }

        /* History Row Card */
        .history-card {
            background: #FFFFFF;
            border: 1px solid #D7EBDD;
            border-radius: 14px;
            padding: 0.95rem 1.1rem;
            margin-bottom: 0.65rem;
        }

        .meal-tag {
            display: inline-block;
            background: #E6F6EC;
            color: #166534;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.16rem 0.55rem;
            border-radius: 999px;
            margin-right: 0.35rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, subtext: str = "", icon: str = "") -> None:
    """Render a clean green-accented metric card."""
    title_html = f"{icon} {label}".strip()
    sub_html = f'<div class="metric-sub">{subtext}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{title_html}</div>
            <div class="metric-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
