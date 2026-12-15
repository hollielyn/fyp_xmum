"""ui_theme.py -- look & feel: palette, CSS, and small HTML components."""
import html

import streamlit as st

import diet_rules as R

MAUVE, PLUM, PLUM_DARK = "#6F3B57", "#4A2539", "#2B1420"   # main colour + darker shades for contrast
OFFWHITE = "#F8F0F3"                                       # replaces the old blue
MAUVE_L, MAUVE_XL = "#D9BCCB", "#EEDDE6"
INK, BG = "#2B1B25", OFFWHITE
SHADOW = "0 6px 20px rgba(74,37,57,.12)"                   # soft, diffused shadow (the "soft touch")
SHADOW_HOVER = "0 10px 28px rgba(74,37,57,.20)"
R_CARD, R_SM = "20px", "12px"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Poppins', 'Segoe UI', sans-serif; color: {INK}; }}
.stApp {{ background: {BG}; }}
section[data-testid="stSidebar"] {{ background: {MAUVE}; }}
section[data-testid="stSidebar"] * {{ color: {OFFWHITE} !important; }}
section[data-testid="stSidebar"] .stButton > button {{ background: rgba(248,240,243,.08); border: 1.5px solid rgba(248,240,243,.55);
        border-radius: {R_SM}; font-weight: 600; justify-content: flex-start; transition: all .15s ease; }}
section[data-testid="stSidebar"] .stButton > button:hover {{ background: {OFFWHITE}; border-color: {OFFWHITE}; }}
section[data-testid="stSidebar"] .stButton > button:hover * {{ color: {MAUVE} !important; }}
section[data-testid="stSidebar"] .stButton > button:disabled {{ opacity: .4; }}
section[data-testid="stSidebar"] div[data-testid="stMetric"] {{ background: {PLUM}; border: none; box-shadow: none; }}
.block-container {{ padding-top: 1.4rem; max-width: 1180px; }}
h1, h2, h3, h4 {{ color: {MAUVE}; letter-spacing: -0.01em; font-weight: 700; }}

.hero {{ background: {MAUVE}; color: {OFFWHITE}; border-radius: 28px; padding: 30px 36px; margin-bottom: 18px;
        box-shadow: 0 14px 36px rgba(74,37,57,.28); }}
.hero h1 {{ color: {OFFWHITE}; margin: 0; font-size: 2rem; font-weight: 800; }}
.hero p  {{ margin: 8px 0 0 0; font-size: .95rem; opacity: .95; }}

.sec {{ margin: 34px 0 12px 0; }}
.sec .num {{ display:inline-block; background:{MAUVE}; color:{OFFWHITE}; border-radius:999px; font-weight:700; font-size:.8rem;
            padding:4px 13px; margin-right:10px; vertical-align:middle; }}
.sec .ttl {{ color:{MAUVE}; font-size:1.4rem; font-weight:800; vertical-align:middle; }}
.sec .sub {{ color:{PLUM}; font-size:.92rem; margin-top:4px; opacity:.85; }}

.card {{ background:#fff; border:none; border-radius:{R_CARD}; padding:20px 24px; box-shadow:{SHADOW}; margin-bottom:16px; }}
.card.blue {{ background:{MAUVE}; color:{OFFWHITE}; }}
.card.blue b {{ color:#fff; }}
.card.blue .muted {{ color:{MAUVE_XL}; opacity:1; }}
.card.mauve {{ background:#fff; border-left:8px solid {MAUVE}; }}
.card.dark {{ background:{PLUM_DARK}; color:{OFFWHITE}; }}
.card.dark b {{ color:#fff; }}
.card.dark .muted {{ color:{MAUVE_L}; opacity:1; }}
.tip {{ background:#fff; border-left:6px solid {MAUVE}; border-radius:{R_SM}; padding:12px 16px; font-size:.9rem; box-shadow:{SHADOW}; }}

/* BMI */
.bmi-big {{ font-size:2.8rem; font-weight:800; color:{MAUVE}; line-height:1; }}
.bmi-lbl {{ font-size:.8rem; color:{PLUM}; text-transform:uppercase; letter-spacing:.08em; font-weight:700; }}
.scale-title {{ font-weight:700; color:{PLUM}; font-size:.9rem; margin:14px 0 2px 0; }}
.scale {{ position:relative; padding-top:30px; }}
.bar {{ display:flex; height:28px; border-radius:999px; overflow:hidden; box-shadow: inset 0 0 0 1.5px rgba(43,20,32,.15); }}
.seg {{ font-size:.68rem; font-weight:700; display:flex; align-items:center; justify-content:center; white-space:nowrap; }}
.pin {{ position:absolute; top:0; transform:translateX(-50%); background:{PLUM_DARK}; color:{OFFWHITE}; font-size:.72rem; font-weight:700;
        padding:2px 9px; border-radius:999px; }}
.pin:after {{ content:''; position:absolute; left:50%; bottom:-5px; transform:translateX(-50%);
        border-left:5px solid transparent; border-right:5px solid transparent; border-top:5px solid {PLUM_DARK}; }}
.ticks {{ position:relative; height:16px; font-size:.68rem; color:{PLUM}; }}
.ticks span {{ position:absolute; transform:translateX(-50%); }}
.you {{ font-size:.88rem; margin-top:4px; }}
.you b {{ color:{MAUVE}; }}

/* comparison table */
table.cmp {{ width:100%; border-collapse:separate; border-spacing:0; background:#fff; border-radius:{R_CARD}; overflow:hidden;
            box-shadow:{SHADOW}; font-size:.9rem; }}
table.cmp th {{ background:{MAUVE}; color:{OFFWHITE}; padding:12px 14px; text-align:left; font-weight:700; font-size:.82rem; }}
table.cmp td {{ padding:12px 14px; border-bottom:1px solid {MAUVE_XL}; vertical-align:middle; }}
table.cmp tr:last-child td {{ border-bottom:none; }}
table.cmp tr.top td {{ background:{OFFWHITE}; }}
.chip {{ display:inline-block; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:700; white-space:nowrap; }}
.chip.add {{ background:{MAUVE}; color:{OFFWHITE}; }}
.chip.reduce {{ background:{PLUM_DARK}; color:{OFFWHITE}; }}
.chip.ok {{ background:{MAUVE_XL}; color:{PLUM}; }}
.muted {{ color:{PLUM}; opacity:.8; font-size:.8rem; }}

/* food guide tiles */
.tile {{ background:#fff; border-radius:{R_CARD}; padding:12px; text-align:center; box-shadow:{SHADOW}; margin-bottom:14px;
         transition: transform .15s ease, box-shadow .15s ease; }}
.tile:hover {{ transform: translateY(-3px); box-shadow:{SHADOW_HOVER}; }}
.tile .emo {{ font-size:3rem; background:{OFFWHITE}; border-radius:14px; height:104px; display:flex; align-items:center; justify-content:center; }}
.tile .nm {{ font-weight:700; color:{MAUVE}; margin-top:8px; font-size:.92rem; }}
.tile .ds {{ color:{PLUM}; font-size:.76rem; min-height:2.2em; opacity:.85; }}
.veg-badge {{ background:{MAUVE}; color:{OFFWHITE}; border-radius:999px; padding:1px 8px; font-size:.68rem; font-weight:700; }}

div[data-testid="stMetric"] {{ background:#fff; border:none; border-radius:{R_CARD}; padding:14px 18px; box-shadow:{SHADOW}; }}
div[data-testid="stMetricValue"] {{ color:{MAUVE}; font-weight:800; }}
.stTabs [data-baseweb="tab-list"] {{ gap:6px; }}
.stTabs [data-baseweb="tab"] {{ border-radius:999px; padding:6px 18px; font-weight:600; background:#fff; }}
.stTabs [aria-selected="true"] {{ background:{MAUVE}; color:{OFFWHITE} !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}
.stButton > button {{ border:1.5px solid {MAUVE}; border-radius:{R_SM}; color:{MAUVE}; font-weight:600; background:#fff;
        transition: all .15s ease; }}
.stButton > button:hover {{ background:{OFFWHITE}; border-color:{PLUM}; color:{PLUM}; }}
.stButton > button[kind="primary"] {{ background:{MAUVE}; color:{OFFWHITE}; border:none; border-radius:{R_SM};
        padding:.6rem 1.6rem; font-weight:700; box-shadow:0 6px 16px rgba(111,59,87,.35); }}
.stButton > button[kind="primary"]:hover {{ background:{PLUM}; color:{OFFWHITE}; transform: translateY(-1px); }}
div[data-testid="stProgress"] > div > div > div > div {{ background:{MAUVE}; border-radius:999px; }}
div[data-testid="stExpander"] details {{ border:none; border-radius:{R_CARD}; background:#fff; box-shadow:{SHADOW}; }}

/* step-by-step planner */
.daychips {{ display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin:4px 0 14px 0; }}
.dchip {{ background:#fff; border-radius:999px; padding:5px 14px; font-size:.85rem; color:{MAUVE}; font-weight:600;
          box-shadow:0 2px 8px rgba(74,37,57,.10); }}
.dchip.on {{ background:{MAUVE}; color:{OFFWHITE}; font-weight:700; box-shadow:0 6px 16px rgba(111,59,87,.35); }}
.dchip.done {{ background:{MAUVE_XL}; color:{PLUM}; }}
.daychips .arrow {{ color:{MAUVE}; font-weight:700; opacity:.6; }}
.steptitle {{ font-size:1.7rem; font-weight:800; color:{MAUVE}; margin:4px 0 2px 0; }}
.mealtotal {{ background:{MAUVE}; color:{OFFWHITE}; border-radius:{R_CARD}; padding:18px 22px; box-shadow:0 10px 26px rgba(111,59,87,.30); }}
.mealtotal .big {{ font-size:2.2rem; font-weight:800; color:#fff; line-height:1.1; }}
.mealtotal .muted {{ color:{MAUVE_XL}; opacity:1; }}
.disclaimer {{ background:{PLUM_DARK}; border-radius:{R_SM}; padding:12px 16px; font-size:.82rem; color:{OFFWHITE}; }}

/* results: priority + explanations */
.prio {{ background:{MAUVE}; color:{OFFWHITE}; border-radius:24px; padding:24px 28px; box-shadow:0 14px 36px rgba(74,37,57,.28); }}
.prio .k {{ font-size:.78rem; text-transform:uppercase; letter-spacing:.1em; font-weight:700; opacity:.85; }}
.prio .h {{ font-size:1.8rem; font-weight:800; line-height:1.2; margin:4px 0 8px 0; color:#fff; }}
.prio .food {{ display:inline-block; background:{OFFWHITE}; color:{MAUVE}; border-radius:999px; padding:4px 14px; font-weight:700;
               font-size:.88rem; margin-bottom:10px; }}
.rank {{ display:inline-flex; width:28px; height:28px; border-radius:999px; background:{MAUVE}; color:{OFFWHITE}; font-weight:800;
         align-items:center; justify-content:center; font-size:.85rem; }}
.rank.ok {{ background:{MAUVE_XL}; color:{PLUM}; }}
.xai-head {{ display:flex; gap:14px; flex-wrap:wrap; }}
.xai-head .card {{ flex:1; min-width:280px; }}
.xai-tag {{ display:inline-block; background:{MAUVE}; color:{OFFWHITE}; border-radius:999px; padding:2px 12px; font-weight:800;
            font-size:.8rem; margin-bottom:6px; }}

/* AI safety check */
.safe {{ display:inline-block; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:700; white-space:nowrap; }}
.safe.ok {{ background:#E4F1E8; color:#2E6B4A; }}
.safe.caution {{ background:#FBEBD3; color:#8A5300; }}
.safe.unsafe {{ background:#7A1F2B; color:#fff; }}
.aibox {{ background:#fff; border-radius:{R_CARD}; padding:16px 18px; box-shadow:{SHADOW}; height:100%; border-top:6px solid {MAUVE}; }}
.aibox.caution {{ border-top-color:#E0A040; }}
.aibox.unsafe {{ border-top-color:#7A1F2B; }}
.aibox .v {{ font-size:1.6rem; font-weight:800; color:{MAUVE}; line-height:1.15; }}
.aibox .v.strike {{ text-decoration:line-through; color:#9b8a93; font-size:1.2rem; }}
.aibox .rs {{ font-size:.8rem; margin-top:6px; }}
.banner {{ border-radius:{R_CARD}; padding:16px 20px; font-weight:600; margin-bottom:12px; }}
.banner.ok {{ background:#E4F1E8; color:#2E6B4A; }}
.banner.caution {{ background:#FBEBD3; color:#6B4000; }}
.banner.unsafe {{ background:#7A1F2B; color:#fff; }}

/* about page */
.person {{ background:#fff; border-radius:{R_CARD}; padding:20px; box-shadow:{SHADOW}; text-align:center; height:100%; }}
.avatar {{ width:96px; height:96px; border-radius:999px; background:{MAUVE}; color:{OFFWHITE}; display:flex; align-items:center;
           justify-content:center; font-size:2rem; font-weight:800; margin:0 auto 10px auto; }}
.person .nm {{ font-weight:800; color:{MAUVE}; font-size:1.05rem; }}
.person .rl {{ font-size:.82rem; color:{PLUM}; opacity:.85; margin-bottom:8px; }}
.flow {{ display:flex; gap:10px; flex-wrap:wrap; }}
.flow .st {{ flex:1; min-width:150px; background:#fff; border-radius:16px; padding:14px; box-shadow:{SHADOW}; }}
.flow .st b {{ color:{MAUVE}; }}
.flow .n {{ display:inline-flex; width:26px; height:26px; border-radius:999px; background:{MAUVE}; color:{OFFWHITE}; font-weight:800;
            align-items:center; justify-content:center; font-size:.8rem; margin-bottom:6px; }}
</style>
"""

# BMI bands from underweight to obese III: light -> dark mauve, with text colour that stays readable
SEG_COLORS = [OFFWHITE, MAUVE_L, "#B07C97", "#8F4E72", MAUVE, PLUM_DARK]
SEG_TEXT = [MAUVE, PLUM_DARK, "#fff", "#fff", "#fff", "#fff"]
LO_VIEW, HI_VIEW = 12.0, 45.0


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>', unsafe_allow_html=True)


def section(num, title, sub=""):
    sub_html = f'<div class="sub">{html.escape(sub)}</div>' if sub else ""
    num_html = f'<span class="num">{num}</span>' if num else ""
    st.markdown(f'<div class="sec">{num_html}<span class="ttl">{html.escape(title)}</span>{sub_html}</div>',
                unsafe_allow_html=True)


def _pos(v):
    v = min(max(v, LO_VIEW), HI_VIEW)
    return (v - LO_VIEW) / (HI_VIEW - LO_VIEW) * 100.0


def _scale(bmi, bands, title):
    idx, label, rng = R.bmi_band(bmi, bands)
    segs, ticks = [], []
    for i, (lo, hi, _, short) in enumerate(bands):
        a, b = max(lo, LO_VIEW), min(hi, HI_VIEW)
        w = (b - a) / (HI_VIEW - LO_VIEW) * 100.0
        opacity = "1" if i == idx else ".55"
        segs.append(f'<div class="seg" style="width:{w:.2f}%;background:{SEG_COLORS[i]};color:{SEG_TEXT[i]};opacity:{opacity}">{short}</div>')
        if 0 < lo < HI_VIEW:
            ticks.append(f'<span style="left:{_pos(lo):.2f}%">{lo:g}</span>')
    return (f'<div class="scale-title">{html.escape(title)}</div>'
            f'<div class="scale"><div class="pin" style="left:{_pos(bmi):.2f}%">{bmi:.1f}</div>'
            f'<div class="bar">{"".join(segs)}</div></div>'
            f'<div class="ticks">{"".join(ticks)}</div>'
            f'<div class="you">You are in: <b>{html.escape(label)}</b> <span class="muted">({rng} kg/m²)</span></div>')


def bmi_panel(bmi):
    st.markdown(
        '<div class="card"><div style="display:flex;gap:28px;flex-wrap:wrap;align-items:flex-start">'
        f'<div style="min-width:120px"><div class="bmi-lbl">Your BMI</div><div class="bmi-big">{bmi:.1f}</div>'
        '<div class="muted">kg/m²</div></div>'
        f'<div style="flex:1;min-width:300px">{_scale(bmi, R.BMI_MY, "Malaysia · Clinical Practice Guidelines (Asian cut-offs)")}'
        f'{_scale(bmi, R.BMI_WHO, "WHO international")}</div></div>'
        '<div class="muted" style="margin-top:10px">Malaysia uses lower cut-offs (overweight from 23.0, obese from 27.5) because '
        'Asian adults carry more health risk at a lower BMI. BMI does not measure body fat directly.</div></div>',
        unsafe_allow_html=True)


SAFE_BADGE = {"ok": "✅ OK", "caution": "⚠️ Caution", "unsafe": "⛔ Unsafe"}


def _chip(kind, amount, unit, what):
    """what = the nutrient's name, so the chip always says WHICH intake to change."""
    if kind == "ok":
        return f'<span class="chip ok">✓ {html.escape(what.capitalize())}: no change needed</span>'
    if kind == "add":
        return f'<span class="chip add">▲ Eat ~{amount:,.0f} {unit} more {html.escape(what)}</span>'
    return f'<span class="chip reduce">▼ Eat ~{amount:,.0f} {unit} less {html.escape(what)}</span>'


def compare_table(rows, top_key=None):
    """rows: dict(key, label, unit, intake, model, rni, lo, hi). RNI target = main recommendation; AI model = reference.
    top_key = the nutrient to change first; its row is highlighted."""
    body = []
    for r in rows:
        what = R.NUTRIENT_WORD[r["key"]]
        if "kind" in r:                     # decided by diet_rules.assess (respects the weight goal)
            rk, ra = r["kind"], r["amount"]
        else:
            rk, ra = R.change_text(r["intake"], r["rni"], r["lo"], r["hi"])
        star = ' <span class="chip add" style="font-size:.7rem">Change first</span>' if r["key"] == top_key else ""
        body.append(
            f'<tr class="{"top" if r["key"] == top_key else ""}"><td><b>{r["label"]}</b>{star}</td>'
            f'<td>{r["intake"]:,.0f} {r["unit"]}</td>'
            f'<td><b style="font-size:1.05rem;color:{MAUVE}">{"up to " if r.get("goal") == "lose" and r["key"] == "kcal" else ""}'
            f'{r["rni"]:,.0f} {r["unit"]}</b><br>'
            f'<span class="muted">{"weight-loss" if r.get("goal") == "lose" else "healthy"} range {r["lo"]:,.0f} – {r["hi"]:,.0f} {r["unit"]}'
            f'{"; eating less is fine" if r.get("note") == "low_ok" else ""}</span><br>{_chip(rk, ra, r["unit"], what)}</td>'
            f'<td class="muted">{r["model"]:,.0f} {r["unit"]}'
            + (f'<br><span class="safe {r["ai_level"]}">{SAFE_BADGE[r["ai_level"]]}</span>' if r.get("ai_level") else "")
            + '</td></tr>')
    st.markdown('<table class="cmp"><tr><th>Nutrient</th><th>What you ate (24-hour recall)</th>'
                '<th>Recommended for you (Malaysian RNI) and what to change</th><th>AI model estimate (for reference)</th></tr>'
                + "".join(body) + '</table>', unsafe_allow_html=True)


def tip(text):
    st.markdown(f'<div class="tip">{text}</div>', unsafe_allow_html=True)


def disclaimer(text):
    st.markdown(f'<div class="disclaimer">{html.escape(text)}</div>', unsafe_allow_html=True)


def day_timeline(slots, icons, current=None, done=()):
    """Row of chips showing the user's eating occasions in order; the current one is highlighted."""
    chips = []
    for s in slots:
        cls = "dchip on" if s == current else ("dchip done" if s in done else "dchip")
        chips.append(f'<span class="{cls}">{icons.get(s, "")} {html.escape(s)}</span>')
    st.markdown('<div class="daychips">' + '<span class="arrow">→</span>'.join(chips) + '</div>', unsafe_allow_html=True)


def step_title(text, sub=""):
    sub_html = f'<div class="sub" style="color:#6B5A64;font-size:.9rem">{html.escape(sub)}</div>' if sub else ""
    st.markdown(f'<div class="steptitle">{html.escape(text)}</div>{sub_html}', unsafe_allow_html=True)
