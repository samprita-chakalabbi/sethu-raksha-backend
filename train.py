"""Trains the fraud classifier on a reproducible SYNTHETIC dataset.
Nothing here is derived from real bank fraud data; metrics describe performance on synthetic data only."""
import json
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from .features import FEATURES
from ..utils.config import settings

ART = settings.ARTIFACT_DIR


def synthetic_dataset(n=8000, seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.14).astype(int)
    f = lambda pf, pg: np.where(y == 1, rng.random(n) < pf, rng.random(n) < pg).astype(float)
    ratio = np.where(y == 1, rng.lognormal(1.2, 0.8, n), rng.lognormal(0.0, 0.45, n))
    df = pd.DataFrame({
        "sim_swap_recent": f(0.55, 0.03),
        "new_device": f(0.72, 0.07),
        "pin_reset_recent": f(0.50, 0.04),
        "amount_ratio": ratio,
        "amount_zscore": (ratio - 1) / 0.4 + rng.normal(0, 0.6, n),
        "new_payee": f(0.85, 0.14),
        "unusual_location": f(0.40, 0.08),
        "velocity_24h": np.where(y == 1, rng.poisson(3.2, n), rng.poisson(0.9, n)).astype(float),
        "mule_connection": f(0.30, 0.01),
        "night_hour": f(0.30, 0.06),
    })
    flip = rng.random(n) < 0.03  # label noise so the task is not trivially separable
    df["label"] = np.where(flip, 1 - y, y)
    for col in ("amount_ratio", "amount_zscore", "new_device", "unusual_location"):  # missing data
        df.loc[rng.random(n) < 0.04, col] = np.nan
    return df


def train():
    ART.mkdir(parents=True, exist_ok=True)
    df = synthetic_dataset(seed=settings.SEED)
    X, y = df[FEATURES], df["label"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=settings.SEED)
    model_type = "xgboost"
    try:
        from xgboost import XGBClassifier
        clf = XGBClassifier(n_estimators=250, max_depth=4, learning_rate=0.07, subsample=0.9,
                            colsample_bytree=0.9, eval_metric="logloss", random_state=settings.SEED, n_jobs=1)
        clf.fit(Xtr, ytr)
        clf.save_model(str(ART / "model.json"))
        (ART / "model.joblib").unlink(missing_ok=True)
        importances = clf.feature_importances_
    except Exception as exc:  # fallback keeps the system running with a real trained model
        print(f"XGBoost failed ({exc}); using scikit-learn fallback")
        from sklearn.ensemble import GradientBoostingClassifier
        from sklearn.impute import SimpleImputer
        from sklearn.pipeline import make_pipeline
        clf = make_pipeline(SimpleImputer(strategy="median"), GradientBoostingClassifier(random_state=settings.SEED))
        clf.fit(Xtr, ytr)
        joblib.dump(clf, ART / "model.joblib")
        (ART / "model.json").unlink(missing_ok=True)
        model_type = "sklearn-gradient-boosting"
        importances = clf[-1].feature_importances_
    prob = clf.predict_proba(Xte)[:, 1]
    pred = (prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(yte, pred).ravel()
    metrics = {
        "model_type": model_type, "data": "synthetic (reproducible, seed=%d) - NOT real bank fraud data" % settings.SEED,
        "train_rows": int(len(Xtr)), "test_rows": int(len(Xte)), "fraud_rate": round(float(y.mean()), 3),
        "accuracy": round(accuracy_score(yte, pred), 4), "precision": round(precision_score(yte, pred), 4),
        "recall": round(recall_score(yte, pred), 4), "f1": round(f1_score(yte, pred), 4),
        "roc_auc": round(roc_auc_score(yte, prob), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "feature_importance": {k: round(float(v), 4) for k, v in zip(FEATURES, importances)},
    }
    (ART / "metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
