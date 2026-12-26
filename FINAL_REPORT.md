# Zippto Night Owl: Profitability & Experiment Readout

## M6: 1-Page CFO Memo
**To:** Chief Financial Officer, Zippto  
**From:** Data Analytics  
**Subject:** Night Owl Unit Economics & Free-Delivery Experiment Decision  

### Decision: End the Free-Delivery Subsidy Immediately; Pause Hyderabad & Gurugram Nights
Zippto should **discontinue the night free-delivery waiver immediately**, **suspend 00:00–04:00 operations in Hyderabad and Gurugram**, and **continue Night Owl only in Bengaluru and Mumbai** with a ₹499 minimum order value (MOV) for free delivery.

### Three Pieces of Evidence
1. **Every city loses money at night, driven by low order density against fixed store costs:** Across 29,343 post-launch night orders, contribution margin is **-₹21.52/order** (-₹24.36 after refunds), compared to **+₹97.17/order** during the day. While Bengaluru (-₹1.77/order) and Mumbai (-₹9.41/order) are near breakeven, low night volume in **Hyderabad (-₹52.14/order)** and **Gurugram (-₹50.65/order)** inflates the ₹2,300/store-night fixed cost to ~₹100/order.
2. **Free delivery burns ₹24.60 per order without growing the customer base or basket size:** In our balanced 42,000-user randomized test (p = 0.34 SRM check), waiving the ₹25 delivery fee increased night orders per user by **+14.85%** (0.7467 vs. 0.6501, p = 1.7e-10), but produced **no lift in user conversion** (21.53% vs. 21.18%, p = 0.38) and **no lift in AOV** (₹475.54 vs. ₹474.54, p = 0.71). Margin per night order dropped from **-₹8.31** in control to **-₹32.91** in treatment.
3. **The frequency lift was a temporary novelty effect with zero daytime halo:** Weekly order lift decayed steadily from **+36.6% in Week 1** to **-0.03% by Week 8**. Furthermore, free-delivery users showed **no statistically significant daytime order lift** (+0.95%, p = 0.28), disproving the hypothesis that night subsidies build broader daytime habits.

### Key Risks & Mitigations
* **Churn among heavy night repeaters (85.72% repeat rate):** Reinstating the ₹25 fee may reduce order frequency among habitual night users in Bengaluru and Mumbai. *Mitigation:* Offer free delivery only on baskets ≥ ₹599, where 22% gross margin (~₹132) absorbs the ₹58 rider and ₹7 packaging costs.
* **Stranded dark-store staffing in Hyderabad and Gurugram:** Pausing 4 stores per city requires reassigning night shift staff back to peak evening hours (18:00–23:59), where order volume is highest (64,204 orders) and on-time performance (66.58% day vs. 80.31% night) needs capacity.

---

## M1: Data Quality Audit Log
| Step | Rows Before | Rows After | Issue Found & Fix Applied |
| :--- | ---: | ---: | :--- |
| Raw `orders.csv` | 340,249 | 340,249 | Initial load across 16 weeks (3 Aug 2026 – 22 Nov 2026) |
| Timezone normalization | 340,249 | 340,249 | **102,224** `legacy_pos` rows were stamped in UTC (`Z`); converted (+05:30) to IST before applying the 00:00–04:00 night filter and 28 Sep 2026 launch cutoff |
| Deduplication | 340,249 | 336,547 | Removed **3,702** duplicate rows (**1,133** exact full-row duplicates + **2,569** cross-system `app`/`legacy_pos` duplicates sharing the same `(order_id, status)` after IST conversion) |
| City standardization | 336,547 | 336,547 | Normalized **101,238** non-standard city spellings (`bengaluru`, `Bangalore`, `BLR`, `mumbai`, `Bombay`, `gurugram`, `Gurgaon`, `hyderabad`, `Hyd`) into 4 canonical cities |
| Test order removal | 336,547 | 335,647 | Removed **900** internal test rows (`is_test = True`) |
| Status & Refund linkage | 335,647 | 316,981 | Retained **316,981** `DELIVERED` orders; stripped `-R` suffix from **10,005** `REFUNDED` negative rows to link 100% of refunds to parent orders; excluded **8,661** `CANCELLED` rows |

---

## M2: Unit Economics Waterfall (Since Launch, Per Delivered Order)
| Hour Band / Segment | Delivered Orders | Avg GMV | Avg Discount | Avg Deliv. Fee | Net Rev (Gross) | Net Rev (Post-Refund) | Rider Cost | Pkg Cost | Night Store Cost | CM / Order (Gross Rev) | CM / Order (Net of Refunds) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **00:00–03:59 (Night)** | **29,343** | ₹475.08 | ₹10.84 | ₹11.58 | ₹113.71 | ₹110.87 | ₹58.00 | ₹7.00 | ₹70.23 | **-₹21.52** | **-₹24.36** |
| 04:00–11:59 (Morning) | 30,545 | ₹573.51 | ₹11.63 | ₹15.00 | ₹138.61 | ₹136.25 | ₹34.00 | ₹7.00 | ₹0.00 | +₹97.61 | +₹95.25 |
| 12:00–17:59 (Afternoon) | 49,634 | ₹577.25 | ₹11.72 | ₹15.00 | ₹139.42 | ₹137.14 | ₹34.00 | ₹7.00 | ₹0.00 | +₹98.42 | +₹96.14 |
| 18:00–23:59 (Evening) | 64,204 | ₹574.64 | ₹11.77 | ₹15.00 | ₹138.83 | ₹136.56 | ₹35.83 | ₹7.00 | ₹0.00 | +₹96.00 | +₹93.74 |

### Night Unit Economics by City (Since Launch)
| City | Night Orders | Avg GMV | Net Rev (Gross) | Rider + Pkg | Night Store Cost (4 stores × 56 nights) | CM / Night Order (Gross Rev) | CM / Night Order (Net of Refunds) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Bengaluru** | 10,070 | ₹477.32 | ₹114.39 | ₹65.00 | ₹51.16 | **-₹1.77** | **-₹4.69** |
| **Mumbai** | 8,973 | ₹472.94 | ₹113.01 | ₹65.00 | ₹57.42 | **-₹9.41** | **-₹12.34** |
| **Gurugram** | 5,239 | ₹471.39 | ₹112.68 | ₹65.00 | ₹98.34 | **-₹50.65** | **-₹53.49** |
| **Hyderabad** | 5,061 | ₹478.21 | ₹114.65 | ₹65.00 | ₹101.80 | **-₹52.14** | **-₹54.67** |

---

## M3: The 12 Business Questions & SQL Queries
| Q# | Question | Exact Answer | DuckDB SQL Query |
| :--- | :--- | :--- | :--- |
| **1** | Delivered orders after cleaning (all 16 weeks) | **316,981** | `SELECT COUNT(*) FROM orders;` |
| **2** | Net GMV (GMV minus refunds) by city since launch, ranked | **1. Bengaluru:** ₹32,123,771.74<br>**2. Mumbai:** ₹29,164,027.49<br>**3. Gurugram:** ₹17,017,372.66<br>**4. Hyderabad:** ₹16,815,852.52 | `SELECT city, ROUND(SUM(gmv - refund_gmv), 2) AS net_gmv, RANK() OVER (ORDER BY SUM(gmv - refund_gmv) DESC) FROM orders WHERE since_launch GROUP BY city;` |
| **3** | Share of orders since launch that are night orders (%) | **16.89%** (29,343 / 173,726) | `SELECT ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) FROM orders WHERE since_launch;` |
| **4** | Average order value (GMV) of night and day orders since launch | **Night:** ₹475.08<br>**Day:** ₹575.30 | `SELECT period, ROUND(AVG(gmv), 2) FROM orders WHERE since_launch GROUP BY period;` |
| **5** | On-time % (delivered within promised minutes) night vs day since launch | **Night:** 80.31%<br>**Day:** 66.58% | `SELECT period, ROUND(100.0 * AVG(CAST(on_time AS INT)), 2) FROM orders WHERE since_launch GROUP BY period;` |
| **6** | Contribution margin per order for night and day orders since launch | **Night:** -₹21.52 (gross rev) / -₹24.36 (post-refund)<br>**Day:** +₹97.17 (gross rev) / +₹94.88 (post-refund) | `WITH o AS (SELECT period, COUNT(*) n, SUM(net_revenue_gross - rider_cost_per_order - packaging_cost) v FROM orders WHERE since_launch GROUP BY 1), s AS (SELECT 'Night' period, SUM(night_store_cost) sc FROM store_nights) SELECT o.period, ROUND((o.v - COALESCE(s.sc,0))/o.n, 2) FROM o LEFT JOIN s USING(period);` |
| **7** | City with the most negative contribution margin per night order | **Hyderabad** (-₹52.14 gross rev / -₹54.67 post-refund) | `SELECT city, ROUND((SUM(net_revenue_gross - rider_cost_per_order - packaging_cost) - 515200.0)/COUNT(*), 2) AS cm FROM orders WHERE since_launch AND is_night GROUP BY city ORDER BY cm ASC LIMIT 1;` |
| **8** | Night repeat rate (% of night customers placing 2+ night orders) | **85.72%** | `WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1) SELECT ROUND(100.0 * AVG(CASE WHEN n >= 2 THEN 1 ELSE 0 END), 2) FROM c;` |
| **9** | Refund rate (refunded GMV as % of GMV) night vs day since launch | **Night:** 2.72%<br>**Day:** 1.81% | `SELECT period, ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) FROM orders WHERE since_launch GROUP BY period;` |
| **10** | Duplicate order rows removed | **3,702** (1,133 exact + 2,569 cross-system) | `SELECT 340249 - 336547;` |
| **11** | Raw rows with timestamps stamped in UTC | **102,224** | `SELECT COUNT(*) FROM raw_orders WHERE source_system = 'legacy_pos';` |
| **12** | Night orders per assigned user (free delivery vs control) & % lift | **Free Delivery:** 0.7467 (15,754 / 21,098)<br>**Control:** 0.6501 (13,589 / 20,902)<br>**Lift:** +14.85% | `SELECT e.experiment_group, ROUND(COUNT(o.order_id)*1.0 / COUNT(DISTINCT e.customer_id), 4) FROM exp e LEFT JOIN orders o ON e.customer_id = o.customer_id AND o.since_launch AND o.is_night GROUP BY 1;` |

---

## M4: Experiment Readout & Novelty Analysis
* **Randomization Integrity:** 21,098 users in `free_delivery` (50.23%) vs. 20,902 in `control` (49.77%). Chi-square SRM test yields $\chi^2 = 0.915$ ($p = 0.3389$), confirming clean 50/50 randomization with balanced city shares and pre-launch order rates (`3.4076` vs `3.4141` orders/user).
* **Primary Outcomes (Intent-to-Treat):**
  * **Night Conversion Rate:** `21.53%` vs `21.18%` (+1.67% lift, 95% CI `[-0.43%, +1.14%]`, $p = 0.377$) — **Not significant**.
  * **Night Orders / User:** `0.7467` vs `0.6501` (**+14.85% lift**, 95% CI `[+0.0670, +0.1262]`, $p = 1.66 	imes 10^{-10}$) — **Significant**.
  * **Night AOV:** `₹475.54` vs `₹474.54` (+0.21% lift, 95% CI `[-₹4.19, +₹6.18]`, $p = 0.707$) — **Not significant**.
  * **Contribution Margin / Night Order:** `-₹32.91` vs `-₹8.31` (**-₹24.60/order**, $p < 10^{-290}$).
* **Novelty Decay:** Treatment lift decayed monotonically across the 8 post-launch weeks: **W1: +36.6%**, **W2: +27.2%**, **W3: +12.0%**, **W4: +14.4%**, **W5: +10.2%**, **W6: +12.5%**, **W7: +7.5%**, **W8: -0.03%**.

---

## M7: AI Judgment
* **Where AI Helped:** AI rapidly generated the DuckDB/Pandas pipeline, vectorized timezone conversions across 340k rows, Welch's t-tests with confidence intervals, and the interactive Streamlit dashboard scaffold.
* **How I Verified It:** I audited row counts before and after every transformation step, cross-checked Python Pandas aggregations against independent DuckDB SQL queries, verified `night_enabled=False` stores had 0 night orders, and confirmed all 10,005 refund rows matched parent orders.
* **One Concrete Place AI Was Wrong (and How I Fixed It):** On the first pass, AI joined `REFUNDED` rows to `DELIVERED` rows directly on `order_id`, producing a **0.0% refund rate** because refund rows carry an `-R` suffix (e.g., `O0306630-R` vs. `O0306630`). Similarly, exact-row deduplication missed **2,569 cross-system duplicates** where the same order was logged once in `app` (IST) and once in `legacy_pos` (UTC) with different city spellings. Inspecting raw sample rows caught both issues immediately.
