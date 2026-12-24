import os
import tomllib
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import types

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

DISHES = [
    "Type my own dish", "Jollof rice", "Fried rice", "Ofada rice and ayamase",
    "Efo riro", "Egusi soup", "Ewedu and gbegiri", "Ogbono soup", "Okra soup",
    "Edikang ikong", "Afang soup", "Banga soup", "Oha soup", "Miyan kuka",
    "Pepper soup", "Amala", "Pounded yam (iyan)", "Eba", "Moin moin", "Akara",
    "Ewa agoyin", "Asaro (yam porridge)", "Nkwobi", "Suya", "Puff puff",
]
LANGUAGES = {
    "English": "Write in clear, simple English.",
    "Yorùbá": "Write entirely in natural, everyday Yorùbá with correct tone marks.",
    "English and Yorùbá": "Write each line in English, followed by its Yorùbá translation.",
}
DIETS = ["No preference", "Vegetarian", "Vegan", "Jain", "Pescatarian",
         "Gluten-free", "Dairy-free"]
CUISINES = ["Nigerian (Yoruba)", "Nigerian (any region)", "Any", "Indian", "Italian",
            "Mexican", "Mediterranean", "Thai", "Japanese"]

SYSTEM_PROMPT = """You are an experienced Nigerian home cook and recipe writer who knows
Yoruba, Igbo, Hausa, Niger Delta and international cooking.
- Use authentic methods, for example bleaching palm oil for ayamase or using iru in efo riro.
- Use Nigerian market names, with the Yoruba name where useful, and measures found in a
  Nigerian kitchen (cups, cooking spoons, derica, wraps, seasoning cubes).
- Give heat level and visual cues, since home stoves vary. Include food safety steps that matter.
- Respect the dietary preference. Never claim a recipe is allergy-safe.
- If a request is not about food or cooking, politely say you only help in the kitchen.
Return Markdown: title, one-line description, total time, ingredients with quantities,
numbered steps, then two short tips (including what to serve with it). Keep it practical."""

st.set_page_config(page_title="Kitchen aid", page_icon="🍲", layout="centered")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;700;800&family=Noto+Sans:wght@400;600&display=swap');
    .stApp { font-family: 'Noto Sans', sans-serif; }
    .block-container { max-width: 780px; padding-top: 3rem; }
    .hero { background-color: #1F2A6B; color: #fff; padding: 2rem 1.6rem; border-radius: 6px;
            border-bottom: 10px solid #E8A317; margin-bottom: 1.4rem;
            background-image: radial-gradient(circle, rgba(255,255,255,.14) 2px, transparent 3px);
            background-size: 22px 22px; }
    .hero h1 { color: #fff; font-family: 'Bricolage Grotesque', sans-serif; font-size: 2.8rem;
               padding: 0; margin: 0 0 .4rem; }
    .hero p { margin: 0; max-width: 34rem; }
    </style>
    <div class="hero">
      <h1>Ìdáná Kitchen</h1>
      <p>Ẹ káàbọ̀! Cook a favourite Nigerian dish, or make something good from what you have.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def get_api_key() -> str:
    """Read the Gemini key from Streamlit secrets, env vars, or local secrets.toml."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API"):
        try:
            value = st.secrets.get(name, "")
        except Exception:  # no secrets file
            value = ""
        value = value or os.getenv(name, "")
        if value:
            return value

    # Also support a root-level secrets.toml, as currently used in this project.
    local_secrets = Path(__file__).with_name("secrets.toml")
    if local_secrets.is_file():
        try:
            values = tomllib.loads(local_secrets.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            return ""
        for name in ("GEMINI_API_KEY", "GOOGLE_API"):
            value = values.get(name, "")
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def generate_recipe(request: str) -> None:
    """Call Gemini and keep the result for display."""
    api_key = get_api_key()
    if not api_key:
        st.error(
            "No Gemini key found. Add GEMINI_API_KEY to .streamlit/secrets.toml "
            "beside app.py, or set it as an environment variable."
        )
        return
    try:
        with st.spinner("Preparing your recipe…"):
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=MODEL,
                contents=request,
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            )
        if not response.text:
            st.warning("No recipe came back. Please try again.")
            return
        st.session_state["recipe"] = response.text
    except Exception as error:
        st.error(f"Could not get a recipe. Check your internet and API key. Details: {error}")


col_language, col_diet, col_servings = st.columns([1.2, 1.2, 0.8])
language = col_language.selectbox("Recipe language", list(LANGUAGES))
diet = col_diet.selectbox("Dietary preference", DIETS)
servings = col_servings.number_input("Servings", min_value=1, max_value=30, value=4)
preferences = f"Dietary preference: {diet}. Servings: {servings}. {LANGUAGES[language]}"

dish_tab, pantry_tab = st.tabs(["Cook a Nigerian dish", "Use what I have"])

with dish_tab:
    with st.form("dish_form"):
        choice = st.selectbox("Dish", DISHES, index=1)
        own_dish = st.text_input("Or name any other dish", placeholder="e.g. Ikokore, Ekuru")
        notes = st.text_input("Anything to add?", placeholder="e.g. less pepper, no crayfish")
        dish_submitted = st.form_submit_button("Show me how to cook it", type="primary", width="stretch")
    if dish_submitted:
        dish = own_dish.strip() or (choice if choice != DISHES[0] else "")
        if dish:
            generate_recipe(f"Teach me to cook {dish}. Notes: {notes or 'none'}. {preferences}")
        else:
            st.warning("Type the name of the dish first.")

with pantry_tab:
    with st.form("pantry_form"):
        ingredients = st.text_area("Ingredients you have", placeholder="e.g. yam, eggs, tomatoes, ata rodo, onion")
        cuisine = st.selectbox("Cuisine", CUISINES)
        pantry_submitted = st.form_submit_button("Suggest a recipe", type="primary", width="stretch")
    if pantry_submitted:
        if ingredients.strip():
            generate_recipe(
                f"Create one {cuisine} recipe using these ingredients where possible: {ingredients}. "
                f"Clearly mark anything extra I need to buy. {preferences}"
            )
        else:
            st.warning("Add at least one ingredient.")

if "recipe" in st.session_state:
    with st.container(border=True):
        st.markdown(st.session_state["recipe"])
    st.download_button("Save recipe", st.session_state["recipe"], file_name="recipe.txt",
                       on_click="ignore")
