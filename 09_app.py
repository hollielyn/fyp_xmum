
import json

import joblib
import numpy as np
import pandas as pd
import streamlit as st

import charts as ch
import config as C
import diet_rules as R
import about
import food_guide
import safety as S
import ui_theme as ui
import xai_utils as xu
from common import transform_raw

st.set_page_config(page_title="Personalised Dietary Recommendation", page_icon="🥗", layout="wide")
ui.inject_css()

DISCLAIMER = ("This tool is a decision-support and educational prototype. Its outputs are NOT a medical diagnosis, a clinically "
              "validated dietary prescription, or a substitute for advice from a qualified healthcare professional or licensed dietitian.")

NUTRIENTS = [  # key, label, model target, unit
    ("kcal", "Calories", "Recommended_Calories", "kcal"),
    ("protein", "Protein", "Recommended_Protein", "g"),
    ("carbs", "Carbohydrate", "Recommended_Carbs", "g"),
    ("fat", "Fat", "Recommended_Fats", "g"),
]
INTAKE_COL = {"kcal": "Caloric_Intake", "protein": "Protein_Intake", "carbs": "Carbohydrate_Intake", "fat": "Fat_Intake"}
HABITS = ["Regular", "Vegetarian"]

MEAL_ICONS = {"Breakfast": "🌅", "Morning snack": "🍪", "Lunch": "🍽️", "Afternoon snack": "☕", "Dinner": "🍛", "Supper": "🌙"}
MEAL_DEFAULTS = {"Breakfast": (1.0, 1.0, 0.0, 0.0), "Lunch": (2.0, 1.0, 1.0, 0.0),
                 "Dinner": (1.5, 1.0, 1.0, 0.0), "Supper": (1.0, 0.5, 0.0, 0.0)}   # rice, protein, veg, fruit (portions)
EXAMPLE_DIR = C.PROJECT_DIR / "assets" / "examples"
EXAMPLE_PLATE = {"Lunch": "lunch_nasi_banjir.jpg", "Dinner": "dinner_nasi_lemak.jpg"}
PORTION_SCALE = EXAMPLE_DIR / "portion_scale.jpg"
PORTION_MAX = 6.0      # every portion slider goes 0-6, so the same number sits in the same place on every slider
HELP = {   # the (?) next to each question
    "rice": "1 portion = 1 fist ≈ 1 rice bowl (≈ 200 kcal). A plate of noodles or nasi goreng ≈ 2 portions. "
            "2 slices of bread ≈ 1 portion. Count roti canai, thosai and putu mayam here too.",
    "prot": "1 portion = 1 fist ≈ a palm-sized piece of chicken or fish, 2 eggs, or 1 piece of tofu or tempeh. "
            "1 egg ≈ ½ portion.",
    "prot_veg": "1 portion = 1 fist ≈ 2 eggs, 1 piece of tofu or tempeh, or 1 cup of cooked dhal or beans. 1 egg ≈ ½ portion.",
    "veg": "1 portion = 1 fist ≈ 1 cup of cooked vegetables, e.g. kangkung, sawi, bayam, broccoli. Ulam counts too.",
    "fruit": "1 portion = 1 fist ≈ 1 medium apple, orange or banana, or 1 slice of papaya, watermelon or pineapple.",
    "ccook": "Plain rice, noodles or bread adds no extra fat. Santan rice (nasi lemak) adds about 1½ teaspoons of fat per "
             "portion; fried rice or noodles about 2 teaspoons of oil per portion.",
    "pcook": "Steamed, boiled or grilled adds almost no fat. Curry, santan and stir-fried dishes add some fat; "
             "deep-fried adds the most (about 1 extra teaspoon of oil per portion).",
    "vcook": "Raw or boiled vegetables add no fat. Stir-fried adds about 1 teaspoon of oil per portion; "
             "masak lemak or curry about 1½ teaspoons.",
    "gravy": "Curry, kuah kacang, masak lemak or other gravy poured over your rice. Clear soup counts as none. "
             "Normal ≈ 1 small ladle (≈ 2 teaspoons of fat); heavy (banjir) ≈ 2 ladles.",
    "skuih": "1 portion ≈ 2 small pieces of steamed kuih (kuih lapis, putu piring, apam, seri muka, kuih talam), "
             "or 1 slice of bread or cake, or 4 plain biscuits.",
    "sfried": "1 piece ≈ 1 goreng pisang, curry puff, cucur or keropok lekor stick, or a small handful of keropok.",
    "milk": "1 glass ≈ 250 ml of milk or a milk alternative (e.g. soy milk). Milk in teh or kopi is counted under drinks.",
}

# model one-hot prefix -> original column (used to merge one-hot bars into "Gender: Female" etc.)
RAW_PREFIX = {"Gender_": "Gender", "Chronic_Disease_": "Chronic_Disease", "Allergies_": "Allergies",
              "Dietary_Habits_": "Dietary_Habits"}
NUM_LABEL = {"Age": ("Age", "years"), "Height_cm": ("Height", "cm"), "Weight_kg": ("Weight", "kg"), "BMI": ("BMI", ""),
             "Exercise_Frequency": ("Exercise", "days/week"), "Caloric_Intake": ("Your calorie intake", "kcal"),
             "Protein_Intake": ("Your protein intake", "g"), "Carbohydrate_Intake": ("Your carbohydrate intake", "g"),
             "Fat_Intake": ("Your fat intake", "g")}


# ------------------------------------------------------------------ answers that survive steps and page changes

def _store():
    return st.session_state.setdefault("_saved", {})


def sync_answers():
    """Run at the top of every page: copy the latest widget values into the permanent store."""
    s = _store()
    for k in list(s):
        if k in st.session_state:
            s[k] = st.session_state[k]


def ans(key, default):
    """Current answer to a question, even when its widget is not on screen."""
    if key in st.session_state:
        return st.session_state[key]
    return _store().get(key, default)


def field(widget, label, key, default, **kw):
    """Create a widget that remembers its value. Pass options=... as a keyword for radio/selectbox."""
    s = _store()
    if key not in st.session_state:
        st.session_state[key] = s.get(key, default)
    opts = kw.get("options")
    if opts is not None:
        opts = list(opts)
        if st.session_state[key] not in opts:
            st.session_state[key] = default if default in opts else opts[0]
    v = widget(label, key=key, **kw)
    s[key] = v
    return v


sync_answers()


# ------------------------------------------------------------------ assets
@st.cache_resource
def load_assets():
    best = json.load(open(C.RESULTS_DIR / "best_models.json"))
    reg = {t: joblib.load(C.MODEL_DIR / f"{best['regression']}_reg_{t}.joblib") for t in C.REG_TARGETS}
    X_train = pd.read_csv(C.DATA_DIR / "X_train.csv")
    raw = pd.read_csv(C.DATA_DIR / "raw_train.csv", keep_default_na=False)
    return best, reg, X_train, raw


@st.cache_resource
def get_explainers(target):
    best, reg, X_train, _ = load_assets()
    model = reg[target]
    return model, xu.make_shap_explainer(model, X_train, False), xu.make_lime_explainer(X_train, False)


@st.cache_data(show_spinner=False, max_entries=64)
def explain_cached(target, user_items):
    """SHAP + LIME for one user and one output. user_items is a hashable tuple of (feature, value)."""
    model, shap_exp, lime_exp = get_explainers(target)
    X = transform_raw(pd.DataFrame([dict(user_items)]))
    shap_vec = np.asarray(xu.shap_values(shap_exp, X, False))[0]
    lime_vec, _ = xu.lime_explain(lime_exp, model, X.iloc[0].values, False)
    base = float(xu.base_values(shap_exp, False))   # average estimate over the training data (SHAP starting point)
    return list(X.columns), shap_vec.tolist(), np.asarray(lime_vec).tolist(), base


def none_first(options):
    return ["None"] + [o for o in sorted(options) if o != "None"] if "None" in options else sorted(options)


# ------------------------------------------------------------------ answers -> eating pattern and intake
def current_slots():
    if ans("n_meals", 3) == 2:
        main = ans("pair", "Lunch + Dinner").split(" + ")
    else:
        main = ["Breakfast", "Lunch", "Dinner"]
    snack_times = []
    if ans("has_snacks", False):
        snack_times = [s for s, k in (("Morning snack", "snack_am"), ("Afternoon snack", "snack_pm")) if ans(k, k == "snack_pm")]
    return R.order_slots(main, snack_times, ans("has_supper", False))


def meal_answers(slot):
    if slot in R.SNACK_SLOTS:
        return dict(carb=ans(f"{slot}_carb", 1.0), fried=ans(f"{slot}_fried", 0.0), fruit=ans(f"{slot}_sfruit", 0.0))
    d = MEAL_DEFAULTS[slot]
    return dict(rice=ans(f"{slot}_rice", d[0]), carb_cook=ans(f"{slot}_ccook", "plain"),
                protein=ans(f"{slot}_prot", d[1]), style=ans(f"{slot}_style", "lean"),
                veg=ans(f"{slot}_veg", d[2]), veg_cook=ans(f"{slot}_vcook", "plain"),
                fruit=ans(f"{slot}_fruit", d[3]), gravy=ans(f"{slot}_gravy", "none"))


def recall_from_answers(slots):
    meals = {s: meal_answers(s) for s in slots if s not in R.SNACK_SLOTS}
    snacks = {s: meal_answers(s) for s in slots if s in R.SNACK_SLOTS}
    milk_t = ans("milk_t", "Low fat")
    return dict(meals=meals, snacks=snacks, milk=dict(glasses=ans("milk_g", 0.0), type=R.MILK_TYPES[milk_t]),
                drinks=st.session_state.get("drinks", []))


def profile(raw_train):
    genders = sorted(raw_train["Gender"].unique())
    p = dict(age=ans("age", 35), gender=ans("gender", genders[0]), height=ans("height", 165.0), weight=ans("weight", 65.0),
             disease=ans("disease", "None"), allergy=ans("allergy", "None"), habit=ans("habit", "Regular"),
             activity=ans("activity", "Moderate"))
    p["bmi"] = R.calc_bmi(p["weight"], p["height"])
    return p


# ------------------------------------------------------------------ navigation helpers
def steps_for(slots):
    return ["About you", "Eating pattern"] + slots + ["Drinks & milk", "Review", "Your plan"]


def go(i):
    st.session_state["step"] = i


def nav_buttons(i, n, next_label="Next →", next_ok=True):
    st.write("")
    c = st.columns([1, 1, 4])
    if i > 0:
        c[0].button("← Back", on_click=go, args=(i - 1,), use_container_width=True)
    if i < n - 1 and next_label:
        c[1].button(next_label, type="primary", on_click=go, args=(i + 1,), disabled=not next_ok, use_container_width=True)


def portion_popover():
    with st.popover("📏 What is 1 portion?"):
        if PORTION_SCALE.exists():
            st.image(str(PORTION_SCALE), use_container_width=True)
        food_guide.portion_help()


def example_plate(slot, first):
    """Labelled example photo for this meal (if there is one), and the 1-6 scale on the first meal page."""
    if first and PORTION_SCALE.exists():
        st.image(str(PORTION_SCALE), use_container_width=True)
    img = EXAMPLE_DIR / EXAMPLE_PLATE.get(slot, "")
    if slot in EXAMPLE_PLATE and img.exists():
        c = st.columns([3, 1.1])
        c[0].image(str(img), use_container_width=True)
        c[1].markdown(f'<div class="tip"><b>📸 Example {slot.lower()}</b><br>Each label shows how that food is counted, '
                      'and the strip under the photo shows what you would enter on this page. Use it to size your own '
                      'meal: 1 portion is about the size of your fist.</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ steps
def step_about(raw_train):
    ui.step_title("About you", "BMI is calculated automatically and shown against the Malaysian and WHO ranges.")
    c = st.columns(4)
    field(c[0].number_input, "Age (years)", "age", 35, min_value=18, max_value=100, step=1)
    field(c[1].radio, "Gender", "gender", None, options=sorted(raw_train["Gender"].unique()), horizontal=True)
    field(c[2].number_input, "Height (cm)", "height", 165.0, min_value=100.0, max_value=250.0, step=1.0)
    field(c[3].number_input, "Weight (kg)", "weight", 65.0, min_value=30.0, max_value=300.0, step=0.5)
    c = st.columns(2)
    field(c[0].selectbox, "Chronic disease", "disease", "None", options=none_first(raw_train["Chronic_Disease"].unique()))
    field(c[1].selectbox, "Food allergy", "allergy", "None", options=none_first(raw_train["Allergies"].unique()))
    c = st.columns(2)
    field(c[0].radio, "Dietary habit", "habit", "Regular", options=HABITS, horizontal=True)
    act = field(c[1].radio, "Physical activity", "activity", "Moderate", options=list(R.ACTIVITY), horizontal=True,
                format_func=lambda k: f"{k} ({R.ACTIVITY[k]['days']} days/week)")
    c[1].caption(f"{act}: {R.ACTIVITY[act]['desc']}.")

    bmi = R.calc_bmi(ans("weight", 65.0), ans("height", 165.0))
    ui.bmi_panel(bmi)
    ok = 10 <= bmi <= 70
    if not ok:
        st.error(f"Calculated BMI ({bmi:.1f}) is outside a plausible range. Please check your height and weight.")
    return ok


def step_pattern():
    ui.step_title("Your eating pattern", "Tell us how you usually eat. The next steps will only ask about the meals you choose here.")
    c = st.columns([1, 1.4, 1.6])
    n_meals = field(c[0].radio, "Main meals per day", "n_meals", 3, options=[2, 3], format_func=lambda n: f"{n} meals")
    if n_meals == 2:
        field(c[1].radio, "Which two meals?", "pair", "Lunch + Dinner",
              options=["Lunch + Dinner", "Breakfast + Lunch", "Breakfast + Dinner"],
              help="Choose 'Lunch + Dinner' if you skip breakfast.")
    else:
        c[1].markdown("**Your main meals**<br>🌅 Breakfast, 🍽️ lunch and 🍛 dinner", unsafe_allow_html=True)
    with c[2]:
        if field(st.checkbox, "I usually have snacks between meals", "has_snacks", False):
            st.markdown("<span class='muted'>When do you snack?</span>", unsafe_allow_html=True)
            field(st.checkbox, "🍪 Morning snack (minum pagi, before lunch)", "snack_am", False)
            field(st.checkbox, "☕ Afternoon snack (minum petang, before dinner)", "snack_pm", True)
        field(st.checkbox, "🌙 I usually have supper (late-night meal)", "has_supper", False)

    slots = current_slots()
    st.markdown("**Your day:**")
    ui.day_timeline(slots, MEAL_ICONS)
    if ans("has_snacks", False) and not any(s in R.SNACK_SLOTS for s in slots):
        st.info("You ticked snacks but did not choose a time, so there will be no snack questions.")
    st.caption(f"Next: {len(slots)} short question pages, one for each of these, then drinks.")


def _slider(label, key, default, help_=None):
    return field(st.slider, label, key, default, min_value=0.0, max_value=PORTION_MAX, step=0.5, help=help_)


def _cook(label, key, options, help_):
    return field(st.radio, label, key, list(options)[0], options=list(options), format_func=lambda k: options[k][0],
                 help=help_)


def step_meal(slot, slots, habit):
    i = slots.index(slot)
    ui.step_title(f"{MEAL_ICONS[slot]} {slot}" + (" (late-night meal)" if slot == "Supper" else ""),
                  "Think about what you ate in the last 24 hours. Slide to the number of fist-sized portions, "
                  "and choose how each food was cooked. Press (?) to see what 1 portion looks like.")
    ui.day_timeline(slots, MEAL_ICONS, current=slot, done=slots[:i])

    # live total for this meal, shown as a strip at the top
    one = (dict(snacks={slot: meal_answers(slot)}) if slot in R.SNACK_SLOTS else dict(meals={slot: meal_answers(slot)}))
    r = R.compute_intake(one)
    t = r["totals"]
    parts = " · ".join(f"{g} {k:,.0f}" for g, k in sorted(r["by_group"].items(), key=lambda kv: -kv[1]) if k > 0)
    top = st.columns([3, 1])
    top[0].markdown(f'<div class="mealtotal"><div class="muted">This {slot.lower()} so far</div>'
                    f'<div class="big">{t["kcal"]:,.0f} kcal</div>'
                    f'<div class="muted">carbohydrate {t["carbs"]:.0f} g · protein {t["protein"]:.0f} g · fat {t["fat"]:.0f} g'
                    f'{"<br>" + html_escape(parts) + " kcal" if parts else ""}</div></div>', unsafe_allow_html=True)
    with top[1]:
        portion_popover()
    st.write("")
    example_plate(slot, first=(slot == next((s for s in slots if s not in R.SNACK_SLOTS), None)))
    st.write("")

    if slot in R.SNACK_SLOTS:
        c = st.columns([1.4, 1])
        with c[0]:
            _slider("🍡 Steamed kuih, bread, biscuits or cake (portions)", f"{slot}_carb", 1.0, HELP["skuih"])
            _slider("🍌 Fried snacks: goreng pisang, keropok, curry puff (pieces)", f"{slot}_fried", 0.0, HELP["sfried"])
            _slider("🍎 Fruit (portions)", f"{slot}_sfruit", 0.0, HELP["fruit"])
        return

    d = MEAL_DEFAULTS[slot]
    veg_diet = habit == "Vegetarian"
    protein_ex = "egg, tofu, tempeh, beans / dhal" if veg_diet else "fish, chicken, egg, tofu, tempeh, meat"
    rows = [
        (lambda: _slider("🍚 Rice, noodles or bread (portions)", f"{slot}_rice", d[0], HELP["rice"]),
         lambda: _cook("How was it cooked?", f"{slot}_ccook", R.CARB_COOK, HELP["ccook"])),
        (lambda: _slider(f"🍗 Protein: {protein_ex} (portions)", f"{slot}_prot", d[1],
                         HELP["prot_veg" if veg_diet else "prot"]),
         lambda: _cook("How was it cooked?", f"{slot}_style", R.PROT_COOK, HELP["pcook"])),
        (lambda: _slider("🥬 Vegetables (portions)", f"{slot}_veg", d[2], HELP["veg"]),
         lambda: _cook("How was it cooked?", f"{slot}_vcook", R.VEG_COOK, HELP["vcook"])),
    ]
    for left_fn, right_fn in rows:            # portion on the left, cooking method beside it on the right
        c = st.columns([1.4, 1], gap="large")
        with c[0]:
            left_fn()
        with c[1]:
            right_fn()
        st.markdown("<hr style='margin:4px 0 10px 0;border:none;border-top:1px solid #EEDDE6'>", unsafe_allow_html=True)
    c = st.columns([1.4, 1], gap="large")
    with c[0]:
        _slider("🍎 Fruit (portions)", f"{slot}_fruit", d[3], HELP["fruit"])
    with c[1]:
        field(st.radio, "🍛 Gravy (kuah) on this meal", f"{slot}_gravy", "none", options=list(R.GRAVY),
              format_func=lambda k: R.GRAVY[k][0], help=HELP["gravy"])


def step_drinks():
    ui.step_title("🥤 Drinks and milk", "These are for the whole day, not one meal. Cooking oil is already counted "
                                       "from how each food was cooked.")
    c = st.columns([1.4, 1], gap="large")
    with c[0]:
        g = field(st.slider, "🥛 Glasses of milk or milk alternative", "milk_g", 0.0, min_value=0.0, max_value=PORTION_MAX,
                  step=0.5, help=HELP["milk"])
    with c[1]:
        if g:
            field(st.radio, "Type of milk", "milk_t", "Low fat", options=list(R.MILK_TYPES),
                  help="Full cream has the most fat; skimmed or unsweetened plant milk the least.")

    st.markdown("---")
    st.markdown("**☕ What did you drink?** Pick a drink, choose how sweet it was, and press **Add**. Repeat for each kind of drink.")
    ui.tip("💧 <b>Plain water, kosong (no sugar) drinks, unsweetened tea and black coffee add almost no calories</b>, so you "
           "don't have to list them. Asking for <i>kurang manis</i> (less sugar) or <i>kosong</i> is one of the easiest ways to cut sugar.")
    drinks = st.session_state.setdefault("drinks", [])
    grp = st.radio("Type of drink", R.DRINK_GROUPS, horizontal=True, key="dr_grp")
    names = [n for n, b in R.BEVERAGES.items() if b["group"] == grp]
    c = st.columns([3, 2.2, 1])
    name = c[0].selectbox("Drink", names, key=f"dr_name_{grp}", help="The serving size is in brackets after each drink.",
                          format_func=lambda n: f"{R.BEVERAGES[n]['emoji']} {n}")
    if R.adjustable(name):
        sweet = c[1].radio("How sweet?", list(R.SWEETNESS), key="dr_sweet",
                           help="Normal = as the shop usually makes it. Kurang manis ≈ half the sugar. Kosong = no sugar.")
    else:
        sweet = "Normal"
        c[1].markdown("<br><span class='muted'>Comes as it is (no sweetness choice)</span>", unsafe_allow_html=True)
    n = c[2].number_input("How many?", min_value=1, max_value=10, value=1, step=1, key="dr_n",
                          help="Number of cups, glasses, cans or bottles, as written in the drink's name.")
    kc = R.kcal_of(*R.drink_macros(name, sweet)) * n
    note = " 👍 almost no calories" if kc < 5 else ""
    st.caption(f"{n} × {name} ({sweet.lower()}) ≈ **{kc:,.0f} kcal**{note}")
    if st.button("➕ Add this drink", type="primary"):
        drinks.append(dict(name=name, sweet=sweet if R.adjustable(name) else "Normal", n=int(n)))
        st.toast(f"Added {n} × {name}")
        st.rerun()

    if drinks:
        st.markdown("**Your drinks yesterday**")
        total = 0.0
        for j, d in enumerate(drinks):
            k = R.kcal_of(*R.drink_macros(d["name"], d["sweet"])) * d["n"]
            total += k
            cc = st.columns([6, 1.5, 0.8])
            sw = f" · {d['sweet']}" if R.adjustable(d["name"]) else ""
            cc[0].markdown(f"{R.BEVERAGES[d['name']]['emoji']} **{d['n']} ×** {d['name']}{sw}")
            cc[1].markdown(f"{k:,.0f} kcal")
            cc[2].button("✕", key=f"rm_{j}", on_click=drinks.pop, args=(j,), help="Remove")
        st.markdown(f"**Drinks total: {total:,.0f} kcal**")
    else:
        st.caption("No drinks added yet. If you only drank water or kosong drinks, you can go straight to Next.")


def step_review(slots, raw_train, p):
    ui.step_title("Review your day", "Check the totals. Go back to any step from the sidebar to change something.")
    intake = R.compute_intake(recall_from_answers(slots))
    t = intake["totals"]
    m = st.columns(4)
    m[0].metric("Calories", f"{t['kcal']:,.0f} kcal")
    m[1].metric("Protein", f"{t['protein']:,.0f} g")
    m[2].metric("Carbohydrate", f"{t['carbs']:,.0f} g")
    m[3].metric("Fat", f"{t['fat']:,.0f} g")
    c = st.columns(2)
    with c[0]:
        st.markdown("**Calories by meal**")
        st.dataframe(pd.DataFrame({"Meal": [f"{MEAL_ICONS[s]} {s}" for s in slots],
                                   "kcal": [round(intake["by_slot"].get(s, 0)) for s in slots]}),
                     hide_index=True, use_container_width=True)
        st.caption("Drinks and milk are counted for the whole day, not for a single meal.")
    with c[1]:
        st.markdown("**Where your calories came from**")
        st.pyplot(ch.breakdown_chart(intake["by_group"]), clear_figure=True)
    ok = 10 <= p["bmi"] <= 70
    if not ok:
        st.error("Your BMI is outside a plausible range. Please fix your height and weight in 'About you'.")
    return intake, ok


def make_recommendation(intake, raw_train, reg_models, p, slots):
    t = intake["totals"]
    notes, model_in = [], {}
    for key, _, _, _ in NUTRIENTS:  # intake -> model inputs, clipped to the range the models were trained on
        col = INTAKE_COL[key]
        lo, hi = float(raw_train[col].min()), float(raw_train[col].max())
        v = float(round(t[key]))
        if v < lo or v > hi:
            notes.append(f"{col.replace('_', ' ')} ({v:,.0f}) is outside the training range {lo:,.0f}-{hi:,.0f}; "
                         f"the model used {min(max(v, lo), hi):,.0f}.")
        model_in[col] = min(max(v, lo), hi)
    for col, v in (("Age", p["age"]), ("Height_cm", p["height"]), ("Weight_kg", p["weight"]), ("BMI", p["bmi"])):
        lo, hi = float(raw_train[col].min()), float(raw_train[col].max())
        if not lo <= v <= hi:
            notes.append(f"{col.replace('_', ' ')} ({v:g}) is outside the range the models were trained on ({lo:g}-{hi:g}); "
                         "the AI estimate may be less reliable.")
    my_idx, my_label, _ = R.bmi_band(p["bmi"], R.BMI_MY)
    user = dict(Age=p["age"], Gender=p["gender"], Height_cm=p["height"], Weight_kg=p["weight"], BMI=p["bmi"],
                Chronic_Disease=p["disease"], Allergies=p["allergy"], Dietary_Habits=p["habit"],
                Exercise_Frequency=R.ACTIVITY[p["activity"]]["rep"], **model_in)
    X_user = transform_raw(pd.DataFrame([user]))
    model_rec = {key: float(reg_models[target].predict(X_user)[0]) for key, _, target, _ in NUTRIENTS}
    rni = R.rni_targets(p["gender"], p["age"], p["weight"], p["activity"], my_idx)
    st.session_state["result"] = dict(user=user, intake=intake, model_rec=model_rec, rni=rni, notes=notes,
                                      my_label=my_label, my_idx=my_idx, habit=p["habit"], disease=p["disease"],
                                      slots=slots, bmi=p["bmi"], activity=p["activity"])


# ------------------------------------------------------------------ page 1: planner (step by step)
def planner():
    try:
        best, reg_models, X_train, raw_train = load_assets()
    except FileNotFoundError as e:
        st.error(f"Missing file: {e.filename}. Run scripts 02-07 first (see header of 09_app.py).")
        st.stop()

    slots = current_slots()
    steps = steps_for(slots)
    n = len(steps)
    i = min(st.session_state.get("step", 0), n - 1)
    st.session_state["step"] = i
    name = steps[i]
    has_result = "result" in st.session_state
    p = profile(raw_train)

    # sidebar: clickable steps + running total
    with st.sidebar:
        st.markdown("**Your progress**")
        for j, s in enumerate(steps):
            mark = "👉" if j == i else ("✓" if j < i else "○")
            st.button(f"{mark} {MEAL_ICONS.get(s, '')} {s}".replace("  ", " "), key=f"nav_{j}", on_click=go, args=(j,),
                      use_container_width=True, disabled=(s == "Your plan" and not has_result))
        so_far = R.compute_intake(recall_from_answers(slots))["totals"]["kcal"]
        st.metric("Eaten so far (estimate)", f"{so_far:,.0f} kcal")

    if i == 0:
        ui.hero("Personalised Dietary Recommendation",
                "Malaysian guidelines + explainable AI. Your plan comes from your profile and what you ate in the last 24 hours.")
        ui.disclaimer(DISCLAIMER)
    st.progress((i + 1) / n, text=f"Step {i + 1} of {n} · {name}")

    if name == "About you":
        ok = step_about(raw_train)
        nav_buttons(i, n, next_ok=ok)
    elif name == "Eating pattern":
        step_pattern()
        nav_buttons(i, n)
    elif name in slots:
        step_meal(name, slots, p["habit"])
        nav_buttons(i, n)
    elif name == "Drinks & milk":
        step_drinks()
        nav_buttons(i, n, next_label="Review my day →")
    elif name == "Review":
        intake, ok = step_review(slots, raw_train, p)
        st.markdown('<div class="tip">⏳ <b>Your plan may take about 1 minute to load</b> (usually 30 seconds to 1½ minutes). '
                    'Your results appear first; the AI explanations (SHAP and LIME) at the bottom take the longest. '
                    'Thank you for your patience!</div>', unsafe_allow_html=True)
        st.write("")
        c = st.columns([1, 2, 3])
        c[0].button("← Back", on_click=go, args=(i - 1,), use_container_width=True)
        if c[1].button("✨ Get my recommendation", type="primary", disabled=not ok, use_container_width=True):
            with st.spinner("Working out your plan..."):
                make_recommendation(intake, raw_train, reg_models, p, slots)
            go(i + 1)
            st.rerun()
    else:  # Your plan
        res = st.session_state.get("result")
        if not res:
            st.info("Complete the steps and press **Get my recommendation** on the Review step.")
            return
        c = st.columns([1.3, 1.3, 3])
        c[0].button("✏️ Edit my answers", on_click=go, args=(0,), use_container_width=True)
        if c[1].button("🔄 Start over", use_container_width=True):
            for k in list(st.session_state):
                del st.session_state[k]
            st.rerun()
        show_results(res)


# ------------------------------------------------------------------ results
SHAP_FULL = "SHapley Additive exPlanations (SHAP)"
LIME_FULL = "Local Interpretable Model-agnostic Explanations (LIME)"


def show_results(res):
    t = res["intake"]["totals"]
    rni, model_rec = res["rni"], res["model_rec"]
    habit = res["habit"]
    prios = R.priorities(t, rni, res["my_label"])
    off = [p for p in prios if p["direction"] != "ok"]
    top = off[0] if off else None

    # ---------------------------------------------------------- A. what to change first
    ui.section("A", "What to change first",
               "We compared what you ate with the healthy range for you (Malaysian RNI 2017) and ranked the four intakes.")
    st.caption("Results reflect your answers the last time you pressed **Get my recommendation**.")
    for n in res["notes"]:
        st.warning(n)
    low = next((p for p in prios if p.get("note") == "very_low"), None)   # very low calories always come first
    if top and not low:
        word = R.NUTRIENT_WORD[top["key"]]
        unit = R.NUTRIENT_UNIT[top["key"]]
        stage = R.bmi_stage(res["my_label"])
        if top["direction"] == "add":
            head = f"Eat more {word}: at least {top['lo']:,.0f} {unit} a day"
        else:
            head = f"Eat less {word}: no more than {top['hi']:,.0f} {unit} a day"
        more = "more" if top["direction"] == "add" else "less"

        def _food(x):
            return R.food_equivalent(top["key"], x, habit) + ("" if top["key"] == "kcal" else f" {more}")
        reason = R.STAGE_KEY_WHY.get((stage, top["key"]),
                                     R.STAGE_WHY[stage].format(label=res["my_label"].lower()))
        st.markdown(
            f'<div class="prio"><div class="k">Your #1 change · {html_escape(res["my_label"])} BMI</div>'
            f'<div class="h">{html_escape(head)}</div>'
            f'<div style="margin-bottom:8px">You had <b>{top["intake"]:,.0f} {unit}</b>. Your healthy range is '
            f'{top["lo"]:,.0f} – {top["hi"]:,.0f} {unit}, with a target of about <b>{top["target"]:,.0f} {unit}</b> '
            f'({top["change"]:,.0f} {unit} {more} than now).</div>'
            + (f'<div class="food">Step 1 · into your range: {html_escape(_food(top["gap"]))}</div> '
               if top["gap"] < top["change"] * 0.8 else "")
            + f'<div class="food">{"Step 2 · " if top["gap"] < top["change"] * 0.8 else ""}to your target: '
              f'{html_escape(_food(top["change"]))}</div>'
            f'<div>{html_escape(reason)}</div></div>',
            unsafe_allow_html=True)
        well = R.strengths_sentence(prios)
        if well:
            st.markdown(f'<div class="banner ok" style="margin-top:12px">👏 {html_escape(well)}</div>', unsafe_allow_html=True)
    elif low:
        st.markdown(f'<div class="prio"><div class="k">Your result · {html_escape(res["my_label"])} BMI</div>'
                    f'<div class="h">Check your calories: {low["intake"]:,.0f} kcal is very low</div>'
                    f'<div>{html_escape(R.change_sentence(low))}</div></div>', unsafe_allow_html=True)
    else:
        head, body = R.praise(prios, res["my_label"])
        tips = "".join(f"<li>{html_escape(t)}</li>" for t in R.KEEP_UP_TIPS)
        st.markdown(f'<div class="prio"><div class="k">Your result · {html_escape(res["my_label"])} BMI</div>'
                    f'<div class="h">{html_escape(head)}</div><div>{html_escape(body)}</div>'
                    f'<div style="margin-top:12px"><b>To keep it up:</b><ul style="margin:6px 0 0 0">{tips}</ul></div></div>',
                    unsafe_allow_html=True)
        if not res.get("celebrated"):          # a small celebration, once per result
            st.balloons()
            res["celebrated"] = True
    st.write("")

    st.markdown("**All four intakes, in order of priority**")
    for rank, p in enumerate(prios, 1):
        word, unit = R.NUTRIENT_WORD[p["key"]], R.NUTRIENT_UNIT[p["key"]]
        ok = p["direction"] == "ok"
        status = R.status_text(p)
        c = st.columns([0.35, 1.6, 4])
        c[0].markdown(f'<span class="rank{" ok" if ok else ""}">{"✓" if ok else rank}</span>', unsafe_allow_html=True)
        c[1].markdown(f"**{word.capitalize()}**  \n<span class='muted'>{status}</span>", unsafe_allow_html=True)
        c[2].markdown(R.change_sentence(p, habit))

    # ---------------------------------------------------------- B. AI suggestion + safety check
    flags, overall = S.check_ai(model_rec, rni, t, res["user"]["Weight_kg"])
    ui.section("B", "What the AI model suggests, and is it safe?",
               "The trained AI model gives its own recommendation. Every number is checked against safety limits before it is shown.")
    banner = {"ok": "✅ The AI model's suggestion passed every safety check.",
              "caution": "⚠️ Parts of the AI model's suggestion need care. See the notes under each number.",
              "unsafe": "⛔ Part of the AI model's suggestion is not recommended for you. Do not follow the crossed-out number; "
                        "a safe value is shown instead."}[overall]
    st.markdown(f'<div class="banner {overall}">{banner}</div>', unsafe_allow_html=True)
    g = st.columns(4)
    for col, (key, lbl, _, unit) in zip(g, NUTRIENTS):
        f = flags[key]
        if f["level"] == "unsafe":
            val = (f'<div class="v strike">{model_rec[key]:,.0f} {unit}</div>'
                   f'<div class="v">{f["safe_value"]:,.0f} {unit}</div><div class="muted">safe value</div>')
        else:
            val = f'<div class="v">{model_rec[key]:,.0f} {unit}</div>'
        reasons = "".join(f"<div class='rs'>• {html_escape(x)}</div>" for x in f["reasons"]) or \
                  "<div class='rs muted'>Within safety limits.</div>"
        col.markdown(f'<div class="aibox {f["level"]}"><div class="muted">AI model · {lbl}</div>{val}'
                     f'<span class="safe {f["level"]}">{S.BADGE[f["level"]]}</span>{reasons}</div>', unsafe_allow_html=True)
    st.caption("Safety limits: at least 1,200 kcal (women) / 1,500 kcal (men); no more than 1,000 kcal a day below what you "
               "eat now; underweight users are never told to eat less; protein at least 0.83 g per kg body weight "
               "(FAO/WHO/UNU); carbohydrate at least 130 g; fat 15-35 % of energy; the four numbers must fit together.")

    # ---------------------------------------------------------- C. numbers side by side
    ui.section("C", "Your numbers side by side",
               "The recommended column is the advice. The AI model's estimate is shown only as a reference.")
    by_key = {p["key"]: p for p in prios}
    rows = [dict(key=key, label=lbl, unit=unit, intake=t[key], model=model_rec[key], rni=rni[key]["target"],
                 lo=rni[key]["lo"], hi=rni[key]["hi"], kind=by_key[key]["direction"], amount=by_key[key]["change"],
                 ai_level=flags[key]["level"], note=by_key[key].get("note", ""), goal=rni["_goal"])
            for key, lbl, _, unit in NUTRIENTS]
    ui.compare_table(rows, top_key=top["key"] if top else None)
    st.write("")
    st.pyplot(ch.compare_chart(rows), clear_figure=True)
    goal_txt = {"lose": "minus 500-750 kcal for gradual weight loss (MOH Malaysia), never below "
                        f"{rni['_floor']:,} kcal",
                "gain": "plus 300-500 kcal for gradual weight gain", "maintain": "±10 % to keep your weight steady"}[rni["_goal"]]
    st.caption(f"Energy: Schofield BMR ({rni['_bmr']:,.0f} kcal) × PAL {rni['_pal']} ({res['activity'].lower()}) = "
               f"{rni['_maintenance']:,.0f} kcal to keep your weight steady (RNI 2017), {goal_txt}. "
               "Carbohydrate 50-65 %, protein 10-20 %, fat 25-30 % of that energy. Error bars show each range.")
    if res["disease"] != "None":
        st.info(f"You listed **{res['disease']}**. Please discuss any dietary changes with your doctor or dietitian.")

    c = st.columns(2)
    with c[0]:
        st.markdown("**Where your calories came from**")
        st.pyplot(ch.breakdown_chart(res["intake"]["by_group"]), clear_figure=True)
    with c[1]:
        st.markdown("**Suggested calories for each meal**")
        aim = R.aim_kcal(rni, t["kcal"])
        split = R.meal_split(aim, res["slots"])
        st.dataframe(pd.DataFrame({"Meal": list(split), "Suggested kcal": [round(v) for v in split.values()],
                                   "You reported (kcal)": [round(res["intake"]["by_slot"].get(s, 0)) for s in split]}),
                     hide_index=True, use_container_width=True)
        st.caption(f"Based on {aim:,.0f} kcal a day"
                   + (" (what you eat now, since that is already below your weight-loss range)"
                      if aim != rni["kcal"]["target"] else " (your target)")
                   + ". Drinks and milk are counted for the whole day, not for a single meal.")

    # ---------------------------------------------------------- C. explanations
    ui.section("D", "How did the AI model reach its estimate?",
               "Two explainable-AI methods open up the AI model so you can see which of your answers it relied on.")
    st.markdown(
        '<div class="xai-head">'
        f'<div class="card"><span class="xai-tag">SHAP</span><br><b>{SHAP_FULL}</b><br>'
        "Based on game theory. It starts from the AI model's <b>average estimate for everyone</b> in the training data, "
        "then shares out the difference between that average and <b>your</b> estimate among your answers. "
        "The bars add up exactly to your estimate, and the result is the same every time.</div>"
        f'<div class="card"><span class="xai-tag">LIME</span><br><b>{LIME_FULL}</b><br>'
        "Makes thousands of small changes to your answers, watches how the AI model's estimate reacts, and fits a "
        "simple straight-line model <b>just around you</b>. It shows which answers matter <b>locally</b>. "
        "It is an approximation, so the numbers can shift slightly between runs.</div></div>",
        unsafe_allow_html=True)
    st.markdown(
        '<div class="card mauve"><b>How to read the graphs</b><br>'
        "• Each bar is <b>one of your own answers</b> (for example your age or what you ate).<br>"
        "• <b>Dark mauve bars pointing right</b> pushed the AI model's estimate <b>up</b>; "
        "<b>light mauve bars pointing left</b> pushed it <b>down</b>.<br>"
        "• <b>Longer bar = bigger effect.</b> The axis is in the nutrient's own unit (kcal or g).<br>"
        "• The graphs explain the <b>AI model's estimate</b> from section B, before any safety correction.</div>",
        unsafe_allow_html=True)

    user_items = tuple(sorted(res["user"].items()))
    expl = {}
    bar = st.progress(0.0, text="Preparing the explanations. This takes about 1 minute the first time; "
                                "thank you for your patience.")
    for j, (key, lbl, target, unit) in enumerate(NUTRIENTS):
        bar.progress(j / len(NUTRIENTS), text=f"Explaining the AI model's {lbl.lower()} estimate ({j + 1} of "
                                               f"{len(NUTRIENTS)})… about 1 minute in total, thank you for your patience.")
        expl[key] = explain_cached(target, user_items)
    bar.empty()
    tabs = st.tabs([f"{lbl}" for _, lbl, _, _ in NUTRIENTS])
    for tab, (key, lbl, target, unit) in zip(tabs, NUTRIENTS):
        with tab:
            cols, shap_vec, lime_vec, base = expl[key]
            s_names, s_vals = group_for_user(cols, shap_vec, res["user"])
            l_names, l_vals = group_for_user(cols, lime_vec, res["user"])
            g = st.columns(2)
            with g[0]:
                st.markdown(f"##### {SHAP_FULL}")
                st.pyplot(ch.contrib_chart(s_names, s_vals, f"SHAP: what moved the {lbl.lower()} estimate",
                                           xlabel=f"Effect on the AI estimate ({unit})"), clear_figure=True)
            with g[1]:
                st.markdown(f"##### {LIME_FULL}")
                st.pyplot(ch.contrib_chart(l_names, l_vals, f"LIME: what mattered locally for {lbl.lower()}",
                                           xlabel=f"Local weight ({unit})"), clear_figure=True)
            text = R.build_explanation(key, t[key], rni, model_rec[key], res["my_label"], habit,
                                       _ranked(s_names, s_vals), _ranked(l_names, l_vals), unit, shap_base=base,
                                       kcal_intake=t["kcal"])
            st.markdown(f'<div class="card mauve">{_md_to_html(text)}</div>', unsafe_allow_html=True)

    # ---------------------------------------------------------- D. bottom line
    ui.section("E", "Bottom line", f"Your single most important change for your current stage ({res['my_label'].lower()} BMI).")
    bl = R.bottom_line(prios, res["my_label"], habit)
    unsafe = [R.NUTRIENT_WORD[k] for k, f in flags.items() if f["level"] == "unsafe"]
    if unsafe:
        bl += ("\n\n**About the AI model:** its suggestion for " + " and ".join(unsafe) + " was not recommended for you, so it was "
               "replaced with a better value. Follow the guideline-based advice above.")
    st.markdown(f'<div class="card dark">{_md_to_html(bl)}</div>', unsafe_allow_html=True)

    with st.expander("How were these numbers calculated?"):
        st.markdown(
            "- **BMI**: weight ÷ height². Malaysia (CPG): <18.5 underweight, 18.5-22.9 normal, 23.0-27.4 overweight, ≥27.5 obese. "
            "WHO: 18.5-24.9 normal, 25.0-29.9 overweight, ≥30 obese.\n"
            "- **Energy target**: Schofield BMR (FAO/WHO/UNU) × PAL from RNI Malaysia 2017 (sedentary 1.4, moderate 1.6, active 1.8), "
            "= the energy needed to keep weight steady. Overweight or obese: 500-750 kcal less per day (MOH Malaysia weight-loss "
            "advice), never below 1,200 (women) / 1,500 (men). Underweight: 300-500 kcal more. Normal: ±10 %. "
            "When losing weight, eating below the calorie, carbohydrate or fat range is not counted as a problem, "
            "except calories under the safe minimum.\n"
            "- **Macronutrients**: carbohydrate 50-65 %, protein 10-20 %, fat 25-30 % of energy (RNI Malaysia 2017); "
            "targets use the mid-range (more protein when underweight).\n"
            "- **What to change first**: each intake's distance outside its healthy range, as a share of its target, "
            "weighted towards energy and protein when underweight and towards energy, fat and carbohydrate when overweight "
            "or obese. Intakes inside their range are not ranked.\n"
            "- **Your intake**: fist-sized portions converted with Malaysian food-exchange values. 1 portion = "
            f"{R.EX_PER_PORTION['rice']} rice exchanges (≈{R.per_portion('rice')['kcal']:.0f} kcal), "
            f"{R.EX_PER_PORTION['meat']} protein exchanges, {R.EX_PER_PORTION['veg']} vegetable exchanges, "
            f"{R.EX_PER_PORTION['fruit']} fruit exchange. Cooking method adds oil per portion (rice: santan 1½ tsp, fried 2 tsp; "
            "protein: deep-fried +1 tsp on top of the medium-fat exchange; vegetables: stir-fried 1 tsp, santan/curry 1½ tsp). "
            "Gravy per meal: less 1 tsp, normal 2 tsp, heavy 4 tsp of fat. Drinks use typical values per serving, with added "
            "sugar scaled for kurang manis (½) and kosong (none). Calories = 4×carbohydrate + 4×protein + 9×fat.\n"
            "- **AI model estimate**: the trained regression model, using your profile, activity level and the intake above.\n"
            "- **References**: the full list of guidelines and methods is on the **About Me** page.")
    st.write("")
    ui.disclaimer(DISCLAIMER)


def _ranked(names, vals):
    return sorted(zip(names, vals), key=lambda nv: -abs(nv[1]))


def html_escape(x):
    import html as _h
    return _h.escape(str(x))


def _fmt(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{round(float(v), 1):g}"


def group_for_user(cols, vec, user):
    """Merge one-hot columns (Gender_Male, Gender_Female...) into one bar per original question,
    labelled with the user's own answer, e.g. 'Gender: Female', 'Age (35 years)'.
    Summing one-hot contributions is the standard way to report SHAP for a categorical variable."""
    agg = {}
    for c_, v in zip(cols, vec):
        raw = next((r for prefix, r in RAW_PREFIX.items() if c_.startswith(prefix)), c_)
        agg[raw] = agg.get(raw, 0.0) + float(v)
    names, vals = [], []
    for raw, v in agg.items():
        if raw in RAW_PREFIX.values():
            names.append(f"{R.FRIENDLY_PREFIX[raw + '_'].capitalize()}: {user.get(raw, '?')}")
        elif raw in NUM_LABEL:
            lbl, unit = NUM_LABEL[raw]
            names.append(f"{lbl} ({_fmt(user[raw])}{' ' + unit if unit else ''})" if raw in user else lbl)
        else:
            names.append(R.friendly(raw).capitalize())
        vals.append(v)
    return names, vals


def _md_to_html(text):
    """Tiny markdown -> HTML for the explanation card (bold + paragraphs only)."""
    import html as _h, re
    out = []
    for para in text.split("\n\n"):
        p = _h.escape(para)
        p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
        out.append(f"<p style='margin:0 0 .6rem 0'>{p}</p>")
    return "".join(out)


# ------------------------------------------------------------------ navigation
pg = st.navigation([st.Page(planner, title="My Plan", icon="🥗", default=True),
                    st.Page(food_guide.render, title="Food Guide", icon="🍚", url_path="food-guide"),
                    st.Page(about.render, title="A Little About This Project", icon="👋", url_path="about")])
pg.run()
