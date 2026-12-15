"""
config.py  --  SHARED SETTINGS (imported by every other script)
Chapter 3 sections: 3.4.3 (columns, split ratio), 3.4.4.1 (CV folds), whole pipeline (paths, seed)

Edit RAW_CSV once and everything else follows.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------- paths
PROJECT_DIR = Path(__file__).resolve().parent
RAW_CSV     = PROJECT_DIR / "data" / "Dataset.csv"   
DATA_DIR    = PROJECT_DIR / "data" / "processed"
MODEL_DIR   = PROJECT_DIR / "models"
RESULTS_DIR = PROJECT_DIR / "results"
FIG_DIR     = RESULTS_DIR / "figures"
CV_DIR      = RESULTS_DIR / "cv"

# ---------------------------------------------------------------- experiment settings
RANDOM_STATE = 42          # one seed everywhere => reproducible
TEST_SIZE    = 0.20        # 3.4.3.6  80:20 split
CV_FOLDS     = 5           # 3.4.4.1  five-fold CV
N_JOBS       = -1          # cores used by GridSearchCV
QUICK_TEST   = os.getenv("QUICK_TEST") == "1"   # QUICK_TEST=1 python script.py  -> tiny grids, smoke test only

# ---------------------------------------------------------------- columns
ID_COL = "Patient_ID"

# 3.4.3.5 Feature selection: columns removed (12) -> 30 - 12 = 18 attributes remain
COLS_TO_DROP = [
    "Patient_ID", "Blood_Pressure_Systolic", "Blood_Pressure_Diastolic", "Cholesterol_Level",
    "Blood_Sugar_Level", "Genetic_Risk_Factor", "Daily_Steps", "Sleep_Hours",
    "Alcohol_Consumption", "Smoking_Habit", "Food_Aversions", "Preferred_Cuisine",
]

REG_TARGETS = ["Recommended_Calories", "Recommended_Protein", "Recommended_Carbs", "Recommended_Fats"]
CLF_TARGET  = "Recommended_Meal_Plan"

# 3.4.3.7 label encoding of the classification target (fixed order from Table 3.X)
CLASS_NAMES = ["Low-Fat Diet", "High-Protein Diet", "Balanced Diet", "Low-Carb Diet"]   # index = encoded class

# 3.4.3.3 columns whose missing values become the category "None"
FILL_NONE_COLS = ["Allergies", "Chronic_Disease", "Food_Aversions"]

# 3.4.3.7 / 3.4.3.8 feature groups used by the preprocessor
CATEGORICAL        = ["Gender", "Chronic_Disease", "Allergies", "Dietary_Habits"]      # one-hot
NUMERIC_TO_SCALE   = ["Age", "Height_cm", "Weight_kg", "BMI"]                          # z-score (as in 3.4.3.8)
NUMERIC_PASSTHROUGH = ["Exercise_Frequency", "Caloric_Intake", "Protein_Intake",       # kept as-is
                       "Carbohydrate_Intake", "Fat_Intake"]
# NOTE: these 5 are part of the "18 attributes" in your 3.4.3.5 but are NOT in the app input list
# of 3.4.7.1 and NOT in the z-score list of 3.4.3.8. See my notes. To drop them, set
# NUMERIC_PASSTHROUGH = []  (then re-run from 02 onwards). To scale them for SVM/MLP, move them
# into NUMERIC_TO_SCALE.

FEATURES = CATEGORICAL + NUMERIC_TO_SCALE + NUMERIC_PASSTHROUGH

# ---------------------------------------------------------------- XAI settings (script 08)
N_EXPLAIN      = 5 if QUICK_TEST else 100   # test rows used for global SHAP plots
N_COMPARE      = 3 if QUICK_TEST else 30    # test rows used for SHAP-vs-LIME agreement
N_STABILITY    = 2 if QUICK_TEST else 5     # test rows used for LIME stability
N_REPEATS      = 3 if QUICK_TEST else 5     # LIME repeats (different seeds) per row
LIME_SAMPLES   = 300 if QUICK_TEST else 2000
TOP_K          = 3                          # top-k overlap for agreement / stability


def ensure_dirs():
    for d in (DATA_DIR, MODEL_DIR, RESULTS_DIR, FIG_DIR, CV_DIR):
        d.mkdir(parents=True, exist_ok=True)
