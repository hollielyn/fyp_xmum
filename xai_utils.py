
import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer

import config as C

_TREES = ("RandomForestRegressor", "RandomForestClassifier", "LGBMRegressor", "LGBMClassifier")


def is_tree(model):
    return type(model).__name__ in _TREES


def predict_fn(model, cols, clf):
    f = model.predict_proba if clf else model.predict
    return lambda a: f(pd.DataFrame(a, columns=cols))


# SHAP
def make_shap_explainer(model, X_train, clf, n_background=30):
    """TreeExplainer for RF / LightGBM (exact, fast); KernelExplainer for SVM / MLP (model-agnostic)."""
    if is_tree(model):
        return shap.TreeExplainer(model)
    background = shap.kmeans(X_train.values, n_background)
    return shap.KernelExplainer(predict_fn(model, list(X_train.columns), clf), background)


def shap_values(explainer, X, clf):
    """Regression -> (n, features); classification -> (classes, n, features). Handles old/new shap formats."""
    if isinstance(explainer, shap.TreeExplainer):
        sv = explainer.shap_values(X, check_additivity=False)
    else:
        sv = explainer.shap_values(X.values)
    if clf:
        if isinstance(sv, list):
            return np.stack(sv, axis=0)
        sv = np.asarray(sv)
        return np.transpose(sv, (2, 0, 1)) if sv.ndim == 3 else sv
    sv = np.asarray(sv)
    return sv[..., 0] if sv.ndim == 3 else sv


def base_values(explainer, clf):
    ev = np.atleast_1d(np.asarray(explainer.expected_value, dtype=float))
    return ev if clf else float(ev[0])


# LIME
def make_lime_explainer(X_train, clf, seed=C.RANDOM_STATE):
    return LimeTabularExplainer(
        X_train.values, feature_names=list(X_train.columns),
        class_names=C.CLASS_NAMES if clf else None,
        mode="classification" if clf else "regression",
        discretize_continuous=True, random_state=seed)


def lime_explain(explainer, model, x_row, clf, label=None, num_samples=C.LIME_SAMPLES):
    """Returns (weight vector aligned with columns, lime Explanation object)."""
    cols = explainer.feature_names
    exp = explainer.explain_instance(
        np.asarray(x_row, dtype=float), predict_fn(model, cols, clf), num_features=len(cols),
        labels=(label,) if clf else (1,), num_samples=num_samples)
    vec = np.zeros(len(cols))
    for idx, w in exp.local_exp[label if clf else 1]:
        vec[idx] = w
    return vec, exp
