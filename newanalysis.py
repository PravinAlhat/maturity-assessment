import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import textwrap
from io import BytesIO
from matplotlib.backends.backend_pdf import PdfPages

# ---------------------------
# CONFIG
# ---------------------------
st.set_page_config(layout="wide")
st.title("✅ Maturity Dashboard")

st.markdown("""
<style>
header {visibility: hidden;}
footer {visibility: hidden;}
#MainMenu {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ---------------------------
# FILE UPLOAD
# ---------------------------
uploaded_file = st.sidebar.file_uploader(
    "Upload Maturity assessment Excel Workbook (.xlsx)", type=["xlsx"]
)

if uploaded_file is None:
    st.warning("⚠️ Upload Excel file to continue")
    st.stop()

st.sidebar.success(f"✅ Loaded: {uploaded_file.name}")

# ---------------------------
# LOAD SHEETS
# ---------------------------
xls = pd.ExcelFile(uploaded_file)
available_sheets = xls.sheet_names

EXCLUDE = ["Start","README","Generics","Summary","SupportSheet"]

# ---------------------------
# UTILS
# ---------------------------
def wrap_labels(labels, width=25):
    return ['\n'.join(textwrap.wrap(str(label), width)) for label in labels]

def get_color(score):
    if score >= 4:
        return "green"
    elif score >= 3:
        return "orange"
    return "red"

# ---------------------------
# LOAD + CLEAN
# ---------------------------
def load_and_clean(sheet):
    try:
        df = pd.read_excel(uploaded_file, sheet_name=sheet, header=None)

        df.columns = df.iloc[0]
        df = df[1:]
        df.columns = [str(c).strip().lower() for c in df.columns]

        rename = {}
        for col in df.columns:
            if "topic" in col:
                rename[col] = "Topic"
            elif "weigted ml" in col or "weighted ml" in col:
                rename[col] = "Weighted_ML"
            elif "weigted max" in col or "weighted max" in col:
                rename[col] = "Weighted_Max"

        df = df.rename(columns=rename)

        if not all(c in df.columns for c in ["Topic","Weighted_ML","Weighted_Max"]):
            return pd.DataFrame()

        df["Weighted_ML"] = pd.to_numeric(df["Weighted_ML"], errors="coerce").fillna(0)
        df["Weighted_Max"] = pd.to_numeric(df["Weighted_Max"], errors="coerce").fillna(0)

        return df[df["Topic"].notna()]

    except:
        return pd.DataFrame()

# ---------------------------
# DETECT VALID SHEETS ✅
# ---------------------------
VALID_SHEETS = []

for sheet in available_sheets:
    if sheet in EXCLUDE:
        continue
    if not load_and_clean(sheet).empty:
        VALID_SHEETS.append(sheet)

st.sidebar.subheader("✅ Valid Sheets")
st.sidebar.write(VALID_SHEETS)

if not VALID_SHEETS:
    st.error("❌ No valid sheets detected")
    st.stop()

# ---------------------------
# SCORE CALCULATIONS ✅
# ---------------------------
def calculate_score(df):
    ml = df["Weighted_ML"].sum()
    mx = df["Weighted_Max"].sum()
    return ml / (mx / 5) if mx else 0

def calculate_sheet_scores(df):
    total_ml = df["Weighted_ML"].sum()
    total_max = df["Weighted_Max"].sum()
    score = total_ml / (total_max / 5) if total_max else 0
    return round(score, 2), int(total_max), int(total_ml)

# ---------------------------
# OVERALL MATURITY ✅
# ---------------------------

def calculate_overall_maturity(df_sum):

    weights = {"High":5, "Medium":3, "Low":1}

    df_sum["Weight"] = df_sum["Importance"].map(weights).fillna(3)

    weighted = (df_sum["Maturity"] * df_sum["Weight"]).sum() / df_sum["Weight"].sum()

    return round(weighted, 1)


def maturity_band(score):
    if score < 2: return "M1"
    elif score < 3: return "M2"
    elif score < 4: return "M3"
    return "M4"

def read_importance_from_excel():

    try:
        df = pd.read_excel(
            uploaded_file,
            sheet_name="Summary",
            header=2
        )

        df = df[["Topic", "Importance"]]

        df["Topic"] = df["Topic"].astype(str).str.strip()
        df["Importance"] = df["Importance"].astype(str).str.strip()

        return df

    except:
        return pd.DataFrame()
# ---------------------------
# BUILD SUMMARY
# ---------------------------


def build_summary():

    df_importance = read_importance_from_excel()

    data = []

    for s in VALID_SHEETS:

        df = load_and_clean(s)
        score = calculate_score(df)

        # ✅ Default fallback
        imp_value = "Medium"

        # ✅ Read from Excel
        if not df_importance.empty:
            match = df_importance[df_importance["Topic"] == s]
            if not match.empty:
                imp_value = match["Importance"].iloc[0]

        data.append({
            "Topic": s,
            "Maturity": score,
            "Importance": imp_value
        })

    df_summary = pd.DataFrame(data)

    # ✅ Excel-style formatting
    df_summary["Display"] = df_summary["Maturity"].apply(lambda x: f"{x:.1f}")

    return df_summary


# ---------------------------
# CONTRIBUTION
# ---------------------------

def calculate_contributions(df):
    weights={"High":5,"Medium":3,"Low":1}
    df["Weight"]=df["Importance"].map(weights).fillna(3)
    df["Contribution"]=df["Maturity"]*df["Weight"]
    total=df["Contribution"].sum()
    df["Contribution %"]=df["Contribution"]/total*100 if total else 0
    df["Risk Score"]=df["Weight"]*(5-df["Maturity"])
    return df

# ---------------------------
# GAP ANALYSIS ✅ (REAL)
# ---------------------------
def get_gap(topic, score):

    t = str(topic).lower()

    if score < 2:
        m = "🔴 Red"
    elif score < 4:
        m = "🟠 Amber"
    else:
        m = "🟢 Green"

    if "documentation" in t:
        return m,\
        "IT design documentation is incomplete or not consistently maintained",\
        "Incorrect implementation, onboarding delays and dependency risks",\
        "Maintain version-controlled design documentation and enforce updates in DoD"

    elif "domain" in t:
        return m,\
        "Domain knowledge is unevenly distributed across the team",\
        "Dependency on key individuals and inconsistent understanding of business processes",\
        "Enable cross-training and maintain domain knowledge repository"

    elif "definition of done" in t:
        return m,\
        "Definition of Done is defined but not consistently enforced",\
        "Incomplete validation may lead to defect leakage to production",\
        "Enforce DoD using CI/CD automation and QA validation gates"

    elif "impact" in t:
        return m,\
        "Impact analysis is not integrated with risk-based testing",\
        "Critical business risks may not be covered during testing",\
        "Implement risk-based impact analysis and align with test planning"

    elif "traceability" in t:
        return m,\
        "Traceability is partial and not consistently maintained",\
        "Coverage gaps and audit risks due to missing trace links",\
        "Implement RTM linking requirements, test cases and defects"

    elif "gathering" in t:
        return m,\
        "Requirements are not structured or refined regularly",\
        "Rework and delivery delays due to unclear requirements",\
        "Adopt structured user stories and backlog refinement practices"

    elif "quality" in t:
        return m,\
        "Requirements lack clear acceptance criteria and business value",\
        "Low testability and ambiguity lead to defects",\
        "Define measurable acceptance criteria and business context"

    else:
        return m,\
        "Process maturity gap identified",\
        "Operational and delivery risks present",\
        "Apply TCOE best practices and continuous improvement"

# ---------------------------
# SWOT ✅
# ---------------------------
def generate_swot(summary):
    s,w,r = [],[],[]
    for _,row in summary.iterrows():
        if row["Score"] >= 4:
            s.append(row["Topic"])
        elif row["Score"] < 3:
            w.append(row["Topic"])
            r.append(f"Improve {row['Topic']}")
    return s,w,r

# ---------------------------
# PDF EXPORT
# ---------------------------
def export_pdf(figs):
    buf = BytesIO()
    with PdfPages(buf) as pdf:
        for f in figs:
            pdf.savefig(f)
    buf.seek(0)
    return buf

def add_title_to_figure(fig, title):
    fig.suptitle(title, fontsize=16, fontweight='bold', y=0.95)
    fig.tight_layout(rect=[0, 0, 1, 0.93])

# ---------------------------
# NAVIGATION
# ---------------------------
page = st.sidebar.radio("Navigation", ["Summary","Sheet Analysis"])
figures = []

# ==========================================================
# SUMMARY ✅
# ==========================================================
if page == "Summary":

    #df_sum = build_summary(VALID_SHEETS)
    df_sum = build_summary()
    df_sum = calculate_contributions(df_sum)

    # ✅ OVERALL MATURITY
    overall = calculate_overall_maturity(df_sum)
    st.metric("📊 Overall Maturity", overall)

    # col1,col2 = st.columns(2)
    # col1.metric("📊 Overall Maturity", overall)
    # col2.metric("🏷️ Maturity Level", maturity_band(overall))

    st.dataframe(df_sum)

    labels = wrap_labels(df_sum["Topic"])

    # ✅ BAR
    st.subheader("📊 Bar Chart")
    fig1, ax1 = plt.subplots(figsize=(12,5))
    ax1.bar(range(len(df_sum)), df_sum["Maturity"], color=df_sum["Maturity"].apply(get_color))
    ax1.set_xticks(range(len(df_sum)))
    ax1.set_xticklabels(labels, rotation=30)
    figures.append(fig1)
    st.pyplot(fig1)

    # ✅ RADAR
    st.subheader("🕸️ Radar Chart")
    
    fig2, ax2 = plt.subplots(figsize=(5,5), subplot_kw=dict(polar=True))

    labels = df_sum["Topic"].tolist()
    values = df_sum["Maturity"].tolist()

    # close loop
    values += values[:1]

    angles = np.linspace(0, 2*np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]

    # plot
    ax2.plot(angles, values, linewidth=2)
    ax2.fill(angles, values, alpha=0.3)

    # ✅ FIX LABELS
    ax2.set_xticks(angles[:-1])
    ax2.set_xticklabels(wrap_labels(labels, 12), fontsize=8)

    # ✅ FIX SCALE
    ax2.set_ylim(0, 5)

    figures.append(fig2)
    st.pyplot(fig2)


     # ------------ CONTRIBUTION ------------
    #df = calculate_contributions(df)

    st.subheader("📊 Weighted Contribution")

    labels = wrap_labels(df_sum["Topic"])
    fig3, ax3 = plt.subplots(figsize=(14, 6))

    ax3.bar(range(len(df_sum)), df_sum["Contribution"], color=df_sum["Maturity"].apply(get_color))
    ax3.set_xticks(range(len(df_sum)))
    ax3.set_xticklabels(labels, rotation=30, ha='right')

    for i, v in enumerate(df_sum["Contribution"]):
        ax3.text(i, v, f"{v:.2f}", ha='center')

    plt.tight_layout()
    add_title_to_figure(fig3, "📊 Weighted Contribution")
    figures.append(fig3)
    st.pyplot(fig3)

    # ------------ PIE ------------
    
    
    fig4, ax4 = plt.subplots(figsize=(6,6))

    # ✅ filter very small contributions
    df_filtered = df_sum[df_sum["Contribution %"] > 2]

    ax4.pie(
        df_filtered["Contribution"],
        labels=df_filtered["Topic"],
        autopct='%1.1f%%',
        textprops={'fontsize':8},
        startangle=90
    )

    ax4.set_title("Contribution Share (%)")

    figures.append(fig4)
    st.pyplot(fig4)


    
# RISK HEATMAP
    st.subheader("🔥 Risk Heatmap")

    fig5, ax5 = plt.subplots(figsize=(7,5))

    x = df_sum["Maturity"]
    y = df_sum["Weight"]

    scatter = ax5.scatter(
        x,
        y,
        s=df_sum["Risk Score"]*40,
        alpha=0.6
    )

    # ✅ ADD OFFSET TO AVOID OVERLAP
    for i, txt in enumerate(df_sum["Topic"]):
        ax5.annotate(
            txt,
            (x.iloc[i], y.iloc[i]),
            xytext=(5,5),             # ✅ small offset
            textcoords="offset points",
            fontsize=8
        )

    ax5.set_xlabel("Maturity")
    ax5.set_ylabel("Importance (Weight)")
    ax5.set_title("Risk Heatmap")

    figures.append(fig5)
    st.pyplot(fig5)


# ==========================================================
# SHEET ANALYSIS ✅
# ==========================================================
else:

    sheet = st.selectbox("Select Sheet", VALID_SHEETS)
    df = load_and_clean(sheet)

    score, max_score, total_ml = calculate_sheet_scores(df)

    col1,col2,col3 = st.columns(3)
    col1.metric("📊 Score", score)
    col2.metric("📈 Max Score", max_score)
    col3.metric("Σ Weighted ML", total_ml)

    summary = df.groupby("Topic")[["Weighted_ML","Weighted_Max"]].sum().reset_index()

    summary["Score"] = summary["Weighted_ML"]/(summary["Weighted_Max"]/5)
    summary["Gap"] = summary["Weighted_Max"] - summary["Weighted_ML"]

    # GAP
    if "requirement" in sheet.lower():
        gap = summary.apply(lambda r: get_gap(r["Topic"], r["Score"]), axis=1)
        summary["Maturity"] = gap.apply(lambda x: x[0])
        summary["Gap Desc"] = gap.apply(lambda x: x[1])
        summary["Risk"] = gap.apply(lambda x: x[2])
        summary["Recommendation"] = gap.apply(lambda x: x[3])

    st.dataframe(summary)

    # SWOT
    st.subheader("📊 SWOT Analysis")
    s,w,r = generate_swot(summary)

    c1,c2 = st.columns(2)
    with c1:
        st.write("✅ Strengths"); [st.write("-",i) for i in s]
        st.write("❌ Weaknesses"); [st.write("-",i) for i in w]
    with c2:
        st.write("🚀 Recommendations"); [st.write("-",i) for i in r]

    labels = wrap_labels(summary["Topic"])

     # GAP
    st.subheader("📊 Gap Analysis Chart")
    fig5, ax5 = plt.subplots(figsize=(12,5))
    ax5.bar(range(len(summary)), summary["Gap"], color="red")
    ax5.set_xticks(range(len(summary)))
    ax5.set_xticklabels(labels, rotation=30)
    figures.append(fig5)
    st.pyplot(fig5)

    # SCORE BAR
    st.subheader("📊 Score per Topic")
    fig3, ax3 = plt.subplots(figsize=(12,5))
    ax3.bar(range(len(summary)), summary["Score"], color=summary["Score"].apply(get_color))
    ax3.set_xticks(range(len(summary)))
    ax3.set_xticklabels(labels, rotation=30)
    figures.append(fig3)
    st.pyplot(fig3)

    # ML vs MAX
    st.subheader("📊 ML vs MAX Chart")
    fig4, ax4 = plt.subplots(figsize=(12,5))
    x = np.arange(len(summary))
    ax4.bar(x-0.2, summary["Weighted_ML"], 0.4, label="ML")
    ax4.bar(x+0.2, summary["Weighted_Max"], 0.4, label="Max")
    ax4.legend()
    ax4.set_xticks(x)
    ax4.set_xticklabels(labels, rotation=30)
    figures.append(fig4)
    st.pyplot(fig4)

   

# ---------------------------
# EXPORT
# ---------------------------
pdf = export_pdf(figures)
st.sidebar.download_button("📄 Download PDF", pdf, "Maturity Assessment_Report.pdf")
