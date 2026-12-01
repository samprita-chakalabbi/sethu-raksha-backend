import json
import numpy as np
import joblib
from .features import FEATURES, LABELS, to_array
from .train import train, ART

_model = {"clf": None, "type": None}


def _load():
    if _model["clf"] is not None:
        return
    if not (ART / "metrics.json").exists() or not ((ART / "model.json").exists() or (ART / "model.joblib").exists()):
        train()
    metrics = json.loads((ART / "metrics.json").read_text())
    if metrics["model_type"] == "xgboost":
        from xgboost import XGBClassifier
        clf = XGBClassifier()
        clf.load_model(str(ART / "model.json"))
    else:
        clf = joblib.load(ART / "model.joblib")
    _model.update(clf=clf, type=metrics["model_type"])


def metrics() -> dict:
    _load()
    return json.loads((ART / "metrics.json").read_text())


def predict(feats: dict):
    """Returns (fraud_probability, top_factors). Factors come from XGBoost SHAP-style contributions."""
    _load()
    X = to_array(feats)
    prob = float(_model["clf"].predict_proba(X)[0, 1])
    contribs = None
    if _model["type"] == "xgboost":
        import xgboost as xgb
        dm = xgb.DMatrix(X, feature_names=FEATURES)
        contribs = _model["clf"].get_booster().predict(dm, pred_contribs=True)[0][:-1]
    else:
        imp = _model["clf"][-1].feature_importances_
        contribs = np.nan_to_num(X[0]) * imp
    order = np.argsort(-contribs)
    top = [{"feature": FEATURES[i], "label": LABELS[FEATURES[i]], "contribution": round(float(contribs[i]), 3)}
           for i in order[:4] if contribs[i] > 0.05]
    return prob, top
