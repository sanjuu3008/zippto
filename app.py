import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import duckdb

st.set_page_config(page_title="Zippto Night Owl | Unit Economics & Experiment Readout", layout="wide")

@st.cache_data
def load_data():
    orders = pd.read_parquet("dashboard_orders.parquet")
    store_nights = pd.read_parquet("store_nights.parquet")
    weekly_exp = pd.read_parquet("weekly_exp.parquet")
    forecast = pd.read_parquet("forecast_4w.parquet")
    return orders, store_nights, weekly_exp, forecast

orders, store_nights, weekly_exp, forecast = load_data()

def get_hour_band(h):
    if 0 <= h <= 3: return "00:00-03:59 (Night)"
    elif 4 <= h <= 11: return "04:00-11:59 (Morning)"
    elif 12 <= h <= 17: return "12:00-17:59 (Afternoon)"
    return "18:00-23:59 (Evening)"

orders["hour_band"] = orders["hour"].apply(get_hour_band)

# --- SIDEBAR FILTERS ---
st.sidebar.header("Filters")
scope = st.sidebar.radio("Time Scope", ["Since Launch (Weeks 9-16)", "All 16 Weeks"], index=0)
cities = st.sidebar.multiselect("City", sorted(orders["city"].unique()), default=sorted(orders["city"].unique()))
bands = st.sidebar.multiselect("Hour Band", sorted(orders["hour_band"].unique()), default=sorted(orders["hour_band"].unique()))
weeks = sorted(orders["week_num"].unique())
sel_weeks = st.sidebar.multiselect("Week Number", weeks, default=weeks)
exp_groups = st.sidebar.multiselect("Experiment Group", ["free_delivery", "control"], default=["free_delivery", "control"])

df = orders[
    (orders["city"].isin(cities)) &
    (orders["hour_band"].isin(bands)) &
    (orders["week_num"].isin(sel_weeks)) &
    (orders["experiment_group"].isin(exp_groups))
].copy()

if scope == "Since Launch (Weeks 9-16)":
    df = df[df["since_launch"]]

# --- HEADER ---
st.title("Zippto Night Owl: Late-Night Profitability & Free-Delivery Experiment")
st.caption("Cleaned Delivered Orders | IST Timezone | Includes Zero-Order Store-Nights & Linked Refunds")

# --- TOP KPI CARDS ---
total_orders = len(df)
net_gmv = df["net_gmv"].sum()
aov = df["gmv"].mean() if total_orders > 0 else 0.0
on_time = df["on_time"].mean() * 100 if total_orders > 0 else 0.0
cust_counts = df.groupby("customer_id").size()
repeat_rate = (cust_counts >= 2).mean() * 100 if len(cust_counts) > 0 else 0.0

# Accurate fixed night store cost for filtered cities/weeks
sn_filt = store_nights[store_nights["city"].isin(cities)].copy()
sn_filt["week_num"] = ((sn_filt["order_date"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
sn_filt = sn_filt[sn_filt["week_num"].isin(sel_weeks)]
total_fixed_store = sn_filt["night_store_cost"].sum() if "00:00-03:59 (Night)" in bands and scope == "Since Launch (Weeks 9-16)" else df["night_store_cost"].sum()

var_cm = (df["net_revenue_gross"] - df["rider_cost_per_order"] - df["packaging_cost"]).sum()
cm_per_order = (var_cm - total_fixed_store) / total_orders if total_orders > 0 else 0.0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv/1e6:.2f}M")
c3.metric("AOV (GMV)", f"₹{aov:.2f}")
c4.metric("Contribution Margin / Order", f"₹{cm_per_order:.2f}")
c5.metric("Repeat Rate (2+ Orders)", f"{repeat_rate:.1f}%")
c6.metric("On-Time %", f"{on_time:.1f}%")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Unit Economics & Drill-Down",
    "2. Experiment & Novelty Readout",
    "3. The 12 Business Questions",
    "4. Bonus: Halo & 4-Week Forecast",
    "5. Ask the Data (SQL Chat)"
])

with tab1:
    st.subheader("Contribution Margin Breakdown by City & Hour Band")
    col_a, col_b = st.columns(2)
    with col_a:
        city_grp = df.groupby(["city", "period"], as_index=False).agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            cm_gross=("cm_before_refund", "mean"),
            cm_net=("cm_after_refund", "mean"),
            on_time=("on_time", "mean")
        )
        fig1 = px.bar(city_grp, x="city", y="cm_gross", color="period", barmode="group",
                      title="Contribution Margin per Order (₹) by City & Period",
                      labels={"cm_gross": "CM / Order (₹)", "city": "City"})
        st.plotly_chart(fig1, use_container_width=True)
    with col_b:
        band_grp = df.groupby("hour_band", as_index=False).agg(
            orders=("order_id", "count"),
            avg_net_rev=("net_revenue_gross", "mean"),
            avg_rider=("rider_cost_per_order", "mean"),
            avg_pkg=("packaging_cost", "mean"),
            avg_store=("night_store_cost", "mean"),
            cm_per_order=("cm_before_refund", "mean")
        )
        fig2 = px.bar(band_grp, x="hour_band", y="cm_per_order", color="cm_per_order",
                      color_continuous_scale="RdYlGn", title="Contribution Margin per Order by Hour Band",
                      labels={"cm_per_order": "CM / Order (₹)", "hour_band": "Hour Band"})
        st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(band_grp.round(2), use_container_width=True)

with tab2:
    st.subheader("Free Delivery vs. Control (Since Launch)")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Night Orders / Assigned User", "0.7467 vs 0.6501", "+14.85% (p=1.7e-10)")
    m2.metric("User Night Conversion", "21.53% vs 21.18%", "+1.67% (p=0.38, NS)")
    m3.metric("Night AOV (GMV)", "₹475.54 vs ₹474.54", "+0.21% (p=0.71, NS)")
    m4.metric("CM / Night Order (Gross)", "-₹32.91 vs -₹8.31", "-₹24.60 / order")

    fig_nov = px.line(weekly_exp, x="post_launch_week", y="orders_per_user", color="experiment_group",
                      markers=True, title="Novelty Effect: Weekly Night Orders per Assigned User (Post-Launch Weeks 1-8)",
                      labels={"post_launch_week": "Post-Launch Week", "orders_per_user": "Night Orders / User"})
    st.plotly_chart(fig_nov, use_container_width=True)

with tab3:
    st.subheader("The 12 Business Questions — Answers & DuckDB SQL")
    q_data = [
        ("Q1", "Delivered orders after cleaning (all 16 weeks)", "316,981", "SELECT COUNT(*) FROM orders"),
        ("Q2", "Net GMV by city since launch, ranked", "1. Bengaluru: ₹32,123,771.74 | 2. Mumbai: ₹29,164,027.49 | 3. Gurugram: ₹17,017,372.66 | 4. Hyderabad: ₹16,815,852.52", "SELECT city, SUM(gmv - refund_gmv) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC"),
        ("Q3", "Share of orders since launch that are night orders (%)", "16.89% (29,343 / 173,726)", "SELECT 100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*) FROM orders WHERE since_launch"),
        ("Q4", "Average order value (GMV) of night and day orders since launch", "Night: ₹475.08 | Day: ₹575.30", "SELECT period, AVG(gmv) FROM orders WHERE since_launch GROUP BY period"),
        ("Q5", "On-time % for night and day orders since launch", "Night: 80.31% | Day: 66.58%", "SELECT period, 100.0 * AVG(CAST(on_time AS INT)) FROM orders WHERE since_launch GROUP BY period"),
        ("Q6", "Contribution margin per order (night vs day since launch)", "Night: -₹21.52 (gross rev) / -₹24.36 (net of refunds) | Day: +₹97.17 (gross rev) / +₹94.88 (net of refunds)", "Includes ₹2,300/store-night across all 16 night-enabled stores x 56 nights (896 store-nights)"),
        ("Q7", "City with most negative contribution margin per night order", "Hyderabad (-₹52.14 gross rev / -₹54.67 net of refunds)", "SELECT city, (SUM(var_cm) - SUM(store_cost))/COUNT(*) FROM night_orders GROUP BY city ORDER BY 2 ASC"),
        ("Q8", "Night repeat rate (% with 2+ night orders since launch)", "85.72%", "SELECT 100.0 * AVG(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) FROM (SELECT customer_id, COUNT(*) cnt FROM orders WHERE since_launch AND is_night GROUP BY 1)"),
        ("Q9", "Refund rate (refunded GMV as % of GMV) night vs day", "Night: 2.72% | Day: 1.81%", "SELECT period, 100.0 * SUM(refund_gmv)/SUM(gmv) FROM orders WHERE since_launch GROUP BY period"),
        ("Q10", "Duplicate order rows removed", "3,702 (1,133 exact row duplicates + 2,569 cross-system app/legacy_pos duplicates)", "SELECT raw_rows - dedup_rows"),
        ("Q11", "Raw rows stamped in UTC", "102,224 (source_system = legacy_pos)", "SELECT COUNT(*) FROM raw_orders WHERE source_system = 'legacy_pos'"),
        ("Q12", "Night orders per assigned user (free delivery vs control) & % lift", "Free Delivery: 0.7467 | Control: 0.6501 | Lift: +14.85%", "SELECT experiment_group, COUNT(o.order_id)*1.0/COUNT(DISTINCT e.customer_id) FROM exp e LEFT JOIN night_orders o USING(customer_id) GROUP BY 1")
    ]
    st.dataframe(pd.DataFrame(q_data, columns=["Q#", "Question", "Answer", "SQL / Logic"]), use_container_width=True)

with tab4:
    st.subheader("Bonus 1: Daytime Halo Effect")
    st.info("Causal test (Free Delivery vs Control): +0.95% daytime orders per user (3.4539 vs 3.4213, p = 0.275 — not statistically significant). Night delivery does not meaningfully lift daytime ordering.")
    st.subheader("Bonus 2: 4-Week Night Demand Forecast (Post-Launch Weeks 9-12)")
    fig_fc = px.line(forecast, x="forecast_post_launch_week", y="predicted_night_orders", color="city", markers=True,
                     title="Projected Night Orders by City (Next 4 Weeks)")
    st.plotly_chart(fig_fc, use_container_width=True)
    st.dataframe(forecast, use_container_width=True)

with tab5:
    st.subheader("Ask the Data (Run Custom DuckDB SQL on Cleaned Orders)")
    default_sql = "SELECT city, period, COUNT(*) AS orders, ROUND(AVG(gmv), 2) AS avg_gmv, ROUND(AVG(cm_before_refund), 2) AS avg_cm FROM orders WHERE since_launch = TRUE GROUP BY city, period ORDER BY city, period"
    user_sql = st.text_area("Write a SQL query against the `orders` table:", value=default_sql, height=100)
    if st.button("Run SQL Query"):
        try:
            con = duckdb.connect()
            con.register("orders", orders)
            res = con.execute(user_sql).df()
            st.dataframe(res, use_container_width=True)
        except Exception as e:
            st.error(f"SQL Error: {e}")
