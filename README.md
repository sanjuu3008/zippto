# 🦉 Zippto Night Owl: Late-Night Profitability & Free-Delivery Experiment Analysis

An end-to-end unit economics audit, data cleaning pipeline, and randomized controlled trial (RCT) readout evaluating Zippto's midnight-to-4 AM delivery launch across four Indian cities.

### 🔗 Project Links
* **Live Interactive Dashboard:** https://zippto-83kogtku4mqzueymxyrf5p.streamlit.app/
* **GitHub Repository:** https://github.com/sanjuu3008/zippto
* **Full Report & CFO Memo:** https://github.com/sanjuu3008/zippto/blob/main/report
* **Analysis Notebook (Python & DuckDB SQL):** [Untitled0.ipynb](Untitled0.ipynb)

---

### 📌 Executive Summary & CFO Decision
* **Decision:** Discontinue the night free-delivery waiver immediately, pause 00:00–04:00 IST operations in **Hyderabad** and **Gurugram**, and retain Night Owl selectively in **Bengaluru** and **Mumbai** with a **₹599 minimum order value (MOV)** threshold.
* **Unit Economics:** Post-launch night orders (29,343 delivered) lose **-₹21.52/order** (-₹24.36 net of refunds) vs. **+₹97.17/order** during the day, driven by lower AOV (₹475.08 vs. ₹575.30), higher night rider payouts (₹58/order), and ₹2,300/store-night fixed overhead.
* **Experiment Readout (42,000 Users):** Waiving the ₹25 delivery fee lifted order frequency by **+14.85%** (0.7467 vs. 0.6501 orders/user, p < 0.001), but had no statistically significant lift on conversion (p = 0.38) or AOV (p = 0.71), worsening margin by **-₹24.60/order**.
* **Novelty Decay & Halo Check:** Weekly order lift decayed from **+36.6% in Week 1** to **-0.03% by Week 8**, with **no daytime habit halo** (+0.95% daytime orders/user, p = 0.28).

---

### 🗂️ Repository Files
* [app.py](app.py) — Interactive Streamlit dashboard featuring executive KPIs, margin waterfalls, dark-store drill-downs, experiment readouts, 4-week demand forecast, and a natural-language **Ask the Data** chat interface.
* [Untitled0.ipynb](Untitled0.ipynb) — Complete Python & DuckDB SQL pipeline covering data cleaning (`340,249 → 316,981` delivered orders), unit economics, all 12 business questions, and statistical testing.
* [report](report) & [FINAL_REPORT.md](FINAL_REPORT.md) — 1-page CFO decision memo, data audit log, unit economics tables, 12 SQL answers, experiment readout, and AI judgment reflection.
* `*.parquet` — Cleaned, compressed datasets powering the live Streamlit application.
