import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import duckdb

st.set_page_config(
    page_title="Zippto Night Owl | Executive Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for crisp executive KPI cards and banners
st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 14px 16px;
        border-radius: 10px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }
    .verdict-box {
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc;
        padding: 16px 20px;
        border-radius: 10px;
        border-left: 5px solid #f59e0b;
        margin-bottom: 1.2rem;
    }
    .verdict-box h4 { margin: 0 0 6px 0; color: #fbbf24; font-size: 1.05rem; }
    .verdict-box p { margin: 0; font-size: 0.92rem; color: #e2e8f0; }
</style>
""", unsafe_allow_html=True)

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
orders["post_launch_week"] = np.where(orders["week_num"] >= 9, orders["week_num"] - 8, 0)

# --- SIDEBAR FILTERS ---
st.sidebar.markdown("## 🦉 Zippto Night Owl")
st.sidebar.caption("Interactive Decision Support")

scope = st.sidebar.radio(
    "Analysis Window",
    ["Since Launch (Weeks 9–16)", "All 16 Weeks (Full History)"],
    index=0
)

all_cities = sorted(orders["city"].unique())
cities = st.sidebar.multiselect("Cities", all_cities, default=all_cities)

all_bands = ["00:00–03:59 (Night)", "04:00–11:59 (Morning)", "12:00–17:59 (Afternoon)", "18:00–23:59 (Evening)"]
bands = st.sidebar.multiselect("Hour Bands", all_bands, default=all_bands)

avail_weeks = sorted(orders[orders["since_launch"]]["week_num"].unique()) if scope == "Since Launch (Weeks 9–16)" else sorted(orders["week_num"].unique())
sel_weeks = st.sidebar.multiselect("Weeks", avail_weeks, default=avail_weeks)

exp_groups = st.sidebar.multiselect(
    "Experiment Group",
    ["free_delivery", "control"],
    default=["free_delivery", "control"]
)

rev_basis = st.sidebar.radio(
    "Margin Basis",
    ["Gross Revenue (Before Refunds)", "Net Revenue (After Refunds)"],
    index=0
)
use_net_rev = rev_basis == "Net Revenue (After Refunds)"

# Filter dataset
df = orders[
    (orders["city"].isin(cities)) &
    (orders["hour_band"].isin(bands)) &
    (orders["week_num"].isin(sel_weeks)) &
    (orders["experiment_group"].isin(exp_groups))
].copy()

if scope == "Since Launch (Weeks 9–16)":
    df = df[df["since_launch"]]

# --- HEADER & EXECUTIVE VERDICT ---
st.title("Zippto Night Owl: Profitability & Experiment Readout")
st.markdown("""
<div class="verdict-box">
    <h4>📌 Executive Decision: End Free-Delivery Subsidy & Pause Hyderabad/Gurugram Nights</h4>
    <p>Night orders lose <b>₹21.52/order</b> (-₹24.36 post-refund) due to ₹58 rider payouts and ₹2,300/night store fixed costs.
    Free delivery lifted order frequency by <b>+14.85%</b>, but decayed to <b>0.0% by Week 8</b>, burned <b>₹24.60 extra margin/order</b>, and created <b>no daytime halo</b>.</p>
</div>
""", unsafe_allow_html=True)

# --- KPI ROW ---
total_orders = len(df)
net_gmv = df["net_gmv"].sum()
aov = df["gmv"].mean() if total_orders > 0 else 0.0
on_time = df["on_time"].mean() * 100 if total_orders > 0 else 0.0
refund_rate = (df["refund_gmv"].sum() / df["gmv"].sum() * 100) if df["gmv"].sum() > 0 else 0.0

cust_counts = df.groupby("customer_id").size()
repeat_rate = (cust_counts >= 2).mean() * 100 if len(cust_counts) > 0 else 0.0

# Exact store-night cost including zero-order store-nights for filtered cities/weeks
sn_filt = store_nights[store_nights["city"].isin(cities)].copy()
sn_filt["week_num"] = ((sn_filt["order_date"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
sn_filt = sn_filt[sn_filt["week_num"].isin(sel_weeks)]

if "00:00–03:59 (Night)" in bands and len(exp_groups) == 2:
    total_fixed_store = sn_filt["night_store_cost"].sum()
else:
    total_fixed_store = df["night_store_cost"].sum()

rev_col = "net_revenue_after_refund" if use_net_rev else "net_revenue_gross"
cm_col = "cm_after_refund" if use_net_rev else "cm_before_refund"
var_cm = (df[rev_col] - df["rider_cost_per_order"] - df["packaging_cost"]).sum()
cm_per_order = (var_cm - total_fixed_store) / total_orders if total_orders > 0 else 0.0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv/1e6:.2f}M")
c3.metric("Avg Order Value", f"₹{aov:.2f}")
c4.metric("CM / Order", f"₹{cm_per_order:.2f}", delta="Loss-making" if cm_per_order < 0 else "Profitable", delta_color="normal" if cm_per_order >= 0 else "inverse")
c5.metric("Repeat Rate (2+)", f"{repeat_rate:.1f}%")
c6.metric("On-Time %", f"{on_time:.1f}%", delta=f"Refund: {refund_rate:.2f}%", delta_color="off")

st.markdown("---")

# --- TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Unit Economics & Waterfall",
    "🧪 Free-Delivery Experiment",
    "📋 The 12 Business Questions",
    "🔮 Bonus: Halo & 4W Forecast",
    "💬 Ask the Data (AI Chat)"
])

with tab1:
    st.subheader("Unit Economics Build-Up & City/Store Drill-Down")
    night_df = df[df["is_night"]]
    day_df = df[~df["is_night"]]

    col_w1, col_w2 = st.columns([1.15, 1])
    with col_w1:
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
                x=["Avg GMV", "Discounts", "COGS (78%)", "Delivery Fee", "Rider Cost", "Packaging", "Store Fixed", "Net CM/Order"],
                textposition="outside",
                y=[avg_gmv_n, -avg_disc_n, -cogs_n, deliv_n, -rider_n, -pkg_n, -store_n, final_cm_n],
                text=[f"₹{v:.1f}" for v in [avg_gmv_n, -avg_disc_n, -cogs_n, deliv_n, -rider_n, -pkg_n, -store_n, final_cm_n]],
                connector={"line": {"color": "#94a3b8"}},
                decreasing={"marker": {"color": "#ef4444"}},
                increasing={"marker": {"color": "#10b981"}},
                totals={"marker": {"color": "#1e293b"}}
            ))
            fig_wf.update_layout(title="Night Order Margin Waterfall (₹ per Delivered Order)", height=410, margin=dict(t=50, b=20))
            st.plotly_chart(fig_wf, use_container_width=True)
        else:
            st.info("Select the 00:00–03:59 (Night) hour band in the sidebar to view the Night Order Waterfall.")

    with col_w2:
        city_comp = df.groupby(["city", "period"], as_index=False).agg(
            orders=("order_id", "count"),
            cm=(cm_col, "mean")
        )
        fig_city = px.bar(
            city_comp, x="city", y="cm", color="period", barmode="group",
            color_discrete_map={"Night": "#ef4444", "Day": "#10b981"},
            title="Contribution Margin per Order (₹): Night vs. Day by City",
            labels={"cm": "CM / Order (₹)", "city": "City", "period": "Period"},
            text_auto=".1f"
        )
        fig_city.update_layout(height=410, margin=dict(t=50, b=20))
        st.plotly_chart(fig_city, use_container_width=True)

    # Hourly trend & Store-level drill-down
    col_h1, col_h2 = st.columns(2)
    with col_h1:
        hr_df = df.groupby("hour", as_index=False).agg(
            orders=("order_id", "count"),
            avg_cm=(cm_col, "mean"),
            on_time=("on_time", "mean")
        )
        fig_hr = px.bar(
            hr_df, x="hour", y="avg_cm", color="avg_cm",
            color_continuous_scale=["#dc2626", "#f59e0b", "#16a34a"],
            title="Hourly Contribution Margin per Order (00:00 to 23:00 IST)",
            labels={"hour": "Hour of Day (IST)", "avg_cm": "CM / Order (₹)"}
        )
        fig_hr.update_layout(height=340)
        st.plotly_chart(fig_hr, use_container_width=True)

    with col_h2:
        st.markdown("**Store-Level Night Drill-Down (Night-Enabled Stores)**")
        sn_store = sn_filt.groupby(["city", "store_id"], as_index=False).agg(
            total_nights=("order_date", "count"),
            zero_order_nights=("sn_orders", lambda s: (s == 0).sum()),
            night_orders=("sn_orders", "sum"),
            total_store_cost=("night_store_cost", "sum")
        )
        night_store_rev = night_df.groupby("store_id", as_index=False).agg(
            var_cm=(rev_col, lambda s: 0.0) # placeholder for merge
        )
        night_df_tmp = night_df.copy()
        night_df_tmp["var_profit"] = night_df_tmp[rev_col] - night_df_tmp["rider_cost_per_order"] - night_df_tmp["packaging_cost"]
        st_var = night_df_tmp.groupby("store_id", as_index=False)["var_profit"].sum()
        sn_store = sn_store.merge(st_var, on="store_id", how="left").fillna({"var_profit": 0.0})
        sn_store["net_cm"] = sn_store["var_profit"] - sn_store["total_store_cost"]
        sn_store["cm_per_order"] = np.where(sn_store["night_orders"] > 0, sn_store["net_cm"] / sn_store["night_orders"], np.nan)
        st.dataframe(
            sn_store[["city", "store_id", "night_orders", "zero_order_nights", "cm_per_order", "net_cm"]]
            .sort_values("cm_per_order")
            .round(2),
            use_container_width=True,
            height=300
        )

with tab2:
    st.subheader("Free Delivery vs. Control Experiment Readout (42,000 Assigned Users)")
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Night Orders / User", "0.7467 vs 0.6501", "+14.85% (p = 1.66e-10)")
    e2.metric("User Night Conversion", "21.53% vs 21.18%", "+1.67% (p = 0.38, NS)")
    e3.metric("Night AOV (GMV)", "₹475.54 vs ₹474.54", "+0.21% (p = 0.71, NS)")
    e4.metric("Margin / Night Order", "-₹32.91 vs -₹8.31", "-₹24.60 / order burn", delta_color="inverse")

    col_e1, col_e2 = st.columns([1.3, 1])
    with col_e1:
        fig_nov = px.line(
            weekly_exp, x="post_launch_week", y="orders_per_user", color="experiment_group",
            markers=True,
            color_discrete_map={"free_delivery": "#2563eb", "control": "#64748b"},
            title="Novelty Effect: Weekly Night Orders per Assigned User (Weeks 1–8 Post-Launch)",
            labels={"post_launch_week": "Post-Launch Week", "orders_per_user": "Night Orders / Assigned User"}
        )
        fig_nov.update_layout(height=380)
        st.plotly_chart(fig_nov, use_container_width=True)

    with col_e2:
        # City-level lift breakdown
        night_since_all = orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(cities)]
        city_exp = night_since_all.groupby(["city", "experiment_group"], as_index=False).agg(
            orders=("order_id", "count"),
            avg_cm=(cm_col, "mean")
        )
        fig_ce = px.bar(
            city_exp, x="city", y="avg_cm", color="experiment_group", barmode="group",
            color_discrete_map={"free_delivery": "#2563eb", "control": "#64748b"},
            title="Night CM / Order by City & Experiment Group",
            labels={"avg_cm": "CM / Night Order (₹)", "city": "City"},
            text_auto=".1f"
        )
        fig_ce.update_layout(height=380)
        st.plotly_chart(fig_ce, use_container_width=True)

    st.markdown("**Statistical Summary Table (Intent-to-Treat & Order-Level)**")
    stat_summary = pd.DataFrame([
        ["Night Conversion Rate (User)", "21.53%", "21.18%", "+1.67%", "[-0.43%, +1.14%]", "0.3773 (Not Sig.)"],
        ["Night Orders per Assigned User", "0.7467", "0.6501", "+14.85%", "[+0.0670, +0.1262]", "1.66e-10 (Significant)"],
        ["Night AOV (GMV per Order)", "₹475.54", "₹474.54", "+0.21%", "[-₹4.19, +₹6.18]", "0.7072 (Not Sig.)"],
        ["Night CM (Gross Rev) per Order", "-₹32.91", "-₹8.31", "-295.84%", "[-₹25.89, -₹23.31]", "< 1e-290 (Significant)"],
        ["Night CM (Gross Rev) per User", "-₹24.58", "-₹5.41", "-354.64%", "[-₹20.50, -₹17.84]", "< 1e-170 (Significant)"]
    ], columns=["Metric", "Free Delivery", "Control", "Relative Lift", "95% Confidence Interval", "p-value"])
    st.dataframe(stat_summary, use_container_width=True)

with tab3:
    st.subheader("The 12 Business Questions — Verified Answers & DuckDB SQL")
    search_q = st.text_input("Filter questions by keyword (e.g., margin, refund, UTC, repeat, lift):", "")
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

with tab4:
    st.subheader("Bonus 1: Does Night Ordering Drive Daytime Habit? (Halo Effect)")
    b1, b2, b3 = st.columns(3)
    b1.metric("Day Orders/User (Free Delivery)", "3.4539", "+0.95% vs Control")
    b2.metric("Day Orders/User (Control)", "3.4213", "Baseline")
    b3.metric("Statistical Significance", "p = 0.2752", "No Causal Daytime Halo", delta_color="off")

    st.subheader("Bonus 2: 4-Week Night Demand & Margin Forecast (Post-Launch Weeks 9–12)")
    col_f1, col_f2 = st.columns([1.2, 1])
    with col_f1:
        fig_fc = px.line(
            forecast, x="forecast_post_launch_week", y="predicted_night_orders", color="city", markers=True,
            title="Projected Weekly Night Orders by City (Next 4 Weeks)",
            labels={"forecast_post_launch_week": "Post-Launch Week", "predicted_night_orders": "Forecast Night Orders"}
        )
        st.plotly_chart(fig_fc, use_container_width=True)
    with col_f2:
        st.dataframe(forecast.round(2), use_container_width=True, height=350)

with tab5:
    st.subheader("Ask the Data (Plain-English Q&A + Live DuckDB SQL)")
    presets = {
        "Compare Night vs Day KPIs since launch": "SELECT period, COUNT(*) AS orders, ROUND(SUM(net_gmv), 2) AS net_gmv, ROUND(AVG(gmv), 2) AS aov, ROUND(100.0*AVG(CAST(on_time AS INT)), 2) AS on_time_pct, ROUND(AVG(cm_before_refund), 2) AS cm_gross FROM orders WHERE since_launch = TRUE GROUP BY period;",
        "Rank cities by Night Contribution Margin": "SELECT city, COUNT(*) AS night_orders, ROUND(AVG(gmv), 2) AS aov, ROUND(AVG(night_store_cost), 2) AS store_cost_per_ord, ROUND(AVG(cm_before_refund), 2) AS cm_gross, ROUND(AVG(cm_after_refund), 2) AS cm_net FROM orders WHERE since_launch = TRUE AND is_night = TRUE GROUP BY city ORDER BY cm_gross ASC;",
        "Compare Free Delivery vs Control by City (Night)": "SELECT city, experiment_group, COUNT(*) AS night_orders, ROUND(AVG(gmv), 2) AS aov, ROUND(AVG(delivery_fee), 2) AS avg_deliv_fee, ROUND(AVG(cm_before_refund), 2) AS cm_gross FROM orders WHERE since_launch = TRUE AND is_night = TRUE GROUP BY city, experiment_group ORDER BY city, experiment_group;",
        "Promo code usage & margin impact at night": "SELECT COALESCE(promo_code, 'NONE') AS promo_code, COUNT(*) AS orders, ROUND(AVG(gmv), 2) AS aov, ROUND(AVG(discount), 2) AS avg_discount, ROUND(AVG(cm_before_refund), 2) AS cm_gross FROM orders WHERE since_launch = TRUE AND is_night = TRUE GROUP BY 1 ORDER BY orders DESC;"
    }
    chosen_q = st.selectbox("Choose a business question (or edit the SQL below):", list(presets.keys()))
    sql_query = st.text_area("DuckDB SQL Query:", value=presets[chosen_q], height=95)
    if st.button("Run Query", type="primary"):
        try:
            con = duckdb.connect()
            con.register("orders", orders)
            out_df = con.execute(sql_query).df()
            st.dataframe(out_df, use_container_width=True)
        except Exception as e:
            st.error(f"Query Error: {e}")
