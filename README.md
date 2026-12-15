# Beauty Salon Service-to-Retail Cross-Sell & Client Segmentation

Data Science semester project: POS data cleaning, FP-Growth association rules, RFM + KMeans client segmentation, temporal validation, ROI simulation, and a Streamlit **Front-Desk Checkout Assistant**.

## Repository structure

| Path | Content |
|---|---|
| `01_phase1_cleaning_eda.ipynb` | Phase 1: artifact removal, key normalization & join (retail product list, service list cross-check), evidence-based FOC / package redemption / freebie classification, sessionized baskets, EDA, baseline attachment rate |
| `02_phase2_rules_segmentation.ipynb` | Phase 2: FP-Growth rules (Service → Retail, Service → Service, treatment category → Retail) with an Apriori benchmark, RFM value tiers (and why raw-RFM KMeans fails), KMeans behavioral personas, trial-size lookup |
| `03_phase3_validation_simulation.ipynb` | Phase 3: 80/20 chronological holdout validation of treatment- and category-level rules (support threshold set on the Train window only; test Lift + one-sided Fisher exact test with Benjamini-Hochberg correction and a client-level check), quarterly revenue simulation (Scenario A: treatment rules, Scenario B: confirmed category rules) |
| `app.py` | Streamlit Front-Desk Checkout Assistant (treatment pairings → category pairings → persona favourites, persona-aware ranking, package components listed last, "Confirmed on recent data" only for pairings confirmed on the holdout, trial sizes for price-sensitive personas; plain single-page layout) |
| `artifacts/` | Aggregated, PII-free outputs used by the app (rules, personas, validation, ROI) |
| `report/` | Executive report and figures |
| `requirements.txt` | Python dependencies |

## How to reproduce

1. Put the raw POS exports in a `Salon_/` folder at the repository root (they are **not** part of the repository; see the data privacy note below). The notebooks expect:
   ```
   Salon_/Sale Ticket Detail.anonymized.csv
   Salon_/Retail Product List.csv
   Salon_/Service List.csv
   ```
   The other exports (`Daily Received`, `Salon Product List`) are not used.
2. Install the dependencies. Use **Python 3.12**: the pinned versions (e.g. `numpy==1.26.4`) do not install on newer Python versions.
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Run the notebooks **in order** from the repository root (each one reads the outputs of the previous one). Phase 1 writes the client-level files to `data/processed/` (git-ignored); Phases 2 and 3 write `artifacts/` and `report/figures/`. Make sure Jupyter uses the kernel from this virtual environment, not a system-wide Python:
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
