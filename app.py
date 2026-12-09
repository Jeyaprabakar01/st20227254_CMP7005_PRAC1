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


def rate_by(df, col, order, outcome=OUTCOME):
    """Hypertension % and patient count for each level of a column, in the given order."""
    table = (df[df[col].isin(order)].groupby(col)[outcome]
             .agg(rate="mean", patients="size").reindex(order).reset_index())
    table["rate"] = table["rate"] * 100
    table["patients"] = table["patients"].fillna(0).astype(int)
    return table


def rate_by_age_group(df, col, order, outcome=OUTCOME):
    """Hypertension % for each level, within each broad age group plus all ages (long format)."""
    parts = []
    for group in AGE_GROUP_ORDER + ["All ages"]:
        subset = df if group == "All ages" else df[df["Age_Group"] == group]
        parts.append(rate_by(subset, col, order, outcome).assign(**{"Age group": group}))
    return pd.concat(parts, ignore_index=True)


def pct(value):
    return "n/a" if pd.isna(value) else f"{value:.1f}%"


def share(mask):
    """Percentage of patients for which a condition is true."""
    return mask.mean() * 100


def small_group_note(table):
    """Warn when any group in the current selection is too small to trust."""
    small = table[(table["patients"] > 0) & (table["patients"] < MIN_GROUP_SIZE)]
    if not small.empty:
        st.caption(f"⚠️ Some groups have fewer than {MIN_GROUP_SIZE} patients in this selection, "
                   "so their rates are unreliable. Widen the filters to compare them fairly.")


def numbers_table(table):
    with st.expander("Show the numbers"):
        st.dataframe(table.rename(columns={"rate": "% with hypertension", "patients": "Patients"})
                     .round(1), hide_index=True, width="stretch")

# ----------------------------------------------------------------------------- charts


def rate_bar_chart(table, col, x_title):
    """Bar chart of hypertension % by level, on a fixed 0 to 100% scale."""
    return (alt.Chart(table).mark_bar(color="#4a8fdd").encode(
        x=alt.X(f"{col}:N", sort=list(table[col]), title=x_title, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="% with hypertension", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip(f"{col}:N", title=x_title),
                 alt.Tooltip("rate:Q", title="% with hypertension", format=".1f"),
                 alt.Tooltip("patients:Q", title="Patients")],
    ).properties(height=320))


def rate_line_chart(table, col, x_title):
    """One line per age group, plus a dashed grey line for all ages."""
    colours = alt.Scale(domain=AGE_GROUP_ORDER + ["All ages"],
                        range=AGE_GROUP_COLOURS + [ALL_AGES_COLOUR])
    return (alt.Chart(table).mark_line(point=True).encode(
        x=alt.X(f"{col}:N", sort=list(dict.fromkeys(table[col])), title=x_title,
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="% with hypertension", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("Age group:N", scale=colours, sort=AGE_GROUP_ORDER + ["All ages"]),
        strokeDash=alt.condition(alt.datum["Age group"] == "All ages",
                                 alt.value([5, 4]), alt.value([1, 0])),
        tooltip=["Age group:N", alt.Tooltip(f"{col}:N", title=x_title),
                 alt.Tooltip("rate:Q", title="% with hypertension", format=".1f"),
                 alt.Tooltip("patients:Q", title="Patients")],
    ).properties(height=340))

# ----------------------------------------------------------------------------- section 1


def show_data_overview(df):
    st.header("What is our patient population like?")

    # Summary statistics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patients", f"{len(df):,}")
    c2.metric("With hypertension", pct(share(df[OUTCOME] == 1)))
    c3.metric("Age range", f"{df['Age'].min():.0f} to {df['Age'].max():.0f}",
              help=f"Median age {df['Age'].median():.0f} years")
    c4.metric("Female / Male", f"{share(df['Gender'] == 'Female'):.0f}% / "
                               f"{share(df['Gender'] == 'Male'):.0f}%")

    # Baseline pattern and key characteristics, side by side
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Hypertension by age")
        bands = rate_by(df, "Age_Band", AGE_BAND_ORDER)
        st.altair_chart(rate_bar_chart(bands, "Age_Band", "Age band"), width="stretch")
        shown = bands.dropna(subset=["rate"])
        st.caption(f"The hypertension rate goes from {pct(shown.iloc[0]['rate'])} at "
                   f"{shown.iloc[0]['Age_Band']} to {pct(shown.iloc[-1]['rate'])} at "
                   f"{shown.iloc[-1]['Age_Band']}. Age is linked to most other factors, so the "
                   "Explore Patterns section compares patients within age groups.")
    with right:
        st.subheader("Key characteristics")
        profile = pd.DataFrame({
            "Characteristic": [
                "Overweight or obese (BMI 25+)", "Family history of hypertension",
                "High or very high salt intake", "Sedentary", "Current smoker",
                "Two or more modifiable risk factors"],
            "% of patients": [
                share(df["BMI_Category"].isin(["Overweight", "Obese"])),
                share(df["Family_History_HTN"] == "Yes"),
                share(df["Salt_Intake"].isin(["High", "Very High"])),
                share(df["Physical_Activity"] == "Sedentary"),
                share(df["Smoking_Status"] == "Current"),
                share(df["Risk_Factor_Group"].isin(["2", "3+"]))],
        }).round(1)
        st.dataframe(profile, hide_index=True, width="stretch")
        st.caption("Modifiable risk factors counted: high salt, heavy alcohol, sedentary "
                   "lifestyle and current smoking.")

    # Data quality and preprocessing
    st.subheader("How the data was prepared, and why it matters")
    imputed = [c for c in df.columns if c.endswith("_Imputed") and c != "Alcohol_Imputed"]
    filled = int(df[imputed].sum().sum()) if imputed else 0
    unknown = int((df["Salt_Intake"] == "Unknown").sum() + (df["Stress_Level"] == "Unknown").sum())
    st.markdown(f"""
| Decision | Why it matters for interpreting the charts |
|---|---|
| Missing alcohol answers ({share(df['Alcohol_Imputed'] == 1):.1f}% of patients) recoded as 'None' | The form had no non-drinker option. This is an assumption, so the alcohol view lets you exclude these patients |
| Missing salt and stress answers ({unknown} values) kept as 'Unknown' | Too few to guess safely. They are left out of the charts |
| Missing clinical values ({filled} values) filled with the median of the same age band | Patients with missing values were younger, so an overall median would have overstated their values |
| No patients removed and no values rescaled | All figures describe the full population in real clinical units |
""")

    # What clinicians should know before exploring
    st.subheader("Before you explore: limitations")
    st.markdown("""
- **Hypertension label:** the dataset labels hypertension at 130/80 mmHg, the threshold in the
  [2017 ACC/AHA guideline](https://www.ahajournals.org/doi/10.1161/HYP.0000000000000065). UK practice
  uses 140/90 mmHg ([NICE NG136](https://www.nice.org.uk/guidance/ng136)), so rates here are higher
  than a UK clinic would record.
- **Blood pressure is not shown as a factor:** hypertension is defined from the readings, so that
  comparison would be circular.
- **Associations, not causes:** the data is a single snapshot, and lifestyle answers are self-reported.
- **Small groups:** rates from fewer than 30 patients are unstable and are flagged under each chart.
- **This population only:** patterns may not match other clinics and must not be applied to
  individual patients.
""")

# ----------------------------------------------------------------------------- section 2


def explore_lifestyle(df):
    c1, c2 = st.columns([2, 1])
    name = c1.selectbox("Factor", list(LIFESTYLE_FACTORS))
    by_age = c2.toggle("Compare within age groups", value=True,
                       help="Age is linked to most factors. Comparing within age groups "
                            "stops age from creating or hiding a pattern.")
    col, order = LIFESTYLE_FACTORS[name]

    data = df
    if col == "Alcohol_Consumption" and st.checkbox(
            "Exclude patients whose alcohol use was not recorded",
            help="Their missing answers were recoded as 'None'. Tick to check the pattern "
                 "without that assumption."):
        data = df[df["Alcohol_Imputed"] == 0]
        order = [lvl for lvl in order if lvl != "None"]

    if by_age:
        table = rate_by_age_group(data, col, order)
        st.altair_chart(rate_line_chart(table, col, name), width="stretch")
        gaps = table[table["Age group"] != "All ages"].pivot(index="Age group", columns=col,
                                                              values="rate")
        within_gap = (gaps[order[-1]] - gaps[order[0]]).mean()
    else:
        table = rate_by(data, col, order)
        st.altair_chart(rate_bar_chart(table, col, name), width="stretch")
        within_gap = None

    overall = rate_by(data, col, order)
    low, high = overall.iloc[0], overall.iloc[-1]
    overall_gap = high["rate"] - low["rate"]
    text = (f"Overall, {pct(high['rate'])} of patients with '{high[col]}' {name.lower()} have "
            f"hypertension, compared with {pct(low['rate'])} with '{low[col]}'.")
    if within_gap is not None and pd.notna(within_gap):
        higher = order[-1] if within_gap > 0 else order[0]
        text += (f" Within the same age group, patients with '{higher}' {name.lower()} have a rate "
                 f"{abs(within_gap):.1f} points higher on average, compared with a "
                 f"{abs(overall_gap):.1f}-point gap overall. If the within-age gap is much smaller "
                 "than the overall gap, age explains much of the pattern.")
    st.caption(text)
    small_group_note(table)
    numbers_table(table)


def explore_clinical(df):
    name = st.selectbox("Marker", list(CLINICAL_MARKERS))
    col, unit = CLINICAL_MARKERS[name]

    data = df[["Age_Group", col, OUTCOME]].copy()
    data["Status"] = data[OUTCOME].map({1: "Hypertension", 0: "No hypertension"})
    chart = (alt.Chart(data).mark_boxplot(extent=1.5, size=28).encode(
        x=alt.X("Age_Group:N", sort=AGE_GROUP_ORDER, title="Age group", axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Status:N", sort=list(STATUS_COLOURS)),
        y=alt.Y(f"{col}:Q", title=f"{name} ({unit})", scale=alt.Scale(zero=False)),
        color=alt.Color("Status:N", scale=alt.Scale(domain=list(STATUS_COLOURS),
                                                    range=list(STATUS_COLOURS.values()))),
    ).properties(height=360))
    st.altair_chart(chart, width="stretch")

    medians = data.pivot_table(index="Age_Group", columns="Status", values=col,
                               aggfunc="median").reindex(AGE_GROUP_ORDER)
    if set(STATUS_COLOURS) <= set(medians.columns):
        gap = (medians["Hypertension"] - medians["No hypertension"]).dropna()
        if not gap.empty:
            label = name if name.isupper() else name.lower()
            dp = 2 if data[col].median() < 10 else 1      # small-valued markers need more decimals
            st.caption(f"Within each age group, the median {label} of patients with "
                       f"hypertension differs from those without by {gap.min():+.{dp}f} to "
                       f"{gap.max():+.{dp}f} {unit}. Boxes show the middle 50% of patients and the "
                       "line is the median.")
    with st.expander("Show the numbers"):
        st.dataframe(medians.round(1), width="stretch")


def explore_combined_risk(df):
    st.markdown("Each patient is counted for high or very high salt, heavy alcohol, a sedentary "
                "lifestyle and current smoking (0 to 4, with 3 and 4 grouped as 3+).")
    order = ["0", "1", "2", "3+"]
    table = rate_by_age_group(df, "Risk_Factor_Group", order)
    st.altair_chart(rate_line_chart(table, "Risk_Factor_Group", "Number of risk factors"),
                    width="stretch")
    overall = rate_by(df, "Risk_Factor_Group", order)
    zero, most = overall.iloc[0], overall.dropna(subset=["rate"]).iloc[-1]
    st.caption(f"Overall, {pct(zero['rate'])} of patients with no listed risk factors have "
               f"hypertension, compared with {pct(most['rate'])} of those with "
               f"{most['Risk_Factor_Group']}. A line that climbs inside every age group suggests "
               "risk builds up, not just that patients with more factors are older.")
    small_group_note(table)
    numbers_table(table)


EXPLORE_VIEWS = {
    "Lifestyle factors": explore_lifestyle,
    "Clinical markers": explore_clinical,
    "Combined risk factors": explore_combined_risk,
}


def show_explore_patterns(df_all):
    st.header("Explore patterns")
    st.markdown("Choose a patient group, then a pattern to explore.")

    c1, c2, c3 = st.columns(3)
    age_bands = c1.multiselect("Age band", AGE_BAND_ORDER, default=AGE_BAND_ORDER)
    genders = c2.multiselect("Gender", ["Female", "Male"], default=["Female", "Male"])
    family = c3.multiselect("Family history of hypertension", ["Yes", "No"], default=["Yes", "No"])

    df = df_all[df_all["Age_Band"].isin(age_bands) & df_all["Gender"].isin(genders)
                & df_all["Family_History_HTN"].isin(family)]
    if df.empty:
        st.warning("No patients match these filters. Select at least one option in each filter.")
        return
    st.caption(f"Showing {len(df):,} of {len(df_all):,} patients, of whom "
               f"{pct(share(df[OUTCOME] == 1))} have hypertension.")

    view = st.radio("Pattern", list(EXPLORE_VIEWS), horizontal=True)
    EXPLORE_VIEWS[view](df)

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
        show_data_overview(df_all)
    with explore:
        show_explore_patterns(df_all)


if __name__ == "__main__":
    main()