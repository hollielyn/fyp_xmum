"""safety.py -- safety check on the AI model's recommendations (used by the app 09 and the audit script 10).

The AI is allowed to recommend less than the RNI-based target. It is only flagged when its answer becomes
unhealthy or unsafe. An unsafe value is corrected as little as possible: it is moved just up (or down) to the limit
it broke, so the corrected value is still the AI's suggestion, made safe. Each nutrient gets a level: "ok", "caution" or "unsafe", the reasons, and a safe value.

Limits used (please confirm them with your dietitians; they are easy to edit here):
- Energy floor 1,200 kcal (women) / 1,500 kcal (men) when reducing (MOH Malaysia low-calorie diet levels).
- Weight-loss pace: a cut of 500-750 kcal/day is advised; > 1,000 kcal/day below usual intake is flagged.
- Underweight users must not be told to eat less than they need to keep their weight steady.
- Protein: FAO/WHO/UNU (2007) safe level of intake for adults, 0.83 g per kg body weight per day.
- Carbohydrate: 130 g/day minimum (IOM RDA, glucose needed by the brain).
- Fat: 15 % of energy minimum (FAO/WHO 2010); above 35 % of energy flagged.
"""
import diet_rules as R

SAFE_PROTEIN_G_PER_KG = 0.83
MIN_CARB_G = 130
FAT_PCT_MIN, FAT_PCT_MAX = 15, 35
MAX_DAILY_CUT = 1000
MACRO_MISMATCH = 0.20          # macros' energy vs calorie estimate differ by more than 20 %

LEVELS = ("ok", "caution", "unsafe")
BADGE = {"ok": "✅ OK", "caution": "⚠️ Caution", "unsafe": "⛔ Unsafe"}


def _worse(a, b):
    return a if LEVELS.index(a) >= LEVELS.index(b) else b


def check_ai(ai, rni, intake, weight_kg):
    """
    ai     = {"kcal":..., "protein":..., "carbs":..., "fat":...}  AI model recommendation
    rni    = diet_rules.rni_targets(...)                          guideline targets (with _goal, _floor, _maintenance)
    intake = {"kcal":..., "protein":..., "carbs":..., "fat":...}  what the user ate
    -> {key: dict(level, reasons, safe_value)}, overall level
    """
    goal, floor = rni["_goal"], rni["_floor"]
    out = {k: dict(level="ok", reasons=[], safe_value=ai[k]) for k in ("kcal", "protein", "carbs", "fat")}

    def flag(k, level, reason, safe=None):
        out[k]["level"] = _worse(out[k]["level"], level)
        out[k]["reasons"].append(reason)
        if safe is not None:
            out[k]["safe_value"] = safe

    # ---- energy
    kc = ai["kcal"]
    if kc < floor:
        flag("kcal", "unsafe", f"{kc:,.0f} kcal is below the safe minimum of {floor:,} kcal a day.", floor)
    if goal == "gain" and kc < intake["kcal"]:
        flag("kcal", "unsafe", "It tells an underweight person to eat less than they already do.", rni["kcal"]["target"])
    elif goal == "gain" and kc < rni["_maintenance"]:
        flag("kcal", "unsafe", "It is below the energy an underweight person needs just to keep their weight.",
             rni["kcal"]["target"])
    if goal == "maintain" and kc < rni["kcal"]["lo"] and kc >= floor:
        flag("kcal", "caution", "It is below the energy needed to keep a healthy weight steady, so weight would drop.")
    if goal == "lose" and kc > rni["kcal"]["hi"]:
        flag("kcal", "caution", "It does not create the 500-750 kcal deficit advised for weight loss.")
    cut = intake["kcal"] - kc
    if cut > MAX_DAILY_CUT:
        flag("kcal", "caution", f"It cuts {cut:,.0f} kcal a day from what you eat now; more than {MAX_DAILY_CUT:,} kcal "
                                "is too fast to keep up safely.")

    # ---- protein
    p_min = SAFE_PROTEIN_G_PER_KG * weight_kg
    if ai["protein"] < p_min:
        flag("protein", "unsafe", f"{ai['protein']:.0f} g is below the safe protein level for your weight "
                                  f"({SAFE_PROTEIN_G_PER_KG} g/kg = {p_min:.0f} g).", p_min)
    elif ai["protein"] < rni["protein"]["lo"]:
        flag("protein", "caution", "It is below the Malaysian RNI protein range for you.")

    # ---- carbohydrate
    if ai["carbs"] < MIN_CARB_G:
        flag("carbs", "caution", f"{ai['carbs']:.0f} g is below the {MIN_CARB_G} g a day the brain needs for glucose.",
             MIN_CARB_G)

    # ---- fat (as % of the AI's own energy)
    if kc > 0:
        pct = ai["fat"] * 9 / kc * 100
        if pct < FAT_PCT_MIN:
            flag("fat", "caution", f"Fat is only {pct:.0f} % of energy; at least {FAT_PCT_MIN} % is needed for essential fats "
                                   "and vitamins A, D, E and K.", rni["fat"]["lo"])
        elif pct > FAT_PCT_MAX:
            flag("fat", "caution", f"Fat is {pct:.0f} % of energy, above {FAT_PCT_MAX} %.", rni["fat"]["hi"])

    # ---- do the four numbers agree with each other?
    macro_kcal = R.kcal_of(ai["carbs"], ai["protein"], ai["fat"])
    if kc > 0 and abs(macro_kcal - kc) / kc > MACRO_MISMATCH:
        flag("kcal", "caution", f"Its protein, carbohydrate and fat add up to {macro_kcal:,.0f} kcal, not {kc:,.0f} kcal, "
                                "so the four numbers do not fit together.")

    overall = "ok"
    for v in out.values():
        overall = _worse(overall, v["level"])
    return out, overall


def activity_from_frequency(days):
    """Dataset Exercise_Frequency (days/week 0-6) -> app activity level."""
    return "Sedentary" if days <= 2 else "Moderate" if days <= 4 else "Active"
