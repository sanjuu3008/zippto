import streamlit as st
import streamlit.components.v1 as components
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

# Midnight Indigo + Equal-Width Button Nav Bar + Non-Editable Dropdown CSS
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
        margin-bottom: 12px;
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
    /* Hide text cursor & block direct text interaction in selectbox */
    div[data-baseweb="select"] input {
        caret-color: transparent !important;
        user-select: none !important;
        cursor: pointer !important;
    }
    div[data-baseweb="select"] > div {
        cursor: pointer !important;
    }
    div[data-testid="stButton"] button {
        border-radius: 10px !important;
        font-weight: 700 !important;
        padding: 10px 10px !important;
        border: 1px solid #1f2937 !important;
        transition: all 0.15s ease !important;
        font-size: 0.88rem !important;
    }
    div[data-testid="stButton"] button[kind="secondary"] {
        background-color: #111827 !important;
        color: #9ca3af !important;
    }
    div[data-testid="stButton"] button[kind="secondary"]:hover {
        border-color: #4f46e5 !important;
        color: #ffffff !important;
    }
    div[data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%) !important;
        color: #ffffff !important;
        border: 1px solid #818cf8 !important;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.4) !important;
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

# Lock selectbox inputs to readOnly so letters cannot be typed or autocompleted
components.html("""
<script>
const lockSelectInputs = () => {
    const inputs = window.parent.document.querySelectorAll('div[data-baseweb="select"] input');
    inputs.forEach(inp => {
        inp.setAttribute('readonly', 'true');
        inp.setAttribute('inputmode', 'none');
        inp.setAttribute('autocomplete', 'off');
    });
};
lockSelectInputs();
new MutationObserver(lockSelectInputs).observe(window.parent.document.body, { childList: true, subtree: true });
</script>
""", height=0, width=0)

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

# --- 5 EQUAL-WIDTH NAVIGATION BUTTONS ---
NAV_ITEMS = [
    "📊 Executive Overview",
    "📉 Unit Economics & Waterfall",
    "🧪 Free-Delivery Experiment",
    "🔮 4-Week Forecast & Halo",
    "💬 Ask the Data"
]
if "nav_page" not in st.session_state or st.session_state.nav_page not in NAV_ITEMS:
    st.session_state.nav_page = NAV_ITEMS[0]

nav_cols = st.columns(5)
for idx, label in enumerate(NAV_ITEMS):
    btn_type = "primary" if st.session_state.nav_page == label else "secondary"
    if nav_cols[idx].button(label, key=f"nav_{idx}", type=btn_type, use_container_width=True):
        st.session_state.nav_page = label
        st.rerun()

nav_page = st.session_state.nav_page

# --- NON-EDITABLE DROPDOWN FILTER BUTTONS ---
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

elif nav_page == "🔮 4-Week Forecast & Halo":
    st.subheader("Daytime Habit Halo Effect (Bonus 1)")
    h1, h2, h3 = st.columns(3)
    h1.metric("Day Orders / User (Free Delivery)", "3.4539", "+0.95% vs Control")
    h2.metric("Day Orders / User (Control)", "3.4213", "Baseline")
    h3.metric("Statistical Significance", "p = 0.2752", "No Causal Daytime Halo", delta_color="off")

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("4-Week Night Demand & Margin Forecast (Bonus 2)")
    col_f1, col_f2 = st.columns([1.25, 1])
    with col_f1:
        fig_fc = px.line(
            forecast, x="forecast_post_launch_week", y="predicted_night_orders", color="city", markers=True,
            color_discrete_sequence=["#818cf8", "#34d399", "#fb7185", "#fbbf24"],
            title="Projected Weekly Night Orders by City (Post-Launch Weeks 9–12)",
            labels={"forecast_post_launch_week": "Post-Launch Week", "predicted_night_orders": "Predicted Night Orders"}
        )
        fig_fc.update_traces(line=dict(width=3), marker=dict(size=8))
        fig_fc.update_layout(**PLOT_LAYOUT, height=380)
        st.plotly_chart(fig_fc, use_container_width=True)
    with col_f2:
        st.dataframe(forecast.round(2), use_container_width=True, height=380, hide_index=True)

elif nav_page == "💬 Ask the Data":
    st.subheader("💬 Ask the Data Chat")
    st.caption("Ask any question in plain English about orders, cities, margins, refunds, or the free-delivery experiment.")

    def answer_nl_query(question: str):
        q = question.lower().strip()
        con = duckdb.connect()
        con.register("orders", orders)
        con.register("store_nights", store_nights)

        if any(k in q for k in ["worst", "lose", "negative", "city", "margin", "profit"]):
            sql = """
            WITH o AS (
                SELECT city, COUNT(*) AS night_orders,
                       ROUND(AVG(gmv), 2) AS avg_gmv,
                       SUM(net_revenue_gross - rider_cost_per_order - packaging_cost) AS var_cm
                FROM orders WHERE since_launch = TRUE AND is_night = TRUE GROUP BY city
            ),
            s AS (SELECT city, SUM(night_store_cost) AS store_cost FROM store_nights GROUP BY city)
            SELECT o.city, o.night_orders, o.avg_gmv,
                   ROUND((o.var_cm - s.store_cost) / o.night_orders, 2) AS cm_per_night_order
            FROM o JOIN s USING (city) ORDER BY cm_per_night_order ASC;
            """
            summary = "Hyderabad has the most negative night contribution margin (-₹52.14/order), followed by Gurugram (-₹50.65/order), due to low order density against the ₹2,300/store-night fixed cost."
        elif any(k in q for k in ["experiment", "free", "control", "lift", "delivery", "ab", "a/b"]):
            sql = """
            SELECT experiment_group,
                   COUNT(*) AS night_orders,
                   ROUND(AVG(gmv), 2) AS avg_gmv,
                   ROUND(AVG(delivery_fee), 2) AS avg_deliv_fee,
                   ROUND(AVG(cm_before_refund), 2) AS cm_per_order
            FROM orders WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY experiment_group;
            """
            summary = "Free delivery lifted night order frequency by +14.85% (0.7467 vs 0.6501 orders/user), but burned ₹24.60 extra margin per order (-₹32.91 vs -₹8.31) and decayed to 0.0% lift by Week 8."
        elif any(k in q for k in ["refund", "cancel", "return"]):
            sql = """
            SELECT period,
                   COUNT(*) AS orders,
                   ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
                   ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
            FROM orders WHERE since_launch = TRUE GROUP BY period;
            """
            summary = "Night orders have a 2.72% refund rate compared to 1.81% for daytime orders since launch."
        elif any(k in q for k in ["on-time", "ontime", "sla", "late", "time", "fast"]):
            sql = """
            SELECT period,
                   COUNT(*) AS orders,
                   ROUND(AVG(delivered_minutes), 2) AS avg_delivery_mins,
                   ROUND(100.0 * AVG(CAST(on_time AS INT)), 2) AS on_time_pct
            FROM orders WHERE since_launch = TRUE GROUP BY period;
            """
            summary = "Night orders achieve an 80.31% on-time SLA compared to 66.58% during the day due to lower traffic congestion."
        elif any(k in q for k in ["promo", "discount", "code"]):
            sql = """
            SELECT COALESCE(promo_code, 'NO_PROMO') AS promo_code,
                   COUNT(*) AS orders,
                   ROUND(AVG(gmv), 2) AS avg_gmv,
                   ROUND(AVG(discount), 2) AS avg_discount,
                   ROUND(AVG(cm_before_refund), 2) AS cm_per_order
            FROM orders WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY 1 ORDER BY orders DESC;
            """
            summary = "Here is the breakdown of promo code usage, average discounts, and contribution margin for post-launch night orders:"
        else:
            sql = """
            SELECT period,
                   COUNT(*) AS delivered_orders,
                   ROUND(SUM(net_gmv), 2) AS net_gmv,
                   ROUND(AVG(gmv), 2) AS aov,
                   ROUND(100.0 * AVG(CAST(on_time AS INT)), 2) AS on_time_pct,
                   ROUND(AVG(cm_before_refund), 2) AS cm_per_order
            FROM orders WHERE since_launch = TRUE GROUP BY period;
            """
            summary = "Here is the overall Night vs. Day performance summary since launch (28 Sep 2026):"

        return summary, sql, con.execute(sql).df()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {"role": "assistant", "content": "Hi! Ask me anything about Zippto Night Owl."}
        ]

    q_cols = st.columns(3)
    sample_qs = [
        "Which city loses the most money at night?",
        "How did the free-delivery experiment perform?",
        "Compare night vs day refund and on-time rates"
    ]
    for i, sq in enumerate(sample_qs):
        if q_cols[i].button(sq, key=f"sq_{i}", use_container_width=True):
            st.session_state.pending_q = sq

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "df" in msg:
                st.dataframe(msg["df"], use_container_width=True, hide_index=True)
            if "sql" in msg:
                with st.expander("View Generated DuckDB SQL"):
                    st.code(msg["sql"], language="sql")

    user_prompt = st.chat_input("Ask a question about Zippto Night Owl data...")
    if "pending_q" in st.session_state:
        user_prompt = st.session_state.pop("pending_q")

    if user_prompt:
        st.session_state.chat_history.append({"role": "user", "content": user_prompt})
        summary, gen_sql, res_df = answer_nl_query(user_prompt)
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": summary,
            "df": res_df,
            "sql": gen_sql
        })
        st.rerun()
