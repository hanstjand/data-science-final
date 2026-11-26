# Beauty Salon Service-to-Retail Cross-Sell & Client Segmentation

Data Science semester project: POS data cleaning, FP-Growth association rules, RFM + KMeans client segmentation, temporal validation, ROI simulation, and a Streamlit **Front-Desk Checkout Assistant**.

## Repository structure

| Path | Content |
|---|---|
| `01_phase1_cleaning_eda.ipynb` | Phase 1 – artifact removal, key normalization & join, FOC/package handling, sessionized baskets, EDA, baseline attachment rate |
| `02_phase2_rules_segmentation.ipynb` | Phase 2 – FP-Growth rules (Service → Retail, Service → Service), RFM value tiers, KMeans behavioral personas |
| `03_phase3_validation_simulation.ipynb` | Phase 3 – 80/20 chronological holdout validation, quarterly revenue simulation |
| `app.py` | Streamlit Front-Desk Checkout Assistant |
| `artifacts/` | Aggregated, PII-free outputs used by the app (rules, personas, validation, ROI) |
| `report/` | Executive report and figures |
| `requirements.txt` | Python dependencies |

## How to reproduce

1. Put the raw POS exports in `Salon_/` (they are **not** part of the repository; see the data privacy note below).
2. Install the dependencies (Python 3.12):
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Run the notebooks **in order** (each one reads the outputs of the previous one):
   ```bash
   jupyter nbconvert --to notebook --execute --inplace 01_phase1_cleaning_eda.ipynb
   jupyter nbconvert --to notebook --execute --inplace 02_phase2_rules_segmentation.ipynb
   jupyter nbconvert --to notebook --execute --inplace 03_phase3_validation_simulation.ipynb
   ```
4. Start the app:
   ```bash
   streamlit run app.py
   ```
   Optional deep link: `http://localhost:8501/?service=Picojoie%20Laser&persona=Machine%2FLuxe%20Therapy%20Seekers`

## Data privacy

* Raw exports (`Salon_/`) and client-level processed files (`data/`) are excluded by `.gitignore` and must not be uploaded to public repositories or cloud storage.
* The customer-name and free-text remark columns are dropped immediately after loading; clients are identified only by the anonymized `Customer Code`.
* Everything in `artifacts/` is aggregated (rules, persona averages) and contains no client identifiers.
