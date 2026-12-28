
import math

INF = math.inf

# BMI
# (lower, upper_exclusive, label, short_label)
BMI_MY = [(0, 18.5, "Underweight", "Under"), (18.5, 23.0, "Normal weight", "Normal"),
          (23.0, 27.5, "Overweight", "Over"), (27.5, 35.0, "Obese class I", "Ob I"),
          (35.0, 40.0, "Obese class II", "Ob II"), (40.0, INF, "Obese class III", "Ob III")]
BMI_WHO = [(0, 18.5, "Underweight", "Under"), (18.5, 25.0, "Normal weight", "Normal"),
           (25.0, 30.0, "Overweight (pre-obese)", "Over"), (30.0, 35.0, "Obese class I", "Ob I"),
           (35.0, 40.0, "Obese class II", "Ob II"), (40.0, INF, "Obese class III", "Ob III")]


def calc_bmi(weight_kg, height_cm):
    return weight_kg / (height_cm / 100.0) ** 2


def band_range_text(lo, hi):
    if lo == 0:
        return f"< {hi:.1f}"
    if hi == INF:
        return f"≥ {lo:.1f}"
    return f"{lo:.1f} – {hi - 0.1:.1f}"


def bmi_band(bmi, bands):
    """-> (index, label, range text)"""
    for i, (lo, hi, label, _) in enumerate(bands):
        if lo <= bmi < hi:
            return i, label, band_range_text(lo, hi)
    return len(bands) - 1, bands[-1][2], band_range_text(bands[-1][0], bands[-1][1])


#  Activity (data column Exercise_Frequency = days/week 0-6)
ACTIVITY = {
    "Sedentary": dict(days="0–2", rep=1.0, pal=1.4, desc="Mostly sitting, little structured exercise"),
    "Moderate":  dict(days="3–4", rep=3.5, pal=1.6, desc="Exercise a few days a week"),
    "Active":    dict(days="5–6", rep=5.5, pal=1.8, desc="Exercise most days of the week"),
}



# RNI-based targets
def schofield_bmr(sex, age, weight_kg):
    """FAO/WHO/UNU (2004) / Schofield weight-based equations, kcal/day, adults."""
    male = str(sex).strip().lower().startswith("m")
    if age < 30:
        return (15.057 * weight_kg + 692.2) if male else (14.818 * weight_kg + 486.6)
    if age < 60:
        return (11.472 * weight_kg + 873.1) if male else (8.126 * weight_kg + 845.6)
    return (11.711 * weight_kg + 587.7) if male else (9.082 * weight_kg + 658.5)


# energy adjustment by Malaysian BMI band index (kcal/day)  -- common dietetic practice, editable
# Energy goal by Malaysian BMI band index. Energy in the RNI (2017) is a MAINTENANCE requirement (BMR x PAL, keeps body
# weight stable). For weight loss, MOH Malaysia advises cutting 500-750 kcal a day from that, without going below
# 1,200 kcal (women) / 1,500 kcal (men). For underweight, a modest surplus (+300 to +500 kcal) supports gradual gain.
GOAL = {0: "gain", 1: "maintain", 2: "lose", 3: "lose", 4: "lose", 5: "lose"}
DEFICIT = (500, 750)            # kcal/day below maintenance for weight loss (MOH Malaysia)
SURPLUS = (300, 500)            # kcal/day above maintenance for weight gain
ENERGY_FLOOR = {"male": 1500, "female": 1200}
WEIGHT_ADJUST = {0: +SURPLUS[0], 1: 0, 2: -DEFICIT[0], 3: -DEFICIT[0], 4: -DEFICIT[0], 5: -DEFICIT[0]}  # kept for reference

RNI_PCT = dict(carbs=(50, 65), protein=(10, 20), fat=(25, 30))
DEFAULT_SPLIT = dict(carbs=57.5, protein=15.0, fat=27.5)
UNDERWEIGHT_SPLIT = dict(carbs=52.5, protein=20.0, fat=27.5)
KCAL_PER_G = dict(carbs=4, protein=4, fat=9)
FAT_MIN_PCT = 20   # below 20 % of energy, fat is flagged even while losing weight (dietitian feedback: 20-35 % of energy)


def rni_targets(sex, age, weight_kg, activity, my_band_idx):
    pal = ACTIVITY[activity]["pal"]
    bmr = schofield_bmr(sex, age, weight_kg)
    maintenance = bmr * pal
    floor = ENERGY_FLOOR["male" if str(sex).lower().startswith("m") else "female"]
    goal = GOAL[my_band_idx]
    if goal == "lose":                      # a weight-loss range: 500-750 kcal below maintenance, never below the floor
        kcal = max(maintenance - DEFICIT[0], floor)
        lo, hi = max(maintenance - DEFICIT[1], floor), kcal
    elif goal == "gain":
        kcal = maintenance + SURPLUS[0]
        lo, hi = maintenance, maintenance + SURPLUS[1]
    else:
        kcal = maintenance
        lo, hi = kcal * 0.9, kcal * 1.1
    split = UNDERWEIGHT_SPLIT if my_band_idx == 0 else DEFAULT_SPLIT
    out = {"kcal": dict(target=kcal, lo=lo, hi=hi), "_bmr": bmr, "_pal": pal, "_maintenance": maintenance,
           "_split": split, "_goal": goal, "_floor": floor}
    for k in ("carbs", "protein", "fat"):
        g = lambda pct: kcal * pct / 100.0 / KCAL_PER_G[k]
        out[k] = dict(target=g(split[k]), lo=g(RNI_PCT[k][0]), hi=g(RNI_PCT[k][1]))
    return out


# Food exchanges (per 1 exchange: carb g, protein g, fat g)
EX = {
    "rice":      dict(c=23, p=2, f=0),    # rice / noodles / bread / starchy foods
    "veg":       dict(c=3,  p=1, f=0),
    "fruit":     dict(c=10, p=0, f=0),
    "meat_lean": dict(c=0,  p=8, f=1),    # steamed / boiled / grilled
    "meat_med":  dict(c=0,  p=8, f=6),    # fried / curry / santan
    "milk_whole": dict(c=12, p=8, f=10),
    "milk_low":   dict(c=12, p=8, f=5),
    "milk_skim":  dict(c=12, p=8, f=0),
    "fat":       dict(c=0,  p=0, f=5),    # 1 tsp oil
    "sugar":     dict(c=5,  p=0, f=0),    # 1 tsp sugar
}
# assumption: how many exchanges are in ONE fist-sized portion (~1 cup / 1 rice bowl)
EX_PER_PORTION = dict(rice=2, veg=2, fruit=1, meat=2, milk=1, snack_carb=1, snack_fried=1)
OIL_LEVELS = {"Little (steamed / boiled / grilled)": 3, "Moderate (some stir-fry)": 6, "A lot (fried, curry, santan)": 9}  # old whole-day question (no longer asked; kept for old saved answers)

# ---------------------------------------------------------------------- cooking method per food, and gravy
# Assumption (please confirm with your dietitians): extra fat added by the cooking method, in teaspoons of oil
# (1 tsp = 5 g fat = 45 kcal) PER FIST-SIZED PORTION of that food.
CARB_COOK = {"plain":  ("🍚 Plain: steamed, boiled or toasted", 0.0),
             "santan": ("🥥 Cooked in santan: nasi lemak, lemang", 1.5),
             "fried":  ("🍳 Fried: nasi goreng, mee goreng", 2.0)}
PROT_COOK = {"lean": ("🥗 Steamed, boiled or grilled", 0.0),        # uses the lean protein exchange
             "med":  ("🍛 Curry, santan or stir-fried", 0.0),       # uses the medium-fat protein exchange
             "deep": ("🍗 Deep-fried: ayam goreng, ikan goreng", 1.0)}   # medium-fat exchange + 1 tsp oil per portion
VEG_COOK = {"plain":   ("🥗 Raw, boiled or steamed: ulam, sup", 0.0),
            "stirfry": ("🥢 Stir-fried: sayur goreng, kangkung belacan", 1.0),
            "santan":  ("🥥 In santan or curry: masak lemak", 1.5)}
# Gravy poured over the meal (kuah): teaspoons of oil/santan fat and grams of carbohydrate per meal.
GRAVY = {"none":   ("None, or clear soup", 0.0, 0),
         "less":   ("Less gravy (kuah sikit)", 1.0, 2),
         "normal": ("Normal gravy", 2.0, 4),
         "heavy":  ("Heavy gravy (kuah banjir)", 4.0, 8)}
MILK_TYPES = {"Full cream": "milk_whole", "Low fat": "milk_low", "Skimmed / plant-based unsweetened": "milk_skim"}

# drinks
# Assumption: typical Malaysian values per serving. c = carbohydrate already in the drink (milk, malt, pearls, fruit),
# s = added sugar in g (scaled by the sweetness the user picks), p = protein g, f = fat g.
# Sugar-sweetened drinks are called "minuman manis" / sugar-sweetened beverages (SSBs).
SWEETNESS = {"Normal": 1.0, "Kurang manis (less sugar)": 0.5, "Kosong (no sugar)": 0.0}
KOPITIAM, CAFE, PACKAGED, ZERO = "Kopitiam & mamak", "Bubble tea & café", "Packaged & canned", "No sugar / plain"
DRINK_GROUPS = [KOPITIAM, CAFE, PACKAGED, ZERO]


def _d(group, emoji, c, s, p, f):
    return dict(group=group, emoji=emoji, c=c, s=s, p=p, f=f)


BEVERAGES = {
    "Teh tarik / Tea with condensed milk (1 glass)":      _d(KOPITIAM, "🫖", 4, 18, 3, 3),
    "Kopi / Coffee with condensed milk (1 cup)":          _d(KOPITIAM, "☕", 3, 15, 2, 2),
    "Teh C / Kopi C, evaporated milk + sugar (1 cup)":     _d(KOPITIAM, "☕", 3, 12, 2, 2),
    "Teh O / Kopi O, no milk (1 cup)":                     _d(KOPITIAM, "🍵", 0, 12, 0, 0),
    "Iced lemon tea / Teh O limau ais (1 glass)":          _d(KOPITIAM, "🍋", 1, 22, 0, 0),
    "Milo ais / Milo panas (1 glass)":                     _d(KOPITIAM, "🥤", 10, 20, 5, 4),
    "Limau ais / Lemon ais (1 glass)":                    _d(KOPITIAM, "🍋", 2, 22, 0, 0),
    "Air barli / barley (1 glass)":                        _d(KOPITIAM, "🌾", 10, 15, 1, 0),
    "Sirap ais / rose syrup (1 glass)":                    _d(KOPITIAM, "🌹", 0, 32, 0, 0),
    "Sirap bandung (1 glass)":                             _d(KOPITIAM, "🌸", 4, 28, 2, 2),
    "Air bunga / chrysanthemum tea (1 glass)":             _d(KOPITIAM, "🌼", 3, 22, 0, 0),
    "Air Luo Han Guo (1 glass)":                           _d(KOPITIAM, "🥤", 3, 22, 0, 0),
    "Soya bean milk (1 glass)":                            _d(KOPITIAM, "🥛", 3, 15, 7, 4),
    "Cincau / grass jelly drink (1 glass)":                _d(KOPITIAM, "🧋", 2, 22, 0, 0),
    "Fresh fruit juice, e.g. orange, watermelon (1 glass)": _d(KOPITIAM, "🍉", 20, 10, 1, 0),
    "Air tebu / sugarcane juice (1 glass)":                _d(KOPITIAM, "🎋", 40, 0, 0, 0),
    "Air kelapa / coconut water (1 glass)":                _d(KOPITIAM, "🥥", 9, 0, 1, 0),

    "Bubble tea, milk tea with pearls (regular cup)":      _d(CAFE, "🧋", 30, 30, 3, 8),
    "Brown sugar boba milk (regular cup)":                 _d(CAFE, "🧋", 35, 30, 8, 8),
    "Fruit tea / fruit bubble tea (regular cup)":          _d(CAFE, "🍹", 6, 30, 0, 0),
    "Latte / cappuccino, no syrup (regular cup)":          _d(CAFE, "☕", 12, 0, 8, 7),
    "Matcha latte (regular cup)":                          _d(CAFE, "🍵", 12, 20, 8, 7),
    "Flavoured latte / mocha / caramel (regular cup)":     _d(CAFE, "☕", 12, 20, 8, 8),
    "Frappé / blended iced coffee (regular cup)":          _d(CAFE, "🥤", 15, 40, 4, 10),
    "Hot or iced chocolate (regular cup)":                 _d(CAFE, "🍫", 8, 20, 5, 5),
    "Smoothie (regular cup)":                              _d(CAFE, "🥤", 35, 10, 3, 2),

    "Soft drink, regular (1 can, 330 ml)":                 _d(PACKAGED, "🥫", 0, 35, 0, 0),
    "Packaged lemon tea / ice tea (1 box, 250 ml)":        _d(PACKAGED, "🧃", 0, 25, 0, 0),
    "Packaged fruit juice drink (1 box, 250 ml)":          _d(PACKAGED, "🧃", 10, 15, 0, 0),
    "Isotonic / sports drink (1 bottle, 500 ml)":          _d(PACKAGED, "💧", 0, 30, 0, 0),
    "Energy drink (1 can)":                                _d(PACKAGED, "⚡", 0, 27, 0, 0),
    "Cultured milk drink, e.g. Yakult (1 bottle)":         _d(PACKAGED, "🍶", 2, 10, 1, 0),
    "Flavoured milk, chocolate / strawberry (1 box)":      _d(PACKAGED, "🥛", 10, 12, 6, 6),
    "3-in-1 coffee / Milo sachet (1 cup)":                 _d(PACKAGED, "🥤", 4, 20, 2, 3),

    "Plain water":                                         _d(ZERO, "💧", 0, 0, 0, 0),
    "Teh O / Kopi O kosong (no sugar)":                    _d(ZERO, "🍵", 0, 0, 0, 0),
    "Chinese / green tea, unsweetened":                    _d(ZERO, "🍵", 0, 0, 0, 0),
    "Black coffee / Americano, no sugar":                  _d(ZERO, "☕", 0, 0, 0, 0),
    "Diet / zero-sugar soft drink (1 can)":                _d(ZERO, "🥫", 0, 0, 0, 0),
    "Sparkling / mineral water":                           _d(ZERO, "🫧", 0, 0, 0, 0),
}


def adjustable(name):
    """Kopitiam / café drinks can be ordered kurang manis or kosong; packaged drinks come as they are."""
    b = BEVERAGES[name]
    return b["s"] > 0 and b["group"] in (KOPITIAM, CAFE)


def drink_macros(name, sweetness="Normal"):
    """-> (carb g, protein g, fat g) for ONE serving at the chosen sweetness."""
    b = BEVERAGES[name]
    mult = SWEETNESS.get(sweetness, 1.0) if adjustable(name) else 1.0
    return b["c"] + b["s"] * mult, b["p"], b["f"]


def kcal_of(c, p, f):
    return 4 * c + 4 * p + 9 * f


def per_portion(group):
    """Nutrients in ONE fist-sized portion of a group (used by the Food Guide page)."""
    key = {"rice": "rice", "veg": "veg", "fruit": "fruit", "meat_lean": "meat", "meat_med": "meat",
           "milk_whole": "milk", "milk_low": "milk", "milk_skim": "milk"}.get(group)
    n = EX_PER_PORTION[key]
    e = EX[group]
    c, p, f = e["c"] * n, e["p"] * n, e["f"] * n
    return dict(c=c, p=p, f=f, kcal=kcal_of(c, p, f), exchanges=n)


MEAL_FIELDS = ("rice", "protein", "veg", "fruit")


def compute_intake(recall):
    """
    recall = {
      "meals":  {"Breakfast": {"rice": 1, "carb_cook": "plain", "protein": 1, "style": "lean"|"med"|"deep",
                                "veg": 0, "veg_cook": "plain", "fruit": 0, "gravy": "none"}, ...},  # portions
      "snacks": {"carb": 1, "fried": 0, "fruit": 1} or None,
      "milk":   {"glasses": 1, "type": "milk_low"},
      "drinks": {"Teh tarik / teh susu (1 glass)": 2, ...},
      "oil_tsp": 6,
    }
    -> dict(totals={kcal, protein, carbs, fat}, by_group={...kcal}, by_slot={...kcal})
    """
    by_group, by_slot = {}, {}
    tot = dict(c=0.0, p=0.0, f=0.0)

    def add(group, slot, c, p, f):
        tot["c"] += c; tot["p"] += p; tot["f"] += f
        k = kcal_of(c, p, f)
        by_group[group] = by_group.get(group, 0) + k
        if slot:
            by_slot[slot] = by_slot.get(slot, 0) + k

    def take(group_name, slot, ex_key, n_exchanges):
        e = EX[ex_key]
        add(group_name, slot, e["c"] * n_exchanges, e["p"] * n_exchanges, e["f"] * n_exchanges)

    for slot, m in recall.get("meals", {}).items():
        rice, prot, veg = m.get("rice", 0), m.get("protein", 0), m.get("veg", 0)
        style = m.get("style", "lean")
        take("Rice & starches", slot, "rice", rice * EX_PER_PORTION["rice"])
        take("Protein foods", slot, "meat_lean" if style == "lean" else "meat_med", prot * EX_PER_PORTION["meat"])
        take("Vegetables", slot, "veg", veg * EX_PER_PORTION["veg"])
        take("Fruit", slot, "fruit", m.get("fruit", 0) * EX_PER_PORTION["fruit"])
        # oil / santan added by how each food was cooked (1 fat exchange = 1 tsp)
        tsp = (rice * CARB_COOK.get(m.get("carb_cook", "plain"), CARB_COOK["plain"])[1]
               + prot * PROT_COOK.get(style, PROT_COOK["lean"])[1]
               + veg * VEG_COOK.get(m.get("veg_cook", "plain"), VEG_COOK["plain"])[1])
        take("Cooking oil & santan", slot, "fat", tsp)
        _, g_tsp, g_carb = GRAVY.get(m.get("gravy", "none"), GRAVY["none"])
        if g_tsp or g_carb:
            add("Gravy (kuah)", slot, g_carb, 0, g_tsp * EX["fat"]["f"])

    sn = recall.get("snacks") or {}
    if "carb" in sn or "fried" in sn or "fruit" in sn:
        sn = {"Snacks": sn}
    for slot, s in sn.items():
        take("Snacks", slot, "rice", s.get("carb", 0) * EX_PER_PORTION["snack_carb"])
        n = s.get("fried", 0) * EX_PER_PORTION["snack_fried"]
        take("Snacks", slot, "rice", n)
        take("Snacks", slot, "fat", 2 * n)                  # fried snack = 1 starch + 2 fat exchanges
        take("Fruit", slot, "fruit", s.get("fruit", 0) * EX_PER_PORTION["fruit"])

    ml = recall.get("milk") or {}
    if ml.get("glasses", 0):
        take("Milk", None, ml.get("type", "milk_low"), ml["glasses"] * EX_PER_PORTION["milk"])

    drinks = recall.get("drinks") or []
    if isinstance(drinks, dict):
        drinks = [dict(name=n, sweet="Normal", n=v) for n, v in drinks.items()]
    for dr in drinks:
        if dr.get("n") and dr["name"] in BEVERAGES:
            c, p, f = drink_macros(dr["name"], dr.get("sweet", "Normal"))
            add("Drinks", None, c * dr["n"], p * dr["n"], f * dr["n"])

    if recall.get("oil_tsp"):
        take("Cooking oil & santan", None, "fat", recall["oil_tsp"])

    totals = dict(kcal=kcal_of(tot["c"], tot["p"], tot["f"]), protein=tot["p"], carbs=tot["c"], fat=tot["f"])
    return dict(totals=totals, by_group=by_group, by_slot=by_slot)


MEAL_WEIGHTS = {"Breakfast": 25, "Morning snack": 5, "Lunch": 30, "Afternoon snack": 5, "Dinner": 30,
                "Supper": 5, "Snacks": 10}

# Eating occasions in the order they happen in a day. The 24-hour recall (app section 3) only shows the
# occasions the user picked in section 2, in this order.
SNACK_SLOTS = ["Morning snack", "Afternoon snack"]           # minum pagi / minum petang
DAY_ORDER = ["Breakfast", "Morning snack", "Lunch", "Afternoon snack", "Dinner", "Supper"]


def order_slots(main_meals, snack_times=(), supper=False):
    """Main meals + chosen snack times + supper, sorted into the order they happen in the day."""
    chosen = set(main_meals) | set(snack_times) | ({"Supper"} if supper else set())
    return [s for s in DAY_ORDER if s in chosen]


def meal_split(kcal_target, slots):
    """Spread the daily energy target over the meals the user actually eats."""
    w = {s: MEAL_WEIGHTS[s] for s in slots}
    tot = sum(w.values())
    return {s: kcal_target * v / tot for s, v in w.items()}


# Explanations (rule based, plain language)
FRIENDLY = {"Age": "age", "Height_cm": "height", "Weight_kg": "weight", "BMI": "BMI",
            "Exercise_Frequency": "physical activity level", "Caloric_Intake": "your calorie intake",
            "Protein_Intake": "your protein intake", "Carbohydrate_Intake": "your carbohydrate intake",
            "Fat_Intake": "your fat intake"}
FRIENDLY_PREFIX = {"Gender_": "gender", "Chronic_Disease_": "chronic disease", "Allergies_": "allergy",
                   "Dietary_Habits_": "dietary habit"}


def friendly(col):
    if col in FRIENDLY:
        return FRIENDLY[col]
    for p, name in FRIENDLY_PREFIX.items():
        if col.startswith(p):
            return name
    return col.replace("_", " ").lower()


def top_factors(cols, vec, k=3):
    """Top-k features by |contribution| with friendly names, merging one-hot columns of the same variable."""
    agg = {}
    for c, v in zip(cols, vec):
        n = friendly(c)
        agg[n] = agg.get(n, 0.0) + float(v)
    order = sorted(agg.items(), key=lambda kv: -abs(kv[1]))[:k]
    return [(n, v) for n, v in order]


def _state(intake, lo, hi):
    return "below" if intake < lo else "above" if intake > hi else "within"


def assess(key, intake, rni, kcal_intake=None):
    """Where one intake stands AND what to do about it, respecting the weight goal:
    - losing weight: being below the calorie / carbohydrate / fat range is NOT a reason to eat more
      (only very low calories, under the safe floor, is flagged);
      but if calories are under the safe floor, carbohydrate and fat are NOT called fine (note 'low_check'),
      and fat under FAT_MIN_PCT % of the energy target is always flagged (note 'fat_low');
    - gaining weight: being above the calorie / protein range is fine.
    kcal_intake: the user's calorie intake, needed for the 'low_check' note (optional)."""
    r, goal = rni[key], rni.get("_goal", "maintain")
    st_ = _state(intake, r["lo"], r["hi"])
    gap = r["lo"] - intake if st_ == "below" else intake - r["hi"] if st_ == "above" else 0.0
    direction = {"below": "add", "above": "reduce"}.get(st_, "ok")
    note = ""
    if goal == "lose" and st_ == "below" and key in ("kcal", "carbs", "fat"):
        direction, gap = "ok", 0.0
        note = "very_low" if key == "kcal" and intake < rni["_floor"] else "low_ok"
        if note == "low_ok" and kcal_intake is not None and kcal_intake < rni["_floor"]:
            note = "low_check"          # calories are already under the safe minimum: don't say "keep to this amount"
        if key == "fat":
            fat_min = rni["kcal"]["target"] * FAT_MIN_PCT / 100.0 / KCAL_PER_G["fat"]
            if intake < fat_min:        # very low fat: needed for hormones and fat-soluble vitamins
                gap = fat_min - intake
                return dict(key=key, state=st_, intake=intake, target=fat_min, lo=fat_min, hi=r["hi"], gap=gap,
                            change=gap, direction="add", note="fat_low")
    if goal == "gain" and st_ == "above" and key in ("kcal", "protein"):
        direction, gap, note = "ok", 0.0, "high_ok"
    change = abs(r["target"] - intake) if direction != "ok" else 0.0
    return dict(key=key, state=st_, intake=intake, target=r["target"], lo=r["lo"], hi=r["hi"], gap=gap,
                change=change, direction=direction, note=note)


ADVICE = {
    "kcal": {
        "below": {"Underweight": "Add energy-dense, nutritious foods: an extra fist-sized portion of rice or wholemeal bread, a glass of milk, a handful of nuts.",
                  "_": "Your energy intake looks low for your size and activity. Add a small extra portion at meals or a healthy snack."},
        "above": {"Overweight": "Trim energy gradually: cut sweet drinks first, then fried foods and oversized rice portions.",
                  "_": "Trim energy gradually: choose water or unsweetened drinks, steam / grill instead of deep-frying, and keep rice to the portions suggested."},
        "within": {"_": "Your energy intake is in line with the Malaysian RNI-based range for you. Keep your portions steady."},
    },
    "protein": {
        "below": {"_": "Add protein: one more fist-sized portion of {protein_examples} at a meal."},
        "above": {"_": "Your protein is higher than needed. Keep protein portions to about one fist-sized serving per meal and fill the rest of the plate with vegetables and wholegrains."},
        "within": {"_": "Your protein intake is within the RNI range. Keep including a protein food at each meal."},
    },
    "carbs": {
        "below": {"_": "Add wholegrain carbohydrates (brown rice, wholemeal bread, oats, sweet potato) in fist-sized portions."},
        "above": {"_": "Cut back on refined carbohydrates and sweet drinks: reduce rice to about one fist-sized bowl per meal and swap sugary drinks for water or unsweetened tea."},
        "within": {"_": "Your carbohydrate intake is within the RNI range. Prefer wholegrains and keep sweet drinks low."},
    },
    "fat": {
        "below": {"_": "Add healthy fats in small amounts: a handful of nuts, fish such as mackerel or sardine, or a few slices of avocado."},
        "above": {"_": "Reduce fat: choose steaming, boiling or grilling over deep-frying, go easy on santan and cooking oil, and limit fried snacks."},
        "within": {"_": "Your fat intake is within the RNI range. Keep using little oil and favour unsaturated fats."},
    },
}
PROTEIN_EXAMPLES = {"Regular": "fish, chicken, egg, tofu or tempeh",
                    "Vegetarian": "egg, tofu, tempeh or legumes (dhal, chickpeas, beans)"}


# which intake to change first
NUTRIENT_WORD = {"kcal": "calories", "protein": "protein", "carbs": "carbohydrate", "fat": "fat"}
NUTRIENT_UNIT = {"kcal": "kcal", "protein": "g", "carbs": "g", "fat": "g"}
NUTRIENT_ADJ = {"kcal": "calorie", "protein": "protein", "carbs": "carbohydrate", "fat": "fat"}   # "the calorie estimate"


def _is(key):
    return "are" if key == "kcal" else "is"


def _how_much(key):
    return "how many calories" if key == "kcal" else f"how much {NUTRIENT_WORD[key]}"


# why a nutrient matters at a given BMI stage (shown next to the #1 change)
STAGE_KEY_WHY = {
    ("over", "protein"): "While losing weight, enough protein keeps you full for longer and protects your muscle.",
    ("over", "kcal"): "Eating a little less energy than you use is what leads to gradual weight loss.",
    ("over", "fat"): "Fat is the most energy-dense nutrient, so cutting it lowers calories fastest.",
    ("over", "carbs"): "Cutting refined carbohydrate and sweet drinks lowers calories without losing much nutrition.",
    ("under", "kcal"): "Eating a little more energy than you use is what leads to gradual, healthy weight gain.",
    ("under", "protein"): "Protein helps any weight you gain to be muscle rather than only fat.",
}


def bmi_stage(bmi_label_my):
    if bmi_label_my == "Underweight":
        return "under"
    if bmi_label_my.startswith("Overweight") or bmi_label_my.startswith("Obese"):
        return "over"
    return "normal"


# extra weight on the nutrients that matter most at each BMI stage (common dietetic priorities, editable)
STAGE_WEIGHT = {"under": {"kcal": 1.5, "protein": 1.3}, "over": {"kcal": 1.5, "fat": 1.2, "carbs": 1.2}, "normal": {}}
STAGE_WHY = {
    "under": "Your BMI is in the underweight range, so getting enough energy and protein to gain weight gradually matters most.",
    "normal": "Your BMI is in the healthy range, so the goal is simply to keep each nutrient inside its healthy range.",
    "over": "Your BMI is in the {label} range, so bringing energy down gradually, mainly by cutting fat and refined "
            "carbohydrate, matters most.",
}


_FRAC = {0.0: "", 0.25: "¼", 0.5: "½", 0.75: "¾"}


def _amount(x, step):
    """Round to the nearest step and write it nicely: 0.5 -> '½', 1.25 -> '1¼', 2 -> '2'."""
    r = math.floor(x / step + 0.5) * step      # round halves up (Python round() would round 2.25 to 2)
    whole = int(r)
    frac = round(r - whole, 2)
    return r, (str(whole) if whole else "") + _FRAC.get(frac, "")


# Everyday units, smallest first: (use while amount <= limit, grams-or-kcal per unit, singular, plural, rounding step)
# Values follow the Malaysian food-exchange list used elsewhere in this file: 1 egg ≈ 1 protein exchange (7 g protein),
# 1 fist-sized portion of protein food ≈ 16 g protein, 1 bowl of rice ≈ 46 g carbohydrate / ≈ 200 kcal,
# 1 teaspoon of oil = 5 g fat, 1 piece of kuih ≈ 100 kcal.
EVERYDAY = {
    "protein": [(12, 7, "egg", "eggs", 0.5),
                (math.inf, 16, "fist-sized portion of chicken, fish, egg or tofu",
                 "fist-sized portions of chicken, fish, egg or tofu", 0.5)],
    "protein_veg": [(12, 7, "egg", "eggs", 0.5),
                    (math.inf, 16, "fist-sized portion of egg, tofu, tempeh or dhal",
                     "fist-sized portions of egg, tofu, tempeh or dhal", 0.5)],
    "carbs": [(math.inf, 46, "bowl of rice", "bowls of rice", 0.25)],
    "fat": [(math.inf, 5, "teaspoon of oil or santan", "teaspoons of oil or santan", 0.5)],
    "kcal": [(150, 100, "piece of kuih", "pieces of kuih", 0.5),
             (math.inf, 200, "bowl of rice", "bowls of rice", 0.5)],
}
TINY = {"protein": "a few bites of chicken, fish or tofu", "protein_veg": "a few bites of tofu, tempeh or egg",
        "carbs": "a spoonful or two of rice", "fat": "less than a teaspoon of oil", "kcal": "a small bite of food"}


def food_equivalent(key, amount, habit="Regular"):
    """Turn grams / kcal into something easy to picture, e.g. 6 g protein -> 'about 1 egg',
    36 g protein -> 'about 2½ fist-sized portions of chicken, fish, egg or tofu', 60 g carbohydrate -> 'about 1¼ bowls of rice'."""
    k = "protein_veg" if key == "protein" and habit == "Vegetarian" else key
    for limit, per, one, many, step in EVERYDAY[k]:
        if amount <= limit:
            break
    r, txt = _amount(amount / per, step)
    if r == 0:
        return TINY[k]
    unit = one if r <= 1 else many
    return f"about the energy in {txt} {unit}" if key == "kcal" else f"about {txt} {unit}"


def priorities(totals, rni, bmi_label_my):
    """Rank the four intakes: furthest outside its range (relative to target) comes first, with extra weight on
    what matters for the user's BMI stage. Intakes that need no change score 0."""
    w = STAGE_WEIGHT[bmi_stage(bmi_label_my)]
    out = []
    for k in ("kcal", "protein", "carbs", "fat"):
        a = assess(k, totals[k], rni, kcal_intake=totals["kcal"])
        a["score"] = a["gap"] / a["target"] * w.get(k, 1.0)
        out.append(a)
    return sorted(out, key=lambda d: -d["score"])


def change_sentence(p, habit="Regular"):
    """Plain sentence that always names the nutrient, e.g.
    'Eat at least 6 g more protein a day to reach your healthy range; about 36 g more brings you to your target (...).'"""
    word, key = NUTRIENT_WORD[p["key"]], p["key"]
    if p.get("note") == "very_low":
        return (f"Your recorded calories ({p['intake']:,.0f} kcal) are below the safe minimum for weight loss. Don't cut "
                "further. A 24-hour recall often misses snacks, drinks and cooking oil, so check nothing was left out. "
                "If your recall is correct, eating this little is not recommended: please speak to a dietitian or doctor.")
    if p.get("note") == "low_check":
        return (f"Your {word} {_is(key)} below the weight-loss range. Because your calories are also below the safe "
                "minimum, don't cut it any further. Check your recall first.")
    if p.get("note") == "fat_low":
        return (f"Your fat ({p['intake']:,.0f} g) is very low, under {FAT_MIN_PCT} % of your energy target. Some fat is "
                "needed for hormones and to absorb vitamins A, D, E and K, even while losing weight. Add about "
                f"{p['gap']:,.0f} g a day ({food_equivalent('fat', p['gap'], habit)} more), ideally from fish, nuts "
                "or a little cooking oil.")
    if p.get("note") == "low_ok":
        return (f"Your {word} {_is(key)} already below the weight-loss range, so there is no need to eat more. "
                "Keep to about this amount.")
    if p.get("note") == "high_ok":
        return f"Your {word} {_is(key)} above the weight-gain target, which is fine while you are underweight."
    if p["direction"] == "ok":
        return f"Keep your {word} about where it is."
    unit = NUTRIENT_UNIT[key]
    more = "more" if p["direction"] == "add" else "less"
    noun = "" if key == "kcal" else f" {word}"

    def food(x):
        return food_equivalent(key, x, habit) + ("" if key == "kcal" else f" {more}")

    if p["gap"] < p["change"] * 0.8:            # only a little outside the range: give both steps
        return (f"Eat at least {p['gap']:,.0f} {unit} {more}{noun} a day ({food(p['gap'])}) to get into your healthy "
                f"range. About {p['change']:,.0f} {unit} {more} ({food(p['change'])}) brings you to your target.")
    return f"Eat about {p['change']:,.0f} {unit} {more}{noun} a day ({food(p['change'])})."


def status_text(p):
    """Short status under each nutrient name in section A."""
    unit = NUTRIENT_UNIT[p["key"]]
    return {"very_low": "below the safe minimum",
            "low_check": "below range (check your recall)",
            "fat_low": "very low (add some healthy fat)",
            "low_ok": "below range (fine while losing weight)",
            "high_ok": "above range (fine while gaining weight)"}.get(
        p.get("note"), "within range ✓" if p["direction"] == "ok" else f"{p['state']} range by {p['gap']:,.0f} {unit}")


def aim_kcal(rni, intake_kcal):
    """The daily calories to actually plan meals around: the target, except when someone losing weight already eats
    less than the range (then keep what they eat, but never below the safe minimum)."""
    if rni["_goal"] == "lose" and intake_kcal < rni["kcal"]["lo"]:
        return max(intake_kcal, rni["_floor"])
    return rni["kcal"]["target"]


def _sign(v, unit):
    return f"{'+' if v > 0 else '−'}{abs(v):,.0f} {unit}".strip()


def build_explanation(key, intake, rni, model_rec, bmi_label_my, habit, shap_top, lime_top, unit, shap_base=None,
                      kcal_intake=None):
    """
    Plain-language explanation for ONE nutrient. Every sentence names the nutrient.
    shap_top / lime_top: [(label, value), ...] sorted by importance, labels like 'Your calorie intake (1,288 kcal)'.
    The advice comes from RNI / BMI rules; the SHAP & LIME text only reports what the AI model used.
    """
    word = NUTRIENT_WORD[key]
    r = rni[key]
    p = assess(key, intake, rni, kcal_intake=kcal_intake)
    st_ = p["state"]
    raw_gap = r["lo"] - intake if st_ == "below" else intake - r["hi"] if st_ == "above" else 0.0
    gap_txt = (f" by about **{raw_gap:,.0f} {unit}**" if st_ != "within" else "")
    parts = [f"**1. Your {word}.** You had about **{intake:,.0f} {unit}** of {word}. The healthy range for you is "
             f"**{r['lo']:,.0f} – {r['hi']:,.0f} {unit}** (target about {r['target']:,.0f} {unit}). "
             f"You are **{st_}** this range{gap_txt}."]

    advice_map = ADVICE[key][st_]
    advice = advice_map.get(bmi_label_my, advice_map["_"]).format(
        protein_examples=PROTEIN_EXAMPLES.get(habit, PROTEIN_EXAMPLES["Regular"]))
    if p["note"]:
        advice = change_sentence(p, habit)
    elif st_ != "within":
        advice = change_sentence(p, habit) + " " + advice
    parts.append(f"**2. What to do about your {word}.** {advice}")

    stage = bmi_stage(bmi_label_my)
    if stage == "under" and key in ("kcal", "protein"):
        parts.append(f"Because your BMI is in the underweight range (Malaysian classification), the {word} target is set a "
                     "little higher so you can gain weight gradually.")
    elif stage == "over" and key == "kcal":
        parts.append(f"Because your BMI is in the **{bmi_label_my.lower()}** range (Malaysian classification), your calorie "
                     f"range is 500-750 kcal below what you need to keep your weight steady (about "
                     f"{rni['_maintenance']:,.0f} kcal), following MOH Malaysia weight-loss advice.")

    if shap_top:
        (s1, v1), rest = shap_top[0], shap_top[1:3]
        base = (f"The AI model starts from the average {NUTRIENT_ADJ[key]} estimate for everyone in its training data "
                f"(about {shap_base:,.0f} {unit}). " if shap_base is not None else "")
        others = (" Next came " + " and ".join(f"{n} ({_sign(v, unit)})" for n, v in rest) + ".") if rest else ""
        parts.append(f"**3. What the SHAP graph shows.** {base}Your answers then move it to its estimate of "
                     f"**{model_rec:,.0f} {unit}**. The answer that moved it most was **{s1}**, which "
                     f"{'raised' if v1 > 0 else 'lowered'} the estimate by about {abs(v1):,.0f} {unit}.{others}")
    if lime_top:
        l1, lv1 = lime_top[0]
        same = shap_top and lime_top[0][0] == shap_top[0][0]
        parts.append(f"**4. What the LIME graph shows.** LIME tried many small changes to your answers and watched how the "
                     f"{NUTRIENT_ADJ[key]} estimate reacted. It also found **{l1}** mattered most "
                     f"({'pushing the estimate up' if lv1 > 0 else 'pushing the estimate down'}), so both methods agree."
                     if same else
                     f"**4. What the LIME graph shows.** LIME tried many small changes to your answers and watched how the "
                     f"{NUTRIENT_ADJ[key]} estimate reacted. It ranked **{l1}** first, while SHAP ranked {shap_top[0][0]} first. "
                     "The two can differ because LIME only looks at answers close to yours, while SHAP shares out the "
                     "whole estimate.")
    own = {"kcal": "Your calorie intake", "protein": "Your protein intake", "carbs": "Your carbohydrate intake",
           "fat": "Your fat intake"}[key]
    link = (f"The AI model leans mostly on {_how_much(key)} you already eat, so it tends to follow your current habits. "
            if shap_top and shap_top[0][0].startswith(own) else "")
    parts.append(f"**5. How this connects to your recommendation.** {link}The graphs explain the AI model's {NUTRIENT_ADJ[key]} estimate, "
                 "which is shown for reference. Your recommended target comes from the Malaysian RNI, which uses your age, "
                 "sex, weight, BMI and activity level directly.")
    return "\n\n".join(parts)


# encouragement
STAGE_KEEP_UP = {
    "over": "Eating like this day after day supports gradual, steady weight loss.",
    "under": "Eating like this day after day supports gradual, healthy weight gain.",
    "normal": "Eating like this day after day helps you keep a healthy weight.",
}
KEEP_UP_TIPS = [
    "Keep sweet drinks kurang manis or kosong, and choose plain water most of the time.",
    "Fill about half your plate with vegetables at lunch and dinner.",
    "Choose steamed, boiled or grilled dishes more often than fried ones, and go easy on the kuah.",
    "Check again in a few weeks, or after any change in your weight or activity.",
]


def _join(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def strengths(prios):
    """Nutrients the user is already doing well on (inside the range, or fine for their goal)."""
    return [NUTRIENT_WORD[p["key"]] for p in prios if p["direction"] == "ok" and p.get("note") not in ("very_low", "low_check")]


def strengths_sentence(prios):
    good = strengths(prios)
    if not good or len(good) == 4:
        return ""
    return f"Well done: your {_join(good)} {'are' if len(good) > 1 or good[0] == 'calories' else 'is'} already on track. Keep that up."


def praise(prios, bmi_label_my):
    """Encouraging message when no intake needs changing. -> (headline, body markdown) or None."""
    if any(p["direction"] != "ok" or p.get("note") == "very_low" for p in prios):
        return None
    stage = bmi_stage(bmi_label_my)
    low = [NUTRIENT_WORD[p["key"]] for p in prios if p.get("note") == "low_ok"]
    if not low:
        head = "You're right on track! 🎉"
        body = (f"All four (calories, protein, carbohydrate and fat) are within your healthy ranges. "
                f"{STAGE_KEEP_UP[stage]} Keep up the good work!")
    else:
        inside = [NUTRIENT_WORD[p["key"]] for p in prios if p.get("note") != "low_ok"]
        head = "You're on track for your weight goal! 🎉"
        body = (f"Your {_join(low)} {'are' if len(low) > 1 or low[0] == 'calories' else 'is'} a little under the "
                "weight-loss range, which is fine while losing weight"
                + (f", and your {_join(inside)} {'are' if len(inside) > 1 or inside[0] == 'calories' else 'is'} "
                   "within range" if inside else "")
                + f". {STAGE_KEEP_UP[stage]} Keep it up, just don't drop below your safe minimum calories.")
    return head, body


def bottom_line(prios, bmi_label_my, habit="Regular"):
    """Final, single take-away: the ONE intake to adjust first for the user's current BMI stage."""
    stage = bmi_stage(bmi_label_my)
    why = STAGE_WHY[stage].format(label=bmi_label_my.lower())
    off = [p for p in prios if p["direction"] != "ok"]
    low = next((p for p in prios if p.get("note") == "very_low"), None)
    if low:                                          # very low calories always come first
        txt = "**Check your calories first.** " + change_sentence(low)
        if off:
            txt += ("\n\n**After that:** once your recall is confirmed, look at your "
                    + ", then ".join(NUTRIENT_WORD[q["key"]] for q in off) + ".")
        return txt
    if not off:
        head, body = praise(prios, bmi_label_my)
        return (f"**{head}** {body}\n\n**To keep it up:** " + " ".join(KEEP_UP_TIPS))
    p = off[0]
    word, unit = NUTRIENT_WORD[p["key"]], NUTRIENT_UNIT[p["key"]]
    rel = p["gap"] / p["target"] * 100
    well = strengths_sentence(prios)
    txt = (f"**The one intake to adjust first is your {word}.** You had about {p['intake']:,.0f} {unit}, but the healthy "
           f"range for you is {p['lo']:,.0f} – {p['hi']:,.0f} {unit}. {change_sentence(p, habit)}\n\n"
           f"**Why this one first?** It is the furthest outside its healthy range ({p['gap']:,.0f} {unit}, about {rel:.0f} % "
           f"of your target). {STAGE_KEY_WHY.get((stage, p['key']), why)}")
    if len(off) > 1:
        nxt = ", then ".join(NUTRIENT_WORD[q["key"]] for q in off[1:])
        txt += f"\n\n**After that:** once your {word} is on track, work on {nxt}. Changing one thing at a time is easier to keep up."
    if low:
        txt += "\n\n**Also:** " + change_sentence(low)
    if well:
        txt += f"\n\n**What you're doing well:** {well}"
    return txt


def change_text(intake, target, lo=None, hi=None, tol_frac=0.05):
    """-> (kind, amount). kind in {'add','reduce','ok'}. Uses [lo,hi] when given, otherwise +/- tol_frac of target."""
    if lo is None:
        lo, hi = target * (1 - tol_frac), target * (1 + tol_frac)
    if intake < lo:
        return "add", target - intake
    if intake > hi:
        return "reduce", intake - target
    return "ok", 0.0
