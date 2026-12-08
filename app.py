"""
Hypertension Patterns Explorer (CMP7005 PRAC1, Task 3)

A decision-support and educational tool that helps GPs and practice nurses understand
hypertension patterns in their patient population. It is NOT a diagnostic tool and does
not predict hypertension for individual patients.

Section 1, Data Overview: what the patient population is like and how the data was prepared.
Section 2, Explore Patterns: interactive views of the main patterns found in the analysis.

Run with:  streamlit run app.py
Data:      hypertension_clean.csv, produced by the preprocess() pipeline in the notebook.
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------- settings

DATA_FILE = "hypertension_clean.csv"
APP_DIR = Path(__file__).resolve().parent
DATA_LOCATIONS = [APP_DIR / DATA_FILE, APP_DIR / "data" / DATA_FILE,
                  APP_DIR.parent / DATA_FILE, APP_DIR.parent / "data" / DATA_FILE]

OUTCOME = "Hypertension_Flag"            # 1 = hypertension, 0 = none (dataset label)
AGE_BAND_ORDER = ["18-29", "30-39", "40-49", "50-59", "60-69", "70+"]
AGE_GROUP_EDGES = [18, 40, 60, float("inf")]
AGE_GROUP_ORDER = ["18-39", "40-59", "60+"]
AGE_GROUP_COLOURS = ["#9ec5f0", "#4a8fdd", "#1c4f8f"]        # light to dark = younger to older
STATUS_COLOURS = {"No hypertension": "#4a8fdd", "Hypertension": "#e8833a"}
ALL_AGES_COLOUR = "#8c8c8c"
MIN_GROUP_SIZE = 30          # groups smaller than this are flagged as unreliable

# Lifestyle factors: display name -> (column, level order)
LIFESTYLE_FACTORS = {
    "Salt intake": ("Salt_Intake", ["Low", "Normal", "High", "Very High"]),
    "Alcohol consumption": ("Alcohol_Consumption", ["None", "Occasional", "Moderate", "Heavy"]),
    "Physical activity": ("Physical_Activity", ["Sedentary", "Light", "Moderate", "Active"]),
    "Smoking status": ("Smoking_Status", ["Never", "Former", "Current"]),
    "Stress level": ("Stress_Level", ["Low", "Moderate", "High", "Very High"]),
}

# Clinical markers: display name -> (column, unit)
CLINICAL_MARKERS = {
    "Waist circumference": ("Waist_Circumference_cm", "cm"),
    "BMI": ("BMI", "kg/m²"),
    "Fasting glucose": ("Fasting_Glucose_mg_dL", "mg/dL"),
    "Cholesterol": ("Cholesterol_mg_dL", "mg/dL"),
    "Creatinine": ("Creatinine_mg_dL", "mg/dL"),
    "Sleep": ("Sleep_Hours", "hours"),
}

REQUIRED_COLUMNS = (
    ["Age", "Age_Band", "Gender", "Family_History_HTN", "BMI_Category", "Alcohol_Imputed",
     "Risk_Factor_Group", OUTCOME]
    + [col for col, _ in LIFESTYLE_FACTORS.values()]
    + [col for col, _ in CLINICAL_MARKERS.values()]
)

# ----------------------------------------------------------------------------- data


@st.cache_data
def load_data():
    """Load the cleaned dataset and add the three broad age groups used for fair comparisons."""
    path = next((p for p in DATA_LOCATIONS if p.exists()), None)
    if path is None:
        return None, f"`{DATA_FILE}` was not found. Run the notebook first so it saves the cleaned data."
    # keep_default_na=False stops pandas reading the alcohol level "None" as a missing value
    df = pd.read_csv(path, keep_default_na=False, na_values=[""])
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return None, f"`{DATA_FILE}` is missing these columns: {', '.join(missing)}"
    df["Age_Group"] = pd.cut(df["Age"], bins=AGE_GROUP_EDGES, labels=AGE_GROUP_ORDER,
                             right=False).astype(str)
    df["Risk_Factor_Group"] = df["Risk_Factor_Group"].astype(str)
    return df, None


# ----------------------------------------------------------------------------- main


def main():
    st.set_page_config(page_title="Hypertension Patterns Explorer", page_icon="🩺", layout="wide")
    st.title("Hypertension Patterns Explorer")
    st.info("Decision-support and educational tool for clinical staff. It shows patterns across "
            "patient groups and is **not** for diagnosing or predicting hypertension in "
            "individual patients.", icon="ℹ️")

    df_all, error = load_data()
    if error:
        st.error(error)
        st.stop()

    overview, explore = st.tabs(["1. Data Overview", "2. Explore Patterns"])
    with overview:
        st.caption(f"{len(df_all):,} patient records loaded. Data Overview in progress.")
    with explore:
        st.caption("Explore Patterns in progress.")


if __name__ == "__main__":
    main()
