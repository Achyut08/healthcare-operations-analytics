import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title="Healthcare Operations Analytics", page_icon="🏥", layout="wide")

NAVY = "#142B4A"
TEAL = "#0F9D9A"
GOLD = "#E6A23C"
RED = "#D95D5D"
MUTED = "#64748B"

st.markdown(f"""
<style>
  .stApp {{ background: #F5F7FB; }}
  [data-testid="stSidebar"] {{ background: #10243D; }}
  [data-testid="stSidebar"] * {{ color: #F8FAFC !important; }}
  .hero {{ background: linear-gradient(115deg,{NAVY},#1E4968); padding: 1.35rem 1.6rem; border-radius: 18px; color: white; margin-bottom: 1rem; }}
  .hero h1 {{ color: white; margin: 0; font-size: 1.8rem; }}
  .hero p {{ color: #D8E6F2; margin: .35rem 0 0 0; }}
  .kpi {{ background: white; padding: 1rem 1.1rem; border-radius: 14px; border: 1px solid #E5EAF1; box-shadow: 0 3px 14px rgba(20,43,74,.05); min-height: 105px; }}
  .kpi-label {{ color: {MUTED}; font-size: .82rem; font-weight: 600; }}
  .kpi-value {{ color: {NAVY}; font-size: 1.65rem; font-weight: 750; margin-top: .25rem; }}
  .kpi-note {{ color: {MUTED}; font-size: .74rem; margin-top: .15rem; }}
  .section {{ color: {NAVY}; font-weight: 750; font-size: 1.08rem; margin: .5rem 0 .2rem 0; }}
  .note {{ color: {MUTED}; font-size: .83rem; }}
</style>
""", unsafe_allow_html=True)

REQUIRED = {
    "Fact_Encounters": ["EncounterID", "PatientKey", "ProviderKey", "DepartmentKey", "PayerKey", "DiagnosisKey", "EncounterDateKey", "DischargeDateKey", "ClaimDateKey", "VisitType", "AppointmentStatus", "WaitMinutes", "ConsultationMinutes", "BilledAmount", "CollectedAmount", "OperatingCost", "SatisfactionScore", "ReadmissionFlag"],
    "Dim_Patient": ["PatientKey", "Age", "AgeBand", "Gender", "City"],
    "Dim_Provider": ["ProviderKey", "ProviderName", "Specialty"],
    "Dim_Department": ["DepartmentKey", "DepartmentName", "Region", "City", "ServiceLine"],
    "Dim_Payer": ["PayerKey", "PayerName", "PayerType"],
    "Dim_Diagnosis": ["DiagnosisKey", "DiagnosisGroup", "CareCategory"],
    "Dim_Date": ["Date", "DateKey", "Year", "MonthName", "MonthNumber", "MonthYear", "YearMonth", "FiscalYear"],
}

@st.cache_data(show_spinner=False)
def load_workbook(file_bytes):
    from io import BytesIO
    xls = pd.ExcelFile(BytesIO(file_bytes))
    tables = {}
    for name, cols in REQUIRED.items():
        if name not in xls.sheet_names:
            raise ValueError(f"Missing worksheet: {name}")
        df = pd.read_excel(xls, sheet_name=name)
        missing = [c for c in cols if c not in df.columns]
        if missing:
            raise ValueError(f"{name} is missing required columns: {', '.join(missing)}")
        tables[name] = df
    f = tables["Fact_Encounters"].copy()
    for c in ["EncounterDateKey", "DischargeDateKey", "ClaimDateKey"]:
        f[c] = pd.to_numeric(f[c], errors="coerce").astype("Int64")
    d = tables["Dim_Date"].copy()
    d["Date"] = pd.to_datetime(d["Date"], errors="coerce")
    d["DateKey"] = pd.to_numeric(d["DateKey"], errors="coerce").astype("Int64")
    f = f.merge(tables["Dim_Department"], on="DepartmentKey", how="left", validate="many_to_one")
    f = f.merge(tables["Dim_Patient"], on="PatientKey", how="left", validate="many_to_one", suffixes=("", "_Patient"))
    f = f.merge(tables["Dim_Provider"], on="ProviderKey", how="left", validate="many_to_one")
    f = f.merge(tables["Dim_Payer"], on="PayerKey", how="left", validate="many_to_one")
    f = f.merge(tables["Dim_Diagnosis"], on="DiagnosisKey", how="left", validate="many_to_one")
    date_lookup = d[["DateKey", "Date", "Year", "MonthName", "MonthNumber", "MonthYear", "YearMonth", "FiscalYear"]].copy()
    f = f.merge(date_lookup, left_on="EncounterDateKey", right_on="DateKey", how="left", validate="many_to_one")
    f["Date"] = pd.to_datetime(f["Date"], errors="coerce")
    f["WaitBand"] = pd.cut(f["WaitMinutes"], bins=[-1,15,30,60,float("inf")], labels=["0–15 min","16–30 min","31–60 min","60+ min"])
    return tables, f

def money(v, decimals=1):
    if pd.isna(v): return "₹0"
    v=float(v)
    if abs(v)>=1e7: return f"₹{v/1e7:.{decimals}f} Cr"
    if abs(v)>=1e5: return f"₹{v/1e5:.{decimals}f} L"
    return f"₹{v:,.0f}"

def pct(v): return f"{v:.1%}" if pd.notna(v) else "—"
def avg_completed(df, col):
    x=df.loc[df.AppointmentStatus.eq("Completed"), col]
    return x.mean() if len(x) else 0

def kpi(label, value, note=""):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

def page_header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle} · Synthetic assessment data · INR</p></div>', unsafe_allow_html=True)

def apply_filters(df):
    st.sidebar.markdown("### FILTERS")
    out=df.copy()
    if out["Date"].notna().any():
        min_d, max_d = out.Date.min().date(), out.Date.max().date()
        chosen=st.sidebar.date_input("Encounter date range", value=(min_d,max_d), min_value=min_d, max_value=max_d)
        if isinstance(chosen, tuple) and len(chosen)==2:
            out=out[out.Date.dt.date.between(chosen[0],chosen[1])]
    for col, label in [("Region","Region"),("DepartmentName","Department"),("VisitType","Visit type"),("AppointmentStatus","Status")]:
        vals=sorted(out[col].dropna().astype(str).unique()) if col in out else []
        selected=st.sidebar.multiselect(label, vals, default=vals)
        if selected and col in out: out=out[out[col].astype(str).isin(selected)]
    return out

def monthly(df, value, agg="sum"):
    z=df.dropna(subset=["Date"]).copy()
    if z.empty: return pd.DataFrame(columns=["Month","Value"])
    z["Month"] = z["Date"].dt.to_period("M").dt.to_timestamp()
    return z.groupby("Month",as_index=False)[value].agg(agg).rename(columns={value:"Value"})

st.sidebar.title("🏥 Healthcare Analytics")
st.sidebar.caption("Operations intelligence | Power BI companion")
upload=st.sidebar.file_uploader("Upload the IMSkills Excel workbook", type=["xlsx"])
st.sidebar.markdown("---")
if not upload:
    st.markdown('<div class="hero"><h1>Healthcare Operations Analytics</h1><p>Executive dashboard · Department performance · Financial analysis · Patient experience</p></div>', unsafe_allow_html=True)
    st.info("Upload Module07_Healthcare_Assessment_Dataset.xlsx using the sidebar to launch the interactive dashboard.")
    st.markdown("### What this dashboard includes")
    a,b,c,d=st.columns(4)
    for col, title, desc in [(a,"Executive Overview","Throughput, service access, collections and satisfaction"),(b,"Department Operations","Workload, completion, provider and wait-time analysis"),(c,"Financial & Payer","Billed, collected, cost, contribution and payer mix"),(d,"Patient Experience","Satisfaction, age bands, visit types and readmissions")]:
        with col: st.markdown(f"<div class='kpi'><div class='kpi-label'>{title}</div><div class='kpi-note'>{desc}</div></div>",unsafe_allow_html=True)
    st.caption("Privacy: the workbook is processed in this app session. Do not publish the source workbook or patient-level records to a public repository.")
    st.stop()

try:
    tables, all_data=load_workbook(upload.getvalue())
except Exception as e:
    st.error(f"Could not load this workbook: {e}")
    st.stop()

st.sidebar.success(f"Loaded {len(all_data):,} encounter rows")
page=st.sidebar.radio("REPORT PAGES",["Executive Overview","Department Operations","Financial & Payer Analysis","Patient Experience","Data Quality & Model"])
df=apply_filters(all_data)
if df.empty:
    st.warning("No records match the selected filters. Adjust the filters in the sidebar.")
    st.stop()

n=len(df); completed=int(df.AppointmentStatus.eq("Completed").sum()); cancelled=int(df.AppointmentStatus.eq("Cancelled").sum()); no_show=int(df.AppointmentStatus.eq("No-show").sum()); rescheduled=int(df.AppointmentStatus.eq("Rescheduled").sum())
completion=completed/n if n else 0
billed=df.BilledAmount.sum(); collected=df.CollectedAmount.sum(); cost=df.OperatingCost.sum(); net=collected-cost
wait=avg_completed(df,"WaitMinutes"); consult=avg_completed(df,"ConsultationMinutes"); satisfaction=df.SatisfactionScore.mean(); readm=int(df.ReadmissionFlag.fillna(0).sum()); readm_rate=readm/completed if completed else 0

if page=="Executive Overview":
    page_header("Healthcare Operations | Executive Overview","A leadership view of encounter throughput and service performance")
    cols=st.columns(5)
    vals=[("Scheduled encounters",f"{n:,}","All appointment statuses"),("Completion rate",pct(completion),f"{completed:,} completed"),("Average wait",f"{wait:.1f} min","Completed encounters only"),("Collected amount",money(collected),"INR collected"),("Satisfaction",f"{satisfaction:.2f}/5","Completed encounters; blanks excluded")]
    for c,(l,v,note) in zip(cols,vals):
        with c:kpi(l,v,note)
    st.markdown("<div class='section'>Monthly operating performance</div>",unsafe_allow_html=True)
    left,right=st.columns([1.55,1])
    with left:
        m=df.dropna(subset=["Date"]).copy(); m["Month"]=m.Date.dt.to_period("M").dt.to_timestamp()
        trend=m.groupby("Month").agg(Scheduled=("EncounterID","count"),Completed=("AppointmentStatus",lambda s:(s=="Completed").sum())).reset_index()
        fig=go.Figure(); fig.add_trace(go.Scatter(x=trend.Month,y=trend.Scheduled,name="Scheduled",mode="lines+markers",line=dict(color=NAVY,width=3))); fig.add_trace(go.Scatter(x=trend.Month,y=trend.Completed,name="Completed",mode="lines+markers",line=dict(color=TEAL,width=3)))
        fig.update_layout(height=330,margin=dict(l=10,r=10,t=20,b=10),legend=dict(orientation="h",y=1.12),paper_bgcolor="white",plot_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    with right:
        status=df.AppointmentStatus.value_counts().rename_axis("Status").reset_index(name="Encounters")
        fig=px.pie(status,names="Status",values="Encounters",hole=.62,color="Status",color_discrete_map={"Completed":TEAL,"Cancelled":GOLD,"No-show":RED,"Rescheduled":"#7894B5"})
        fig.update_layout(height=330,margin=dict(l=5,r=5,t=20,b=5),legend=dict(orientation="h",y=-.1),paper_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    st.markdown("<div class='section'>Department workload and completion</div>",unsafe_allow_html=True)
    dept=df.groupby("DepartmentName").agg(Scheduled=("EncounterID","count"),Completed=("AppointmentStatus",lambda s:(s=="Completed").sum())).reset_index().sort_values("Scheduled")
    dept["Completion Rate"]=dept.Completed/dept.Scheduled
    fig=go.Figure(); fig.add_trace(go.Bar(y=dept.DepartmentName,x=dept.Scheduled,name="Scheduled",orientation="h",marker_color="#9AAEC4")); fig.add_trace(go.Bar(y=dept.DepartmentName,x=dept.Completed,name="Completed",orientation="h",marker_color=TEAL)); fig.update_layout(barmode="overlay",height=420,margin=dict(l=10,r=10,t=15,b=10),paper_bgcolor="white",plot_bgcolor="white",legend=dict(orientation="h",y=1.1))
    st.plotly_chart(fig,use_container_width=True)
    st.caption("Completion rate = completed encounters ÷ all scheduled encounters. Cancelled, no-show and rescheduled appointments remain in the denominator.")

elif page=="Department Operations":
    page_header("Department Operations","Workload, throughput, provider performance and patient access")
    cols=st.columns(5)
    for c,(l,v,note) in zip(cols,[("Encounters",f"{n:,}","Scheduled"),("Completion",pct(completion),"Completed / scheduled"),("No-show rate",pct(no_show/n if n else 0),f"{no_show:,} no-shows"),("Average wait",f"{wait:.1f} min","Completed only"),("Consultation",f"{consult:.1f} min","Completed only")]):
        with c:kpi(l,v,note)
    dep=df.groupby("DepartmentName").agg(Encounters=("EncounterID","count"),Completed=("AppointmentStatus",lambda s:(s=="Completed").sum()),Wait=("WaitMinutes","mean"),Satisfaction=("SatisfactionScore","mean")).reset_index()
    dep["Completion Rate"]=dep.Completed/dep.Encounters
    l,r=st.columns(2)
    with l:
        f=px.bar(dep.sort_values("Encounters"),x="Encounters",y="DepartmentName",orientation="h",color="Completion Rate",color_continuous_scale=["#E8A14B",TEAL],title="Department workload and completion"); f.update_layout(height=430,paper_bgcolor="white",plot_bgcolor="white"); st.plotly_chart(f,use_container_width=True)
    with r:
        m=df.dropna(subset=["Date"]).copy();m["Month"]=m.Date.dt.to_period("M").dt.to_timestamp();tr=m.groupby("Month").agg(Encounters=("EncounterID","count"),Completed=("AppointmentStatus",lambda s:(s=="Completed").sum())).reset_index();tr["Completion Rate"]=tr.Completed/tr.Encounters
        f=go.Figure();f.add_bar(x=tr.Month,y=tr.Encounters,name="Encounters",marker_color="#9AAEC4");f.add_scatter(x=tr.Month,y=tr["Completion Rate"]*tr.Encounters.max(),name="Completion rate (scaled)",mode="lines+markers",line=dict(color=TEAL,width=3));f.update_layout(title="Monthly volume and completion trend",height=430,paper_bgcolor="white",plot_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    st.markdown("<div class='section'>Department and provider scorecard</div>",unsafe_allow_html=True)
    score=df.groupby(["DepartmentName","ProviderName"],dropna=False).agg(Encounters=("EncounterID","count"),Completed=("AppointmentStatus",lambda s:(s=="Completed").sum()),Avg_Wait=("WaitMinutes","mean"),Avg_Satisfaction=("SatisfactionScore","mean")).reset_index();score["Completion_Rate"]=score.Completed/score.Encounters
    st.dataframe(score.sort_values(["DepartmentName","Encounters"],ascending=[True,False]).style.format({"Avg_Wait":"{:.1f}","Avg_Satisfaction":"{:.2f}","Completion_Rate":"{:.1%}"}),use_container_width=True,height=380)
    st.caption("Provider-level values are descriptive and should be interpreted alongside workload and case mix.")

elif page=="Financial & Payer Analysis":
    page_header("Financial & Payer Analysis","Revenue conversion, operating cost and payer-level performance")
    cols=st.columns(5)
    for c,(l,v,note) in zip(cols,[("Billed",money(billed),"INR billed"),("Collected",money(collected),"INR collected"),("Operating cost",money(cost),"INR operating cost"),("Net contribution",money(net),"Collected less operating cost"),("Collection rate",pct(collected/billed if billed else 0),"Collected ÷ billed")]):
        with c:kpi(l,v,note)
    l,r=st.columns(2)
    with l:
        m=df.dropna(subset=["Date"]).copy();m["Month"]=m.Date.dt.to_period("M").dt.to_timestamp();tr=m.groupby("Month").agg(Billed=("BilledAmount","sum"),Collected=("CollectedAmount","sum")).reset_index();f=go.Figure();f.add_bar(x=tr.Month,y=tr.Billed,name="Billed",marker_color="#9AAEC4");f.add_bar(x=tr.Month,y=tr.Collected,name="Collected",marker_color=TEAL);f.update_layout(title="Monthly billed vs collected",barmode="group",height=390,paper_bgcolor="white",plot_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    with r:
        payer=df.groupby(["PayerName","PayerType"]).agg(Billed=("BilledAmount","sum"),Collected=("CollectedAmount","sum"),Cost=("OperatingCost","sum")).reset_index();payer["Collection Rate"]=payer.Collected/payer.Billed.replace(0,pd.NA);f=px.bar(payer,x="PayerName",y=["Billed","Collected"],barmode="group",title="Payer billed and collected",color_discrete_sequence=["#9AAEC4",TEAL]);f.update_layout(height=390,paper_bgcolor="white",plot_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    st.markdown("<div class='section'>Payer variance and department contribution</div>",unsafe_allow_html=True)
    payer["Collection Gap"]=payer.Billed-payer.Collected;payer["Net Contribution"]=payer.Collected-payer.Cost
    st.dataframe(payer.style.format({"Billed":"₹{:,.0f}","Collected":"₹{:,.0f}","Cost":"₹{:,.0f}","Collection Gap":"₹{:,.0f}","Net Contribution":"₹{:,.0f}","Collection Rate":"{:.1%}"}),use_container_width=True)
    dept=df.groupby("DepartmentName").agg(Collected=("CollectedAmount","sum"),Cost=("OperatingCost","sum")).reset_index();dept["Net Contribution"]=dept.Collected-dept.Cost;f=px.bar(dept.sort_values("Net Contribution"),x="Net Contribution",y="DepartmentName",orientation="h",title="Net contribution by department",color="Net Contribution",color_continuous_scale=[RED,"#E8EAF0",TEAL]);f.update_layout(height=390,paper_bgcolor="white",plot_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    st.caption("Net contribution is a simplified operational metric (collected amount minus operating cost), not audited accounting profit. Claim-date analysis is available in the Power BI DAX pack via USERELATIONSHIP.")

elif page=="Patient Experience":
    page_header("Patient Experience","Service quality, satisfaction, wait-time and readmission patterns")
    cols=st.columns(4)
    for c,(l,v,note) in zip(cols,[("Satisfaction",f"{satisfaction:.2f}/5","Blank scores excluded"),("Average wait",f"{wait:.1f} min","Completed only"),("Readmission rate",pct(readm_rate),f"{readm:,} readmission flags"),("Completed encounters",f"{completed:,}","Completed status")]):
        with c:kpi(l,v,note)
    l,r=st.columns(2)
    with l:
        sat=df.dropna(subset=["SatisfactionScore"]);f=px.histogram(sat,x="SatisfactionScore",nbins=10,title="Satisfaction score distribution",color_discrete_sequence=[TEAL]);f.update_layout(height=360,paper_bgcolor="white",plot_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    with r:
        f=px.box(df[df.AppointmentStatus.eq("Completed")],x="VisitType",y="WaitMinutes",color="VisitType",title="Wait time by visit type");f.update_layout(height=360,showlegend=False,paper_bgcolor="white",plot_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    st.markdown("<div class='section'>Experience by department and visit type</div>",unsafe_allow_html=True)
    exp=df.groupby(["DepartmentName","VisitType"]).agg(Avg_Satisfaction=("SatisfactionScore","mean"),Avg_Wait=("WaitMinutes","mean"),Encounters=("EncounterID","count")).reset_index()
    f=px.density_heatmap(exp,x="VisitType",y="DepartmentName",z="Avg_Satisfaction",histfunc="avg",title="Average satisfaction by department and visit type",color_continuous_scale="Tealgrn");f.update_layout(height=430,paper_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    age=df.groupby(["AgeBand","VisitType"]).size().reset_index(name="Encounters");f=px.density_heatmap(age,x="VisitType",y="AgeBand",z="Encounters",title="Encounter volume by age band and visit type",color_continuous_scale="Blues");f.update_layout(height=350,paper_bgcolor="white");st.plotly_chart(f,use_container_width=True)
    st.caption("Satisfaction is recorded for completed encounters only. Readmission rate is defined here as readmission-flagged encounters divided by completed encounters.")

else:
    page_header("Data Quality & Model","Validation checks, star-schema structure and assumptions")
    fact=tables["Fact_Encounters"]
    checks=[]
    checks.append(("Fact row count",len(fact),"Expected 18,000"))
    checks.append(("Unique EncounterID",fact.EncounterID.nunique(),"Expected one unique ID per scheduled encounter"))
    for name,key in [("Dim_Patient","PatientKey"),("Dim_Provider","ProviderKey"),("Dim_Department","DepartmentKey"),("Dim_Payer","PayerKey"),("Dim_Diagnosis","DiagnosisKey"),("Dim_Date","DateKey")]:
        checks.append((f"{name} rows",len(tables[name]),f"Unique {key}: {tables[name][key].nunique()}"))
    for fk,dim,key in [("PatientKey","Dim_Patient","PatientKey"),("ProviderKey","Dim_Provider","ProviderKey"),("DepartmentKey","Dim_Department","DepartmentKey"),("PayerKey","Dim_Payer","PayerKey"),("DiagnosisKey","Dim_Diagnosis","DiagnosisKey"),("EncounterDateKey","Dim_Date","DateKey")]:
        missing=set(fact[fk].dropna())-set(tables[dim][key].dropna())
        checks.append((f"Unmatched {fk}",len(missing),"Expected 0"))
    checks_df=pd.DataFrame(checks,columns=["Validation check","Observed","Expectation"])
    st.dataframe(checks_df,use_container_width=True,hide_index=True)
    st.markdown("<div class='section'>Model relationship design</div>",unsafe_allow_html=True)
    st.code("Dim_Patient ───────┐\nDim_Provider ──────┤\nDim_Department ────┤\nDim_Payer ─────────┤── Fact_Encounters\nDim_Diagnosis ─────┤\nDim_Date ──────────┘\n  Active: EncounterDateKey\n  Inactive: DischargeDateKey, ClaimDateKey",language="text")
    st.markdown("**Assumptions:** Completion rate uses all scheduled encounters as denominator. Wait and consultation averages use completed encounters only. Satisfaction excludes blank values. Net contribution = collections less operating costs; it is not audited profit.")
    st.warning("Security_User_Department is intentionally excluded from the base reporting model. Implement and test row-level security in Power BI before using it for access control.")

st.markdown("---")
st.caption("Healthcare Operations Analytics · IMSkills Module 07 · Synthetic educational dataset only · Do not publish the source workbook or patient-level records.")
