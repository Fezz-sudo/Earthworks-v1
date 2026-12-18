import io
import streamlit as st
import plotly.graph_objects as go
import earthworks_engine as eng

st.set_page_config(page_title="Earthworks Optimisation MVP", layout="wide")
st.title("Earthworks Cost & Vertical Alignment Optimiser")

# --- Sidebar Inputs ---
st.sidebar.header("Site & Rate Parameters")
uploaded_file = st.sidebar.file_uploader(
    "Upload Survey File (.csv or .xlsx)",
    type=["csv", "xlsx"]
)
cell_area = st.sidebar.number_input("Grid Cell Area (m²)", min_value=1.0, value=100.0, step=10.0)
cut_rate = st.sidebar.number_input("Bulk Cut Rate (ZAR/m³)", min_value=0.0, value=85.0, step=5.0)
fill_rate = st.sidebar.number_input("Bulk Fill Rate (ZAR/m³)", min_value=0.0, value=110.0, step=5.0)

# --- Load Survey Data ---
if uploaded_file is not None:
    if uploaded_file.name.lower().endswith(".xlsx"):
        point_ids, existing_list, design_list = eng.load_survey_from_excel(uploaded_file)
    else:
        text_stream = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
        point_ids, existing_list, design_list = eng.load_survey_from_csv(text_stream)
else:
    point_ids, existing_list, design_list = eng.load_survey_from_csv("full_survey.csv")

# --- Run Baseline & Optimisation ---
base_cut_vol, base_fill_vol, base_net_bal, _, _, base_tot_cost = eng.evaluate_design_surface(
    existing_list, design_list, cell_area, cut_rate, fill_rate
)

opt_dz, opt_saved, opt_net_bal, shifts_tested, costs_tested = eng.optimise_vertical_shift(
    existing_list, design_list, cell_area, cut_rate, fill_rate, base_tot_cost
)

# Interactive slider defaulting to the optimal shift
custom_dz = st.sidebar.slider(
    "Inspect Vertical Shift Δz (m)",
    min_value=-3.0,
    max_value=3.0,
    value=float(opt_dz),
    step=0.1,
)

active_design = eng.shifted_elevations(design_list, custom_dz)
act_cut_vol, act_fill_vol, act_net_bal, _, _, act_tot_cost = eng.evaluate_design_surface(
    existing_list, active_design, cell_area, cut_rate, fill_rate
)
act_saved = base_tot_cost - act_tot_cost

# --- Top KPI Summary Cards ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Optimal Shift (Δz)", f"{opt_dz:+.2f} m")
col2.metric("Baseline Cost", f"R {base_tot_cost:,.2f}")
col3.metric(
    f"Active Cost (Δz = {custom_dz:+.2f} m)",
    f"R {act_tot_cost:,.2f}",
    delta=f"-R {act_saved:,.2f}",
    delta_color="inverse"
)
col4.metric("Active Net Balance", f"{act_net_bal:,.1f} m³")

# --- Chart 1: Longitudinal Elevation Profile Comparison ---
st.subheader("1. Existing Ground vs. Baseline Design vs. Shifted Design Profile")
fig_profile = go.Figure()

fig_profile.add_trace(go.Scatter(
    x=point_ids, y=existing_list, mode="lines+markers",
    name="Existing Ground (NGL)", line=dict(color="#2E7D32", width=3)
))
fig_profile.add_trace(go.Scatter(
    x=point_ids, y=design_list, mode="lines+markers",
    name="Baseline Design (Δz = 0.0 m)", line=dict(color="#757575", width=2, dash="dash")
))
fig_profile.add_trace(go.Scatter(
    x=point_ids, y=active_design, mode="lines+markers",
    name=f"Shifted Design (Δz = {custom_dz:+.2f} m)", line=dict(color="#1565C0", width=3)
))

fig_profile.update_layout(
    xaxis_title="Survey Station / Point ID",
    yaxis_title="Elevation (m MSL)",
    hovermode="x unified",
    height=420
)
st.plotly_chart(fig_profile, width="stretch")

# --- Chart 2: Total Cost vs. Vertical Shift Curve ---
st.subheader("2. Earthworks Cost Optimisation Curve (Cost vs. Δz)")
fig_cost = go.Figure()

fig_cost.add_trace(go.Scatter(
    x=shifts_tested, y=costs_tested, mode="lines+markers",
    name="Total Earthworks Cost (ZAR)", line=dict(color="#D84315", width=3)
))
fig_cost.add_trace(go.Scatter(
    x=[opt_dz], y=[base_tot_cost - opt_saved], mode="markers+text",
    name="Global Minimum Cost",
    text=[f"Optimal: {opt_dz:+.2f} m (R {base_tot_cost - opt_saved:,.0f})"],
    textposition="top center",
    marker=dict(color="#1B5E20", size=14, symbol="star")
))

fig_cost.update_layout(
    xaxis_title="Vertical Alignment Shift Δz (m)",
    yaxis_title="Total Earthworks Cost (ZAR)",
    hovermode="x unified",
    height=400
)
st.plotly_chart(fig_cost, width="stretch")
