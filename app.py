import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import duckdb

st.set_page_config(
    page_title="Zippto Night Owl: Late-Night Profitability & Free-Delivery Experiment Analysis",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Midnight Indigo + Top Navigation Bar CSS
st.markdown("""
<style>
    [data-testid="collapsedControl"] { display: none; }
    .stApp {
        background-color: #090d16;
        color: #f8fafc;
    }
    .block-container {
        padding-top: 3.2rem;
        padding-bottom: 2.2rem;
        max-width: 1440px;
    }
    .top-navbar {
        background: linear-gradient(90deg, #111827 0%, #1e1b4b 50%, #111827 100%);
        border: 1px solid #312e81;
        border-radius: 14px;
        padding: 16px 22px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
    }
    .brand-title {
        font-size: 1.22rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.01em;
    }
    .brand-sub {
        font-size: 0.82rem;
        color: #a5b4fc;
        margin-top: 2px;
    }
    .status-pill {
        background: rgba(99, 102, 241, 0.2);
        border: 1px solid #6366f1;
        color: #c7d2fe;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        white-space: nowrap;
    }
    div[data-testid="stRadio"] > div {
        background-color: #111827;
        border: 1px solid #1f2937;
        padding: 6px 10px;
        border-radius: 12px;
        gap: 8px;
        justify-content: center;
    }
    div[data-testid="stRadio"] label {
        background-color: transparent;
        padding: 6px 14px;
        border-radius: 8px;
        color: #9ca3af !important;
        font-weight: 600 !important;
    }
    div[data-testid="stRadio"] label:has(input:checked) {
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.35);
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(160deg, #111827 0%, #0f172a 100%);
        border: 1px solid #1e293b;
        border-bottom: 3px solid #6366f1;
        padding: 15px 18px;
        border-radius: 12px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.3);
    }
    div[data-testid="stMetric"] label {
        color: #94a3b8 !important;
        font-size: 0.76rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #f8fafc !important;
        font-size: 1.6rem !important;
        font-weight: 800 !important;
    }
</style>
""", unsafe_allow_html=True)

PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(17, 24, 39, 0.85)",
    plot_bgcolor="rgba(17, 24, 39, 0.0)",
    font=dict(color="#e5e7eb", family="Inter, sans-serif"),
    xaxis=dict(gridcolor="#1f2937", zerolinecolor="#374151"),
    yaxis=dict(gridcolor="#1f2937", zerolinecolor="#374151"),
    margin=dict(t=50, b=28, l=20, r=20)
)

@st.cache_data
def load_data():
    orders = pd.read_parquet("dashboard_orders.parquet")
    store_nights = pd.read_parquet("store_nights.parquet")
    weekly_exp = pd.read_parquet("weekly_exp.parquet")
    forecast = pd.read_parquet("forecast_4w.parquet")
    return orders, store_nights, weekly_exp, forecast

orders, store_nights, weekly_exp, forecast = load_data()

def get_hour_band(h):
    if 0 <= h <= 3: return "00:00–03:59 (Night)"
    elif 4 <= h <= 11: return "04:00–11:59 (Morning)"
    elif 12 <= h <= 17: return "12:00–17:59 (Afternoon)"
    return "18:00–23:59 (Evening)"

orders["hour_band"] = orders["hour"].apply(get_hour_band)

# --- TOP HEADER BAR ---
st.markdown("""
<div class="top-navbar">
    <div>
        <div class="brand-title">🦉 Zippto Night Owl: Late-Night Profitability & Free-Delivery Experiment Analysis</div>
        <div class="brand-sub">00:00–04:00 IST Unit Economics, Store-Level Margins & Randomized Controlled Trial Readout</div>
    </div>
    <div class="status-pill">● 316,981 CLEANED ORDERS · 4 CITIES</div>
</div>
""", unsafe_allow_html=True)

# --- TOP HORIZONTAL NAVIGATION BAR ---
nav_page = st.radio(
    "Navigation",
    [
        "📊 Executive Overview",
        "📉 Unit Economics & Waterfall",
        "🧪 Free-Delivery Experiment",
        "📋 12 Business Questions",
        "🔮 Forecast & AI SQL Chat"
    ],
    horizontal=True,
    label_visibility="collapsed"
)

# --- UNIFORM DROPDOWN FILTER BUTTONS ---
with st.expander("🎛️ Global Filters (Window, City, Hour Band, Week, Experiment Arm)", expanded=True):
    f1, f2, f3, f4, f5 = st.columns(5)
    with f1:
        scope = st.selectbox("Window", ["Since Launch (W9–16)", "All 16 Weeks"], index=0)
    with f2:
        all_cities = sorted(orders["city"].unique())
        sel_city = st.selectbox("City", ["All Cities"] + all_cities, index=0)
    with f3:
        all_bands = ["00:00–03:59 (Night)", "04:00–11:59 (Morning)", "12:00–17:59 (Afternoon)", "18:00–23:59 (Evening)"]
        sel_band = st.selectbox("Hour Band", ["All Hour Bands", "Night Only (00:00–03:59)", "Day Only (04:00–23:59)"] + all_bands, index=0)
    with f4:
        avail_weeks = sorted(orders[orders["since_launch"]]["week_num"].unique()) if scope == "Since Launch (W9–16)" else sorted(orders["week_num"].unique())
        week_labels = ["All Weeks"] + [f"Week {w}" for w in avail_weeks]
        sel_week_label = st.selectbox("Week", week_labels, index=0)
    with f5:
        sel_exp = st.selectbox("Experiment Arm", ["All Arms (Both)", "free_delivery", "control"], index=0)

# Map dropdown selections to filter lists
cities = all_cities if sel_city == "All Cities" else [sel_city]

if sel_band == "All Hour Bands":
    bands = all_bands
elif sel_band == "Night Only (00:00–03:59)":
    bands = ["00:00–03:59 (Night)"]
elif sel_band == "Day Only (04:00–23:59)":
    bands = ["04:00–11:59 (Morning)", "12:00–17:59 (Afternoon)", "18:00–23:59 (Evening)"]
else:
    bands = [sel_band]

sel_weeks = avail_weeks if sel_week_label == "All Weeks" else [int(sel_week_label.replace("Week ", ""))]
exp_groups = ["free_delivery", "control"] if sel_exp == "All Arms (Both)" else [sel_exp]

df = orders[
    (orders["city"].isin(cities)) &
    (orders["hour_band"].isin(bands)) &
    (orders["week_num"].isin(sel_weeks)) &
    (orders["experiment_group"].isin(exp_groups))
].copy()

if scope == "Since Launch (W9–16)":
    df = df[df["since_launch"]]

# --- KPI STRIP ---
total_orders = len(df)
net_gmv = df["net_gmv"].sum()
aov = df["gmv"].mean() if total_orders > 0 else 0.0
on_time = df["on_time"].mean() * 100 if total_orders > 0 else 0.0
refund_rate = (df["refund_gmv"].sum() / df["gmv"].sum() * 100) if df["gmv"].sum() > 0 else 0.0
cust_counts = df.groupby("customer_id").size()
repeat_rate = (cust_counts >= 2).mean() * 100 if len(cust_counts) > 0 else 0.0

sn_filt = store_nights[store_nights["city"].isin(cities)].copy()
sn_filt["week_num"] = ((sn_filt["order_date"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
sn_filt = sn_filt[sn_filt["week_num"].isin(sel_weeks)]

if "00:00–03:59 (Night)" in bands and len(exp_groups) == 2 and scope == "Since Launch (W9–16)":
    total_fixed_store = sn_filt["night_store_cost"].sum()
else:
    total_fixed_store = df["night_store_cost"].sum()

var_cm = (df["net_revenue_gross"] - df["rider_cost_per_order"] - df["packaging_cost"]).sum()
cm_per_order = (var_cm - total_fixed_store) / total_orders if total_orders > 0 else 0.0

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Delivered Orders", f"{total_orders:,}", sel_city)
k2.metric("Net GMV", f"₹{net_gmv/1e6:.2f}M", f"Refund: {refund_rate:.2f}%")
k3.metric("Avg Order Value", f"₹{aov:.2f}", "Night ₹475 vs Day ₹575")
k4.metric("CM / Order", f"₹{cm_per_order:.2f}", "Negative" if cm_per_order < 0 else "Positive", delta_color="inverse" if cm_per_order < 0 else "normal")
k5.metric("Repeat Rate (2+)", f"{repeat_rate:.1f}%", "Night: 85.7%")
k6.metric("On-Time SLA %", f"{on_time:.1f}%", "Night: 80.3%")

st.markdown("<br>", unsafe_allow_html=True)

# --- PAGE ROUTING ---
if nav_page == "📊 Executive Overview":
    c_left, c_right = st.columns(2)
    with c_left:
        city_comp = df.groupby(["city", "period"], as_index=False).agg(cm=("cm_before_refund", "mean"))
        fig_city = px.bar(
            city_comp, x="city", y="cm", color="period", barmode="group",
            color_discrete_map={"Night": "#fb7185", "Day": "#10b981"},
            title="Contribution Margin / Order (₹): Night vs. Day by City",
            text_auto=".1f"
        )
        fig_city.update_layout(**PLOT_LAYOUT, height=410)
        st.plotly_chart(fig_city, use_container_width=True)

    with c_right:
        fig_nov = px.line(
            weekly_exp, x="post_launch_week", y="orders_per_user", color="experiment_group",
            markers=True,
            color_discrete_map={"free_delivery": "#818cf8", "control": "#34d399"},
            title="Free-Delivery Novelty Decay (Weekly Night Orders / User)",
            labels={"post_launch_week": "Post-Launch Week", "orders_per_user": "Night Orders / User"}
        )
        fig_nov.update_traces(line=dict(width=3), marker=dict(size=8))
        fig_nov.update_layout(**PLOT_LAYOUT, height=410)
        st.plotly_chart(fig_nov, use_container_width=True)

elif nav_page == "📉 Unit Economics & Waterfall":
    night_df = df[df["is_night"]]
    w1, w2 = st.columns([1.15, 1])
    with w1:
        if len(night_df) > 0:
            avg_gmv_n = night_df["gmv"].mean()
            avg_disc_n = night_df["discount"].mean()
            cogs_n = 0.78 * (avg_gmv_n - avg_disc_n)
            deliv_n = night_df["delivery_fee"].mean()
            rider_n = night_df["rider_cost_per_order"].mean()
            pkg_n = night_df["packaging_cost"].mean()
            store_n = (total_fixed_store / len(night_df)) if len(exp_groups) == 2 else night_df["night_store_cost"].mean()
            final_cm_n = (avg_gmv_n - avg_disc_n - cogs_n + deliv_n - rider_n - pkg_n - store_n)

            fig_wf = go.Figure(go.Waterfall(
                orientation="v",
                measure=["absolute", "relative", "relative", "relative", "relative", "relative", "relative", "total"],
                x=["Avg GMV", "Discounts", "COGS (78%)", "Deliv. Fee", "Rider Cost", "Packaging", "Store Fixed", "CM / Order"],
                textposition="outside",
                y=[avg_gmv_n, -avg_disc_n, -cogs_n, deliv_n, -rider_n, -pkg_n, -store_n, final_cm_n],
                text=[f"₹{v:.1f}" for v in [avg_gmv_n, -avg_disc_n, -cogs_n, deliv_n, -rider_n, -pkg_n, -store_n, final_cm_n]],
                connector={"line": {"color": "#4b5563"}},
                decreasing={"marker": {"color": "#fb7185"}},
                increasing={"marker": {"color": "#10b981"}},
                totals={"marker": {"color": "#6366f1"}}
            ))
            fig_wf.update_layout(**PLOT_LAYOUT, title="Night Order Margin Waterfall (₹ / Order)", height=410)
            st.plotly_chart(fig_wf, use_container_width=True)
        else:
            st.info("Select 'All Hour Bands' or 'Night Only (00:00–03:59)' in the Hour Band dropdown to view the Night Waterfall.")

    with w2:
        hr_df = df.groupby("hour", as_index=False).agg(orders=("order_id", "count"), avg_cm=("cm_before_refund", "mean"))
        fig_hr = px.bar(
            hr_df, x="hour", y="avg_cm", color="avg_cm",
            color_continuous_scale=["#fb7185", "#818cf8", "#10b981"],
            title="24-Hour Profitability Curve (CM / Order by IST Hour)",
            labels={"hour": "Hour (IST)", "avg_cm": "CM / Order (₹)"}
        )
        fig_hr.update_layout(**PLOT_LAYOUT, height=410, coloraxis_showscale=False)
        st.plotly_chart(fig_hr, use_container_width=True)

    st.markdown("##### Dark Store Night Drill-Down (Includes Zero-Order Store-Nights)")
    sn_store = sn_filt.groupby(["city", "store_id"], as_index=False).agg(
        nights=("order_date", "count"),
        zero_nights=("sn_orders", lambda s: (s == 0).sum()),
        night_orders=("sn_orders", "sum"),
        store_cost=("night_store_cost", "sum")
    )
    night_tmp = night_df.copy()
    night_tmp["var_profit"] = night_tmp["net_revenue_gross"] - night_tmp["rider_cost_per_order"] - night_tmp["packaging_cost"]
    st_var = night_tmp.groupby("store_id", as_index=False)["var_profit"].sum()
    sn_store = sn_store.merge(st_var, on="store_id", how="left").fillna({"var_profit": 0.0})
    sn_store["net_cm"] = sn_store["var_profit"] - sn_store["store_cost"]
    sn_store["cm_per_order"] = np.where(sn_store["night_orders"] > 0, sn_store["net_cm"] / sn_store["night_orders"], np.nan)
    st.dataframe(
        sn_store[["city", "store_id", "night_orders", "zero_nights", "cm_per_order", "net_cm"]].sort_values("cm_per_order").round(2),
        use_container_width=True, hide_index=True
    )

elif nav_page == "🧪 Free-Delivery Experiment":
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Night Orders / User", "0.7467 vs 0.6501", "+14.85% (p = 1.66e-10)")
    e2.metric("User Night Conversion", "21.53% vs 21.18%", "+1.67% (p = 0.38, NS)")
    e3.metric("Night AOV (GMV)", "₹475.54 vs ₹474.54", "+0.21% (p = 0.71, NS)")
    e4.metric("Margin / Night Order", "-₹32.91 vs -₹8.31", "-₹24.60 extra burn", delta_color="inverse")

    col_e1, col_e2 = st.columns([1.25, 1])
    with col_e1:
        fig_nov = px.line(
            weekly_exp, x="post_launch_week", y="orders_per_user", color="experiment_group",
            markers=True,
            color_discrete_map={"free_delivery": "#818cf8", "control": "#34d399"},
            title="Weekly Night Orders per Assigned User (Post-Launch Weeks 1–8)"
        )
        fig_nov.update_traces(line=dict(width=3), marker=dict(size=8))
        fig_nov.update_layout(**PLOT_LAYOUT, height=380)
        st.plotly_chart(fig_nov, use_container_width=True)

    with col_e2:
        night_since_all = orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(cities)]
        city_exp = night_since_all.groupby(["city", "experiment_group"], as_index=False).agg(avg_cm=("cm_before_refund", "mean"))
        fig_ce = px.bar(
            city_exp, x="city", y="avg_cm", color="experiment_group", barmode="group",
            color_discrete_map={"free_delivery": "#818cf8", "control": "#34d399"},
            title="Night CM / Order by City & Experiment Group",
            text_auto=".1f"
        )
        fig_ce.update_layout(**PLOT_LAYOUT, height=380)
        st.plotly_chart(fig_ce, use_container_width=True)

elif nav_page == "📋 12 Business Questions":
    search_q = st.text_input("Filter questions by keyword:", placeholder="e.g., Hyderabad, UTC, repeat, margin, lift...")
    q_data = [
        ("Q1", "Delivered orders after cleaning (all 16 weeks)", "316,981", "SELECT COUNT(*) FROM orders;"),
        ("Q2", "Net GMV (GMV minus refunds) by city since launch, ranked", "1. Bengaluru: ₹32,123,771.74 | 2. Mumbai: ₹29,164,027.49 | 3. Gurugram: ₹17,017,372.66 | 4. Hyderabad: ₹16,815,852.52", "SELECT city, ROUND(SUM(gmv - refund_gmv), 2) AS net_gmv, RANK() OVER (ORDER BY SUM(gmv - refund_gmv) DESC) FROM orders WHERE since_launch GROUP BY city;"),
        ("Q3", "Share of orders since launch that are night orders (%)", "16.89% (29,343 / 173,726)", "SELECT ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) FROM orders WHERE since_launch;"),
        ("Q4", "Average order value (GMV) of night and day orders since launch", "Night: ₹475.08 | Day: ₹575.30", "SELECT period, ROUND(AVG(gmv), 2) FROM orders WHERE since_launch GROUP BY period;"),
        ("Q5", "On-time % (delivered within promised minutes) night vs day since launch", "Night: 80.31% | Day: 66.58%", "SELECT period, ROUND(100.0 * AVG(CAST(on_time AS INT)), 2) FROM orders WHERE since_launch GROUP BY period;"),
        ("Q6", "Contribution margin per order (night vs day since launch)", "Night: -₹21.52 (gross rev) / -₹24.36 (post-refund) | Day: +₹97.17 (gross rev) / +₹94.88 (post-refund)", "Includes ₹2,300/store-night across all 16 night-enabled stores x 56 nights (896 store-nights, including 0-order nights)."),
        ("Q7", "City with most negative contribution margin per night order", "Hyderabad (-₹52.14 gross rev / -₹54.67 post-refund)", "SELECT city, ROUND((SUM(net_revenue_gross - rider_cost_per_order - packaging_cost) - 515200.0)/COUNT(*), 2) FROM orders WHERE since_launch AND is_night GROUP BY city ORDER BY 2 ASC LIMIT 1;"),
        ("Q8", "Night repeat rate (% of night customers placing 2+ night orders)", "85.72%", "WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1) SELECT ROUND(100.0 * AVG(CASE WHEN n >= 2 THEN 1 ELSE 0 END), 2) FROM c;"),
        ("Q9", "Refund rate (refunded GMV as % of GMV) night vs day since launch", "Night: 2.72% | Day: 1.81%", "SELECT period, ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) FROM orders WHERE since_launch GROUP BY period;"),
        ("Q10", "Duplicate order rows removed", "3,702 (1,133 exact row duplicates + 2,569 cross-system app/legacy_pos duplicates)", "SELECT 340249 - 336547;"),
        ("Q11", "Raw rows stamped in UTC", "102,224 (source_system = legacy_pos)", "SELECT COUNT(*) FROM raw_orders WHERE source_system = 'legacy_pos';"),
        ("Q12", "Night orders per assigned user (free delivery vs control) & % lift", "Free Delivery: 0.7467 | Control: 0.6501 | Lift: +14.85%", "SELECT e.experiment_group, ROUND(COUNT(o.order_id)*1.0 / COUNT(DISTINCT e.customer_id), 4) FROM exp e LEFT JOIN orders o ON e.customer_id = o.customer_id AND o.since_launch AND o.is_night GROUP BY 1;")
    ]
    q_df = pd.DataFrame(q_data, columns=["Q#", "Question", "Exact Answer", "DuckDB SQL Query"])
    if search_q:
        q_df = q_df[q_df.apply(lambda r: search_q.lower() in r.to_string().lower(), axis=1)]
    st.dataframe(q_df, use_container_width=True, hide_index=True)

elif nav_page == "🔮 Forecast & AI SQL Chat":
    col_f1, col_f2 = st.columns([1.2, 1])
    with col_f1:
        fig_fc = px.line(
            forecast, x="forecast_post_launch_week", y="predicted_night_orders", color="city", markers=True,
            color_discrete_sequence=["#818cf8", "#34d399", "#fb7185", "#fbbf24"],
            title="4-Week Night Demand Forecast by City (Post-Launch Weeks 9–12)"
        )
        fig_fc.update_traces(line=dict(width=3), marker=dict(size=8))
        fig_fc.update_layout(**PLOT_LAYOUT, height=340)
        st.plotly_chart(fig_fc, use_container_width=True)
    with col_f2:
        st.markdown("##### Daytime Halo Check & 4-Week Projection")
        st.info("Daytime Halo Test: Free-delivery users placed 3.4539 day orders vs 3.4213 in control (+0.95%, p = 0.275 — not significant).")
        st.dataframe(forecast.round(2), use_container_width=True, height=230, hide_index=True)

    st.markdown("---")
    st.subheader("💬 Ask the Data (DuckDB SQL Runner)")
    presets = {
        "Compare Night vs Day KPIs since launch": "SELECT period, COUNT(*) AS orders, ROUND(SUM(net_gmv), 2) AS net_gmv, ROUND(AVG(gmv), 2) AS aov, ROUND(100.0*AVG(CAST(on_time AS INT)), 2) AS on_time_pct, ROUND(AVG(cm_before_refund), 2) AS cm_gross FROM orders WHERE since_launch = TRUE GROUP BY period;",
        "Rank cities by Night Contribution Margin": "SELECT city, COUNT(*) AS night_orders, ROUND(AVG(gmv), 2) AS aov, ROUND(AVG(night_store_cost), 2) AS store_cost_per_ord, ROUND(AVG(cm_before_refund), 2) AS cm_gross, ROUND(AVG(cm_after_refund), 2) AS cm_net FROM orders WHERE since_launch = TRUE AND is_night = TRUE GROUP BY city ORDER BY cm_gross ASC;",
        "Compare Free Delivery vs Control by City (Night)": "SELECT city, experiment_group, COUNT(*) AS night_orders, ROUND(AVG(gmv), 2) AS aov, ROUND(AVG(delivery_fee), 2) AS avg_deliv_fee, ROUND(AVG(cm_before_refund), 2) AS cm_gross FROM orders WHERE since_launch = TRUE AND is_night = TRUE GROUP BY city, experiment_group ORDER BY city, experiment_group;"
    }
    chosen_q = st.selectbox("Select an analytical question:", list(presets.keys()))
    sql_query = st.text_area("SQL Query:", value=presets[chosen_q], height=90)
    if st.button("Run SQL Query", type="primary"):
        try:
            con = duckdb.connect()
            con.register("orders", orders)
            out_df = con.execute(sql_query).df()
            st.dataframe(out_df, use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"Query Error: {e}")
