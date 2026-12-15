
import html
from pathlib import Path

import streamlit as st

import ui_theme as ui

PHOTO_DIR = Path(__file__).resolve().parent / "assets" / "people"
EXTS = (".jpg", ".jpeg", ".png", ".webp")

# me
ME = dict(
    name="Allyne Hee Chee Yien",
    role="Final-year student · Bachelor of Engineering in Data Science · Xiamen University Malaysia",
    photo="me",
    bio=("I'm the person behind this little project. It started with a simple thought: understanding our nutritional needs shouldn't have to be difficult or costly. I created this application with the hope of making dietary guidance a little more accessible and helping people better understand their daily nutritional needs. I hope you find it helpful on your journey towards healthier eating!"),
    contact="dsc2309687@xmu.edu.my",
)

# the project
PROJECT = dict(
    title="Machine Learning-Based Personalised Dietary Recommendation Sytem with Comparative Explainable Feature Analysis",
    summary=("Eating well starts with understanding what our bodies need. This application brings together nutritional guidelines and machine learning to help Malaysian adults explore their daily dietary needs, compare nutritional intake and understand how personalised recommendations are generated. "),
    aims=[
        "Estimate calories, protein, carbohydrates and fat from your food intake over the past 24 hours using simple, fist-sized portion estimates.",
        "Calculate personalised daily intake targets based on Malaysian RNI 2017 guidelines and BMI classifications for Asian adults.",
        "Uses Support Vector Machine (SVM), one of the machine learning algorithms to generate recommendations.",
        "Use SHAP and LIME to explain the factors influencing the model's predictions, making its recommendations easier to understand. ",
    ],
)

#  supervisor
SUPERVISORS = [
    dict(name="Dr. Geetha Kanaparan", role="Project Supervisor · Senior Lecturer", photo="supervisor",
         note="My sincere gratitude to Dr. Geetha for the continuous academic guidance, encouragement and valuable feedback throughout this project."),
]

# dietitians
DIETITIANS = [
    dict(name="Ms. Teong Lee Fang", role="Clinical Dietitian · Selayang Hospital, Selangor", photo="dietitian1",
         note="Thank you for your valuable guidance in assessing my dataset, refining the project direction, and advising me on suitable machine learning approaches. Your insights and support during the early development stages have been greatly appreciated."),
         
    dict(name="Alisa Lau", role="Dietitian & Research Officer · Ministry of Defence, Brunei Darussalam", photo="dietitian2",
         note="I sincerely appreciate your time and willingness to share your knowledge of nutrition and dietary practices. Your professional insights have helped broaden my understanding and contributed to the development of this system."),
         
    dict(name="Lee Xin Ci", role="Dietitian · Columbia Asia Hospital, Petaling Jaya", photo="dietitian3",
         note="Thank you for generously sharing your professional knowledge and insights into dietetics during our interview. Your expertise has provided valuable input and helped strengthen the dietary foundation of this project."),
         
    dict(name="Chin Yi Ying", role="Lecturer · Universiti Sultan Zainal Abidin (UniSZA)", photo="dietitian4",
         note="Thank you for generously agreeing to contribute your time and professional expertise towards the independent evaluation of this system. Your willingness to support this project is sincerely appreciated"),
]

# ------------------------------------------------------------------ 5. references (shown at the bottom of the page)
# Each entry: (group, reference text, link or ""). Add or remove lines freely.
REFERENCES = [
    ("Nutrition guidelines used in the system",
     "Ministry of Health Malaysia. (2017). Recommended nutrient intakes for Malaysia.",
     "https://hq.moh.gov.my/nutrition/wp-content/uploads/2023/12/FA-Buku-RNI.pdf"),
    ("Nutrition guidelines used in the system",
     "Ministry of Health Malaysia. (n.d.). Diet penurunan berat badan [Weight-loss diet guide].",
     "https://hq.moh.gov.my/bpkk/images/Diet_Penurunan_Berat_Badan_10.pdf"),
    # ("Nutrition guidelines used in the system",
    #  "Ministry of Health Malaysia. (YEAR). Clinical practice guidelines: Management of obesity (EDITION).", "LINK"),
    ("Nutrition guidelines used in the system",
     "FAO/WHO/UNU. (2004). Human energy requirements: Report of a joint FAO/WHO/UNU expert consultation "
     "(FAO Food and Nutrition Technical Report Series No. 1). FAO.", ""),
    ("Nutrition guidelines used in the system",
     "WHO/FAO/UNU. (2007). Protein and amino acid requirements in human nutrition "
     "(WHO Technical Report Series No. 935). World Health Organization.", ""),
    ("Nutrition guidelines used in the system",
     "FAO. (2010). Fats and fatty acids in human nutrition: Report of an expert consultation "
     "(FAO Food and Nutrition Paper No. 91). FAO.", ""),
    ("Nutrition guidelines used in the system",
     "Institute of Medicine. (2005). Dietary reference intakes for energy, carbohydrate, fiber, fat, fatty acids, "
     "cholesterol, protein, and amino acids. The National Academies Press.", ""),
    ("Explainable AI methods",
     "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. "
     "Advances in Neural Information Processing Systems, 30.", ""),
    ("Explainable AI methods",
     "Ribeiro, M. T., Singh, S., & Guestrin, C. (2016). \"Why should I trust you?\": Explaining the predictions of any "
     "classifier. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, "
     "1135-1144.", ""),
    ("Images",
     "Vecteezy. (n.d.). Organic stock photos [Stock photos].", "https://www.vecteezy.com/free-photos/organic"),
]

THANKS = ("Thank you to everyone who tested the system and shared feedback. This tool is an educational prototype and "
          "does not replace advice from a qualified healthcare professional.")


# ------------------------------------------------------------------ layout (no need to edit below)
def _photo(slug):
    for e in EXTS:
        p = PHOTO_DIR / f"{slug}{e}"
        if p.exists():
            return str(p)
    return None


def _initials(name):
    parts = [w for w in name.replace("'s", "").split() if w[:1].isalpha()]
    return "".join(w[0] for w in parts[:2]).upper() or "?"


def _person(col, p):
    with col:
        img = _photo(p["photo"])
        if img:
            c = st.columns([1, 1.2, 1])
            c[1].image(img, use_container_width=True)
            avatar = ""
        else:
            avatar = f'<div class="avatar">{html.escape(_initials(p["name"]))}</div>'
        st.markdown(f'<div class="person">{avatar}<div class="nm">{html.escape(p["name"])}</div>'
                    f'<div class="rl">{html.escape(p["role"])}</div><div>{html.escape(p["note"])}</div></div>',
                    unsafe_allow_html=True)


def _people(people):
    for i in range(0, len(people), 3):
        cols = st.columns(3)
        for col, p in zip(cols, people[i:i + 3]):
            _person(col, p)


def render():
    ui.hero("A Little About This Project", "The person, the project and the people behind this system.")

    # --- me
    c = st.columns([1, 2.6])
    with c[0]:
        img = _photo(ME["photo"])
        if img:
            st.image(img, use_container_width=True)
        else:
            st.markdown(f'<div class="person"><div class="avatar" style="width:120px;height:120px;font-size:2.6rem">'
                        f'{html.escape(_initials(ME["name"]))}</div></div>', unsafe_allow_html=True)
    with c[1]:
        contact = (f'<div class="muted" style="margin-top:8px">✉️ {html.escape(ME["contact"])}</div>' if ME["contact"] else "")
        st.markdown(f'<div class="card"><div class="xai-tag">Hello 👋</div>'
                    f'<div style="font-size:1.5rem;font-weight:800;color:#6F3B57">{html.escape(ME["name"])}</div>'
                    f'<div class="muted" style="margin-bottom:10px">{html.escape(ME["role"])}</div>'
                    f'<div>{html.escape(ME["bio"])}</div>{contact}</div>', unsafe_allow_html=True)

    # --- project
    ui.section("", "The Final Year Project", PROJECT["title"])
    st.markdown(f'<div class="card">{html.escape(PROJECT["summary"])}</div>', unsafe_allow_html=True)
    st.markdown("**What You Can Explore**")
    for a in PROJECT["aims"]:
        st.markdown(f"- {a}")

    st.markdown("**How it works**")
    flow = [("Your profile", "Age, sex, height, weight, health and activity"),
            ("24-hour recall", "Meals, snacks and drinks in fist-sized portions"),
            ("Malaysian RNI target", "Personal energy and nutrient ranges"),
            ("AI model + SHAP & LIME", "A reference estimate, explained"),
            ("Your plan", "What to change first, in everyday food amounts")]
    st.markdown('<div class="flow">' + "".join(
        f'<div class="st"><span class="n">{i}</span><br><b>{html.escape(t)}</b><br><span class="muted">{html.escape(d)}</span></div>'
        for i, (t, d) in enumerate(flow, 1)) + '</div>', unsafe_allow_html=True)

    # --- people
    ui.section("", "My lecturer", "Guidance and supervision")
    _people(SUPERVISORS)
    ui.section("", "Dietitians who helped", "Expert input on portions, food values and advice")
    _people(DIETITIANS)

    st.write("")
    st.markdown(f'<div class="tip">💜 {html.escape(THANKS)}</div>', unsafe_allow_html=True)

    # --- references
    ui.section("", "References", "Guidelines, methods and images used in this system")
    groups = {}
    for group, text, link in REFERENCES:
        groups.setdefault(group, []).append((text, link))
    body = ""
    for group, items in groups.items():
        body += f'<div style="font-weight:700;color:#6F3B57;margin:10px 0 6px 0">{html.escape(group)}</div>'
        for text, link in items:
            url = (f' <a href="{html.escape(link)}" target="_blank">{html.escape(link)}</a>' if link else "")
            body += (f'<div style="padding-left:1.6em;text-indent:-1.6em;margin-bottom:8px;font-size:.9rem">'
                     f'{html.escape(text)}{url}</div>')
    st.markdown(f'<div class="card">{body}</div>', unsafe_allow_html=True)
