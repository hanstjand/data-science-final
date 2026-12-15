# 8-minute presentation and live demo: outline

Total: **8:00** (10 slides, including a 2-minute live demo, plus about 15 seconds spare). The deck is [report/Presentation.pptx](report/Presentation.pptx); each slide's speaker notes hold the script below. All numbers come from the notebooks and the Executive Report.

| # | Time | Slide | What to say |
|---|---|---|---|
| 1 | 0:00-0:20 | **Turning treatments into take-home sales** (title, team) | The salon earns from treatments and take-home products. We used five years of POS data to find which products sell after which treatments, which clients to target, and how the front desk can act on it. |
| 2 | 0:20-1:05 | **Only 1 in 12 treatment visits sells a product** (stat cards, attachment and top-treatment charts) | Retail = 21% of service + retail revenue, but only **8.4%** of treatment visits include a product. Machine/Luxe (13.9%) and Classic Facials (12.3%) attach best; Body/Slimming only 1.9%. Volume fell from ~500 to ~75 service visits per quarter, so each visit needs to earn more. A product sale uses no therapist time or treatment room. |
| 3 | 1:05-1:40 | **Cleaning the POS export** (six icon cards) | FOC lines print a nominal "Total"; zeroing them reconciles all 3,817 tickets (RM 0.21 difference). 1,328 RM0 package redemptions kept, 802 promotional freebies removed. Visit = Customer Code + date (158 split tickets merged). Treatment groups agree with the salon's Service List on 98% of lines. Names and remarks dropped: anonymized codes only. |
| 4 | 1:40-2:25 | **Lift shows which products follow a treatment** (rules table, 4.1x callout) | FP-Growth on 2,809 visits (Apriori gives identical itemsets). min_support 0.15% = at least 5 visits: at 0.5% no retail rule survives. Lift > 1.2. Example: "I-Oxypico clients are 4.1x as likely to buy Smart Tone SPF30." The most frequent pair (Picojoie + Classic Wellness) has Lift 0.82, so frequency alone would mislead. |
| 5 | 2:25-3:10 | **Category rules held up on the newest visits** (train/test bar, validation chart) | Train = first 80% of dates, Test = last 20%. With tiny test counts we add a one-sided Fisher exact test (p < 0.05). Treatment-level rules are thin: the significant ones are existing packages, and Picojoie → Tonic rests on one visit (p = 0.18). All 6 category rules keep Lift > 1.2 and **3 are significant, all after Machine/Luxe treatments**: Smart Tone SPF30 (p = 0.006), Smooth Balancing Tonic (p = 0.015), Doctor Oxygen (p = 0.02). |
| 6 | 3:10-3:45 | **Personas come from behavior, value from RFM** (raw vs. behavioral KMeans, elbow/silhouette plot) | Raw RFM is skewed (top 5% = 43% of revenue). KMeans on raw RFM scores 0.64 at k = 2 but only splits 94 big spenders from everyone else; from k = 6 one cluster is a single client. So RFM rules set value tiers, and KMeans on behavior (log1p → scaler → KMeans) gives personas: k = 7, silhouette 0.45. Personas overlap (clients who mix categories score 0.26). |
| 7 | 3:45-4:25 | **Each persona gets its own checkout play** (persona rows with size bars and RFM tiers) | Machine/Luxe clients hear about aftercare, skincare buyers get the full-size regimen, package and discount-driven clients get the trial size first. 47 of the 99 slimming package regulars are At-Risk, so the win-back starts there. |
| 8 | 4:25-6:25 | **Live demo** (annotated app screenshot, 6 steps) | Switch to the app and follow the demo script below. |
| 9 | 6:25-7:20 | **One confirmed prompt adds RM 818-1,227 a quarter** (ROI chart, 3 actions) | Recommended: a mandatory checkout prompt after every Machine/Luxe treatment, led by Smart Tone SPF30 → **+RM 818-1,227 per quarter** (10-15% conversion, +3.1-4.7% retail revenue). The treatment-level alternative gives only RM 498-747 on weaker evidence. Bundles: Machine/Luxe Aftercare Kit (with a trial-size version) + Facial Home-Care Duo as a test. Win back 93 At-Risk Regulars (17% of revenue), starting with 47 Prepaid Slimming clients. |
| 10 | 7:20-7:45 | **Limits and next steps** (three icon columns) | Product cost missing (31/144), so the figures are revenue. Small test window (330 visits), so recheck the rules each quarter. Conversion rates are assumed, so log offers and accepts during a 3-month pilot. Thank you / Q&A. |

## Live demo script (about 2 minutes)

Start the app **before** recording (`streamlit run app.py`). Each step can also be opened directly with a link, e.g. `http://localhost:8501/?service=I-Oxypico&persona=Machine%2FLuxe%20Therapy%20Seekers`.

1. **I-Oxypico, no persona** (★ = own pairing). #1 is Smart Tone SPF30: "🟢 Strong pairing", Lift 4.1x, and "✅ confirmed on recent data for all Machine/Luxe Therapies treatments". Explain Lift / Confidence / Zhang using the plain-language bullets. Point out #2 and #3 (Doctor Oxygen, Smooth Balancing Tonic) are the other confirmed Machine/Luxe products.
2. **Add persona Machine/Luxe Therapy Seekers.** The sidebar strategy appears, the talking point becomes "It protects the result you have just invested in", and because this persona's fit for Smart Tone is below average, the app says **"Lead with the trial size"**: 15g at RM 152 instead of RM 299.
3. **HIFU 1ST TRIAL + Prepaid Slimming Package Regulars** (☆ = uses its category's pairings). HIFU has no rule of its own, but the Machine/Luxe category rules still give confirmed recommendations, and every product is offered as a trial size first for this price-sensitive persona.
4. **Classic Wellness Facial + Skincare Retail Buyers.** Deep Cleansing Cleanser (Lift 4.5x), high persona fit (3.4x), full-size regimen talking point. Note it has no ✅: it is a pilot pairing, as the report says.
5. **Skin Tag Removal.** Biovegetal Mask, Lift 77x and ✅, plus the 📦 "usually sold inside a treatment package" note: the bundle insight.
6. **Unlimited Body Slimming Sessions, no persona.** A warning says there is no proven pairing; the app falls back to best-sellers and says so. Point out that the app says so when it has no evidence instead of inventing a pairing.

## Recording checklist

- Screen-record at 1080p with the browser zoom at 100%.
- Do not show the raw CSV files, the `Salon_/` folder or `data/processed/` on screen (privacy policy).
- Post the recording link on the Moodle forum.
