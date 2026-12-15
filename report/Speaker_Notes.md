# Speaker notes

What to say on each slide of `Presentation.html`. The slides carry a short title, one subtitle
line, a few numbers and one takeaway line at the bottom; the explanation is here. At about 140
words a minute, each note fits its time slot. The live demo comes after the last slide; follow
`Demo_Script.md` for it.

## Running order

| # | Slide | Time | Ends at |
|---|---|---|---|
| 1 | Service-to-Retail Cross-Sell & Client Segmentation | 0:10 | 0:10 |
| 2 | Retail Attachment Baseline | 0:35 | 0:45 |
| 3 | Recommended Actions | 0:40 | 1:25 |
| 4 | Data Cleaning Pipeline | 0:35 | 2:00 |
| 5 | Association Rules | 0:40 | 2:40 |
| 6 | Temporal Validation | 0:35 | 3:15 |
| 7 | Client Personas | 0:35 | 3:50 |
| 8 | ROI Simulation | 0:30 | 4:20 |
| 9 | Limitations & Next Steps | 0:20 | 4:40 |
| 10 | Thank You / Continue to Live Demo | 0:10 | 4:50 |
| | **Live demo in the app** (`Demo_Script.md`) | 2:00 | 6:50 |

That leaves about a minute of slack, so there's no need to rush.

---

## 1. Service-to-Retail Cross-Sell & Client Segmentation (0:10)

> We analysed five years of the salon's POS data to answer two questions: which product to suggest
> after each treatment, and which clients to treat differently.

## 2. Retail Attachment Baseline (0:35)

> Only 8.7% of treatment visits end with a product: 235 out of 2,711. Products are 21% of revenue.
> The rate depends a lot on the treatment: about 2% after slimming, 14% after Machine/Luxe
> treatments like laser and HIFU. And the chart shows why this matters: visits fell from about 500
> a quarter in 2022 to about 75 now. Selling a product at checkout needs no therapist and no room,
> so it's the cheapest growth left.

## 3. Recommended Actions (0:40)

> Three moves for next quarter. First, a checkout prompt after every laser, HIFU or oxygen
> treatment, offering Smart Tone SPF30. That pairing held up on the newest data, and it's worth RM
> 817 to 1,225 a quarter. Second, an aftercare kit built from the two validated products, plus a
> cheaper trial-size kit. Third, win back the 89 At-Risk Regulars. They brought in 17% of revenue
> but haven't visited for almost three years. Start with the slimming package holders.

## 4. Data Cleaning Pipeline (0:35)

> Here's how we got from the raw export to clean baskets. We removed five summary rows, normalised
> the item codes, and grouped lines into one basket per client per day. That's 3,234 visits, and
> 2,711 of them include a treatment. Two decisions matter most. Free promotional items are removed,
> so they don't create fake pairings. Package redemptions stay as visits but with no revenue. After
> that, every ticket matches the POS grand total, and client names are gone.

## 5. Association Rules (0:40)

> We ran FP-Growth, which is faster than Apriori on sparse baskets like these. Minimum support is
> 0.15%, so a pairing needs at least five visits; set it higher and nothing survives, lower and you
> get noise. We keep Lift above 1.2 and rank by Lift and Zhang's metric, not by how often things
> happen, so popular treatments don't crowd the list. Read the highlighted row like this: clients
> who had I-Oxypico are 3.8 times more likely to buy Smart Tone than the average client. And the
> grey row is a warning: that mask is part of the Skin Tag package, so it isn't a real upsell.

## 6. Temporal Validation (0:35)

> Then we checked whether these patterns still hold. We trained on data up to October 2024 and
> tested on the last 13 months. Single-treatment rules had too little to go on: some treatments weren't
> sold at all, and I-Oxypico had 29 visits but no matching sale. Grouped by category, all five rules
> kept a Lift above 1.2, and three Machine/Luxe products stay
> significant after correcting for multiple tests. It's still only 5 to 8 sales per rule, so we
> recommend a pilot, not a full rollout.

## 7. Client Personas (0:35)

> For segmentation we used two layers. RFM tells us who is worth most: 150 Champions bring 58% of
> revenue, and 89 At-Risk Regulars hold 17%. Raw RFM doesn't cluster well, so KMeans works on
> behaviour instead: what clients buy, packages and discounts. Seven groups score best. Each persona
> gets its own pitch, from aftercare for Machine/Luxe clients to trial sizes for discount seekers.
## 8. ROI Simulation (0:30)

> What is this worth? If 10 to 15% of eligible visits that don't buy today pick up one product,
> scenario B adds RM 817 to 1,225 a quarter, or 3 to 5% of retail revenue. It beats the
> single-treatment scenarios because it's validated and reaches more visits. This is revenue
> before product cost.

## 9. Limitations & Next Steps (0:20)

> Four limits: product costs are missing, recent evidence is thin, POS categories are inferred, and
> the uptake is assumed. So the next step is a one-quarter pilot that logs every offer and compares
> against today's 8.7%.

## 10. Thank You / Continue to Live Demo (0:10)

> Attachment is 8.7% today, and one validated prompt is worth up to RM 1,225 a quarter. Thank you.
> Now let me show you how this works at the front desk.

**Switch to the app now and follow `Demo_Script.md` (2:00).**
