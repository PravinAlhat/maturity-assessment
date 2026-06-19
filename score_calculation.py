import streamlit as st
import pandas as pd
import numpy as np
import textwrap

import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
from matplotlib.backends.backend_pdf import PdfPages

# ---------------------------
# CONFIG
# ---------------------------
st.set_page_config(layout="wide")
st.title("✅ Maturity Dashboard")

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
# LOAD CLEAN DATA
# ---------------------------
def load_and_clean(sheet):
    try:
        df = pd.read_excel(uploaded_file, sheet_name=sheet, header=None)
        df.columns = df.iloc[0]
        df = df[1:]
        df.columns = [str(c).strip().lower() for c in df.columns]

        rename={}
        for col in df.columns:
            if "topic" in col:
                rename[col]="Topic"
            elif "weighted ml" in col or "weigted ml" in col:
                rename[col]="Weighted_ML"
            elif "weighted max" in col or "weigted max" in col:
                rename[col]="Weighted_Max"

        df = df.rename(columns=rename)

        if not all(c in df.columns for c in ["Topic","Weighted_ML","Weighted_Max"]):
            return pd.DataFrame()

        df["Weighted_ML"]=pd.to_numeric(df["Weighted_ML"],errors="coerce").fillna(0)
        df["Weighted_Max"]=pd.to_numeric(df["Weighted_Max"],errors="coerce").fillna(0)

        return df[df["Topic"].notna()]

    except:
        return pd.DataFrame()

VALID_SHEETS=[s for s in available_sheets if s not in EXCLUDE and not load_and_clean(s).empty]

# ---------------------------
# CALCULATIONS
# ---------------------------
def calculate_score(df):
    ml=df["Weighted_ML"].sum()
    mx=df["Weighted_Max"].sum()
    return ml/(mx/5) if mx else 0

def calculate_sheet_scores(df):
    ml=df["Weighted_ML"].sum()
    mx=df["Weighted_Max"].sum()
    return round(ml/(mx/5),2), int(mx), int(ml)

def get_kpi_color(score):
    if score < 2:
        return "#f8d7da"  # light red
    elif score < 4:
        return "#fff3cd"  # light amber
    else:
        return "#d4edda"  # light green


# ---------------------------
# IMPORTANCE FROM EXCEL
# ---------------------------
def read_importance():
    try:
        df=pd.read_excel(uploaded_file,sheet_name="Summary",header=2)
        return df[["Topic","Importance"]]
    except:
        return pd.DataFrame()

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

# ---------------------------
# BUILD SUMMARY
# ---------------------------
def build_summary():
    imp=read_importance()
    data=[]
    for s in VALID_SHEETS:
        df=load_and_clean(s)
        score=calculate_score(df)
        importance="Medium"

        if not imp.empty:
            m=imp[imp["Topic"]==s]
            if not m.empty:
                importance=m["Importance"].iloc[0]

        data.append({"Topic":s,"Maturity":score,"Importance":importance})
    return pd.DataFrame(data)

# ---------------------------
# CONTRIBUTIONS
# ---------------------------
def calculate_contributions(df):
    weights={"High":5,"Medium":3,"Low":1}
    df["Weight"]=df["Importance"].map(weights).fillna(3)
    df["Contribution"]=df["Maturity"]*df["Weight"]
    df["Contribution %"]=df["Contribution"]/df["Contribution"].sum()*100
    df["Risk Score"]=df["Weight"]*(5-df["Maturity"])
    return df

# ---------------------------
# GAP LOGIC ✅ RESTORED
# ---------------------------
# ---------------------------
# GAP ANALYSIS ✅ (FULL VERSION)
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
        "Apply TCoE best practices and continuous improvement"

# ---------------------------
# SWOT ✅ RESTORED
# ---------------------------
def generate_swot(summary):
    s,w,r=[],[],[]
    for _,row in summary.iterrows():
        if row["Score"]>=4:
            s.append(row["Topic"])
        elif row["Score"]<3:
            w.append(row["Topic"])
            r.append(f"Improve {row['Topic']}")
    return s,w,r

# ---------------------------
# NAVIGATION
# ---------------------------
page=st.sidebar.radio("Navigation",["Summary","Sheet Analysis"])
figures = []

# ======================================================
# SUMMARY
# ======================================================
if page=="Summary":

    df_sum=calculate_contributions(build_summary())

    overall=(df_sum["Maturity"]*df_sum["Weight"]).sum()/df_sum["Weight"].sum()
    
    
    overall_score = round(overall, 1)
    overall_color = get_kpi_color(overall_score)

    st.subheader("📊 Overall Maturity")

    st.markdown(f"""
    <div style="
        background-color:{overall_color};
        padding:12px;
        border-radius:10px;
        text-align:left;
        width:300px;
        margin: 0;
    ">
        <h5 style="margin-bottom:5px;">Score</h5>
        <h3 style="margin:5px 0;">{overall_score}</h3>
        <p style="font-size:14px;">
        {'🔴 Low' if overall_score<2 else '🟠 Medium' if overall_score<4 else '🟢 High'}
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.dataframe(df_sum)

    # BAR
    fig1=px.bar(df_sum,x="Topic",y="Maturity",color="Maturity")
    st.plotly_chart(fig1,use_container_width=True)

    # RADAR
    topics=df_sum["Topic"].tolist()
    values=df_sum["Maturity"].tolist()
    values+=values[:1]; topics+=topics[:1]
    fig2=go.Figure(data=[go.Scatterpolar(r=values,theta=topics,fill="toself")])
    fig2.update_layout(polar=dict(radialaxis=dict(range=[0,5])))
    st.plotly_chart(fig2,use_container_width=True)

    # CONTRIBUTION
    fig3=px.bar(df_sum,x="Topic",y="Contribution")
    st.plotly_chart(fig3,use_container_width=True)

    # PIE
    fig4=px.pie(df_sum,values="Contribution",names="Topic")
    st.plotly_chart(fig4,use_container_width=True)

    # HEATMAP
    fig5=px.scatter(df_sum,x="Maturity",y="Weight",size="Risk Score",text="Topic")
    st.plotly_chart(fig5,use_container_width=True)

# ======================================================
# SHEET ANALYSIS ✅ FULL FIXED
# ======================================================
else:

    sheet=st.selectbox("Select Sheet",VALID_SHEETS)
    df=load_and_clean(sheet)

    score,max_score,ml=calculate_sheet_scores(df)

    
    
    st.subheader("📊 KPIs")

    col1, col2, col3 = st.columns([1,1,1], gap="medium")

    score_color = get_kpi_color(score)

    
    with col1:
        st.markdown(f"""
        <div style="
            background-color:{score_color};
            padding:12px;
            border-radius:12px;
            text-align:center;
            min-height:120px;
        ">
            <h5 style="margin-bottom:5px;">Score</h5>
            <h3 style="margin:5px 0;">{score}</h3>
            <p style="font-size:14px;">
            {'🔴 Low' if score<2 else '🟠 Medium' if score<4 else '🟢 High'}
            </p>
        </div>
        """, unsafe_allow_html=True)


    with col2:
        st.markdown(f"""
        <div style="
            background-color:#e3f2fd;
            padding:20px;
            border-radius:12px;
            text-align:center;
        ">
            <h4>Max Score</h4>
            <h2>{max_score}</h2>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div style="
            background-color:#e8f5e9;
            padding:20px;
            border-radius:12px;
            text-align:center;
        ">
            <h4>Weighted ML</h4>
            <h2>{ml}</h2>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br><br>", unsafe_allow_html=True)

    summary=df.groupby("Topic")[["Weighted_ML","Weighted_Max"]].sum().reset_index()
    summary["Score"]=summary["Weighted_ML"]/(summary["Weighted_Max"]/5)
    summary["Gap"]=summary["Weighted_Max"]-summary["Weighted_ML"]

    # ✅ GAP ENRICHMENT RESTORED
    gap=summary.apply(lambda r:get_gap(r["Topic"],r["Score"]),axis=1)
    summary["Maturity Band"]=gap.apply(lambda x:x[0])
    summary["Gap Desc"]=gap.apply(lambda x:x[1])
    summary["Risk"]=gap.apply(lambda x:x[2])
    summary["Recommendation"]=gap.apply(lambda x:x[3])

    st.dataframe(summary)

    # ✅ SWOT RESTORED
    st.subheader("📊 SWOT Analysis")
    s,w,r=generate_swot(summary)

    c1,c2=st.columns(2)
    with c1:
        st.write("✅ Strengths")
        for i in s: st.write("-",i)
        st.write("❌ Weaknesses")
        for i in w: st.write("-",i)
    with c2:
        st.write("🚀 Recommendations")
        for i in r: st.write("-",i)

    # ✅ GAP CHART
    fig_gap=px.bar(summary,x="Topic",y="Gap",color_discrete_sequence=["red"])
    st.plotly_chart(fig_gap,use_container_width=True)

    # ✅ SCORE CHART
    fig_score=px.bar(summary,x="Topic",y="Score",color="Score")
    st.plotly_chart(fig_score,use_container_width=True)

    # ✅ ML vs MAX
    fig_mlmax=go.Figure()
    fig_mlmax.add_bar(x=summary["Topic"],y=summary["Weighted_ML"],name="ML")
    fig_mlmax.add_bar(x=summary["Topic"],y=summary["Weighted_Max"],name="Max")
    fig_mlmax.update_layout(barmode="group")
    st.plotly_chart(fig_mlmax,use_container_width=True)

    # ---------------------------
# EXPORT
# ---------------------------
pdf = export_pdf(figures)
st.sidebar.download_button("📄 Download PDF", pdf, "Maturity Assessment_Report.pdf")
