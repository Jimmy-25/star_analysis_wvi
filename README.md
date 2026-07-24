# STAR Rwanda Reading Assessment Dashboard

An interactive Streamlit dashboard analyzing World Vision's STAR (grade 3 reading)
assessment data for Rwanda, following the **STAR Data Analysis Guidance** (Appendix D).

## What's included

- `app.py` — the Streamlit dashboard
- `star_cleaned_data.csv` — cleaned, analysis-ready dataset (derived from the
  `Cleaned_Data` sheet of `wv_Rwanda_STAR_cleaned.xlsx`, with abandoned/summary rows removed)
- `requirements.txt` — Python dependencies

## How to run it

1. Make sure Python 3.9+ is installed.
2. In this folder, install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Launch the dashboard:
   ```
   streamlit run app.py
   ```
4. Your browser will open automatically at `http://localhost:8501`.

> Keep `app.py` and `star_cleaned_data.csv` in the same folder — the app loads the CSV
> from its own directory.

## What the dashboard covers

Following the STAR Data Analysis Guidance, each subtest tab (Letter Identification,
Most Used Words, Decodable Words, Comprehension) shows:
- Average performance for all students (total score + %)
- Average performance by group (Sex, Area Programme, District) with **t-test p-values**
- Span/distribution of scores (histogram)
- Item-level performance (most/least identified items)

Additional tabs cover:
- **Reading Proficiency (CWB)** — the Non-reader / Beginner / Reader-with-comprehension
  tiers and the Child Wellbeing Outcome indicator (horizon indicator C2A.21685 / OIOS 45)
- **Fluency & Accuracy** — words-per-minute and reading accuracy for readers
- **Home Environment** — how home literacy support and ECD attendance relate to outcomes
- **Insights & Recommendations** — auto-generated narrative summary based on the current filters

All charts and numbers update live based on the District / Area Programme / Sex / Age
filters in the sidebar.

## Key methodology notes

- **Sex coding**: the raw data codes sex as 1/2. This dashboard assumes the standard
  Tangerine/STAR convention (1 = Male, 2 = Female). Please verify against your
  enumerator manual/codebook if this matters for your reporting.
- **Reading proficiency tiers** (non-reader/beginner/reader-with-comprehension) and the
  accuracy/fluency fields were already computed in the cleaned workbook and are used as-is.
- Group comparisons use **Welch's t-test** (unequal variances) and, for the three-tier
  proficiency breakdown by sex, a **chi-square test**, both flagged significant at p<0.05.
