# 8-Minute Presentation & Live Demo — Outline

Total: **8:00** (≈ 9 slides + 2-minute live demo). Numbers come from the notebooks and the Executive Report.

| # | Time | Slide | Key message / what to say |
|---|---|---|---|
| 1 | 0:00–0:30 | **Title & problem** | Salon earns from treatments + take-home products. Goal: find Service → Retail cross-sell patterns and client personas, and put them in a front-desk tool. |
| 2 | 0:30–1:15 | **Baseline** (Figure: revenue mix + attachment by category) | Retail = 21% of service+retail revenue. Only **8.4%** of treatment visits include a product. Machine/Luxe (13.9%) and Classic Facials (12.3%) attach best; Body/Slimming only 1.9%. Volume fell from ~500 to ~75 service visits per quarter, so every visit counts. |
| 3 | 1:15–2:00 | **Data hygiene** | Grand Total / cash-drawer rows removed. FOC lines print a fake "Total", and excluding them reconciles all 3,817 tickets with the Grand Total. 1,328 RM0 package redemptions kept, 802 promotional freebies removed. Visits = Customer Code + date (158 split tickets). Names and remarks dropped, anonymized codes only. |
| 4 | 2:00–3:00 | **Association rules** (Table 1) | FP-Growth (sparse data, 0.6% density, low support). min_support 0.0015 = ≥ 5 visits; Lift > 1.2. Show 3 pairings: Classic Wellness Facial → Deep Cleansing Cleanser (Lift 4.5), I-Oxypico → Smart Tone SPF30 (4.1), Picojoie Laser → Smooth Balancing Tonic (2.7). Popularity bias: the most frequent pair (Picojoie + Classic Wellness) has Lift 0.82. |
| 5 | 3:00–3:30 | **Temporal validation** | Train = first 80% of dates, Test = last 20%. 2 of 5 testable Service → Retail rules and 2 of 5 Service → Service rules keep Lift > 1.2 (Picojoie → Tonic 5.1; OXY-PICO ↔ Post Care 110). Older rules not testable because those treatments are no longer sold. |
| 6 | 3:30–4:15 | **Segmentation** (Elbow/Silhouette + persona table) | Raw RFM is skewed (top 5% = 43% of revenue) and F and M are correlated (0.63 / 0.76), so it is not clustered. RFM tiers are rule-based. KMeans on behavior ratios + category shares in a log1p → scaler → KMeans pipeline: k = 7, silhouette 0.45, archetypes along a continuum. Name the 7 personas. |
| 7 | 4:15–6:15 | **LIVE DEMO – Checkout Assistant** | See demo script below. |
| 8 | 6:15–7:15 | **ROI & recommendations** | 3 prompts → **+RM 498–747 per quarter** (10–15% conversion, +1.9–2.8% retail revenue). Bundles: Laser Recovery Kit, Oxy Glow & Protect (modelled on the Skin Tag package). Win back 93 At-Risk Regulars (17% of revenue). |
| 9 | 7:15–8:00 | **Limitations & next steps** | Product cost missing (31/144) → no margin optimization. Sparse rules → re-validate quarterly. Log offered/accepted in the app to measure the real conversion. Thank you / Q&A. |

## Live demo script (≈ 2 minutes)

1. `streamlit run app.py` (start it **before** recording).
2. Select **Picojoie Laser** (★ = has proven pairing). Show 3 products ranked by Lift, unit prices, and the plain-language explanation of Lift / Confidence / Zhang.
3. Select persona **Machine/Luxe Therapy Seekers** → the sidebar strategy appears and the talking point changes to "protects the result you have just invested in". Point out the persona-fit note and the "✅ confirmed on recent data" badge.
4. Switch to **Classic Wellness Facial** + persona **Skincare Retail Buyers** → Deep Cleansing Cleanser, high persona fit (3.4x), full-regimen talking point.
5. Select **Skin Tag Removal** → 📦 "usually sold inside a package" note (bundle insight).
6. Select **Unlimited Body Slimming Sessions** → "no proven pairing yet": the app is honest when evidence is missing.

## Recording checklist

- Screen-record at 1080p; keep the browser zoom at 100%.
- Do not show the raw CSV files or the `data/processed` folder on screen (privacy policy).
- Post the recording link on the Moodle forum.
