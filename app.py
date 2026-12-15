"""Suggest retail products for completed treatments.

Run with `streamlit run app.py` after generating the notebook artifacts.

Recommendations come from three levels of evidence, used in this order:
1. Treatment pairings: FP-Growth rules for the exact treatment (>= 5 supporting visits).
2. Category pairings: rules for the treatment's category (>= 9 supporting visits), used to
   fill the list when the treatment has few or no rules of its own.
3. Persona favourites: products the chosen persona already buys, shown only when no rule
   matches and clearly labelled as having no proven pairing.
Within each level, a chosen persona re-ranks the products by how often that persona buys them.
Products mostly sold inside a treatment package are listed after every other pairing: they are part of
an existing bundle, not a new cross-sell.
A pairing is marked as confirmed only if it held on the most recent 20% of dates (Lift > 1.2) and
passed a one-sided Fisher exact test after Benjamini-Hochberg correction (q < 0.05).
Price-sensitive personas are steered to trial sizes.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ART_DIR = Path(__file__).parent / "artifacts"
NO_PERSONA = "Not sure / skip"
VALID = "Valid (Test lift > 1.2)"
ALPHA = 0.05

# Personas that rarely pay full price for products: lead with the trial/travel size when one exists.
TRIAL_PERSONAS = {"Prepaid Slimming Package Regulars", "Discount-Driven Trial Seekers",
                  "Redemption-Only Package Holders"}

# Persona fit multiplies Lift when ranking: buys 2x as often -> x2, half as often -> x0.5.
FIT_MIN, FIT_MAX, FIT_NO_HISTORY = 0.5, 2.0, 0.75
FALLBACK_MIN_BUYERS = 3

# These descriptions are combined into the receptionist's talking point.
TREATMENT_BENEFIT = {
    "Machine/Luxe Therapies": "has stimulated skin renewal, so the skin now needs extra repair and protection",
    "Classic Facials": "has deep-cleansed and hydrated the skin",
    "Body/Slimming & Massage": "has relaxed the muscles and boosted circulation",
    "TCM & Wellness": "has rebalanced the body and calmed the skin",
    "Other Services": "has refreshed the skin",
}

# Use the first matching product keyword.
PRODUCT_BENEFIT = [
    (r"SPF|SUN", "shields freshly treated skin from UV and pigmentation"),
    (r"MASK", "gives a weekly at-home boost of hydration and calm"),
    (r"EYE", "keeps the delicate eye area firm and bright"),
    (r"CLEANS|WASH|MOUSSE|MILK|REMOVER|FOAMING", "cleanses gently without undoing today's results"),
    (r"TONIC|TONER|LOTION", "rebalances the skin so serums absorb better"),
    (r"CONCENTRATE|SERUM|AMPOULE|ESSENCE|ELIXIR", "delivers concentrated repair actives every day"),
    (r"OIL", "relaxes and nourishes the skin barrier"),
    (r"CREAM|GEL|BALM", "locks in moisture and supports skin repair"),
]

ACRONYMS = {"HIFU", "TCM", "EMS", "DPL", "PDT", "CO2", "SPF", "SHR", "SHRS", "BB", "GF+"}

SOURCE_LABEL = {
    "treatment": "Treatment pairing",
    "category": "Category pairing",
    "persona": "No proven pairing · persona favourite",
    "popular": "No proven pairing · best-seller",
}


def pretty(name: str) -> str:
    """Make POS names readable while keeping acronyms and product codes."""
    words = []
    for word in name.split():
        core = word.strip("()+-,")
        keep_word = (
            core in ACRONYMS
            or not word.isupper()
            or len(core) <= 2
            or any(ch.isdigit() for ch in core)
        )
        words.append(word if keep_word else word.capitalize())
    return " ".join(words)


def attach_validation(rules: pd.DataFrame, validation: pd.DataFrame, ante_col: str) -> pd.DataFrame:
    """Look up each rule's temporal-validation status and adjusted test p-value (rules not tested get NaN)."""
    keys = validation[ante_col].str.replace(" + ", " || ", regex=False) + " -> " + validation["Recommend"]
    lookup = (validation.assign(Key=keys).drop_duplicates("Key").set_index("Key")[["Status", "Test q-value"]]
              .rename(columns={"Status": "Validation", "Test q-value": "Test_Q"}))
    found = lookup.reindex(rules["Antecedents"] + " -> " + rules["Consequent"])
    return found.set_axis(rules.index)


@st.cache_data
def load_artifacts():
    """Read the notebook outputs used by the app."""
    rules = pd.read_csv(ART_DIR / "service_retail_rules.csv")
    rules = rules.join(attach_validation(
        rules, pd.read_csv(ART_DIR / "temporal_validation.csv"), "If the client had"))

    cat_rules = pd.read_csv(ART_DIR / "category_retail_rules.csv")
    cat_rules = cat_rules.join(attach_validation(
        cat_rules, pd.read_csv(ART_DIR / "category_temporal_validation.csv"), "Category"))

    for df in (rules, cat_rules):
        df["Antecedent_List"] = df["Antecedents"].str.split(" || ", regex=False)

    catalog = pd.read_csv(ART_DIR / "service_catalog.csv")
    personas = pd.read_csv(ART_DIR / "persona_profiles.csv", index_col="Persona")
    personas = personas.sort_values("Clients", ascending=False)
    affinity = pd.read_csv(ART_DIR / "persona_product_affinity.csv")
    products = pd.read_csv(ART_DIR / "retail_catalog.csv")
    return rules, cat_rules, catalog, personas, affinity, products


def persona_fit(products: pd.Series, persona: str, affinity: pd.DataFrame) -> pd.Series:
    """Persona_Index per product (NaN when the persona has never bought it)."""
    if persona == NO_PERSONA:
        return pd.Series(np.nan, index=products.index)
    index = affinity[affinity["Persona"] == persona].set_index("Product")["Persona_Index"]
    return products.map(index)


def rank_with_persona(df: pd.DataFrame, persona: str, affinity: pd.DataFrame) -> pd.DataFrame:
    """Rank by Lift, adjusted for how often the persona buys each product."""
    df = df.assign(Persona_Index=persona_fit(df["Consequent"], persona, affinity))
    if persona == NO_PERSONA:
        multiplier = 1.0
    else:
        multiplier = df["Persona_Index"].clip(FIT_MIN, FIT_MAX).fillna(FIT_NO_HISTORY)
    df = df.assign(Score=df["Lift"] * multiplier)
    return df.sort_values(["Score", "Confidence", "Antecedent_Count"], ascending=[False, False, False])


def recommend(selected: list, persona: str, top_n: int, data) -> pd.DataFrame:
    """Treatment pairings first, then category pairings, then persona favourites."""
    rules, cat_rules, catalog, _, affinity, products = data
    chosen = set(selected)
    categories = set(catalog.set_index("Service").loc[selected, "Category"])

    levels = []
    treatment = rules[rules["Antecedent_List"].apply(lambda s: set(s) <= chosen)]
    levels.append(rank_with_persona(treatment, persona, affinity).assign(Source="treatment"))
    category = cat_rules[cat_rules["Antecedent_List"].apply(lambda s: set(s) <= categories)]
    levels.append(rank_with_persona(category, persona, affinity).assign(Source="category"))
    recs = pd.concat(levels)
    # Package components already reach the client through an existing bundle, so their high Lift does not
    # make them a new cross-sell: list them after every other pairing, keeping the order within each group.
    recs = (recs.sort_values("Bundle_Share", key=lambda share: share >= 0.5, kind="stable")
            .drop_duplicates("Consequent"))

    # A treatment pairing can be thin on its own but confirmed for the treatment's whole category.
    confirmed = category[(category["Validation"] == VALID) & (category["Test_Q"] < ALPHA)]
    recs["Category_Confirmed"] = recs["Consequent"].map(
        confirmed.drop_duplicates("Consequent").set_index("Consequent")["Antecedents"])

    if len(recs) < top_n:
        # No (or too few) proven pairings: fall back to what this kind of client already buys.
        if persona != NO_PERSONA:
            fav = affinity[(affinity["Persona"] == persona) & (affinity["Buyers"] >= FALLBACK_MIN_BUYERS)]
            fav = fav.sort_values(["Buyers", "Persona_Index"], ascending=False)
            fallback = fav.rename(columns={"Product": "Consequent"})[["Consequent", "Buyers", "Persona_Index"]]
            fallback = fallback.assign(Source="persona")
        else:
            fallback = pd.DataFrame(columns=["Consequent", "Buyers", "Persona_Index", "Source"])
        if fallback.empty:
            fallback = (products.rename(columns={"Product": "Consequent"})[["Consequent", "Buyers"]]
                        .assign(Source="popular"))
        fallback = fallback.merge(products[["Product", "List_Price"]], left_on="Consequent",
                                  right_on="Product", how="left").drop(columns="Product")
        fallback = fallback[~fallback["Consequent"].isin(recs["Consequent"])]
        recs = pd.concat([recs, fallback])

    return recs.head(top_n).reset_index(drop=True)


def basis_services(rec: pd.Series, selected: list, catalog: pd.DataFrame) -> list:
    """The completed treatments a recommendation is based on."""
    if rec["Source"] == "treatment":
        return list(rec["Antecedent_List"])
    category_of = catalog.set_index("Service")["Category"]
    if rec["Source"] == "category":
        return [s for s in selected if category_of.get(s) in rec["Antecedent_List"]]
    return selected


def talking_point(rec: pd.Series, selected: list, persona: str, personas: pd.DataFrame,
                  catalog: pd.DataFrame) -> str:
    """Combine treatment, product and persona descriptions into a short prompt."""
    services = basis_services(rec, selected, catalog)
    category = catalog.set_index("Service")["Category"].get(services[0], "Other Services")
    treatment_part = TREATMENT_BENEFIT.get(category, TREATMENT_BENEFIT["Other Services"])
    product_part = "helps maintain today's results at home"
    for pattern, benefit in PRODUCT_BENEFIT:
        if re.search(pattern, rec["Consequent"].upper()):
            product_part = benefit
            break

    if persona == NO_PERSONA:
        hook = "It is the easiest way to keep today's results going at home."
    else:
        hook = personas.loc[persona, "Talking_Hook"]
    service_text = " and ".join(pretty(s) for s in services)
    return f"Today's {service_text} {treatment_part}, and the {pretty(rec['Consequent'])} {product_part}. {hook}"


def strength_label(lift: float) -> str:
    """Choose a strength badge from the lift value."""
    if lift >= 3:
        return "🟢 Strong pairing"
    if lift >= 1.5:
        return "🟡 Moderate pairing"
    return "⚪ Mild pairing"


def persona_fit_text(index) -> str:
    """Explain how often this persona buys the product."""
    if pd.isna(index):
        return "No purchase history for this product in this persona yet: introduce it as something new."
    if index >= 1.2:
        return f"High fit: this persona buys it {index:.1f}x more often than the average client."
    if index >= 0.8:
        return "Average fit for this persona."
    return f"Below-average fit ({index:.1f}x): keep the pitch light or suggest a trial size."


def source_caption(rec: pd.Series, selected: list, catalog: pd.DataFrame, persona: str) -> str:
    """One line explaining where the recommendation comes from."""
    if rec["Source"] in ("treatment", "category"):
        # A package component's high Lift reflects the existing bundle, so it gets no strength badge.
        package = rec["Bundle_Share"] >= 0.5
        strength = "📦 Package item, not a new cross-sell" if package else strength_label(rec["Lift"])
    if rec["Source"] == "treatment":
        basis = " + ".join(pretty(s) for s in rec["Antecedent_List"])
        text = f"{strength} · {SOURCE_LABEL['treatment']} after {basis}"
    elif rec["Source"] == "category":
        basis = " + ".join(rec["Antecedent_List"])
        text = f"{strength} · {SOURCE_LABEL['category']}: after any {basis} treatment"
    elif rec["Source"] == "persona":
        return f"⚪ {SOURCE_LABEL['persona']}: bought by {int(rec['Buyers'])} clients with this persona"
    else:
        return f"⚪ {SOURCE_LABEL['popular']}: bought by {int(rec['Buyers'])} clients"
    if rec.get("Validation") == VALID and rec.get("Test_Q", np.nan) < ALPHA:
        text += " · ✅ confirmed on recent data"
    elif rec["Source"] == "treatment" and pd.notna(rec.get("Category_Confirmed")):
        text += f" · ✅ confirmed on recent data for all {rec['Category_Confirmed']} treatments"
    elif rec.get("Validation") == VALID:
        text += " · held on recent data, but on too few visits to be sure"
    return text


def trial_option(product: str, products: pd.DataFrame):
    """(trial product, trial price) when the catalogue has a smaller size of this product, else None."""
    match = products.loc[products["Product"].eq(product), ["Trial_Product", "Trial_Price"]].dropna()
    if match.empty:
        return None
    return match.iloc[0]["Trial_Product"], float(match.iloc[0]["Trial_Price"])


def show_trial_size(rec: pd.Series, persona: str, products: pd.DataFrame) -> None:
    """Suggest the trial size first for price-sensitive clients; otherwise just mention it."""
    trial = trial_option(rec["Consequent"], products)
    if trial is None:
        return
    name, price = trial
    low_fit = pd.notna(rec.get("Persona_Index")) and rec["Persona_Index"] < 0.8
    if persona in TRIAL_PERSONAS or low_fit:
        full = f" instead of RM {rec['List_Price']:,.0f}" if pd.notna(rec.get("List_Price")) else ""
        st.info(f"💡 **Lead with the trial size:** {pretty(name)} at RM {price:,.0f}{full}. "
                "A smaller first purchase is an easier yes for this client.")
    else:
        st.caption(f"💡 Also available as a trial size: {pretty(name)} (RM {price:,.0f}).")


def show_rule_metrics(rec: pd.Series) -> None:
    """Lift, Confidence and Zhang's metric with plain-language explanations."""
    lift_column, confidence_column, zhang_column = st.columns(3)
    lift_column.metric("Lift", f"{rec['Lift']:.1f}x",
                       help="How many times more often clients with this treatment buy the product, "
                            "compared with an average treatment client.")
    confidence_column.metric("Confidence", f"{rec['Confidence']:.1%}",
                             help="Share of visits with this treatment that already included the product.")
    zhang_column.metric("Zhang's metric", f"{rec['Zhang']:.2f}",
                        help="From -1 to +1. Close to +1 means the product is bought with this treatment far "
                             "more than with other treatments, even after allowing for how popular the "
                             "product is. It shows a strong link, not proof that the treatment causes the purchase.")
    who = "this treatment" if rec["Source"] == "treatment" else "this type of treatment"
    st.markdown(
        f"- Clients who had {who} are **{rec['Lift']:.1f}x more likely** to take this product home than an average treatment client.\n"
        f"- Today about **{rec['Confidence'] * 100:.0f} in 100** of these clients buy it, so most of them still leave without it.\n"
        f"- Zhang's metric of **{rec['Zhang']:.2f}** (max 1.0) means the link holds even after allowing for how popular the product is. "
        f"Based on **{int(rec['Visits'])} past visits**."
    )


# Page setup
st.set_page_config(page_title="Checkout Assistant", page_icon="💆", layout="wide")
data = load_artifacts()
rules, cat_rules, catalog, personas, affinity, products = data

# Allow demo links to preselect a treatment and persona.
# Links may use the POS name or the displayed name, in any capitalization.
service_lookup = {name.casefold(): s for s in catalog["Service"] for name in (s, pretty(s))}
default_services = [service_lookup[q.casefold()] for q in st.query_params.get_all("service")
                    if q.casefold() in service_lookup]
default_persona = st.query_params.get("persona", NO_PERSONA)

st.title("💆 Front-Desk Checkout Assistant")
st.caption("Select the treatment(s) the client just completed to see which take-home product to recommend, "
           "how strong the evidence is, and what to say.")

# Checkout inputs
with st.sidebar:
    st.header("1. Completed treatment(s)")
    service_options = catalog.sort_values(["Has_Retail_Rule", "Visits"], ascending=False)["Service"].tolist()
    has_rule = set(catalog.loc[catalog["Has_Retail_Rule"], "Service"])
    rule_categories = set(cat_rules["Antecedents"].str.split(" || ", regex=False).explode())
    has_category_rule = set(catalog.loc[catalog["Category"].isin(rule_categories), "Service"])

    def label(service: str) -> str:
        if service in has_rule:
            return f"★ {pretty(service)}"
        if service in has_category_rule:
            return f"☆ {pretty(service)}"
        return pretty(service)

    selected_services = st.multiselect(
        "Treatments in this visit", service_options, default=default_services,
        format_func=label, placeholder="Type or pick a treatment",
    )
    st.caption("★ = has its own retail pairing · ☆ = uses its treatment category's pairings")

    st.header("2. Client persona (optional)")
    persona_options = [NO_PERSONA] + personas.index.tolist()
    persona_index = persona_options.index(default_persona) if default_persona in persona_options else 0
    persona = st.selectbox("Behavioral persona", persona_options, index=persona_index)
    if persona != NO_PERSONA:
        st.info(personas.loc[persona, "Strategy"])

    top_n = st.slider("Max. recommendations", 1, 5, 3)

# Recommendations
if not selected_services:
    st.info("👈 Start by selecting the treatment(s) the client just completed.")
else:
    recs = recommend(selected_services, persona, top_n, data)
    if recs["Source"].isin(["persona", "popular"]).all():
        buyers = "clients with this persona" if recs["Source"].eq("persona").any() else "clients overall"
        st.warning(f"No proven retail pairing for this treatment yet. The products below are what {buyers} "
                   "most often buy: ask about the client's home-care routine before suggesting one.")
    elif persona != NO_PERSONA:
        st.caption(f"Ranked by Lift, adjusted for how often {persona} buy each product.")

    st.subheader(f"Recommended take-home product{'s' if len(recs) > 1 else ''}")
    for rank, (_, rec) in enumerate(recs.iterrows(), start=1):
        with st.container(border=True):
            head, price = st.columns([4, 1])
            head.markdown(f"### {rank}. {pretty(rec['Consequent'])}")
            head.caption(source_caption(rec, selected_services, catalog, persona))
            if pd.notna(rec["List_Price"]):
                price.metric("Unit price", f"RM {rec['List_Price']:,.2f}")
            show_trial_size(rec, persona, products)

            if rec["Source"] in ("treatment", "category"):
                show_rule_metrics(rec)
                if rec["Bundle_Share"] >= 0.5:
                    st.caption("📦 This product is usually sold inside a treatment package: "
                               "check whether the client already received it.")
            if persona != NO_PERSONA:
                st.caption(f"👤 Persona fit: {persona_fit_text(rec.get('Persona_Index'))}")
            st.success(f"🗣️ **Talking point:** "
                       f"{talking_point(rec, selected_services, persona, personas, catalog)}")

with st.expander("ℹ️ How to read these numbers"):
    st.markdown(
        "- **Lift**: 1.0 means no link. Above 1.2 counts as a real pairing; the higher, the stronger.\n"
        "- **Confidence**: how often the pairing already happens today. Low values are normal: most clients currently buy no product at all.\n"
        "- **Zhang's metric**: corrects for popular products. Values near +1 show a strong link between this treatment and the product. "
        "Like Lift, it shows that the two go together, not that the treatment causes the purchase.\n"
        "- **Treatment pairing** (★): mined for this exact treatment (at least 5 supporting visits). "
        "**Category pairing** (☆): mined for all treatments in the same category (at least 9 supporting visits). "
        "**✅ confirmed on recent data**: the pairing was found in older visits, still held (Lift > 1.2) in the most recent "
        "20% of dates, and passed a Fisher exact test corrected for the number of pairings tested (q < 0.05). "
        "It rests on a handful of recent sales, so it is the best evidence we have, not a guarantee. "
        "*Held on recent data* means the Lift held but on too few visits to rule out chance.\n"
        "- **📦 Package item**: usually sold inside a treatment package, so it is listed after the other pairings. "
        "Check whether the client already received it.\n"
        "- **💡 Trial size**: when the catalogue has a smaller size (e.g. 30ml next to 200ml), it is suggested first for "
        "price-sensitive personas (package regulars, discount-driven and redemption-only clients).\n"
        "- **Persona favourite / best-seller**: shown only when no pairing exists. These products are popular, "
        "but there is no evidence that this treatment makes them more likely.\n"
        "- Recommendations come from the salon's own POS history (FP-Growth association rules). "
        "Clients are identified only by anonymized codes; no personal data is used."
    )
