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
TOP_N = 3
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


def evidence_note(rec: pd.Series) -> str:
    """One plain sentence on where the recommendation comes from and how solid it is."""
    if rec["Source"] == "persona":
        return f"No proven pairing. Bought by {int(rec['Buyers'])} clients with this persona."
    if rec["Source"] == "popular":
        return f"No proven pairing. Best-seller, bought by {int(rec['Buyers'])} clients."
    if rec["Source"] == "treatment":
        text = "Pairing after " + " + ".join(pretty(s) for s in rec["Antecedent_List"])
    else:
        text = "Pairing after any " + " + ".join(rec["Antecedent_List"]) + " treatment"
    if rec["Bundle_Share"] >= 0.5:
        # A package component's high Lift reflects the existing bundle, not a new cross-sell.
        return text + ". Usually part of a treatment package: check whether the client already has it."
    if rec.get("Validation") == VALID and rec.get("Test_Q", np.nan) < ALPHA:
        text += ". Confirmed on recent data"
    elif rec["Source"] == "treatment" and pd.notna(rec.get("Category_Confirmed")):
        text += f". Confirmed on recent data for all {rec['Category_Confirmed']} treatments"
    elif rec.get("Validation") == VALID:
        text += ". Held on recent data, but on too few visits to be sure"
    return text + "."


def trial_note(rec: pd.Series, persona: str, products: pd.DataFrame):
    """Point to the trial size, first choice for price-sensitive clients; None when there is none."""
    match = products.loc[products["Product"].eq(rec["Consequent"]), ["Trial_Product", "Trial_Price"]].dropna()
    if match.empty:
        return None
    name, price = match.iloc[0]["Trial_Product"], float(match.iloc[0]["Trial_Price"])
    low_fit = pd.notna(rec.get("Persona_Index")) and rec["Persona_Index"] < 0.8
    if persona in TRIAL_PERSONAS or low_fit:
        return f"Offer the trial size first: {pretty(name)}, RM {price:,.0f}."
    return f"Trial size available: {pretty(name)}, RM {price:,.0f}."


def show_rule_metrics(rec: pd.Series) -> None:
    """Lift, Confidence and Zhang's metric, followed by one plain-language line."""
    lift_column, confidence_column, zhang_column = st.columns(3)
    lift_column.metric("Lift", f"{rec['Lift']:.1f}x",
                       help="How many times more often clients with this treatment buy the product, "
                            "compared with an average treatment client.")
    confidence_column.metric("Confidence", f"{rec['Confidence']:.1%}",
                             help="Share of visits with this treatment that already included the product.")
    zhang_column.metric("Zhang's metric", f"{rec['Zhang']:.2f}",
                        help="From -1 to +1. Close to +1 means the link holds even after allowing for "
                             "how popular the product is.")
    who = "this treatment" if rec["Source"] == "treatment" else "this type of treatment"
    st.caption(
        f"Clients who had {who} buy this product {rec['Lift']:.1f} times as often as the average "
        f"treatment client. About {rec['Confidence'] * 100:.0f} in 100 already buy it. "
        f"A Zhang's metric of {rec['Zhang']:.2f} (maximum 1) means the link is not just because the "
        f"product is popular. Based on {int(rec['Visits'])} past visits."
    )


# Page setup
st.set_page_config(page_title="Checkout Assistant", layout="centered")
# Hide Streamlit's coloured decoration bar to keep the page plain.
st.markdown("<style>[data-testid='stDecoration'] {display: none;}</style>", unsafe_allow_html=True)
data = load_artifacts()
rules, cat_rules, catalog, personas, affinity, products = data

# Allow demo links to preselect a treatment and persona.
# Links may use the POS name or the displayed name, in any capitalization.
service_lookup = {name.casefold(): s for s in catalog["Service"] for name in (s, pretty(s))}
default_services = [service_lookup[q.casefold()] for q in st.query_params.get_all("service")
                    if q.casefold() in service_lookup]
default_persona = st.query_params.get("persona", NO_PERSONA)

st.title("Front-Desk Checkout Assistant")
st.caption("Select the treatments the client just completed to see which take-home product to "
           "recommend, why, and what to say.")

# Checkout inputs: treatments with a pairing are listed first.
service_options = catalog.sort_values(["Has_Retail_Rule", "Visits"], ascending=False)["Service"].tolist()
persona_options = [NO_PERSONA] + personas.index.tolist()
persona_index = persona_options.index(default_persona) if default_persona in persona_options else 0
treatment_column, persona_column = st.columns([3, 2])
selected_services = treatment_column.multiselect(
    "Completed treatments", service_options, default=default_services,
    format_func=pretty, placeholder="Type or pick a treatment",
)
persona = persona_column.selectbox("Client persona (optional)", persona_options, index=persona_index)

# Recommendations
if not selected_services:
    st.write("Select at least one treatment to see recommendations.")
else:
    recs = recommend(selected_services, persona, TOP_N, data)
    st.subheader("Recommended products")
    if recs["Source"].isin(["persona", "popular"]).all():
        st.caption("No proven retail pairing for this treatment yet. These are popular products: ask "
                   "about the client's home-care routine before suggesting one.")
    elif persona != NO_PERSONA:
        st.caption("Ranked by Lift, adjusted for how often this persona buys each product.")

    for rank, (_, rec) in enumerate(recs.iterrows(), start=1):
        with st.container(border=True):
            name_column, price_column = st.columns([4, 1])
            name_column.markdown(f"**{rank}. {pretty(rec['Consequent'])}**")
            name_column.caption(evidence_note(rec))
            if pd.notna(rec["List_Price"]):
                price_column.markdown(f"**RM {rec['List_Price']:,.2f}**")
            trial = trial_note(rec, persona, products)
            if trial:
                st.markdown(trial)
            if rec["Source"] in ("treatment", "category"):
                show_rule_metrics(rec)
            st.markdown(f"**Talking point:** {talking_point(rec, selected_services, persona, personas, catalog)}")

with st.expander("How to read these numbers"):
    st.markdown(
        "- **Lift**: 1.0 means no link; a pairing needs more than 1.2. Higher means stronger.\n"
        "- **Confidence**: how often the pairing already happens. Low values are normal, because most "
        "clients buy no product at all today.\n"
        "- **Zhang's metric**: from -1 to +1. Close to +1 means the link is not explained by the "
        "product simply being popular. Like Lift, it shows that the two go together, not that the "
        "treatment causes the purchase.\n"
        "- **Confirmed on recent data**: the pairing was found in older visits, still held in the most "
        "recent 20% of dates and passed a significance test corrected for the number of pairings tested "
        "(q < 0.05). It rests on a handful of recent sales, so it is the best evidence available, not a "
        "guarantee.\n"
        "- **Package item**: usually sold inside a treatment package, so it is listed after the other "
        "pairings.\n"
        "- **Trial size**: offered first to price-sensitive personas (package regulars, discount-driven "
        "and redemption-only clients).\n"
        "- Recommendations come from the salon's own POS history. Clients are identified only by "
        "anonymized codes; no personal data is used."
    )
