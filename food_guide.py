
import html
from pathlib import Path

import streamlit as st

import diet_rules as R
import ui_theme as ui

IMG_DIR = Path(__file__).resolve().parent / "assets" / "foods"
EXTS = (".jpg", ".jpeg", ".png", ".webp")

# slug, display name, emoji, short note, vegetarian-friendly
FOODS = {
    "Carbohydrates": [
        ("nasi_putih", "White Rice", "🍚", "Staple. 1 fist-sized bowl = 1 portion", True),
        ("beras_perang", "Brown rice", "🍚", "Wholegrain, more fibre", True),
        ("mi_kuning", "Noodles", "🍜", "Yellow Mee, Meehoon, Kuey Teow, Laksa Noodles", True),
        ("roti", "Bread", "🍞", "Wholemeal is better; 2 slices ≈ 1 portion", True),
        ("roti_canai", "Roti canai", "🫓", "Carbohydrate plus a lot of fat", True),
        ("kuih", "Steamed kuih", "🍡", "Kuih lapis, putu piring, apam, seri muka. Fried kuih count as fried snacks", True),
        ("ubi_keledek", "Sweet potato / tapioca", "🍠", "Starchy root vegetables", True),
        ("oat", "Oats / cereal", "🥣", "Choose unsweetened", True),
    ],
    "Protein": [
        ("ayam", "Chicken", "🍗", "Remove skin; grill or steam", False),
        ("ikan", "Fish", "🐟", "Mackerel, sardine, kembung: good fats too", False),
        ("telur", "Egg", "🥚", "Boiled or poached", True),
        ("tauhu", "Tofu", "🧈", "Plant protein", True),
        ("tempe", "Tempeh", "🟫", "Fermented soy, plant protein", True),
        ("kekacang", "Beans & dhal", "🫘", "Lentils, chickpeas, kidney beans", True),
        ("udang", "Prawn & seafood", "🦐", "Lean protein", False),
        ("daging", "Beef / mutton", "🥩", "Choose lean cuts, limit portions", False),
    ],
    "Fats": [
        ("minyak_masak", "Cooking oil", "🫗", "1 teaspoon ≈ 5 g fat ≈ 45 kcal", True),
        ("santan", "Santan (coconut milk)", "🥥", "High in saturated fat; use sparingly", True),
        ("kacang", "Nuts", "🥜", "Handful (about 30 g): healthy fats", True),
        ("alpukat", "Avocado", "🥑", "Unsaturated fat", True),
        ("gorengan", "Fried foods", "🍤", "Goreng pisang, keropok, curry puff, fried chicken", False),
        ("mentega", "Butter / margarine", "🧈", "Spread thinly", True),
        ("kuah_kari", "Curry gravy", "🍛", "Hidden fat from oil and santan", True),
        ("ikan_berlemak", "Oily fish", "🐠", "Omega-3 fats: a healthy choice", False),
    ],
    "Vegetables & fruit": [
        ("sayur_hijau", "Green vegetables", "🥬", "Kangkung, sawi, bayam, broccoli: aim for half your plate", True),
        ("sayur_lain", "Other vegetables", "🥕", "Carrot, cucumber, long beans, tomato", True),
        ("pisang", "Banana", "🍌", "1 medium ≈ 1 portion", True),
        ("betik", "Papaya / watermelon", "🍉", "Choose whole fruit over juice", True),
        ("jambu", "Guava / apple / orange", "🍎", "1 fist-sized fruit ≈ 1 portion", True),
        ("mangga", "Mango / durian", "🥭", "Delicious but energy-dense; small portions", True),
    ],
}


def _find_image(slug):
    for e in EXTS:
        p = IMG_DIR / f"{slug}{e}"
        if p.exists():
            return str(p)
    return None


def _tile(col, slug, name, emoji, note, veg=None, extra=""):
    with col:
        img = _find_image(slug)
        if img:
            st.image(img, use_container_width=True)
            visual = ""
        else:
            visual = f'<div class="emo">{emoji}</div>'
        badge = ' <span class="veg-badge">vegetarian</span>' if veg else ""
        st.markdown(f'<div class="tile">{visual}<div class="nm">{html.escape(name)}{badge}</div>'
                    f'<div class="ds">{html.escape(note)}</div>{extra}</div>', unsafe_allow_html=True)


def _grid(items, n_cols=4):
    for i in range(0, len(items), n_cols):
        cols = st.columns(n_cols)
        for col, it in zip(cols, items[i:i + n_cols]):
            _tile(col, *it)


def _portion_box(title, group, what):
    p = R.per_portion(group)
    st.markdown(f'<div class="card blue"><b>{title}</b><br>1 portion (about the size of your fist ✊) of {what} ≈ '
                f'<b>{p["kcal"]:.0f} kcal</b> · carbohydrate {p["c"]:.0f} g · protein {p["p"]:.0f} g · fat {p["f"]:.0f} g'
                '<div class="muted" style="margin-top:4px">This is the same "portion" you enter on the My Plan page.</div></div>',
                unsafe_allow_html=True)


# What one fist-sized portion looks like, per food group (used here and in the planner's pop-up)
PORTION_ROWS = [
    ("🍚", "Rice, noodles, bread", "rice", "1 rice bowl = 1 portion · a plate of noodles ≈ 2 portions · 2 slices of bread ≈ 1 portion"),
    ("🍗", "Protein, steamed / boiled / grilled", "meat_lean", "1 palm-sized piece of chicken or fish · 2 eggs · 1 piece of tofu or tempeh"),
    ("🍳", "Protein, fried / curry / santan", "meat_med", "ayam goreng, ikan goreng, rendang, kari: same size, more fat"),
    ("🥬", "Vegetables", "veg", "1 cup of cooked vegetables, e.g. kangkung, sawi, broccoli"),
    ("🍎", "Fruit", "fruit", "1 medium apple, orange or banana · 1 slice of papaya or watermelon"),
]


def portion_help():
    """Compact 'what is 1 portion' guide, shown inside a pop-up on the planner so users don't have to leave the page."""
    st.markdown("**1 portion = about the size of your fist ✊**")
    for emoji, name, group, examples in PORTION_ROWS:
        kcal = R.per_portion(group)["kcal"]
        st.markdown(f"{emoji} **{name}** · ≈ {kcal:.0f} kcal per portion  \n"
                    f"<span class='muted'>{html.escape(examples)}</span>", unsafe_allow_html=True)
    st.caption("Cooking method and gravy are asked beside each food. Milk and drinks are asked separately.")


def render():
    ui.hero("Food Guide", "Which foods are carbohydrates, proteins and fats, and how much sweet drinks add up.")
    ui.tip("<b>How big is 1 portion?</b> Make a fist: a bowl or heap about that size is <b>1 portion</b> (roughly 1 cup). "
           "Your answers on the My Plan page are kept while you look around here.")

    scale = Path(__file__).resolve().parent / "assets" / "examples" / "portion_scale.jpg"
    if scale.exists():
        st.image(str(scale), use_container_width=True)

    tabs = st.tabs(["🍚 Carbohydrates", "🍗 Protein", "🫒 Fats", "🥬 Vegetables & fruit", "🧋 Sweet drinks"])

    with tabs[0]:
        ui.section("", "Carbohydrate foods", "Your body's main energy source. Rice, noodles, bread, kuih and starchy roots.")
        _portion_box("Rice & starches", "rice", "rice or noodles")
        _grid(FOODS["Carbohydrates"])
    with tabs[1]:
        ui.section("", "Protein foods", "Builds and repairs muscle. Fish, poultry, eggs, tofu, tempeh and legumes.")
        _portion_box("Lean protein (steamed, boiled, grilled)", "meat_lean", "cooked protein food")
        _grid(FOODS["Protein"])
    with tabs[2]:
        ui.section("", "Fat foods", "Needed in small amounts. Prefer unsaturated fats and go easy on frying and santan.")
        st.markdown(f'<div class="card blue"><b>Cooking oil</b><br>1 teaspoon of oil ≈ '
                    f'<b>{R.kcal_of(0, 0, 5):.0f} kcal</b> · 5 g fat. On My Plan you choose how each food was cooked '
                    '(plain, santan, stir-fried or deep-fried) and how much gravy you had.</div>', unsafe_allow_html=True)
        _grid(FOODS["Fats"])
    with tabs[3]:
        ui.section("", "Vegetables & fruit", "Fibre, vitamins and minerals. Whole fruit is better than fruit juice.")
        c1, c2 = st.columns(2)
        with c1:
            _portion_box("Vegetables", "veg", "cooked vegetables")
        with c2:
            _portion_box("Fruit", "fruit", "fruit")
        _grid(FOODS["Vegetables & fruit"])
    with tabs[4]:
        ui.section("", "Drinks count too", "Sweet drinks (minuman manis) are easy to forget, but they add calories and sugar. "
                   "Add them on the planner so your total is realistic.")
        ui.tip("<b>Good news:</b> plain water, <i>kosong</i> (no sugar) drinks and unsweetened tea or black coffee add almost "
               "no calories. Asking for <i>kurang manis</i> (less sugar) roughly halves the added sugar.")
        for grp in R.DRINK_GROUPS:
            st.markdown(f"#### {grp}")
            items = []
            for name, b in R.BEVERAGES.items():
                if b["group"] != grp:
                    continue
                kcal = R.kcal_of(*R.drink_macros(name, "Normal"))
                sugar_tsp = b["s"] / 5.0
                if R.adjustable(name):
                    k0 = R.kcal_of(*R.drink_macros(name, "Kosong (no sugar)"))
                    sub = f"≈ {sugar_tsp:.0f} tsp added sugar<br>kosong: ≈ {k0:.0f} kcal"
                elif kcal < 5:
                    sub = "almost no calories 👍"
                else:
                    sub = f"≈ {sugar_tsp:.0f} tsp added sugar" if b["s"] else "natural sugars"
                slug = "".join(ch_ if ch_.isalnum() else "_" for ch_ in name.split(" (")[0].lower()).strip("_")
                extra = f'<div class="muted" style="margin-top:6px"><b>≈ {kcal:.0f} kcal</b><br>{sub}</div>'
                items.append((slug, name, b["emoji"], "Typical serving; varies by shop", None, extra))
            _grid(items)
        ui.tip("Values are typical estimates and vary by shop and brand.")

    st.write("")
    ui.disclaimer("Food examples and portion sizes are for general education. Portion-to-exchange conversions follow the Malaysian "
                  "food exchange system and are approximate.")
