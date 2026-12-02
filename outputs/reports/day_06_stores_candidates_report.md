# Day 6 Completion Report — Stores & Candidate Sites

**Goal for Day 6:** Create valid existing-store (`stores.csv`) and proposed new-store (`candidate_sites.csv`) datasets for mapping and suitability comparison.

---

## 1. Existing Stores (`data/sample/stores.csv`)
- Generated **150 synthetic stores** (`50` each around Connaught Place, Karol Bagh, and Lajpat Nagar) using the logic from `notebooks/GeoPulse_Store_Dataset.ipynb` with a fixed random seed (`42`) so results stay repeatable.
- Also saved the raw notebook-column file in `data/raw/delhi_store_data.csv`.
- Added `store_type` so Week 4's scoring and overlap analysis can separate your own outlets from competing outlets:
  - **Own brand stores (`own`):** `30` stores (`10` per hub)
  - **Competitor stores (`competitor`):** `120` stores (`40` per hub)
- **Missing values:** `0` | **Zone match:** `50` stores in `Z001`, `50` in `Z002`, `50` in `Z003`.

---

## 2. Candidate Store Sites (`data/sample/candidate_sites.csv`)
Created **8 potential new store locations** across commercial, mixed-use, and residential zones so the dashboard and scoring model can compare high-traffic vs. lower-cost options:

| Candidate ID | Candidate Name | Area | Zone ID (Type) | Est. Monthly Rent (INR) |
| :--- | :--- | :--- | :--- | :---: |
| `C001` | CP Inner Circle Block B | Connaught Place | `Z001` (`commercial`) | ₹420,000 |
| `C002` | CP Outer Ring Radial | Connaught Place | `Z001` (`commercial`) | ₹310,000 |
| `C003` | Karol Bagh Ajmal Khan North | Karol Bagh | `Z002` (`commercial`) | ₹265,000 |
| `C004` | Karol Bagh Metro Plaza | Karol Bagh | `Z002` (`commercial`) | ₹225,000 |
| `C005` | Lajpat Nagar Central Plaza | Lajpat Nagar | `Z003` (`mixed-use`) | ₹240,000 |
| `C006` | Lajpat Nagar Ring Road Edge | Lajpat Nagar | `Z003` (`mixed-use`) | ₹195,000 |
| `C007` | Janpath Corner Arcade | Janpath | `Z004` (`mixed-use`) | ₹290,000 |
| `C008` | Defence Colony Market Block | Defence Colony | `Z006` (`residential`) | ₹175,000 |

---

## 3. Quality Checks Passed
- **Stores (`stores.csv`):** `150` rows, `0` missing values, `150` unique `store_id` values.
- **Candidates (`candidate_sites.csv`):** `8` rows, `0` missing values, `8` unique `candidate_id` values, all located inside valid Delhi zones.
- **Synthetic label:** Both datasets include `source_type = "synthetic"`.
