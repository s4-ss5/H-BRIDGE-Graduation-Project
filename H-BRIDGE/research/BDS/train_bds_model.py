"""
train_bds_model.py
Trains the Behavioral Device Signature (BDS) Champion Verifier Model.
Evaluates hardware and system activity telemetry:
- cpu_temperature
- cpu_usage
- cpu_load
- memory_usage
- battery_level
- cpu_power
Generates:
- Baseline device reference profile (mu, sigma)
- Deviations (Z-scores, Mahalanobis/Euclidean distance)
- Champion ExtraTrees/RandomForest Verifier
- Serialized model artifact: bds_verifier_champion.joblib
"""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix
)
from sklearn.model_selection import StratifiedKFold

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "bds_device_telemetry_sample.csv"
MODEL_OUTPUT_PATH = BASE_DIR / "bds_verifier_champion.joblib"
PROFILE_OUTPUT_PATH = BASE_DIR / "device_reference_profiles.json"

FEATURES = [
    "cpu_temperature",
    "cpu_usage",
    "cpu_load",
    "memory_usage",
    "battery_level",
    "cpu_power"
]

def main():
    print("=" * 70)
    print("TRAINING BEHAVIORAL DEVICE SIGNATURE (BDS) VERIFIER")
    print("=" * 70)

    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Missing dataset at {DATASET_PATH}")

    df = pd.read_csv(DATASET_PATH)
    print(f"Loaded dataset: {df.shape[0]} samples, {df.shape[1]} columns")

    # Clean missing / infs
    df = df.dropna(subset=FEATURES + ["anomaly"])
    for f in FEATURES:
        df[f] = pd.to_numeric(df[f], errors="coerce").fillna(df[f].median())

    # Build reference profile from legitimate device activity (anomaly == 0)
    legit_df = df[df["anomaly"] == 0.0]
    profile = {
        "device_id": "DEV_PRIMARY_DESKTOP",
        "description": "Authorized Primary Desktop Workstation",
        "mean": {f: float(legit_df[f].mean()) for f in FEATURES},
        "std": {f: float(max(1e-3, legit_df[f].std())) for f in FEATURES},
        "quantiles": {
            f: {
                "q25": float(legit_df[f].quantile(0.25)),
                "q50": float(legit_df[f].median()),
                "q75": float(legit_df[f].quantile(0.75))
            } for f in FEATURES
        }
    }

    with open(PROFILE_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({"DEV_PRIMARY_DESKTOP": profile}, f, indent=2)
    print(f"Saved device baseline profile to: {PROFILE_OUTPUT_PATH}")

    # Compute Z-scores relative to reference profile
    z_matrix = []
    for _, row in df.iterrows():
        z_row = []
        for f in FEATURES:
            u = profile["mean"][f]
            s = profile["std"][f]
            z_row.append(abs(float(row[f]) - u) / s)
        manhattan = sum(z_row)
        euclidean = np.sqrt(sum(np.array(z_row) ** 2))
        z_matrix.append(z_row + [manhattan, euclidean])

    z_matrix = np.array(z_matrix)
    # Binary label: 1 = Authentic / Legitimate (anomaly == 0), 0 = Anomaly / Compromised (anomaly == 1)
    y = (df["anomaly"].values == 0.0).astype(int)

    feature_names = [f + "_z" for f in FEATURES] + ["manhattan_dist", "euclidean_dist"]

    print(f"Constructed BDS feature matrix: {z_matrix.shape}")
    print(f"Class distribution: Genuine = {np.sum(y == 1)}, Anomaly/Impostor = {np.sum(y == 0)}")

    # 5-Fold Cross Validation
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    accs, precs, recs, f1s, aucs = [], [], [], [], []

    for fold, (train_idx, test_idx) in enumerate(skf.split(z_matrix, y), 1):
        clf = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42, n_jobs=-1)
        clf.fit(z_matrix[train_idx], y[train_idx])
        y_pred = clf.predict(z_matrix[test_idx])
        y_prob = clf.predict_proba(z_matrix[test_idx])[:, 1]

        accs.append(accuracy_score(y[test_idx], y_pred))
        precs.append(precision_score(y[test_idx], y_pred))
        recs.append(recall_score(y[test_idx], y_pred))
        f1s.append(f1_score(y[test_idx], y_pred))
        aucs.append(roc_auc_score(y[test_idx], y_prob))

    print("-" * 70)
    print(f"BDS 5-Fold Cross-Validation Results:")
    print(f"  Accuracy:  {np.mean(accs):.4f} (+/- {np.std(accs):.4f})")
    print(f"  Precision: {np.mean(precs):.4f} (+/- {np.std(precs):.4f})")
    print(f"  Recall:    {np.mean(recs):.4f} (+/- {np.std(recs):.4f})")
    print(f"  F1-Score:  {np.mean(f1s):.4f} (+/- {np.std(f1s):.4f})")
    print(f"  ROC-AUC:   {np.mean(aucs):.4f} (+/- {np.std(aucs):.4f})")

    # Fit final champion model on all data
    champion_bds = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42, n_jobs=-1)
    champion_bds.fit(z_matrix, y)

    y_final_pred = champion_bds.predict(z_matrix)
    cm = confusion_matrix(y, y_final_pred)
    tn, fp, fn, tp = cm.ravel()
    far = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    frr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    print(f"  Final FAR (False Acceptance): {far * 100:.2f}%")
    print(f"  Final FRR (False Rejection):  {frr * 100:.2f}%")

    bundle = {
        "model": champion_bds,
        "features": FEATURES,
        "feature_names": feature_names,
        "reference_profile": profile,
        "metrics": {
            "accuracy": float(np.mean(accs)),
            "precision": float(np.mean(precs)),
            "recall": float(np.mean(recs)),
            "f1_score": float(np.mean(f1s)),
            "roc_auc": float(np.mean(aucs)),
            "far": float(far),
            "frr": float(frr)
        }
    }

    joblib.dump(bundle, MODEL_OUTPUT_PATH)
    print(f"Serialized BDS Champion model bundle to: {MODEL_OUTPUT_PATH}")
    print("=" * 70)

if __name__ == "__main__":
    main()
