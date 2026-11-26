"""Front-Desk Checkout Assistant.

Streamlit app for salon receptionists: select the treatment(s) a client just completed
(and optionally the client's persona) to get data-backed retail recommendations,
association strength metrics and a ready-to-use talking point.

Run with:  streamlit run app.py
Requires the artifacts produced by the Phase 2 and Phase 3 notebooks (folder `artifacts/`).
"""
import re
from pathlib import Path

import pandas as pd
import streamlit as st

ART_DIR = Path(__file__).parent / "artifacts"
NO_PERSONA = "Not sure / skip"

# Benefit of each treatment category, used in the talking point
TREATMENT_BENEFIT = {
    "Machine/Luxe Therapies": "has stimulated skin renewal, so the skin now needs extra repair and protection",
    "Classic Facials": "has deep-cleansed and hydrated the skin",
    "Body/Slimming & Massage": "has relaxed the muscles and boosted circulation",
    "TCM & Wellness": "has rebalanced the body and calmed the skin",
    "Other Services": "has refreshed the skin",
}

# Benefit of a product, matched on keywords in the product name (first match wins)
PRODUCT_BENEFIT = [
    (r"SPF|SUN", "shields freshly treated skin from UV and pigmentation"),
    (r"MASK", "gives a weekly at-home boost of hydration and calm"),
    (r"EYE", "keeps the delicate eye area firm and bright"),
    (r"CLEANS|WASH|MOUSSE|MILK|REMOVER", "cleanses gently without undoing today's results"),
    (r"TONIC|TONER|LOTION", "rebalances the skin so serums absorb better"),
    (r"CONCENTRATE|SERUM|AMPOULE|ESSENCE|ELIXIR", "delivers concentrated repair actives every day"),
    (r"OIL", "relaxes and nourishes the skin barrier"),
    (r"CREAM|GEL|BALM", "locks in moisture and supports skin repair"),
]

ACRONYMS = {"HIFU", "TCM", "EMS", "DPL", "PDT", "CO2", "SPF", "SHR", "SHRS", "BB", "GF+"}


def pretty(name: str) -> str:
    """Turn ALL-CAPS POS names into readable title case while keeping known acronyms."""
    words = []
    for word in name.split():
        core = word.strip("()+-,")
        if core in ACRONYMS or not word.isupper() or len(core) <= 2 or any(ch.isdigit() for ch in core):
            words.append(word)
        else:
            words.append(word.capitalize())
    return " ".join(words)


@st.cache_data
def load_artifacts():
    """Load the rule, persona and validation tables produced by the notebooks."""
    rules = pd.read_csv(ART_DIR / "service_retail_rules.csv")
    rules["Antecedent_List"] = rules["Antecedents"].str.split(" || ", regex=False)
    catalog = pd.read_csv(ART_DIR / "service_catalog.csv")
    personas = pd.read_csv(ART_DIR / "persona_profiles.csv", index_col="Persona").sort_values("Clients", ascending=False)
    affinity = pd.read_csv(ART_DIR / "persona_product_affinity.csv")
    validation = pd.read_csv(ART_DIR / "temporal_validation.csv")
    # Map 'A || B' rule keys to the validation status computed in Phase 3
    validation["Key"] = validation["If the client had"].str.replace(" + ", " || ", regex=False) + " -> " + validation["Recommend"]
    rules["Validation"] = (rules["Antecedents"] + " -> " + rules["Consequent"]).map(validation.set_index("Key")["Status"])
    return rules, catalog, personas, affinity


def recommend(selected: list, rules: pd.DataFrame, persona: str, affinity: pd.DataFrame, top_n: int) -> pd.DataFrame:
    """Rules whose treatments were all completed in this visit, best rule per product, ranked by Lift then Confidence."""
    chosen = set(selected)
    matched = rules[rules["Antecedent_List"].apply(lambda ante: set(ante) <= chosen)]
    matched = (matched.sort_values(["Lift", "Confidence", "Antecedent_Count"], ascending=False)
               .drop_duplicates("Consequent"))
    if persona != NO_PERSONA:
        persona_index = affinity[affinity["Persona"] == persona].set_index("Product")["Persona_Index"]
        matched = matched.assign(Persona_Index=matched["Consequent"].map(persona_index))
    return matched.head(top_n)


def talking_point(rule: pd.Series, persona: str, personas: pd.DataFrame) -> str:
    """1-2 sentence sales prompt linking the treatment benefit, the product benefit and the persona."""
    service = " and ".join(pretty(s) for s in rule["Antecedent_List"])
    treatment_part = TREATMENT_BENEFIT.get(rule["Antecedent_Category"], TREATMENT_BENEFIT["Other Services"])
    product_part = next((benefit for pattern, benefit in PRODUCT_BENEFIT if re.search(pattern, rule["Consequent"].upper())),
                        "helps maintain today's results at home")
    hook = (personas.loc[persona, "Talking_Hook"] if persona != NO_PERSONA
            else "It is the easiest way to keep today's results going at home.")
    return f"Today's {service} {treatment_part}, and the {pretty(rule['Consequent'])} {product_part}. {hook}"


def strength_label(lift: float) -> str:
    """Plain-language strength badge from the Lift value."""
    if lift >= 3:
        return "🟢 Strong pairing"
    if lift >= 1.5:
        return "🟡 Moderate pairing"
    return "⚪ Mild pairing"


def persona_fit_text(index) -> str:
    """Translate the persona-product index into a short note."""
    if pd.isna(index):
        return "No purchase history for this product in this persona yet: introduce it as something new."
    if index >= 1.2:
        return f"High fit: this persona buys it {index:.1f}x more often than the average client."
    if index >= 0.8:
        return "Average fit for this persona."
    return f"Below-average fit ({index:.1f}x): keep the pitch light or suggest a trial size."


# ---------------------------------------------------------------- page
st.set_page_config(page_title="Checkout Assistant", page_icon="💆", layout="wide")
rules, catalog, personas, affinity = load_artifacts()

# Optional pre-selection through the URL, e.g. ?service=Picojoie%20Laser&persona=Classic%20Facial%20Clients
default_services = [s for s in st.query_params.get_all("service") if s in set(catalog["Service"])]
default_persona = st.query_params.get("persona", NO_PERSONA)

st.title("💆 Front-Desk Checkout Assistant")
st.caption("Select the treatment(s) the client just completed to see which take-home product to recommend, "
           "how strong the evidence is, and what to say.")

# Sidebar inputs: completed services + optional persona
with st.sidebar:
    st.header("1. Completed treatment(s)")
    service_options = catalog.sort_values(["Has_Retail_Rule", "Visits"], ascending=False)["Service"].tolist()
    has_rule = set(catalog.loc[catalog["Has_Retail_Rule"], "Service"])
    selected_services = st.multiselect(
        "Treatments in this visit", service_options, default=default_services,
        format_func=lambda s: f"★ {pretty(s)}" if s in has_rule else pretty(s),
        placeholder="Type or pick a treatment",
    )
    st.caption("★ = treatment with a proven retail pairing")

    st.header("2. Client persona (optional)")
    persona_options = [NO_PERSONA] + personas.index.tolist()
    persona = st.selectbox("Behavioral persona", persona_options,
                           index=persona_options.index(default_persona) if default_persona in persona_options else 0)
    if persona != NO_PERSONA:
        st.info(personas.loc[persona, "Strategy"])

    top_n = st.slider("Max. recommendations", 1, 5, 3)

# Main panel: recommendations
if not selected_services:
    st.info("👈 Start by selecting the treatment(s) the client just completed.")
else:
    recs = recommend(selected_services, rules, persona, affinity, top_n)
    if recs.empty:
        st.warning("No proven retail pairing for this treatment yet. Ask about the client's home-care routine "
                   "and follow the persona tip in the sidebar.")
    else:
        st.subheader(f"Recommended take-home product{'s' if len(recs) > 1 else ''}")
        for rank, (_, rule) in enumerate(recs.iterrows(), start=1):
            with st.container(border=True):
                head, price = st.columns([4, 1])
                head.markdown(f"### {rank}. {pretty(rule['Consequent'])}")
                head.caption(f"{strength_label(rule['Lift'])} · after {' + '.join(pretty(s) for s in rule['Antecedent_List'])}"
                             + (" · ✅ confirmed on recent data" if rule["Validation"] == "Valid (Test lift > 1.2)" else ""))
                price.metric("Unit price", f"RM {rule['List_Price']:,.2f}")

                # Association strength metrics with plain-language help
                m1, m2, m3 = st.columns(3)
                m1.metric("Lift", f"{rule['Lift']:.1f}x",
                          help="How many times more often clients with this treatment buy the product, compared with an average treatment client.")
                m2.metric("Confidence", f"{rule['Confidence']:.1%}",
                          help="Share of visits with this treatment that already included the product.")
                m3.metric("Zhang's metric", f"{rule['Zhang']:.2f}",
                          help="From -1 to +1. Close to +1 means the treatment itself drives the purchase, not just the product's popularity.")
                st.markdown(
                    f"- Clients who had this treatment are **{rule['Lift']:.1f}x more likely** to take this product home than an average treatment client.\n"
                    f"- Today about **{rule['Confidence'] * 100:.0f} in 100** of these clients buy it, so most still leave without it. That is the opportunity.\n"
                    f"- Zhang's metric of **{rule['Zhang']:.2f}** (max 1.0) means the link comes from the treatment, not from the product just being popular."
                )
                if rule["Bundle_Share"] >= 0.5:
                    st.caption("📦 This product is usually sold inside a treatment package: check whether the client already received it.")
                if persona != NO_PERSONA:
                    st.caption(f"👤 Persona fit: {persona_fit_text(rule.get('Persona_Index'))}")
                st.success(f"🗣️ **Talking point:** {talking_point(rule, persona, personas)}")

with st.expander("ℹ️ How to read these numbers"):
    st.markdown(
        "- **Lift**: 1.0 means no link. Above 1.2 counts as a real pairing; the higher, the stronger.\n"
        "- **Confidence**: how often the pairing already happens today. Low values are normal: most clients currently buy no product at all.\n"
        "- **Zhang's metric**: corrects for popular products. Values near +1 show a genuine treatment-driven link.\n"
        "- Recommendations come from the salon's own POS history (FP-Growth association rules, minimum 5 supporting visits). "
        "Clients are identified only by anonymized codes; no personal data is used."
    )
