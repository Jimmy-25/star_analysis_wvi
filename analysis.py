import streamlit as st
import pandas as pd
import numpy as np
from scipy import stats
import plotly.express as px
import plotly.graph_objects as go
import os

# ----------------------------------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="STAR Rwanda Reading Assessment Dashboard",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRIMARY = "#1f4e79"
ACCENT = "#e07b39"
GREEN = "#2e8b57"
GREY = "#8a8a8a"

st.markdown(
    """
    <style>
    .metric-card {background-color:#f5f7fa; border-radius:10px; padding:14px; border:1px solid #e3e7ec;}
    .insight-box {background-color:#eef5ee; border-left:5px solid #2e8b57; padding:12px 16px; border-radius:6px; margin-bottom:10px;}
    .rec-box {background-color:#fdf2e9; border-left:5px solid #e07b39; padding:12px 16px; border-radius:6px; margin-bottom:10px;}
    h1, h2, h3 {color:#1f4e79;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# DATA LOADING
# ----------------------------------------------------------------------------
DATA_PATH = os.path.join(os.path.dirname(__file__), "star_cleaned_data.csv")

LETTER_COLS = [f"letter_{i}" for i in range(24)]
MUW_COLS = [f"muw_{i}" for i in range(1, 11)]
DCW_COLS = [f"dcw_{i}" for i in range(1, 11)]

RENAME_MAP = {
    "loc.District_label": "District",
    "loc.Area_Programme_label": "Area_Programme",
    "loc.School_label": "School",
}
PCT_COLS = ["ltrspct", "muwpct", "dcwpct", "readpct", "comppct"]
NEG_CLEAN_COLS = LETTER_COLS + MUW_COLS + DCW_COLS + ["ltrstot", "muwtot", "dcwtot", "readtot", "wpmc"]
NUMERIC_COLS = NEG_CLEAN_COLS + [f"comp{i}" for i in range(1, 6)] + \
    ["comptot", "reader", "nonreader", "beginner", "rwc", "age", "ecdattend",
     "seeread", "helpstudy", "read2u", "story2u", "booktype_storybk"]

@st.cache_data
def load_data(uploaded_file):
    """Load and lightly clean a STAR Cleaned_Data file (.xlsx or .csv)."""
    if uploaded_file.name.lower().endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        xls = pd.ExcelFile(uploaded_file)
        sheet = "Cleaned_Data" if "Cleaned_Data" in xls.sheet_names else xls.sheet_names[0]
        df = pd.read_excel(xls, sheet_name=sheet)
        if "_id" in df.columns:
            df = df.loc[df["_id"].notna()].copy()

    df.rename(columns={k: v for k, v in RENAME_MAP.items() if k in df.columns}, inplace=True)

    if "sex_label" not in df.columns and "sex" in df.columns:
        df["sex_label"] = df["sex"].map({1: "Male", 2: "Female"})
    for c in ["District", "Area_Programme"]:
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip()
    for c in NUMERIC_COLS:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in NEG_CLEAN_COLS:
        if c in df.columns:
            df.loc[df[c] < 0, c] = np.nan
    for c in PCT_COLS:
        if c in df.columns:
            df[c] = df[c].clip(lower=0, upper=1)
    return df


st.sidebar.title("STAR Dashboard")
st.sidebar.markdown("### Upload your data")
uploaded_file = st.sidebar.file_uploader(
    "Upload the STAR `Cleaned_Data` file (.xlsx or .csv)", type=["xlsx", "csv"]
)

if uploaded_file is None:
    st.title("STAR Reading Assessment Dashboard")
    st.info("Please upload your STAR **Cleaned_Data** file (.xlsx or .csv) in the sidebar to begin the analysis.")
    st.stop()

try:
    df_all = load_data(uploaded_file)
except Exception as e:
    st.error(f"Could not read this file: {e}")
    st.stop()

required_cols = {"reader", "nonreader", "beginner", "rwc", "ltrspct", "sex_label", "District", "Area_Programme", "age"}
missing = required_cols - set(df_all.columns)
if missing:
    st.error(f"This file is missing expected STAR columns: {', '.join(sorted(missing))}. "
             f"Please upload a STAR `Cleaned_Data` export.")
    st.stop()

st.sidebar.success(f"✅ Loaded {len(df_all):,} student records.")
st.sidebar.markdown("### Filter the data")

districts = sorted(df_all["District"].dropna().unique().tolist())
sel_districts = st.sidebar.multiselect("District", districts, default=districts)

df_d = df_all[df_all["District"].isin(sel_districts)]
aps = sorted(df_d["Area_Programme"].dropna().unique().tolist())
sel_aps = st.sidebar.multiselect("Area Programme (AP)", aps, default=aps)

sexes = sorted(df_all["sex_label"].dropna().unique().tolist())
sel_sex = st.sidebar.multiselect("Sex", sexes, default=sexes)

age_min, age_max = int(df_all["age"].min()), int(df_all["age"].max())
sel_age = st.sidebar.slider("Age range", age_min, age_max, (age_min, age_max))

df = df_all[
    df_all["District"].isin(sel_districts)
    & df_all["Area_Programme"].isin(sel_aps)
    & df_all["sex_label"].isin(sel_sex)
    & df_all["age"].between(sel_age[0], sel_age[1])
].copy()

st.sidebar.markdown("---")
st.sidebar.metric("Students in current selection", f"{len(df):,}", help="Out of {:,} total".format(len(df_all)))
st.sidebar.markdown(
    "Built from World Vision's **STAR** (grade 3 reading) tool, following the "
    "*STAR Data Analysis Guidance* (Appendix D)."
)

if len(df) == 0:
    st.warning("No students match the current filter selection. Please widen your filters.")
    st.stop()


# ----------------------------------------------------------------------------
# SIDEBAR FILTERS
# ----------------------------------------------------------------------------
st.sidebar.title(" STAR Dashboard Filters")
st.sidebar.caption("Filter the data — every chart below updates automatically.")

districts = sorted(df_all["District"].dropna().unique().tolist())
sel_districts = st.sidebar.multiselect("District", districts, default=districts)

df_d = df_all[df_all["District"].isin(sel_districts)]
aps = sorted(df_d["Area_Programme"].dropna().unique().tolist())
sel_aps = st.sidebar.multiselect("Area Programme (AP)", aps, default=aps)

sexes = sorted(df_all["sex_label"].dropna().unique().tolist())
sel_sex = st.sidebar.multiselect("Sex", sexes, default=sexes)

age_min, age_max = int(df_all["age"].min()), int(df_all["age"].max())
sel_age = st.sidebar.slider("Age range", age_min, age_max, (age_min, age_max))

df = df_all[
    df_all["District"].isin(sel_districts)
    & df_all["Area_Programme"].isin(sel_aps)
    & df_all["sex_label"].isin(sel_sex)
    & df_all["age"].between(sel_age[0], sel_age[1])
].copy()

st.sidebar.markdown("---")
st.sidebar.metric("Students in current selection", f"{len(df):,}", help="Out of {:,} total".format(len(df_all)))
st.sidebar.markdown(
    "Built from World Vision's **STAR** (grade 3 reading) tool, following the "
    "*STAR Data Analysis Guidance* (Appendix D)."
)

if len(df) == 0:
    st.warning("No students match the current filter selection. Please widen your filters.")
    st.stop()

# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def sig_stars(p):
    if pd.isna(p):
        return ""
    if p < 0.001:
        return "p<0.001 ***"
    if p < 0.01:
        return "p<0.01 **"
    if p < 0.05:
        return "p<0.05 *"
    return "not significant"


def group_summary(data, metric, group_col):
    """Mean, n, std for metric by group_col."""
    g = data.groupby(group_col)[metric].agg(["mean", "count", "std"]).reset_index()
    g.columns = [group_col, "Mean", "N", "Std"]
    return g.sort_values("Mean", ascending=False)


def two_group_ttest(data, metric, group_col, g1, g2):
    a = data.loc[data[group_col] == g1, metric].dropna()
    b = data.loc[data[group_col] == g2, metric].dropna()
    if len(a) < 2 or len(b) < 2:
        return None
    t, p = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
    return {
        "group1": g1, "mean1": a.mean(), "n1": len(a),
        "group2": g2, "mean2": b.mean(), "n2": len(b),
        "t": t, "p": p,
    }


def metric_block(data, total_col, pct_col, out_of, label):
    """Render the standard 'average performance for all students' block."""
    c1, c2, c3 = st.columns(3)
    n = data[total_col].notna().sum()
    c1.metric(f"Students assessed on {label}", f"{n:,}")
    c2.metric(f"Average total score (out of {out_of})", f"{data[total_col].mean():.1f}")
    c3.metric("Average percentage correct", f"{data[pct_col].mean()*100:.1f}%")


def group_bar(data, metric, group_col, title, pct=False):
    g = group_summary(data, metric, group_col)
    if pct:
        g["Mean_display"] = g["Mean"] * 100
        y_label = "Average % correct"
        text_fmt = g["Mean_display"].round(1).astype(str) + "%"
    else:
        g["Mean_display"] = g["Mean"]
        y_label = "Average score"
        text_fmt = g["Mean_display"].round(1)
    fig = px.bar(
        g, x=group_col, y="Mean_display", text=text_fmt,
        color="Mean_display", color_continuous_scale="Teal",
        title=title, labels={"Mean_display": y_label},
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(coloraxis_showscale=False, height=420, xaxis_tickangle=-40)
    st.plotly_chart(fig, use_container_width=True)
    return g


def histogram_span(data, pct_col, title, nbins=10):
    d = data[pct_col].dropna() * 100
    if len(d) == 0:
        st.info("No data available for this histogram with current filters.")
        return
    edges = list(range(0, 101, 10)) + [101]  # 11 edges -> 10 bins
    labels = [f"{edges[i]}-{edges[i+1]-1}%" for i in range(len(edges) - 1)]
    labels[-1] = "90-100%"
    cut = pd.cut(d, bins=edges, labels=labels, right=False, include_lowest=True)
    counts = cut.value_counts().reindex(labels).fillna(0)
    pct = (counts / counts.sum() * 100).round(1)
    fig = px.bar(
        x=pct.index, y=pct.values, text=pct.values,
        labels={"x": "Percent of items correct", "y": "% of students"},
        title=f"{title} (N={len(d):,})",
        color=pct.values, color_continuous_scale="Blues",
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(coloraxis_showscale=False, height=420)
    st.plotly_chart(fig, use_container_width=True)


def item_difficulty(data, cols, label_prefix):
    perf = data[cols].mean(skipna=True).sort_values(ascending=False)
    perf_df = pd.DataFrame({
        "Item": [f"{label_prefix} {c.split('_')[-1]}" for c in perf.index],
        "raw": perf.index,
        "% Correct": (perf.values * 100).round(1),
    })
    return perf_df


def item_bar(perf_df, title, top=True, n=8, color=GREEN):
    d = perf_df.sort_values("% Correct", ascending=not top).head(n)
    d = d.sort_values("% Correct", ascending=True)
    fig = px.bar(
        d, x="% Correct", y="Item", orientation="h", text="% Correct",
        title=title, color_discrete_sequence=[color],
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(height=320, xaxis_range=[0, 105])
    st.plotly_chart(fig, use_container_width=True)


TABS = st.tabs([
    " Overview",
    " Letter ID",
    " Most Used Words",
    " Decodable Words",
    " Comprehension",
    " Reading Proficiency (CWB)",
    " Fluency & Accuracy",
    " Home Environment",
    " Insights & Recommendations",
])

# ============================================================================
# TAB 0 — OVERVIEW
# ============================================================================
with TABS[0]:
    st.title("STAR Reading Assessment — Rwanda")
    st.caption(
        "Grade 3 reading assessment data, "
        "use the filters on the left to explore "
        "specific districts, Area Programmes, sexes, or age groups."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students (filtered)", f"{len(df):,}")
    c2.metric("Districts", df["District"].nunique())
    c3.metric("Area Programmes", df["Area_Programme"].nunique())
    c4.metric("Schools", df["School"].nunique())

    c1, c2, c3 = st.columns(3)
    with c1:
        fig = px.pie(df, names="sex_label", title="Sex distribution", hole=0.45,
                     color_discrete_sequence=[PRIMARY, ACCENT])
        fig.update_layout(height=340)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        age_counts = df["age"].value_counts().sort_index()
        fig = px.bar(x=age_counts.index, y=age_counts.values, title="Age distribution",
                     labels={"x": "Age (years)", "y": "Number of students"},
                     color_discrete_sequence=[PRIMARY])
        fig.update_layout(height=340)
        st.plotly_chart(fig, use_container_width=True)
    with c3:
        ecd = df["ecdattend"].map({1: "Attended ECD", 0: "Did not attend"}).value_counts()
        fig = px.pie(names=ecd.index, values=ecd.values, title="Early Childhood Development (ECD) attendance",
                     hole=0.45, color_discrete_sequence=[GREEN, GREY])
        fig.update_layout(height=340)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Students by District and Area Programme")
    counts = df.groupby(["District", "Area_Programme"]).size().reset_index(name="Students")
    fig = px.treemap(counts, path=["District", "Area_Programme"], values="Students",
                      color="Students", color_continuous_scale="Teal",
                      title="Sample distribution across Districts / APs")
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)

    with st.expander("ℹ️ About this dataset & methodology notes"):
        st.markdown("""
- **Source:** World Vision STAR (Grade 3 reading) assessment, Rwanda, cleaned dataset (`Cleaned_Data` sheet).
- **N = {:,}** valid student records after removing abandoned/duplicate assessments (see the workbook's `Cleaning_Log`).
- **Sex coding:** the raw file codes sex as 1/2. We apply the standard Tangerine/STAR convention **1 = Male, 2 = Female**. If your organization uses the reverse coding, this is the one assumption in this dashboard worth double-checking against your enumerator manual.
- **Subtests:** Letter Identification (24 items), Most Used Words (10 items), Decodable Words (10 items), a reading passage (with a reader/non-reader classification), and 5 literal comprehension questions (only for children classified as "readers").
- **Reading proficiency tiers** (Non-reader / Beginner reader / Reader with comprehension) and the accuracy/fluency fields were already pre-computed in the cleaned workbook, consistent with the STAR Data Analysis Guidance, and are used as-is here.
- Statistical comparisons use **Welch's t-test** (does not assume equal variances), consistent with the guide's instruction to report **p-values** for group differences, with significance at p<0.05.
""".format(len(df_all)))

# ============================================================================
# TAB 1 — LETTER IDENTIFICATION
# ============================================================================
with TABS[1]:
    st.header("Letter Identification")
    st.caption("24 letters administered per the STAR tool item grid (letter_0 – letter_23).")

    metric_block(df, "ltrstot", "ltrspct", 24, "Letter Identification")
    st.markdown("---")

    colA, colB = st.columns(2)
    with colA:
        st.subheader("Average performance by Sex")
        group_bar(df, "ltrspct", "sex_label", "Letter ID: % correct by Sex", pct=True)
        if len(sel_sex) >= 2:
            r = two_group_ttest(df, "ltrspct", "sex_label", sel_sex[0], sel_sex[1])
            if r:
                st.markdown(f"""
<div class="insight-box"><b>{r['group1']}</b>: {r['mean1']*100:.1f}% (n={r['n1']}) vs
<b>{r['group2']}</b>: {r['mean2']*100:.1f}% (n={r['n2']}) &nbsp;|&nbsp; <b>{sig_stars(r['p'])}</b></div>
""", unsafe_allow_html=True)
    with colB:
        st.subheader("Score distribution (span)")
        histogram_span(df, "ltrspct", "Letter ID score distribution")

    st.subheader("Average performance by Area Programme")
    group_bar(df, "ltrspct", "Area_Programme", "Letter ID: % correct by Area Programme", pct=True)

    st.subheader("Item-level performance")
    perf = item_difficulty(df, LETTER_COLS, "Letter item")
    c1, c2 = st.columns(2)
    with c1:
        item_bar(perf, "Most identified letter items", top=True, color=GREEN)
    with c2:
        item_bar(perf, "Least identified letter items", top=False, color=ACCENT)
    st.caption("Note: item identities (letter_0…letter_23) are positional codes in the raw data; "
               "the actual alphabet letter shown to each child was not exported to this cleaned file, "
               "so items are labeled by their position in the test grid.")

# ============================================================================
# TAB 2 — MOST USED WORDS
# ============================================================================
with TABS[2]:
    st.header("Most Used Words")
    st.caption("10 high-frequency words administered per the STAR tool item grid.")

    metric_block(df, "muwtot", "muwpct", 10, "Most Used Words")
    st.markdown("---")

    colA, colB = st.columns(2)
    with colA:
        st.subheader("Average performance by Sex")
        group_bar(df, "muwpct", "sex_label", "Most Used Words: % correct by Sex", pct=True)
        if len(sel_sex) >= 2:
            r = two_group_ttest(df, "muwpct", "sex_label", sel_sex[0], sel_sex[1])
            if r:
                st.markdown(f"""
<div class="insight-box"><b>{r['group1']}</b>: {r['mean1']*100:.1f}% (n={r['n1']}) vs
<b>{r['group2']}</b>: {r['mean2']*100:.1f}% (n={r['n2']}) &nbsp;|&nbsp; <b>{sig_stars(r['p'])}</b></div>
""", unsafe_allow_html=True)
    with colB:
        st.subheader("Score distribution (span)")
        histogram_span(df, "muwpct", "Most Used Words score distribution")

    st.subheader("Average performance by Area Programme")
    group_bar(df, "muwpct", "Area_Programme", "Most Used Words: % correct by Area Programme", pct=True)

    st.subheader("Item-level performance")
    perf = item_difficulty(df, MUW_COLS, "Word")
    c1, c2 = st.columns(2)
    with c1:
        item_bar(perf, "Most identified words", top=True, n=10, color=GREEN)
    with c2:
        item_bar(perf, "Least identified words", top=False, n=10, color=ACCENT)

# ============================================================================
# TAB 3 — DECODABLE WORDS
# ============================================================================
with TABS[3]:
    st.header("Decodable Words")
    st.caption("10 decodable (invented/regular) words administered per the STAR tool item grid.")

    metric_block(df, "dcwtot", "dcwpct", 10, "Decodable Words")
    st.markdown("---")

    colA, colB = st.columns(2)
    with colA:
        st.subheader("Average performance by Sex")
        group_bar(df, "dcwpct", "sex_label", "Decodable Words: % correct by Sex", pct=True)
        if len(sel_sex) >= 2:
            r = two_group_ttest(df, "dcwpct", "sex_label", sel_sex[0], sel_sex[1])
            if r:
                st.markdown(f"""
<div class="insight-box"><b>{r['group1']}</b>: {r['mean1']*100:.1f}% (n={r['n1']}) vs
<b>{r['group2']}</b>: {r['mean2']*100:.1f}% (n={r['n2']}) &nbsp;|&nbsp; <b>{sig_stars(r['p'])}</b></div>
""", unsafe_allow_html=True)
    with colB:
        st.subheader("Score distribution (span)")
        histogram_span(df, "dcwpct", "Decodable Words score distribution")

    st.subheader("Average performance by Area Programme")
    group_bar(df, "dcwpct", "Area_Programme", "Decodable Words: % correct by Area Programme", pct=True)

    st.subheader("Item-level performance")
    perf = item_difficulty(df, DCW_COLS, "Word")
    c1, c2 = st.columns(2)
    with c1:
        item_bar(perf, "Most identified decodable words", top=True, n=10, color=GREEN)
    with c2:
        item_bar(perf, "Least identified decodable words", top=False, n=10, color=ACCENT)

# ============================================================================
# TAB 4 — COMPREHENSION
# ============================================================================
with TABS[4]:
    st.header("Reading Comprehension")
    st.caption(
        "Per the STAR guidance, comprehension scores are only calculated for children "
        "classified by the enumerator as **readers**. Non-readers are excluded from this section "
        "(they are captured in the Reading Proficiency tab instead)."
    )

    readers = df[df["reader"] == 1]
    n_readers = len(readers)
    reader_rate = n_readers / len(df) * 100 if len(df) else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Classified as readers", f"{n_readers:,} / {len(df):,}", f"{reader_rate:.1f}% of sample")
    c2.metric("Avg. comprehension score (out of 5)", f"{readers['comptot'].mean():.1f}" if n_readers else "n/a")
    c3.metric("Avg. comprehension %", f"{readers['comppct'].mean()*100:.1f}%" if n_readers else "n/a")

    st.markdown("---")
    colA, colB = st.columns(2)
    with colA:
        st.subheader("Comprehension performance by Sex (readers only)")
        if n_readers:
            group_bar(readers, "comppct", "sex_label", "Comprehension: % correct by Sex", pct=True)
            if len(sel_sex) >= 2:
                r = two_group_ttest(readers, "comppct", "sex_label", sel_sex[0], sel_sex[1])
                if r:
                    st.markdown(f"""
<div class="insight-box"><b>{r['group1']}</b>: {r['mean1']*100:.1f}% (n={r['n1']}) vs
<b>{r['group2']}</b>: {r['mean2']*100:.1f}% (n={r['n2']}) &nbsp;|&nbsp; <b>{sig_stars(r['p'])}</b></div>
""", unsafe_allow_html=True)
    with colB:
        st.subheader("Distribution of comprehension scores")
        if n_readers:
            counts = readers["comptot"].value_counts().sort_index()
            fig = px.bar(x=counts.index, y=counts.values,
                         labels={"x": "Comprehension questions correct (out of 5)", "y": "Number of readers"},
                         title="Comprehension score distribution (readers only)",
                         color_discrete_sequence=[PRIMARY])
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Comprehension performance by Area Programme (readers only)")
    if n_readers:
        group_bar(readers, "comppct", "Area_Programme", "Comprehension: % correct by AP (readers only)", pct=True)

    st.subheader("Item-level: which comprehension questions are hardest?")
    if n_readers:
        comp_cols = [f"comp{i}" for i in range(1, 6)]
        perf = readers[comp_cols].mean().sort_values(ascending=False) * 100
        fig = px.bar(x=[f"Q{c[-1]}" for c in perf.index], y=perf.values, text=perf.round(1),
                     labels={"x": "Comprehension question", "y": "% answered correctly"},
                     title="% of readers answering each comprehension question correctly",
                     color=perf.values, color_continuous_scale="Blues")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False, height=380)
        st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# TAB 5 — READING PROFICIENCY / CWB OUTCOME
# ============================================================================
with TABS[5]:
    st.header("Reading Proficiency Tiers — Child Wellbeing Outcome")
    st.caption(
        "Per the STAR guidance, students are classified into three tiers: **Non-reader**, "
        "**Beginner reader** (reader, ≤60% / 3 of 5 comprehension questions correct), and "
        "**Reader with comprehension** (reader, ≥80% / 4-5 of 5 correct — this is the group counted "
        "toward the **Child Wellbeing Outcome / horizon indicator C2A.21685 & OIOS 45**: "
        "*'proportion of Grade 3 children achieving at least a minimum proficiency level in reading'*)."
    )

    total = len(df)
    n_non = (df["nonreader"] == 1).sum()
    n_beg = (df["beginner"] == 1).sum()
    n_rwc = (df["rwc"] == 1).sum()

    c1, c2, c3 = st.columns(3)
    c1.metric("Non-readers", f"{n_non:,}", f"{n_non/total*100:.1f}%")
    c2.metric("Beginner readers", f"{n_beg:,}", f"{n_beg/total*100:.1f}%")
    c3.metric(" Readers with comprehension (CWB)", f"{n_rwc:,}", f"{n_rwc/total*100:.1f}%")

    st.markdown("---")

    def tier_table(data, group_col):
        t = data.groupby(group_col).agg(
            N=("rwc", "size"),
            Non_reader=("nonreader", lambda x: (x == 1).mean() * 100),
            Beginner=("beginner", lambda x: (x == 1).mean() * 100),
            Reader_with_comprehension=("rwc", lambda x: (x == 1).mean() * 100),
        ).reset_index()
        return t

    def stacked_tier_chart(t, group_col, title):
        fig = go.Figure()
        fig.add_bar(name="Non-reader", x=t[group_col], y=t["Non_reader"], marker_color=GREY)
        fig.add_bar(name="Beginner reader", x=t[group_col], y=t["Beginner"], marker_color=ACCENT)
        fig.add_bar(name="Reader with comprehension", x=t[group_col], y=t["Reader_with_comprehension"], marker_color=GREEN)
        fig.update_layout(barmode="stack", title=title, yaxis_title="% of students",
                          height=460, xaxis_tickangle=-40, legend=dict(orientation="h", y=-0.3))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("By Sex")
    t_sex = tier_table(df, "sex_label")
    stacked_tier_chart(t_sex, "sex_label", "Reading proficiency tiers by Sex")
    st.dataframe(t_sex.round(1), use_container_width=True, hide_index=True)

    # chi-square test for tier distribution by sex
    if len(sel_sex) >= 2 and df["sex_label"].nunique() >= 2:
        tier_col = np.select(
            [df["nonreader"] == 1, df["beginner"] == 1, df["rwc"] == 1],
            ["Non-reader", "Beginner", "Reader with comprehension"], default="Unclassified"
        )
        ct = pd.crosstab(df["sex_label"], tier_col)
        if ct.shape[0] >= 2 and ct.shape[1] >= 2:
            chi2, p, dof, _ = stats.chi2_contingency(ct)
            st.markdown(f"""
<div class="insight-box">Chi-square test of tier distribution by sex: χ²={chi2:.2f}, dof={dof} &nbsp;|&nbsp; <b>{sig_stars(p)}</b></div>
""", unsafe_allow_html=True)

    st.subheader("By Area Programme")
    t_ap = tier_table(df, "Area_Programme").sort_values("Reader_with_comprehension", ascending=False)
    stacked_tier_chart(t_ap, "Area_Programme", "Reading proficiency tiers by Area Programme")

    st.subheader("By District")
    t_dist = tier_table(df, "District").sort_values("Reader_with_comprehension", ascending=False)
    stacked_tier_chart(t_dist, "District", "Reading proficiency tiers by District")

    with st.expander(" Full data table — proficiency tiers by Area Programme"):
        st.dataframe(t_ap.round(1), use_container_width=True, hide_index=True)

# ============================================================================
# TAB 6 — FLUENCY & ACCURACY
# ============================================================================
with TABS[6]:
    st.header("Fluency & Accuracy (optional STAR indicators)")
    st.caption("Calculated only for children classified as readers, using the passage-reading exercise.")

    readers = df[df["reader"] == 1]
    n_readers = len(readers)

    c1, c2, c3 = st.columns(3)
    c1.metric("Avg. fluency", f"{readers['wpmc'].mean():.0f} words/min" if readers['wpmc'].notna().any() else "n/a")
    c2.metric("Avg. accuracy", f"{readers['readpct'].mean()*100:.1f}%" if n_readers else "n/a")
    c3.metric("Avg. words read correctly", f"{readers['readtot'].mean():.0f}" if n_readers else "n/a")

    colA, colB = st.columns(2)
    with colA:
        st.subheader("Fluency (words per minute) by Sex")
        if n_readers:
            group_bar(readers, "wpmc", "sex_label", "Fluency (WPM) by Sex")
            if len(sel_sex) >= 2:
                r = two_group_ttest(readers, "wpmc", "sex_label", sel_sex[0], sel_sex[1])
                if r:
                    st.markdown(f"""
<div class="insight-box"><b>{r['group1']}</b>: {r['mean1']:.1f} wpm (n={r['n1']}) vs
<b>{r['group2']}</b>: {r['mean2']:.1f} wpm (n={r['n2']}) &nbsp;|&nbsp; <b>{sig_stars(r['p'])}</b></div>
""", unsafe_allow_html=True)
    with colB:
        st.subheader("Fluency distribution")
        d = readers["wpmc"].dropna()
        if len(d):
            fig = px.histogram(d, nbins=30, title="Distribution of reading fluency (words/min)",
                               labels={"value": "Words per minute correct"},
                               color_discrete_sequence=[PRIMARY])
            fig.update_layout(height=400, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Fluency vs. Comprehension — is reading faster linked to better understanding?")
    d = readers.dropna(subset=["wpmc", "comppct"])
    if len(d) > 5:
        corr = d["wpmc"].corr(d["comppct"])
        fig = px.scatter(d, x="wpmc", y="comppct",
                         labels={"wpmc": "Fluency (words/min)", "comppct": "Comprehension %"},
                         title=f"Fluency vs. Comprehension (correlation r = {corr:.2f})",
                         color_discrete_sequence=[PRIMARY], opacity=0.4)
        # Manually computed trend line (avoids requiring the optional statsmodels package)
        try:
            slope, intercept = np.polyfit(d["wpmc"], d["comppct"], 1)
            x_line = np.linspace(d["wpmc"].min(), d["wpmc"].max(), 50)
            y_line = slope * x_line + intercept
            fig.add_trace(go.Scatter(x=x_line, y=y_line, mode="lines", name="Trend",
                                      line=dict(color=ACCENT, width=3)))
        except Exception:
            pass
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Accuracy by Area Programme")
    if n_readers:
        group_bar(readers, "readpct", "Area_Programme", "Accuracy: % words read correctly by AP", pct=True)

# ============================================================================
# TAB 7 — HOME & LEARNING ENVIRONMENT
# ============================================================================
with TABS[7]:
    st.header("Home & Learning Environment")
    st.caption(
        "STAR also collects background/contextual questions. This section explores whether home "
        "literacy support is associated with better reading outcomes — useful for programmatic decisions."
    )

    env_vars = {
        "seeread": "Sees family members reading",
        "helpstudy": "Someone at home helps with study",
        "read2u": "Someone reads to the child",
        "story2u": "Someone tells the child stories",
        "booktype_storybk": "Storybooks available at home",
    }

    rows = []
    for col, label in env_vars.items():
        sub = df.dropna(subset=[col])
        yes = sub[sub[col] == 1]
        no = sub[sub[col] == 0]
        if len(yes) > 5 and len(no) > 5:
            t, p = stats.ttest_ind(yes["rwc"], no["rwc"], equal_var=False)
            rows.append({
                "Factor": label,
                "% RWC if Yes": yes["rwc"].mean() * 100,
                "% RWC if No": no["rwc"].mean() * 100,
                "N (Yes)": len(yes), "N (No)": len(no),
                "Significance": sig_stars(p),
            })
    env_df = pd.DataFrame(rows)

    if len(env_df):
        fig = go.Figure()
        fig.add_bar(name="Factor present", x=env_df["Factor"], y=env_df["% RWC if Yes"], marker_color=GREEN)
        fig.add_bar(name="Factor absent", x=env_df["Factor"], y=env_df["% RWC if No"], marker_color=GREY)
        fig.update_layout(barmode="group", title="% Reading with Comprehension by Home Environment Factor",
                          yaxis_title="% Reader with comprehension", height=460, xaxis_tickangle=-15)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(env_df.round(1), use_container_width=True, hide_index=True)
    else:
        st.info("Not enough data in the current filter selection to compute this comparison.")

    st.subheader("ECD (pre-primary) attendance and reading outcomes")
    sub = df.dropna(subset=["ecdattend"])
    if len(sub):
        t = sub.groupby("ecdattend").agg(
            N=("rwc", "size"),
            RWC_pct=("rwc", lambda x: (x == 1).mean() * 100),
        ).reset_index()
        t["ecdattend"] = t["ecdattend"].map({1: "Attended ECD", 0: "Did not attend"})
        fig = px.bar(t, x="ecdattend", y="RWC_pct", text=t["RWC_pct"].round(1),
                    labels={"RWC_pct": "% Reader with comprehension", "ecdattend": ""},
                    title="Reading with comprehension by ECD attendance",
                    color_discrete_sequence=[PRIMARY])
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        yes = sub[sub["ecdattend"] == 1]["rwc"]
        no = sub[sub["ecdattend"] == 0]["rwc"]
        if len(yes) > 5 and len(no) > 5:
            t_stat, p = stats.ttest_ind(yes, no, equal_var=False)
            st.markdown(f"""
<div class="insight-box">ECD attendance vs. reading with comprehension: <b>{sig_stars(p)}</b></div>
""", unsafe_allow_html=True)

# ============================================================================
# TAB 8 — INSIGHTS & RECOMMENDATIONS
# ============================================================================
with TABS[8]:
    st.header("Key Insights & Recommendations")
    st.caption("Generated dynamically from your current filter selection — narrow the filters on the left "
               "to see insights for a specific district, AP, or sex.")

    readers = df[df["reader"] == 1]
    n_readers = len(readers)
    reader_rate = n_readers / len(df) * 100
    rwc_rate = (df["rwc"] == 1).mean() * 100
    beg_rate = (df["beginner"] == 1).mean() * 100
    non_rate = (df["nonreader"] == 1).mean() * 100

    # sex gap
    sex_gap_txt = ""
    if df["sex_label"].nunique() >= 2:
        rwc_by_sex = df.groupby("sex_label")["rwc"].mean() * 100
        gap = rwc_by_sex.max() - rwc_by_sex.min()
        higher = rwc_by_sex.idxmax()
        ct = pd.crosstab(df["sex_label"], df["rwc"])
        try:
            chi2, p, _, _ = stats.chi2_contingency(ct)
            sig = sig_stars(p)
        except Exception:
            sig = ""
        sex_gap_txt = f"**{higher}** students reach the reader-with-comprehension tier at a rate {gap:.1f} percentage points higher than the other sex ({sig})."

    # weakest AP
    ap_perf = df.groupby("Area_Programme")["rwc"].mean().sort_values() * 100
    weakest_ap = ap_perf.index[0] if len(ap_perf) else "n/a"
    weakest_ap_val = ap_perf.iloc[0] if len(ap_perf) else 0
    strongest_ap = ap_perf.index[-1] if len(ap_perf) else "n/a"
    strongest_ap_val = ap_perf.iloc[-1] if len(ap_perf) else 0

    st.markdown("### Key Findings")
    st.markdown(f"""
<div class="insight-box"> <b>Overall reading proficiency:</b> Of {len(df):,} students assessed,
<b>{rwc_rate:.1f}%</b> are reading with comprehension (the Child Wellbeing Outcome indicator),
<b>{beg_rate:.1f}%</b> are beginner readers, and <b>{non_rate:.1f}%</b> are non-readers.
{reader_rate:.1f}% of all students were classified as "readers" by enumerators, but only
{ (df['rwc'].sum()/df['reader'].sum()*100 if df['reader'].sum() else 0):.1f}% of those readers cleared the 80% comprehension bar needed to count as proficient.</div>

<div class="insight-box"> <b>Gender:</b> {sex_gap_txt if sex_gap_txt else "Insufficient sex variation in current selection to compare."}</div>

<div class="insight-box"> <b>Geographic variation:</b> <b>{strongest_ap}</b> has the highest reading-with-comprehension
rate ({strongest_ap_val:.1f}%), while <b>{weakest_ap}</b> has the lowest ({weakest_ap_val:.1f}%) — a gap of
{strongest_ap_val - weakest_ap_val:.1f} percentage points between Area Programmes.</div>

<div class="insight-box"> <b>Foundational skills:</b> Average Letter Identification is {df['ltrspct'].mean()*100:.1f}%,
Most Used Words {df['muwpct'].mean()*100:.1f}%, and Decodable Words {df['dcwpct'].mean()*100:.1f}%.
Comprehension for readers averages {readers['comppct'].mean()*100:.1f}% — this cascade (letters → words → comprehension)
shows where the biggest skill drop-off occurs.</div>
""", unsafe_allow_html=True)

    if n_readers > 5 and readers["wpmc"].notna().sum() > 5:
        corr = readers[["wpmc", "comppct"]].dropna().corr().iloc[0, 1]
        st.markdown(f"""
<div class="insight-box"> <b>Fluency matters:</b> Reading fluency (words/min) and comprehension are correlated
at r = {corr:.2f} among readers — {"a moderate-to-strong" if abs(corr) > 0.3 else "a modest"} positive relationship,
suggesting fluency practice is a reasonable lever for improving comprehension.</div>
""", unsafe_allow_html=True)

    st.markdown("### Recommendations")
    st.markdown(f"""
<div class="rec-box">✅ <b>Prioritize {weakest_ap} and other low-performing Area Programmes</b> for targeted
teacher coaching, remedial reading camps, and additional reading material distribution, since
reading-with-comprehension rates there lag the best-performing AP by
{strongest_ap_val - weakest_ap_val:.1f} points.</div>

<div class="rec-box">✅ <b>Strengthen the foundational-skills-to-comprehension pipeline.</b> Because letter
identification and word recognition scores are well above comprehension scores, invest in
explicit comprehension-strategy instruction (e.g., questioning, retelling) rather than
only decoding drills, once basic decoding is secured.</div>

<div class="rec-box">✅ <b>Address the "beginner reader" bottleneck.</b> {beg_rate:.1f}% of students can decode
but do not yet comprehend at proficiency level — this group is the most efficient target for
intervention, as they are closest to reaching the minimum proficiency threshold.</div>

<div class="rec-box">✅ <b>Build on the fluency–comprehension link</b> by incorporating repeated/guided oral
reading practice in the classroom and at home to raise words-per-minute scores, which appear
associated with stronger comprehension.</div>

<div class="rec-box">✅ <b>Promote home literacy support.</b> Where storybook access, home reading, and
storytelling are associated with higher reading-with-comprehension rates (see the Home
Environment tab), community-level book distribution and caregiver sensitization on reading
with children may reinforce classroom gains.</div>

<div class="rec-box">✅ <b>Monitor and close the gender gap</b> where present, and disaggregate future
teacher-training and remedial-reading targeting by sex where the gap is statistically
significant, to ensure resources reach the group falling behind.</div>
""", unsafe_allow_html=True)

    st.markdown("---")
    st.caption(
        "⚠️ These insights are generated automatically from the data currently in view. "
        "They are intended to support — not replace — programmatic judgment and further "
        "qualitative follow-up (e.g., classroom observation, teacher interviews) before "
        "designing interventions."
    )
