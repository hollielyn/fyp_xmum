"""
common.py  --  SHARED FUNCTIONS (imported by 02-09; never run directly)
Chapter 3 sections: 3.4.3.7-3.4.3.8 (preprocessor), 3.4.4.1 (Grid Search + 5-fold CV runner)
"""
import re
import time
import warnings
from types import SimpleNamespace

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import GridSearchCV, KFold, StratifiedKFold
from sklearn.preprocessing import OneHotEncoder, StandardScaler

import config as C

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)


# ------------------------------------------------------------------ 3.4.3.7 label encoding of target
def _plan_key(s):
    return str(s).lower().replace("-", " ").replace("_", " ").replace(" diet", "").strip()

_PLAN_CODES = {_plan_key(n): i for i, n in enumerate(C.CLASS_NAMES)}   # low fat->0, high protein->1, balanced->2, low carb->3


def encode_plan(series):
    """Manual label encoding: 0 Low-Fat, 1 High-Protein, 2 Balanced, 3 Low-Carb (Table 3.X)."""
    codes = series.map(lambda v: _PLAN_CODES.get(_plan_key(v)))
    if codes.isna().any():
        raise ValueError(f"Unknown meal-plan labels: {sorted(series[codes.isna()].unique())}")
    return codes.astype(int)


# ------------------------------------------------------------------ 3.4.3.7 / 3.4.3.8 preprocessor
def build_preprocessor():
    """One-hot for nominal columns, z-score for continuous columns, rest passthrough."""
    pre = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), C.CATEGORICAL),
         ("num", StandardScaler(), C.NUMERIC_TO_SCALE)],
        remainder="passthrough", verbose_feature_names_out=False,
    )
    pre.set_output(transform="pandas")
    return pre


def clean_columns(df):
    df.columns = [re.sub(r"[^0-9a-zA-Z_]+", "_", c).strip("_") for c in df.columns]
    return df


def transform_raw(raw_df, preprocessor=None):
    """Raw user/test rows -> model-ready features (used by 02 and by the app 09)."""
    pre = preprocessor or joblib.load(C.MODEL_DIR / "preprocessor.joblib")
    return clean_columns(pre.transform(raw_df[C.FEATURES]))


def load_split():
    d = C.DATA_DIR
    return SimpleNamespace(
        X_train=pd.read_csv(d / "X_train.csv"), X_test=pd.read_csv(d / "X_test.csv"),
        yreg_train=pd.read_csv(d / "y_reg_train.csv"), yreg_test=pd.read_csv(d / "y_reg_test.csv"),
        yclf_train=pd.read_csv(d / "y_clf_train.csv")[C.CLF_TARGET],
        yclf_test=pd.read_csv(d / "y_clf_test.csv")[C.CLF_TARGET],
    )


# ------------------------------------------------------------------ 3.4.4.1 Grid Search + 5-fold CV
def prefix_grid(grid, prefix):
    return {prefix + k: v for k, v in grid.items()}


def _quick(grid):
    return {k: v[:1] for k, v in grid.items()} if C.QUICK_TEST else grid


def run_model_family(name, make_reg, reg_grid, make_clf, clf_grid,
                     reg_scoring="neg_root_mean_squared_error", clf_scoring="f1_macro"):
    """
    Fits ONE algorithm in both configurations:
      - 4 regressors (one per nutritional target)  -> models/{name}_reg_{target}.joblib
      - 1 classifier (Recommended_Meal_Plan)       -> models/{name}_clf.joblib
    Each uses GridSearchCV (5-fold) on the TRAINING set only and is refitted on the full
    training set (refit=True), exactly as described in 3.4.4.1.
    Also saves CV_mean / CV_std (formulas in 3.4.4.1, std uses k-1) to results/cv/.
    """
    C.ensure_dirs()
    d = load_split()
    summary = []

    def fit(task, target, estimator, grid, scoring, cv, y, out_name):
        t0 = time.time()
        gs = GridSearchCV(estimator, _quick(grid), scoring=scoring, cv=cv, n_jobs=C.N_JOBS, refit=True)
        gs.fit(d.X_train, y)
        sign = -1.0 if scoring.startswith("neg_") else 1.0
        fold_scores = np.array([gs.cv_results_[f"split{i}_test_score"][gs.best_index_]
                                for i in range(C.CV_FOLDS)]) * sign
        row = dict(model=name, task=task, target=target, scoring=scoring.replace("neg_", ""),
                   best_params=str(gs.best_params_), cv_mean=fold_scores.mean(),
                   cv_std=fold_scores.std(ddof=1), fit_seconds=round(time.time() - t0, 1))
        summary.append(row)
        pd.DataFrame(gs.cv_results_).to_csv(C.CV_DIR / f"{name}_{out_name}_cv_results.csv", index=False)
        joblib.dump(gs.best_estimator_, C.MODEL_DIR / f"{name}_{out_name}.joblib")
        print(f"[{name}] {task:<14} {target:<22} CV {row['scoring']}={row['cv_mean']:.4f} "
              f"+/- {row['cv_std']:.4f}  {gs.best_params_}  ({row['fit_seconds']}s)")

    reg_cv = KFold(C.CV_FOLDS, shuffle=True, random_state=C.RANDOM_STATE)
    for t in C.REG_TARGETS:
        fit("regression", t, make_reg(), reg_grid, reg_scoring, reg_cv, d.yreg_train[t], f"reg_{t}")

    clf_cv = StratifiedKFold(C.CV_FOLDS, shuffle=True, random_state=C.RANDOM_STATE)
    fit("classification", C.CLF_TARGET, make_clf(), clf_grid, clf_scoring, clf_cv, d.yclf_train, "clf")

    pd.DataFrame(summary).to_csv(C.CV_DIR / f"{name}_cv_summary.csv", index=False)
    print(f"\n[{name}] done. Models -> {C.MODEL_DIR}, CV tables -> {C.CV_DIR}")
