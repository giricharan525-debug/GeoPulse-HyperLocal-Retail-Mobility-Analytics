# GeoPulse — Candidate Site Suitability Scoring Methodology

> **Guardrail Notice:** All sample datasets in `data/sample/` (Delhi: Connaught Place, Karol Bagh, Lajpat Nagar) are **synthetic/simulated** for prototyping. Suitability weights and thresholds defined here are **transparent, configurable starting points** for decision support—not scientifically validated predictors of store revenue or profit.

---

## 1. Purpose & Spatial Reference Standard

GeoPulse scores proposed retail candidate locations (`candidate_sites.csv`) using an explainable weighted linear model across **five interpretable factors** normalized to a `0–100` scale.

- **Coordinate Reference Systems (CRS):**
  - Storage and map rendering use **WGS 84 (`EPSG:4326`)**.
  - All distance, buffer, and polygon-area calculations reproject first to **WGS 84 / UTM Zone 43N (`EPSG:32643`)** in meters so proximity thresholds are metric and accurate for Delhi.
- **No Unverified Claims:**
  - `mobility_points.csv` observations measure **GPS observation ping density**, not verified store visits or customer purchases.
  - Proximity or shared-zone overlap with existing stores is a **catchment overlap risk proxy**, never proof of sales cannibalization.

---

## 2. Suitability Formula & Configurable Weights

Each candidate site receives five factor scores $S_i \in [0, 100]$. Default weights match `DEFAULT_SCORING_WEIGHTS` in [`src/geopulse/config.py`](src/geopulse/config.py):

| Factor Key | Factor Name | Default Weight | Core Question | Source Dataset / Module |
| :--- | :--- | :---: | :--- | :--- |
| `zone_suitability` | Zone suitability | **30%** (`0.30`) | Does the polygon land-use class fit retail expansion? | `zones.geojson` via `assign_points_to_zones()` |
| `footfall_level` | Footfall level | **30%** (`0.30`) | How strong is observed mobility ping activity in the zone? | `summarize_zones()` (`total_observations` / `avg_daily_observations`) |
| `own_store_distance` | Distance from own stores | **20%** (`0.20`) | Is the site far enough from existing brand outlets to avoid direct overlap? | `stores.csv` (`store_type == "own"`) in `EPSG:32643` |
| `competitor_context` | Competitor context | **10%** (`0.10`) | How crowded is the nearby competitive landscape? | `stores.csv` (`store_type == "competitor"`) in `EPSG:32643` |
| `rent_cost` | Rent / operating cost | **10%** (`0.10`) | Is estimated monthly rent commercially competitive vs. peer sites? | `candidate_sites.csv` (`estimated_monthly_rent_inr`) |

### Base Weighted Formula (All Factors Available)

$$
\text{Total Score} = 0.30\,S_{\text{zone}} + 0.30\,S_{\text{footfall}} + 0.20\,S_{\text{own}} + 0.10\,S_{\text{comp}} + 0.10\,S_{\text{rent}}
$$

- All weights $w_i \ge 0$ are user-adjustable in the dashboard/config and normalized so $\sum w_i = 1.0$.
- Output scores lie on `[0, 100]`, always accompanied by per-factor raw values, normalized `0–100` factor scores, weighted contributions, and any missing-factor notices.

---

## 3. Factor Normalization Rules (`0–100`)

Every input factor is normalized to `[0, 100]` **before** applying weights so different units (categories, ping counts, meters, INR/month) combine transparently without scale distortion.

### 3.1 Zone Suitability ($S_{\text{zone}}$, default 30%)

Assigned by spatially joining each candidate point (`EPSG:4326`) against `zones.geojson` (`predicate="intersects"`):

| Intersecting `zone_type` | Baseline Normalized Score | Rationale |
| :--- | :---: | :--- |
| `commercial` | `95` | Primary retail hub zoning (`Z001`, `Z002`) |
| `mixed-use` | `80` | Strong commercial + residential foot-traffic mix (`Z003`, `Z004`) |
| `residential` | `45` | Neighborhood convenience potential, lower general retail pull (`Z005`, `Z006`) |
| `industrial` | `20` | Limited walk-in consumer retail suitability (`Z007`, `Z008`) |
| `outside` / `unknown` | **Missing** | Candidate falls outside defined zone polygons or lacks a valid `zone_type` |

*(Baseline category scores are configurable parameters so planners can adapt them to specific store formats.)*

### 3.2 Footfall Level ($S_{\text{footfall}}$, default 30%)

Uses observed synthetic traffic in the candidate's intersecting zone (`total_observations` by default via `footfall_col="total_observations"` from `summarize_zones()`):

- **Zone-Catalog Min–Max Scaling (`footfall_scale_scope="zones"`, default):** Min–max bounds $x_{\min}$ and $x_{\max}$ are computed across **all valid zones in `zone_summary_df`** (falling back to candidate-row `zone_observations` only when `zone_summary_df` is unavailable or `footfall_scale_scope="candidates"` is explicitly selected). Anchoring on the full zone catalog prevents candidate scores from shifting artificially when scoring a single site or subset of sites:
  $$
  S_{\text{footfall}} =
  \begin{cases}
  0.0 & \text{if } x_{\max} = 0 \text{ (all zones in scope have zero traffic)} \\
  50.0 & \text{if } x_{\max} = x_{\min} > 0 \text{ (all zones in scope have equal non-zero traffic)} \\
  100 \times \dfrac{x - x_{\min}}{x_{\max} - x_{\min}} & \text{otherwise (clamped to } [0, 100]\text{)}
  \end{cases}
  $$
- **Low-Traffic & Zero-Traffic Zones:** A site inside the lowest-traffic zone in `zone_summary_df` (or any zero-traffic zone when $x_{\min} = 0$) receives $S_{\text{footfall}} = 0.0$ cleanly without dropping the site; intermediate low-to-moderate zones (`Z004`–`Z007` in the regenerated Delhi sample while `Z008` is the low-traffic zone) scale proportionally against the full zone range $[x_{\min}, x_{\max}]$.
- **Outside Polygon:** If the candidate does not intersect any zone polygon (`zone_id` is `NA`), `footfall_level` is marked **missing** rather than assumed to be `0`.

### 3.3 Distance from Own Stores ($S_{\text{own}}$, default 20%)

Computed in **`EPSG:32643`** as Euclidean distance $d_{\text{own}}$ (in meters) to the nearest existing store where `store_type == "own"`:

- **Illustrative Catchment Thresholds:**
  - **High-overlap zone ($d_{\text{own}} < 300\text{ m}$):** $S_{\text{own}} = 30 \times \dfrac{d_{\text{own}}}{300}$ (scores `0` to `30`)
  - **Transition buffer ($300\text{ m} \le d_{\text{own}} < 1{,}000\text{ m}$):** $S_{\text{own}} = 30 + 70 \times \dfrac{d_{\text{own}} - 300}{700}$ (linearly ramps `30` to `100`)
  - **Low-overlap zone ($d_{\text{own}} \ge 1{,}000\text{ m}$):** $S_{\text{own}} = 100$
- If no `own` stores exist in `stores.csv`, `own_store_distance` is marked **missing**.

### 3.4 Competitor Context ($S_{\text{comp}}$, default 10%)

Computed in **`EPSG:32643`** from existing stores where `store_type == "competitor"` within a `500 m` trade-area radius ($n_{\text{comp},500}$):

- **Fixed Saturation Cap Scaling:** Using a fixed configurable saturation cap $N_{\text{cap}} = 20$ (`competitor_saturation_cap = 20` in `scoring.py`):
  $$
  S_{\text{comp}} = 100 \times \max\left(0,\; 1 - \dfrac{n_{\text{comp},500}}{N_{\text{cap}}}\right)
  $$
  - `0` competitors within `500 m` $\rightarrow$ `100.0` (uncontested local catchment)
  - $\ge 20$ competitors within `500 m` $\rightarrow$ `0.0` (capped saturation floor; counts above `20` do not go negative and are not dynamically rescaled)
- If no `competitor` stores exist in `stores.csv`, `competitor_context` is marked **missing**.
- *(Note: In some retail categories, modest competitor clustering signals proven foot-traffic demand; planners can adjust `competitor_context` weight to `0%` or modify the curve if clustering is desirable.)*

### 3.5 Rent / Operating Cost ($S_{\text{rent}}$, default 10%)

Uses `estimated_monthly_rent_inr` from `candidate_sites.csv` (`₹175,000`–`₹420,000/mo` in the Delhi sample):

- **Inverse Min–Max Cost Normalization:** Lower monthly rent yields a higher affordability score:
  $$
  S_{\text{rent}} =
  \begin{cases}
  50.0 & \text{if } r_{\max} = r_{\min} \\
  100 \times \dfrac{r_{\max} - r}{r_{\max} - r_{\min}} & \text{otherwise}
  \end{cases}
  $$
- If `estimated_monthly_rent_inr` is `NaN`, missing, or $\le 0$, `rent_cost` is marked **missing**.

---

## 4. Explicit Missing-Factor Handling

Missing inputs must **never** be silently filled with `0` (which artificially penalizes incomplete rows) or fabricated defaults. Let $\mathcal{A}$ be the set of available factors for a candidate and $\mathcal{M}$ be the missing factors:

1. **Weight Renormalization (Default Exploratory Mode):**
   - When $\sum_{i \in \mathcal{A}} w_i > 0$, renormalize active weights proportionally:
     $$
     \tilde{w}_i = \dfrac{w_i}{\sum_{j \in \mathcal{A}} w_j}, \qquad \text{Total Score} = \sum_{i \in \mathcal{A}} \tilde{w}_i \, S_i
     $$
   - Explicitly record:
     - `missing_factors`: exact list of missing factor keys (e.g., `["rent_cost"]`)
     - `available_weight_pct`: percentage of configured weight backed by observed factors (e.g., `90%`)
     - `score_status`: `"Complete"` when $\mathcal{M} = \emptyset$, `"Partial (Renormalized)"` when $\mathcal{M} \ne \emptyset$ and $\sum_{i \in \mathcal{A}} w_i \ge 0.60$, or `"Low Coverage"` when $\sum_{i \in \mathcal{A}} w_i < 0.60$.
2. **Strict Incomplete Mode (Optional Flag):**
   - If strict completeness is required (or $\sum_{i \in \mathcal{A}} w_i = 0$), return `total_score = None` and mark the site `"Incomplete"` so partially documented locations cannot rank ahead of complete sites without review.

---

## 5. Methodological Caveats: Store Distance & Overlap vs. Sales Cannibalization

Interpreting `own_store_distance` and nearby store overlap requires domain judgment—**distance alone is neither universally good nor universally bad**, and proximity does **not** prove lost sales:

1. **Format Dependence:** High-frequency convenience formats (QSR, coffee kiosks, pharmacies) frequently operate profitably `300–500 m` apart in dense hubs, whereas destination retail (furniture, large-format apparel, hypermarkets) requires wider `1–3 km` spacing.
2. **Urban Density & Physical Barriers:** Straight-line `EPSG:32643` radii ignore multi-lane highways, metro/rail corridors, ring roads, and walk-time friction across Delhi hubs (`Connaught Place`, `Karol Bagh`, `Lajpat Nagar`). Two sites `400 m` apart across a barrier may share little practical foot traffic.
3. **Demand Overflow vs. Cannibalization:** High store proximity can coexist with unmet excess demand or multi-purpose trips. Conversely, true **sales cannibalization** measures net lost revenue/customers from an existing store after opening—which requires store-level POS transactions, customer loyalty IDs, or before/after A/B controls.
4. **Proxy Labelling Requirement:** All distance/buffer/shared-zone overlap outputs implemented in `src/geopulse/recommendation/` must remain explicitly labelled as **estimated overlap risk proxies**, not measured sales cannibalization.

---

## 6. Store Overlap Risk Proxy Tiers (`overlap.py`)

`compute_store_overlap_proxy()` evaluates three metric proxy signals in **`EPSG:32643`** using a default circular catchment radius $R = 500\text{ m}$ around each candidate site and own brand stores (`store_type == "own"`):

1. `nearest_own_store_m` ($d_{\text{own}}$): Euclidean distance (meters) to the nearest existing own store.
2. `own_buffer_overlap_pct` ($B_{\text{own}}$): Percentage of the candidate's $500\text{ m}$ circle overlapping the union of all existing own stores' $500\text{ m}$ circles.
3. `same_zone_own_stores` ($Z_{\text{own}}$): Count of existing own stores intersecting the candidate's assigned zone polygon.

> **Why Buffer Thresholds Are Set at `70%` and `30%` (Avoiding Distance Redundancy):** For two equal $R = 500\text{ m}$ circular buffers separated by distance $d$, a **single** own store at $d = 300\text{ m}$ already produces $62.38\%$ area overlap (and $50\%$ overlap occurs at $d = 404\text{ m}$), while a single own store at $d = 600\text{ m}$ produces $28.48\%$ overlap. Setting the earlier High buffer threshold at $50\%$ would trigger out to $404\text{ m}$ even for one store, making the `< 300 m` check completely redundant. Raising the cumulative buffer thresholds to **`70%` (High)** and **`30%` (Medium)** ensures distance thresholds capture direct single-store proximity while buffer overlap thresholds specifically capture **multi-store catchment encirclement** beyond those distances:

| `overlap_risk_proxy` Tier | Exact Rule (`500 m` default catchment) | Interpretation (Proxy Only — Not Proven Lost Sales) |
| :--- | :--- | :--- |
| **High** | `nearest_own_store_m < 300 m` **OR** `own_buffer_overlap_pct >= 70.0%` | Direct close proximity (`< 300 m`) to an own outlet, or heavy multi-store encirclement covering $\ge 70\%$ of the $500\text{ m}$ catchment. |
| **Medium** | Not High, **AND** (`nearest_own_store_m < 600 m` **OR** `own_buffer_overlap_pct >= 30.0%` **OR** `same_zone_own_stores > 0`) | Moderate own-store distance (`300–600 m`), multi-store buffer overlap $\ge 30\%$ beyond `600 m`, or shared zoning with an existing own outlet. |
| **Low** | `nearest_own_store_m >= 600 m` **AND** `own_buffer_overlap_pct < 30.0%` **AND** `same_zone_own_stores == 0` | Clear metric separation (`>= 600 m`), low cumulative catchment overlap (`< 30%`), and no existing own stores in the same zone. |
| **Unavailable** | No existing `own` stores in scope (`nearest_own_store_m` is `NaN`) | Brand overlap proxy cannot be calculated (competitor-density metrics still evaluate independently). |

---

## 7. Recommendation Label Thresholds

Candidate scores (`0–100`) and proximity overlap proxy tiers (`High`, `Medium`, `Low`, `Unavailable`) map to transparent decision-support labels defined in [`src/geopulse/recommendation/ranking.py`](src/geopulse/recommendation/ranking.py):

| Recommendation Label | Rule / Threshold | Interpretation |
| :--- | :--- | :--- |
| **High Priority Candidate** | `total_score >= 65.0` **and** `overlap_risk_proxy != "High"` | Strong composite suitability without high own-brand proximity overlap |
| **Review with Overlap Caution** | `total_score >= 65.0` **and** `overlap_risk_proxy == "High"` | Strong zone/footfall potential paired with `< 300 m` or `>= 70%` `500 m` brand buffer overlap |
| **Watchlist / Secondary Option** | `50.0 <= total_score < 65.0` | Moderate composite score; evaluate strategic gaps, rent, or format fit |
| **Deprioritize (Low Score)** | `total_score < 50.0` | Lower composite suitability under active weights |
| **Low Coverage (Review Inputs)** | `score_status == "Low Coverage"` (`< 60%` weight available) | Insufficient factor coverage for reliable peer comparison |
| **Incomplete / Needs Data** | `score_status == "Incomplete"` or `total_score` unavailable | Missing required inputs under strict mode or zero available weight |

---

---

## 8. Weight Sensitivity Check (`±10` Percentage Points, Renormalized)

Tested each default factor weight (`30% / 30% / 20% / 10% / 10%`) independently at `+10 pp` and `-10 pp` (clamped at `0%` and renormalized so active weights sum to `100%`) against the synthetic Delhi baseline (**baseline top 3:** `#1 C004 (67.27)`, `#2 C002 (66.38)`, `#3 C007 (64.94)`):

| Factor Perturbed (`±10 pp`) | Renormalized Target Weight | Top-3 Order Preserved? | Top-3 Set Preserved? | Resulting Top 3 (`candidate_id` · score) |
| :--- | :---: | :---: | :---: | :--- |
| `zone_suitability` `+10 pp` | `36.4%` | Yes | Yes | `C004` (`69.79`), `C002` (`68.98`), `C007` (`66.31`) |
| `zone_suitability` `-10 pp` | `22.2%` | No | Yes | `C004` (`64.19`), `C007` (`63.26`), `C002` (`63.20`) |
| `footfall_level` `+10 pp` | `36.4%` | No | No | `C002` (`69.43`), `C004` (`69.32`), `C003` (`64.82`) |
| `footfall_level` `-10 pp` | `22.2%` | No | No | `C007` (`67.29`), `C004` (`64.75`), `C008` (`64.11`) |
| `own_store_distance` `+10 pp` | `27.3%` | No | No | `C007` (`64.72`), `C008` (`63.45`), `C004` (`62.90`) |
| `own_store_distance` `-10 pp` | `11.1%` | No | No | `C004` (`72.61`), `C002` (`71.87`), `C003` (`68.95`) |
| `competitor_context` `+10 pp` | `18.2%` | No | No | `C007` (`68.13`), `C008` (`63.53`), `C004` (`61.15`) |
| `competitor_context` `-10 pp` | `0.0%` | No | No | `C004` (`74.74`), `C002` (`73.75`), `C003` (`69.23`) |
| `rent_cost` `+10 pp` | `18.2%` | No | No | `C004` (`68.39`), `C002` (`64.43`), `C006` (`63.89`) |
| `rent_cost` `-10 pp` | `0.0%` | No | No | `C002` (`68.76`), `C001` (`66.76`), `C007` (`66.26`) |

**Takeaway:** The top 3 **do not** stay identical across `±10 pp` shifts (`1 / 10` keeps the exact top-3 order; `2 / 10` keep the same top-3 set). `C004` remains in the top 3 in `9 / 10` perturbations (only leaving when rent cost drops to `0%`), while boosting `own_store_distance` or `competitor_context` elevates low-overlap, uncontested corridors (`C007`, `C008`) ahead of crowded hub locations (`C002`, `C003`).

---

## 9. Implementation Modules

- **Scoring:** [`src/geopulse/recommendation/scoring.py`](src/geopulse/recommendation/scoring.py) — `0–100` factor normalization, configurable weights, and explicit missing-factor tracking.
- **Overlap Proxy:** [`src/geopulse/recommendation/overlap.py`](src/geopulse/recommendation/overlap.py) — `EPSG:32643` store-distance and shared-zone/buffer overlap proxy calculations with explicit proxy explanations.
- **Ranking & UI:** [`src/geopulse/recommendation/ranking.py`](src/geopulse/recommendation/ranking.py) and [`app/pages/3_Site_Recommendations.py`](app/pages/3_Site_Recommendations.py) — Ranked candidate table, score breakdown charts, recommendation thresholds, and rationales.
