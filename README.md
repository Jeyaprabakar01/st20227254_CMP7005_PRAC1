# Hypertension Risk Analytics and Decision-Support Application

**Module:** CMP7005 Programming for Data Analysis (PRAC1), Cardiff Metropolitan University  
**Author:** Jeyaprabakar Elancheliyan (st20227254)  
**Live application:** [https://st20227254-cmp7005-prac1.streamlit.app/](https://st20227254-cmp7005-prac1.streamlit.app/)

This project analyses an anonymised primary care dataset of 5,000 patients to understand which
demographic, lifestyle and clinical factors are associated with hypertension. The findings are
presented in a Jupyter notebook and in a Streamlit application designed for GPs and practice nurses.

> The application is an exploratory and educational tool. It is **not** a diagnostic tool and does
> not predict hypertension for individual patients.

## Repository structure

```
st20227254_CMP7005_PRAC1/
├── data/
│   ├── hypertension_dataset_5000.csv
│   └── hypertension_clean.csv
├── st20227254_CMP7005_PRAC1.ipynb
├── app.py
├── requirements.txt
└── README.md
```

| File | Description |
|---|---|
| `data/hypertension_dataset_5000.csv` | Original patient dataset |
| `data/hypertension_clean.csv` | Cleaned dataset produced by the notebook's `preprocess()` pipeline and used by the app |
| `st20227254_CMP7005_PRAC1.ipynb` | Main notebook: research questions, data understanding, preprocessing, analysis and conclusion |
| `app.py` | Streamlit application (Hypertension Patterns Explorer) |
| `requirements.txt` | Python packages needed for the notebook and the app |

## Project structure

1. **Research motivation:** four research questions on age, salt and alcohol, cardiometabolic markers and combined risk factors.
2. **Data understanding:** structure, data types, missing values, duplicates, unusual values and how the hypertension label is defined.
3. **Preprocessing:** age-band median imputation, encoding of categorical variables and clinically meaningful engineered features (pulse pressure, mean arterial pressure, age bands, BMI categories and a risk-factor count). No scaling is applied.
4. **Analysis:** each key comparison is repeated within age groups, because age is linked to most variables.
5. **Application:** a two-section Streamlit app (Data Overview and Explore Patterns).
6. **Conclusion:** key findings, data handling decisions, application design, contribution, limitations and next steps.

## Running the notebook

Open `st20227254_CMP7005_PRAC1.ipynb` in Google Colab or Jupyter and run all cells from the top.
The notebook loads `data/hypertension_dataset_5000.csv` and saves `data/hypertension_clean.csv` for the app.

## Running the application

The application is deployed on Streamlit Community Cloud and can be opened directly in a browser:
[https://st20227254-cmp7005-prac1.streamlit.app/](https://st20227254-cmp7005-prac1.streamlit.app/)

To run it locally instead, open the repository in GitHub Codespaces (**Code → Codespaces → Create codespace on main**) or on
your own computer, then run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app reads `data/hypertension_clean.csv`, so run the notebook first if that file is missing.

## Key findings

- Hypertension rises with age, from 13.8% at 18-29 to 63.2% at 70+, with the steepest increase between the 50s and 60s.
- Salt intake, physical inactivity and alcohol remain linked to hypertension among patients of the same age.
- Risk factors add up: patients aged 60+ with three or more modifiable risk factors have a 93.0% hypertension rate, compared with 32.6% for those with none.
- Waist circumference separates patients with and without hypertension better than any other clinical marker.
- The dataset labels hypertension at 130/80 mmHg. Under the UK 140/90 mmHg threshold, prevalence falls from 35.0% to 12.1%, but the same factors remain the strongest.

## Limitations

The data is cross-sectional, so the results show associations rather than causes. Each patient has a
single blood pressure reading, lifestyle answers are self-reported, and the findings describe this
dataset only.
