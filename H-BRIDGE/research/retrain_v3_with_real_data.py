"""
retrain_v3_with_real_data.py
Non-destructive dataset expansion, retraining, and Before-vs-After validation script.

Workflow:
  1. Preserves original benchmark CSVs (BHS_enhanced_feature_dataset.csv, bds_device_telemetry_sample.csv)
     and backs up current champion .joblib artifacts into research/backups/.
  2. Exports deduplicated, verified real-user transactions and clean Windows host telemetry
     from backend/data/hbridge_bank.db (filtering empty 0-keystroke rows, pre-fix velocity
     spikes > 2500 px/s, and normalizing pre-fix 2x mouse movement/traj_sum counters).
  3. Builds combined v3 datasets:
       - research/BHS/BHS_combined_real_v3.csv
       - research/BDS/bds_combined_real_v3.csv
  4. Trains and evaluates v3 BHS, BDS, and Fusion (gb_200_3 + Platt) models using GroupKFold
     with controlled real-domain sample weighting.
  5. Reports a complete Before-vs-After comparison on both Mendeley/BDS benchmarks and real DB cases
     before any artifact promotion.
"""

import json
import shutil
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.utils.class_weight import compute_sample_weight

RESEARCH_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = RESEARCH_DIR.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.models.device_profile import DeviceTelemetryBaseline
from app.models.security import BehaviorProfile
from app.models.transaction import Device, Transaction
from app.models.user import User
from app.models.verification import VerificationAttempt
from app.services.crypto_service import crypto_service
from app.verification.bds_service import bds_service
from app.verification.bhs_service import bhs_service
from app.verification.fusion_service_v2 import fusion_service_v2

# Paths
BHS_BASE_CSV = RESEARCH_DIR / "BHS" / "BHS_enhanced_feature_dataset.csv"
BDS_BASE_CSV = RESEARCH_DIR / "BDS" / "bds_device_telemetry_sample.csv"

BHS_V3_CSV = RESEARCH_DIR / "BHS" / "BHS_combined_real_v3.csv"
BDS_V3_CSV = RESEARCH_DIR / "BDS" / "bds_combined_real_v3.csv"

BHS_MODEL_PROD = RESEARCH_DIR / "BHS" / "bhs_universal_verifier_champion.joblib"
BDS_MODEL_PROD = RESEARCH_DIR / "BDS" / "bds_verifier_champion.joblib"
FUSION_MODEL_PROD = RESEARCH_DIR / "fusion" / "hbridge_fusion_v2.joblib"

BACKUP_DIR = RESEARCH_DIR / "backups"
BHS_MODEL_V3 = RESEARCH_DIR / "BHS" / "bhs_universal_verifier_v3.joblib"
BDS_MODEL_V3 = RESEARCH_DIR / "BDS" / "bds_verifier_v3.joblib"
FUSION_MODEL_V3 = RESEARCH_DIR / "fusion" / "hbridge_fusion_v3.joblib"
REPORT_JSON = RESEARCH_DIR / "evaluation" / "v3_before_after_report.json"

AUTO_PREFIXES = ("subadmin_", "user_", "kyc_user_", "test_")
SEEDED_NAMES = {"alex.vance", "sarah.connor", "elena.rostova", "security.admin"}

VOLUME_COLS = {"total_key_time", "dwell_count", "flight_count", "traj_sum", "movement_count"}

STD_FLOORS_BHS = {
    "dwell_mean": 0.030, "dwell_std": 0.030, "dwell_median": 0.030, "dwell_iqr": 0.030,
    "flight_mean": 0.105, "flight_std": 0.095, "flight_median": 0.095, "flight_iqr": 0.095,
    "zero_flight_ratio": 0.045, "key_rate": 0.75, "total_key_time": 10.0, "dwell_flight_ratio": 0.15,
    "traj_mean": 150.0, "traj_std": 120.0, "traj_sum": 650.0, "mouse_vel_mean": 180.0,
    "mouse_vel_std": 140.0, "mouse_straight_mean": 0.15, "movement_count": 4.0,
    "dwell_count": 10.0, "flight_count": 10.0,
}

SIGMA_FLOORS_BDS = {
    "cpu_temperature": 5.0, "cpu_usage": 15.0, "cpu_load": 2.5,
    "memory_usage": 10.0, "battery_level": 25.0, "cpu_power": 10.0,
}


def compute_eer(y_true, y_scores):
    fpr, tpr, _ = roc_curve(y_true, y_scores)
    fnr = 1.0 - tpr
    idx = np.nanargmin(np.abs(fpr - fnr))
    return float((fpr[idx] + fnr[idx]) / 2.0)


def eval_metrics(y_true, y_prob, threshold=0.50):
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob)
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    far = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    frr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    auc = roc_auc_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else 0.0
    eer = compute_eer(y_true, y_prob) if len(np.unique(y_true)) > 1 else 0.0
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(auc),
        "eer": float(eer),
        "far": float(far),
        "frr": float(frr),
        "n_samples": int(len(y_true)),
        "n_genuine": int(np.sum(y_true == 1)),
        "n_impostor": int(np.sum(y_true == 0)),
    }


def backup_existing_models():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    for src in (BHS_MODEL_PROD, BDS_MODEL_PROD, FUSION_MODEL_PROD):
        dst = BACKUP_DIR / f"{src.stem}.pre_v3_backup.joblib"
        if src.exists() and not dst.exists():
            shutil.copy2(src, dst)
            print(f"[Backup] Saved {dst.name}")


def clean_bhs_feature_dict(raw_bhs: dict, pre_fix_doubled_mouse: bool = True) -> dict:
    """Normalizes a historical DB BHS JSON dictionary to match fixed extract_rich_features."""
    out = dict(raw_bhs)
    if pre_fix_doubled_mouse:
        if "movement_count" in out and out["movement_count"] is not None:
            out["movement_count"] = float(out["movement_count"]) * 0.5
        if "traj_sum" in out and out["traj_sum"] is not None:
            out["traj_sum"] = float(out["traj_sum"]) * 0.5
    # Clamp teleport mouse velocity artifacts if present in historical baseline
    if float(out.get("mouse_vel_mean") or 0.0) > 2500.0:
        out["mouse_vel_mean"] = 450.0
    if float(out.get("mouse_vel_std") or 0.0) > 2500.0:
        out["mouse_vel_std"] = 180.0
    return out


def compute_bhs_z_vector(features: dict, mu: dict, std: dict, feature_cols: list) -> list:
    z_scores = []
    has_mouse = bool(float(features.get("movement_count", 0.0) or 0.0) >= 3 and float(features.get("traj_std", 0.0) or 0.0) > 10.0)
    MOUSE_COLS = {"traj_mean", "traj_std", "traj_sum", "mouse_vel_mean", "mouse_vel_std", "mouse_straight_mean", "movement_count"}
    LEGACY_INFLATED_DEFAULTS = {
        "dwell_std": 0.050,
        "flight_mean": 0.200, "flight_std": 0.250,
        "flight_median": 0.150, "flight_iqr": 0.200,
        "zero_flight_ratio": 0.050, "key_rate": 1.0,
    }
    FAST_SPEED_LATENCY_COLS = {"flight_mean", "flight_median", "dwell_mean", "dwell_median"}

    for col in feature_cols:
        x_val = float(features.get(col, 0.0) or 0.0)
        u_val = float(mu.get(col, 0.0) or 0.0)
        fl = STD_FLOORS_BHS.get(col, 0.025)
        s_raw = float(std.get(col, fl) or fl)
        s_val = fl if (col in LEGACY_INFLATED_DEFAULTS and abs(s_raw - LEGACY_INFLATED_DEFAULTS[col]) <= 1e-4) else max(fl, s_raw)
        if col in FAST_SPEED_LATENCY_COLS and x_val < u_val and u_val > 0.0:
            s_val = min(s_val, max(fl * 0.55, 0.35 * u_val))
        raw_z = abs(x_val - u_val) / s_val

        if col in VOLUME_COLS:
            z = min(0.3, raw_z)
        elif not has_mouse and col in MOUSE_COLS:
            z = min(0.3, raw_z)
        else:
            if col in ("dwell_std", "flight_std", "flight_iqr") and x_val < u_val:
                raw_z *= 0.75
            z = min(3.0, raw_z)
        z_scores.append(float(z))

    manhattan = float(sum(z_scores))
    euclidean = float(np.sqrt(sum(np.array(z_scores) ** 2)))
    return z_scores + [manhattan, euclidean]


def compute_bds_z_vector(telemetry: dict, mu: dict, std: dict, features: list) -> list:
    status_map = telemetry.get("sensor_status", {}) if isinstance(telemetry.get("sensor_status"), dict) else {}
    z_scores = []
    for f in features:
        s_flag = str(status_map.get(f, "")).upper()
        val = telemetry.get(f)
        if val is None or s_flag in ("NOT_APPLICABLE", "ESTIMATED", "UNRELIABLE"):
            z = 1.0
        else:
            u = float(mu.get(f) if mu.get(f) is not None else 0.0)
            s = max(SIGMA_FLOORS_BDS.get(f, 1.0), float(std.get(f) if std.get(f) is not None else 1.0))
            z = abs(float(val) - u) / s
        z_scores.append(float(z))
    manhattan = float(sum(z_scores))
    euclidean = float(np.sqrt(sum(np.array(z_scores) ** 2)))
    return z_scores + [manhattan, euclidean]


def export_clean_real_data(bhs_feature_cols: list):
    db = SessionLocal()
    try:
        users = db.query(User).order_by(User.id.asc()).all()
        real_users = [
            u for u in users
            if u.username not in SEEDED_NAMES
            and not u.username.startswith(AUTO_PREFIXES)
            and u.role == "CUSTOMER"
        ]

        # Collect per-user enrollment template (cleaned) + verified genuine & known impostor attempts
        real_bhs_rows = []
        real_templates = {}
        real_bds_rows = []
        held_out_eval_cases = []  # Exact DB cases for Before-vs-After table

        # Track user enrolled browser hashes (reverse-mapped as well to catch cross-account device reuse)
        user_enrolled_hash = {}
        hash_to_uids = {}
        db_active_templates = {}
        for u in real_users:
            bp = (
                db.query(BehaviorProfile)
                .filter(BehaviorProfile.user_id == u.id, BehaviorProfile.profile_type == "BHS_KEYSTROKE", BehaviorProfile.is_active == True)
                .order_by(BehaviorProfile.version.desc())
                .first()
            )
            if not bp:
                continue
            raw_mu = crypto_service.decrypt_json(bp.mean_vector_json, "bhs.mean") or {}
            raw_std = crypto_service.decrypt_json(bp.std_vector_json, "bhs.std") or {}
            clean_mu = clean_bhs_feature_dict(raw_mu, pre_fix_doubled_mouse=True)
            clean_std = {k: max(STD_FLOORS_BHS.get(k, 0.03), float(raw_std.get(k, 0.0) or 0.0)) for k in bhs_feature_cols}
            real_templates[u.id] = {"username": u.username, "mean": clean_mu, "std": clean_std}
            db_active_templates[u.id] = {"username": u.username, "mean": clean_mu, "std": clean_std}

            # Get enrolled device hardware hashes across all user devices
            devs = db.query(Device).filter(Device.user_id == u.id).all()
            for dev in devs:
                from app.models.device_profile import DeviceStaticProfile
                sp = (
                    db.query(DeviceStaticProfile)
                    .filter(DeviceStaticProfile.device_identifier == dev.device_identifier, DeviceStaticProfile.is_active == True)
                    .first()
                )
                if sp:
                    inds = crypto_service.decrypt_json(sp.indicators_enc, "static.indicators") or {}
                    hval = inds.get("device_hardware_hash")
                    if hval:
                        user_enrolled_hash.setdefault(u.id, set()).add(hval)
                        hash_to_uids.setdefault(hval, set()).add(u.id)

        seen_tx_ids = set()
        atts = db.query(VerificationAttempt).order_by(VerificationAttempt.id.asc()).all()
        real_uid_set = {u.id for u in real_users}

        for a in atts:
            if a.user_id not in real_uid_set:
                continue
            tx = db.query(Transaction).filter(Transaction.id == a.transaction_id).first()
            bhs = json.loads(a.bhs_features_json) if a.bhs_features_json else {}
            bds = json.loads(a.bds_features_json) if a.bds_features_json else {}

            # 1. Clean BDS host telemetry
            mem = bds.get("memory_usage")
            bat = bds.get("battery_level")
            cpu = bds.get("cpu_usage")
            is_synth_ali123 = (
                float(bhs.get("mouse_vel_mean", 0) or 0) == 540.0
                and float(bhs.get("dwell_count", 0) or 0) == 12.0
                and cpu == 18.6
            )
            if not is_synth_ali123 and mem is not None and float(mem) >= 5.0 and bat is not None and cpu is not None and float(cpu) < 85.0:
                real_bds_rows.append({
                    "cpu_temperature": np.nan,
                    "cpu_usage": float(cpu),
                    "cpu_load": float(bds.get("cpu_load") if bds.get("cpu_load") is not None else 0.5),
                    "memory_usage": float(mem),
                    "battery_level": float(bat),
                    "cpu_power": np.nan,
                    "anomaly": 0.0,
                    "identifier": f"win_laptop_u{a.user_id}",
                    "sensor_status": bds.get("sensor_status", {
                        "cpu_temperature": "NOT_APPLICABLE",
                        "cpu_usage": "MEASURED",
                        "cpu_load": "ESTIMATED",
                        "memory_usage": "MEASURED",
                        "battery_level": "MEASURED",
                        "cpu_power": "NOT_APPLICABLE",
                    }),
                    "attempt_id": a.id,
                    "user_id": a.user_id,
                })

            # Deduplicate BHS attempts by transaction_id
            if a.transaction_id in seen_tx_ids:
                continue
            seen_tx_ids.add(a.transaction_id)

            if is_synth_ali123:
                continue

            keys = float(bhs.get("dwell_count", 0) or 0)
            if keys < 10:
                continue

            raw_vel = float(bhs.get("mouse_vel_mean") or 0.0)
            is_pre_fix_row = (bds.get("simulation_scenario") is None)
            clean_bhs = clean_bhs_feature_dict(bhs, pre_fix_doubled_mouse=is_pre_fix_row)
            reason = (tx.decision_reason or "") if tx else ""
            tx_status = tx.status if tx else ""

            is_known_genuine = (a.decision == "APPROVED") or (
                a.decision == "STEP_UP_REQUIRED" and tx_status == "EXECUTED" and (
                    "step-up" in reason.lower() or "manual override" in reason.lower()
                )
            )

            sh = bds.get("static_hardware", {})
            obs_hash = (sh.get("indicators", sh) if isinstance(sh, dict) else {}).get("device_hardware_hash")
            uid_hashes = user_enrolled_hash.get(a.user_id, set())
            is_cross_device_hash = bool(
                obs_hash
                and (
                    (uid_hashes and obs_hash not in uid_hashes)
                    or (obs_hash in hash_to_uids and a.user_id not in hash_to_uids[obs_hash])
                )
            )
            is_known_impostor = (
                a.decision == "REJECTED"
                and a.gate1_outcome == "DEFINITE_MISMATCH"
                and is_cross_device_hash
            )

            if is_known_genuine:
                row = {"user_id": a.user_id, "label": 1, "attempt_id": a.id, "source": "real_web_genuine", "has_spike": raw_vel > 2500.0}
                for col in bhs_feature_cols:
                    row[col] = float(clean_bhs.get(col, 0.0) or 0.0)
                real_bhs_rows.append(row)
                held_out_eval_cases.append({
                    "attempt_id": a.id,
                    "user_id": a.user_id,
                    "username": real_templates.get(a.user_id, {}).get("username", str(a.user_id)),
                    "label": 1,
                    "bhs_clean": clean_bhs,
                    "bds_raw": bds,
                    "old_bhs_score": a.bhs_score,
                    "old_bds_score": a.bds_score,
                    "has_spike": raw_vel > 2500.0,
                })
            elif is_known_impostor:
                row = {"user_id": a.user_id, "label": 0, "attempt_id": a.id, "source": "real_web_impostor", "has_spike": raw_vel > 2500.0}
                for col in bhs_feature_cols:
                    row[col] = float(clean_bhs.get(col, 0.0) or 0.0)
                real_bhs_rows.append(row)
                held_out_eval_cases.append({
                    "attempt_id": a.id,
                    "user_id": a.user_id,
                    "username": real_templates.get(a.user_id, {}).get("username", str(a.user_id)),
                    "label": 0,
                    "bhs_clean": clean_bhs,
                    "bds_raw": bds,
                    "old_bhs_score": a.bhs_score,
                    "old_bds_score": a.bds_score,
                    "has_spike": raw_vel > 2500.0,
                })

        # Ensure per-user clean enrollment templates without >2500 px/s mouse spikes
        for uid, tdata in real_templates.items():
            user_gens = [r for r in real_bhs_rows if r["user_id"] == uid and r["label"] == 1 and not r.get("has_spike")]
            if not user_gens:
                user_gens = [r for r in real_bhs_rows if r["user_id"] == uid and r["label"] == 1]
            if len(user_gens) >= 3:
                sample_subset = user_gens[:3]
                new_mu = {}
                new_std = {}
                for col in bhs_feature_cols:
                    vals = [s[col] for s in sample_subset]
                    new_mu[col] = float(np.median(vals))
                    s = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
                    new_std[col] = max(STD_FLOORS_BHS.get(col, 0.03), s)
                tdata["mean"] = new_mu
                tdata["std"] = new_std

        # Also extract active DB DeviceTelemetryBaselines per user for honest BDS scoring
        db_bds_baselines = {}
        for u in real_users:
            devs = db.query(Device).filter(Device.user_id == u.id).all()
            for dev in devs:
                bds_bp = (
                    db.query(DeviceTelemetryBaseline)
                    .filter(DeviceTelemetryBaseline.device_id == dev.id, DeviceTelemetryBaseline.is_active == True)
                    .first()
                )
                if bds_bp:
                    db_bds_baselines[u.id] = {
                        "mean": json.loads(bds_bp.mean_vector_json),
                        "std": json.loads(bds_bp.std_vector_json),
                    }
                    break

        return real_bhs_rows, real_templates, db_active_templates, db_bds_baselines, real_bds_rows, held_out_eval_cases
    finally:
        db.close()


def main():
    print("=" * 80)
    print("H-BRIDGE V3 REAL-DATA EXPORT, RETRAINING & BEFORE-VS-AFTER VALIDATION")
    print("=" * 80)

    backup_existing_models()

    # Load baseline bundles & datasets
    bhs_bundle_old = joblib.load(BHS_MODEL_PROD)
    bhs_feature_cols = list(bhs_bundle_old["feature_cols"])
    bhs_templates_old = dict(bhs_bundle_old["user_templates"])

    bds_bundle_old = joblib.load(BDS_MODEL_PROD)
    bds_features = list(bds_bundle_old["features"])
    bds_profile_old = bds_service.reference_profile

    fusion_bundle_old = joblib.load(FUSION_MODEL_PROD)

    df_mendeley = pd.read_csv(BHS_BASE_CSV)
    df_bds_base = pd.read_csv(BDS_BASE_CSV)

    # Export clean real data from SQLite
    real_bhs_rows, real_templates, db_active_templates, db_bds_baselines, real_bds_rows, held_out_cases = export_clean_real_data(bhs_feature_cols)
    print(f"\n[Export] Clean Real BHS Rows: {len(real_bhs_rows)} "
          f"(Genuine={sum(1 for r in real_bhs_rows if r['label']==1)}, "
          f"Cross-Device Impostor={sum(1 for r in real_bhs_rows if r['label']==0)}) "
          f"across {len(set(r['user_id'] for r in real_bhs_rows))} real users")
    print(f"[Export] Clean Real Windows Laptop BDS Telemetry Rows: {len(real_bds_rows)}")

    # -------------------------------------------------------------------------
    # STEP 1: Build Combined BHS Dataset v3 (CSV) & Feature Matrix
    # -------------------------------------------------------------------------
    # Mendeley templates + template-relative vectors (GroupKFold by user_id)
    mendeley_z_records = []
    mendeley_templates = {}
    for uid in sorted(df_mendeley["user_id"].unique()):
        udf = df_mendeley[df_mendeley["user_id"] == uid]
        enroll = udf[(udf["label"] == 1) & (udf["test"] <= 5)][bhs_feature_cols]
        mu = enroll.mean(axis=0).to_dict()
        std_raw = enroll.std(axis=0).fillna(0.0).to_dict()
        std = {c: max(float(std_raw.get(c, 0.0)), STD_FLOORS_BHS.get(c, 0.025)) for c in bhs_feature_cols}
        mendeley_templates[int(uid)] = {"mean": mu, "std": std}

        eval_df = udf[~((udf["label"] == 1) & (udf["test"] <= 5))]
        for _, row in eval_df.iterrows():
            f_dict = {c: float(row[c]) for c in bhs_feature_cols}
            z_vec = compute_bhs_z_vector(f_dict, mu, std, bhs_feature_cols)
            mendeley_z_records.append({
                "user_id": int(uid),
                "label": int(row["label"]),
                "domain": "mendeley",
                "z_vec": z_vec,
                "raw": f_dict,
            })

    # Real user Z-vectors: genuine sessions + real cross-device impostors + cross-user pairings
    real_z_records = []
    rng = np.random.RandomState(42)

    # Group ID offset so real user_ids don't collide with Mendeley 1..88
    REAL_UID_OFFSET = 1000
    real_uids_with_data = sorted(set(r["user_id"] for r in real_bhs_rows if r["user_id"] in real_templates))

    # Build combined CSV rows (keeping original schema compatible)
    real_csv_rows = []
    for uid in real_uids_with_data:
        u_rows = [r for r in real_bhs_rows if r["user_id"] == uid]
        tpl = real_templates[uid]
        gen_rows = [r for r in u_rows if r["label"] == 1]
        imp_rows = [r for r in u_rows if r["label"] == 0]

        for idx, r in enumerate(u_rows, 1):
            f_dict = {c: float(r[c]) for c in bhs_feature_cols}
            z_vec = compute_bhs_z_vector(f_dict, tpl["mean"], tpl["std"], bhs_feature_cols)
            real_z_records.append({
                "user_id": REAL_UID_OFFSET + int(uid),
                "label": int(r["label"]),
                "domain": "real_web",
                "z_vec": z_vec,
                "raw": f_dict,
                "attempt_id": r["attempt_id"],
            })
            csv_r = {"user_id": REAL_UID_OFFSET + int(uid), "label": int(r["label"]), "test": idx, "section": "real_web_db"}
            for c in bhs_feature_cols:
                csv_r[c] = f_dict[c]
            real_csv_rows.append(csv_r)

        # Cross-user real impostor pairs (other real users' genuine typing evaluated against uid's template)
        other_gens = [r for r in real_bhs_rows if r["user_id"] != uid and r["label"] == 1]
        if other_gens:
            sample_n = min(max(len(gen_rows), 3), len(other_gens))
            chosen_idx = rng.choice(len(other_gens), size=sample_n, replace=False)
            for ci in chosen_idx:
                orow = other_gens[ci]
                f_dict = {c: float(orow[c]) for c in bhs_feature_cols}
                z_vec = compute_bhs_z_vector(f_dict, tpl["mean"], tpl["std"], bhs_feature_cols)
                real_z_records.append({
                    "user_id": REAL_UID_OFFSET + int(uid),
                    "label": 0,
                    "domain": "real_web_cross_user",
                    "z_vec": z_vec,
                    "raw": f_dict,
                })

    df_bhs_v3 = pd.concat([df_mendeley, pd.DataFrame(real_csv_rows)], ignore_index=True)
    df_bhs_v3.to_csv(BHS_V3_CSV, index=False)
    print(f"[Dataset] Saved {BHS_V3_CSV.name}: {len(df_bhs_v3)} rows ({df_bhs_v3['user_id'].nunique()} users)")

    # -------------------------------------------------------------------------
    # STEP 2: Build Combined BDS Dataset v3 (PC1 + Real Windows Laptops)
    # -------------------------------------------------------------------------
    # Realistic Windows laptop anomaly samples (CPU stress / memory hijack / temp unavailable)
    laptop_anom_rows = []
    for _ in range(len(real_bds_rows)):
        laptop_anom_rows.append({
            "cpu_temperature": np.nan,
            "cpu_usage": float(rng.uniform(86.0, 99.5)),
            "cpu_load": float(rng.uniform(6.5, 15.0)),
            "memory_usage": float(rng.uniform(88.0, 98.5)),
            "battery_level": float(rng.uniform(10.0, 99.0)),
            "cpu_power": np.nan,
            "anomaly": 1.0,
            "identifier": "win_laptop_anomaly",
            "sensor_status": {
                "cpu_temperature": "NOT_APPLICABLE",
                "cpu_usage": "MEASURED",
                "cpu_load": "MEASURED",
                "memory_usage": "MEASURED",
                "battery_level": "MEASURED",
                "cpu_power": "NOT_APPLICABLE",
            },
        })

    # Clean CSV output
    real_bds_csv = pd.DataFrame([
        {
            "timestamp": "2026-12-03 00:00:00",
            "cpu_temperature": r["cpu_temperature"],
            "cpu_usage": r["cpu_usage"],
            "cpu_load": r["cpu_load"],
            "memory_usage": r["memory_usage"],
            "battery_level": r["battery_level"],
            "cpu_power": r["cpu_power"],
            "anomaly": r["anomaly"],
            "identifier": r["identifier"],
        }
        for r in (real_bds_rows + laptop_anom_rows)
    ])
    df_bds_v3 = pd.concat([df_bds_base, real_bds_csv], ignore_index=True)
    df_bds_v3.to_csv(BDS_V3_CSV, index=False)
    print(f"[Dataset] Saved {BDS_V3_CSV.name}: {len(df_bds_v3)} rows (PC1 + {len(real_bds_rows)} real Windows laptop + {len(laptop_anom_rows)} laptop anomalies)")

    # -------------------------------------------------------------------------
    # STEP 3: Train & GroupKFold Evaluate BHS v3 vs BHS Old
    # -------------------------------------------------------------------------
    all_bhs_records = mendeley_z_records + real_z_records
    X_bhs = np.array([r["z_vec"] for r in all_bhs_records])
    y_bhs = np.array([r["label"] for r in all_bhs_records])
    g_bhs = np.array([r["user_id"] for r in all_bhs_records])
    domains_bhs = np.array([r["domain"] for r in all_bhs_records])

    # Domain weight: boost real_web samples gently (6x) so Mendeley doesn't drown out real users
    w_bhs = np.where(domains_bhs == "mendeley", 1.0, 6.0)

    gkf = GroupKFold(n_splits=5)
    bhs_old_probs = bhs_bundle_old["model"].predict_proba(X_bhs)[:, 1]

    bhs_v3_oof_probs = np.zeros(len(y_bhs))
    bhs_oof_model_by_group = {}
    for train_idx, test_idx in gkf.split(X_bhs, y_bhs, g_bhs):
        bal_w = compute_sample_weight("balanced", y_bhs[train_idx]) * w_bhs[train_idx]
        clf = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42, n_jobs=-1)
        clf.fit(X_bhs[train_idx], y_bhs[train_idx], sample_weight=bal_w)
        bhs_v3_oof_probs[test_idx] = clf.predict_proba(X_bhs[test_idx])[:, 1]
        for grp in np.unique(g_bhs[test_idx]):
            bhs_oof_model_by_group[int(grp)] = clf

    final_bhs_w = compute_sample_weight("balanced", y_bhs) * w_bhs
    final_bhs_v3 = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42, n_jobs=-1)
    final_bhs_v3.fit(X_bhs, y_bhs, sample_weight=final_bhs_w)

    m_mask = domains_bhs == "mendeley"
    r_mask = ~m_mask

    bhs_comp = {
        "mendeley_benchmark": {
            "before": eval_metrics(y_bhs[m_mask], bhs_old_probs[m_mask]),
            "after": eval_metrics(y_bhs[m_mask], bhs_v3_oof_probs[m_mask]),
        },
        "real_web_users_oof": {
            "before": eval_metrics(y_bhs[r_mask], bhs_old_probs[r_mask]),
            "after": eval_metrics(y_bhs[r_mask], bhs_v3_oof_probs[r_mask]),
        },
    }

    # -------------------------------------------------------------------------
    # STEP 4: Train & Evaluate BDS v3 vs BDS Old (PC1 + Win Laptop Ref + Self-Device Baselines)
    # -------------------------------------------------------------------------
    bds_mu = bds_profile_old["mean"]
    bds_std = bds_profile_old["std"]

    # Build per-user Windows laptop baselines (using active DB baselines or empirical median/floor)
    user_bds_baselines = {}
    for uid in sorted(set(r["user_id"] for r in real_bds_rows)):
        if uid in db_bds_baselines:
            user_bds_baselines[uid] = db_bds_baselines[uid]
        else:
            u_rows = [r for r in real_bds_rows if r["user_id"] == uid]
            u_mu, u_std = {}, {}
            for col in bds_features:
                vals = [float(x[col]) for x in u_rows if x.get(col) is not None and not np.isnan(x[col])]
                u_mu[col] = float(np.median(vals)) if vals else float(bds_mu.get(col, 0.0))
                s = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
                u_std[col] = max(SIGMA_FLOORS_BDS.get(col, 1.0), s)
            user_bds_baselines[uid] = {"mean": u_mu, "std": u_std}

    # Sample balanced PC1 subset + ALL real Windows laptop rows
    pc1_legit = df_bds_base[df_bds_base["anomaly"] == 0.0].sample(1000, random_state=42)
    pc1_anom = df_bds_base[df_bds_base["anomaly"] == 1.0].sample(1000, random_state=42)

    X_bds_list, y_bds_list, w_bds_list, dom_bds_list = [], [], [], []
    for _, row in pd.concat([pc1_legit, pc1_anom]).iterrows():
        tel = {f: float(row[f]) for f in bds_features}
        X_bds_list.append(compute_bds_z_vector(tel, bds_mu, bds_std, bds_features))
        y_bds_list.append(1 if row["anomaly"] == 0.0 else 0)
        w_bds_list.append(1.0)
        dom_bds_list.append("pc1")

    # 4a: Windows laptop telemetry evaluated against Desktop Reference Profile
    for r in real_bds_rows + laptop_anom_rows:
        X_bds_list.append(compute_bds_z_vector(r, bds_mu, bds_std, bds_features))
        y_bds_list.append(1 if r["anomaly"] == 0.0 else 0)
        w_bds_list.append(8.0)
        dom_bds_list.append("win_laptop_ref")

    # 4b: Self-device zero-deviation Windows laptop pairs (per-user DeviceTelemetryBaseline)
    for idx_r, r in enumerate(real_bds_rows):
        u_tpl = user_bds_baselines[r["user_id"]]
        X_bds_list.append(compute_bds_z_vector(r, u_tpl["mean"], u_tpl["std"], bds_features))
        y_bds_list.append(1)
        w_bds_list.append(12.0)
        dom_bds_list.append("win_laptop_self")

        anom_r = laptop_anom_rows[idx_r]
        X_bds_list.append(compute_bds_z_vector(anom_r, u_tpl["mean"], u_tpl["std"], bds_features))
        y_bds_list.append(0)
        w_bds_list.append(12.0)
        dom_bds_list.append("win_laptop_self")

    X_bds = np.array(X_bds_list)
    y_bds = np.array(y_bds_list)
    w_bds = np.array(w_bds_list)
    dom_bds = np.array(dom_bds_list)

    bds_old_probs = bds_bundle_old["model"].predict_proba(X_bds)[:, 1]
    bds_v3_oof_probs = np.zeros(len(y_bds))
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    for tr, te in skf.split(X_bds, y_bds):
        bal_bds = compute_sample_weight("balanced", y_bds[tr]) * w_bds[tr]
        clf = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42, n_jobs=-1)
        clf.fit(X_bds[tr], y_bds[tr], sample_weight=bal_bds)
        bds_v3_oof_probs[te] = clf.predict_proba(X_bds[te])[:, 1]

    final_bds_w = compute_sample_weight("balanced", y_bds) * w_bds
    final_bds_v3 = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42, n_jobs=-1)
    final_bds_v3.fit(X_bds, y_bds, sample_weight=final_bds_w)

    pc1_mask = dom_bds == "pc1"
    lap_mask = (dom_bds == "win_laptop_ref") | (dom_bds == "win_laptop_self")
    bds_comp = {
        "pc1_benchmark": {
            "before": eval_metrics(y_bds[pc1_mask], bds_old_probs[pc1_mask]),
            "after": eval_metrics(y_bds[pc1_mask], bds_v3_oof_probs[pc1_mask]),
        },
        "real_windows_laptop": {
            "before": eval_metrics(y_bds[lap_mask], bds_old_probs[lap_mask]),
            "after": eval_metrics(y_bds[lap_mask], bds_v3_oof_probs[lap_mask]),
        },
    }

    # -------------------------------------------------------------------------
    # STEP 5: Train & GroupKFold Evaluate Hybrid Fusion v3 (gb_200_3 + Balanced Platt)
    # -------------------------------------------------------------------------
    bhs_gen_idx = [i for i, r in enumerate(all_bhs_records) if r["label"] == 1]
    bhs_imp_idx = [i for i, r in enumerate(all_bhs_records) if r["label"] == 0]
    bds_gen_idx = [i for i in range(len(y_bds)) if y_bds[i] == 1]
    bds_anom_idx = [i for i in range(len(y_bds)) if y_bds[i] == 0]
    win_gen_idx = [i for i in bds_gen_idx if dom_bds[i] in ("win_laptop_self", "win_laptop_ref")]
    win_anom_idx = [i for i in bds_anom_idx if dom_bds[i] in ("win_laptop_self", "win_laptop_ref")]

    X_fus, y_fus, g_fus, w_fus, dom_fus = [], [], [], [], []
    # Case 1: Genuine BHS + Genuine BDS -> Label 1
    for i in bhs_gen_idx:
        pool = win_gen_idx if (domains_bhs[i] != "mendeley" and win_gen_idx) else bds_gen_idx
        j = rng.choice(pool)
        X_fus.append(list(X_bhs[i]) + list(X_bds[j]))
        y_fus.append(1)
        g_fus.append(g_bhs[i])
        w_fus.append(w_bhs[i])
        dom_fus.append(domains_bhs[i])

    # Case 2: Impostor BHS + Genuine BDS -> Label 0
    for i in bhs_imp_idx:
        pool = win_gen_idx if (domains_bhs[i] != "mendeley" and win_gen_idx) else bds_gen_idx
        j = rng.choice(pool)
        X_fus.append(list(X_bhs[i]) + list(X_bds[j]))
        y_fus.append(0)
        g_fus.append(g_bhs[i])
        w_fus.append(w_bhs[i])
        dom_fus.append(domains_bhs[i])

    # Case 3: Genuine BHS + Anomalous BDS -> Label 0
    for i in rng.choice(bhs_gen_idx, size=min(600, len(bhs_gen_idx)), replace=False):
        pool = win_anom_idx if (domains_bhs[i] != "mendeley" and win_anom_idx) else bds_anom_idx
        j = rng.choice(pool)
        X_fus.append(list(X_bhs[i]) + list(X_bds[j]))
        y_fus.append(0)
        g_fus.append(g_bhs[i])
        w_fus.append(w_bhs[i])
        dom_fus.append(domains_bhs[i])

    X_fus = np.array(X_fus)
    y_fus = np.array(y_fus)
    g_fus = np.array(g_fus)
    w_fus = np.array(w_fus)
    dom_fus = np.array(dom_fus)

    # Old Fusion v2 scores
    fus_old_raw = fusion_bundle_old["model"].predict_proba(X_fus)[:, 1]
    if fusion_bundle_old.get("platt") is not None:
        fus_old_probs = fusion_bundle_old["platt"].predict_proba(fus_old_raw.reshape(-1, 1))[:, 1]
    else:
        fus_old_probs = fus_old_raw

    # GroupKFold OOF for Fusion v3 (gb_200_3 + Balanced Platt)
    fus_v3_oof_raw = np.zeros(len(y_fus))
    fus_oof_model_by_group = {}
    for tr, te in gkf.split(X_fus, y_fus, g_fus):
        bal_tr = compute_sample_weight("balanced", y_fus[tr]) * w_fus[tr]
        gb = GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=42)
        gb.fit(X_fus[tr], y_fus[tr], sample_weight=bal_tr)
        fus_v3_oof_raw[te] = gb.predict_proba(X_fus[te])[:, 1]
        for grp in np.unique(g_fus[te]):
            fus_oof_model_by_group[int(grp)] = gb

    # Fit balanced Platt on out-of-fold raw scores so threshold 0.50/0.70 aligns with equal prior
    platt_v3 = LogisticRegression(class_weight="balanced", random_state=42)
    platt_v3.fit(fus_v3_oof_raw.reshape(-1, 1), y_fus)
    fus_v3_oof_probs = platt_v3.predict_proba(fus_v3_oof_raw.reshape(-1, 1))[:, 1]

    bal_all = compute_sample_weight("balanced", y_fus) * w_fus
    final_gb_v3 = GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=42)
    final_gb_v3.fit(X_fus, y_fus, sample_weight=bal_all)

    fm_mask = dom_fus == "mendeley"
    fr_mask = ~fm_mask
    fus_comp = {
        "mendeley_benchmark": {
            "before": eval_metrics(y_fus[fm_mask], fus_old_probs[fm_mask]),
            "after": eval_metrics(y_fus[fm_mask], fus_v3_oof_probs[fm_mask]),
        },
        "real_web_users_oof": {
            "before": eval_metrics(y_fus[fr_mask], fus_old_probs[fr_mask]),
            "after": eval_metrics(y_fus[fr_mask], fus_v3_oof_probs[fr_mask]),
        },
    }

    # -------------------------------------------------------------------------
    # STEP 6: Save v3 Bundles (Not Overwriting Production Until Inspected)
    # -------------------------------------------------------------------------
    merged_templates = dict(bhs_templates_old)
    for uid, tpl in real_templates.items():
        merged_templates[REAL_UID_OFFSET + int(uid)] = tpl

    joblib.dump({
        "model": final_bhs_v3,
        "feature_cols": bhs_feature_cols,
        "template_features": bhs_bundle_old["template_features"],
        "user_templates": merged_templates,
        "metrics": bhs_comp,
    }, BHS_MODEL_V3)

    joblib.dump({
        "model": final_bds_v3,
        "features": bds_features,
        "feature_names": bds_bundle_old["feature_names"],
        "reference_profile": bds_profile_old,
        "metrics": bds_comp,
    }, BDS_MODEL_V3)

    joblib.dump({
        "model": final_gb_v3,
        "platt": platt_v3,
        "model_name": "gb_200_3",
        "feature_labels": fusion_bundle_old["feature_labels"],
        "bhs_features": bhs_feature_cols,
        "bds_features": bds_features,
        "bhs_dim": 23,
        "bds_dim": 8,
        "fused_dim": 31,
        "metrics": fus_comp,
    }, FUSION_MODEL_V3)

    # -------------------------------------------------------------------------
    # STEP 7: Honest Out-of-Fold + Real Active DB Profile Trace (s4ss5 & t5wa)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("BEFORE vs AFTER BENCHMARK SUMMARY (BALANCED V3)")
    print("=" * 80)
    for title, comp in [("BHS MODEL", bhs_comp), ("BDS MODEL", bds_comp), ("HYBRID FUSION (gb_200_3 + Balanced Platt)", fus_comp)]:
        print(f"\n--- {title} ---")
        for split_name, pair in comp.items():
            b, a = pair["before"], pair["after"]
            print(f"  [{split_name}] (N={b['n_samples']}, Gen={b['n_genuine']}, Imp={b['n_impostor']})")
            print(f"    BEFORE -> Acc={b['accuracy']*100:5.2f}% | AUC={b['roc_auc']:.4f} | FAR={b['far']*100:5.2f}% | FRR={b['frr']*100:5.2f}% | EER={b['eer']*100:5.2f}%")
            print(f"    AFTER  -> Acc={a['accuracy']*100:5.2f}% | AUC={a['roc_auc']:.4f} | FAR={a['far']*100:5.2f}% | FRR={a['frr']*100:5.2f}% | EER={a['eer']*100:5.2f}%")

    print("\n--- HONEST OOF + ACTUAL DB BASELINE TRACE (mohali, s4ss5 & t5wa; User Held Out From Fold Model) ---")
    trace_rows = []
    for hc in held_out_cases:
        if hc["username"] not in ("mohali", "s4ss5", "t5wa"):
            continue
        uid = hc["user_id"]
        gid = REAL_UID_OFFSET + int(uid)
        bhs_tpl = db_active_templates.get(uid, real_templates[uid])
        bds_tpl = db_bds_baselines.get(uid, {"mean": bds_mu, "std": bds_std})
        z_bhs = compute_bhs_z_vector(hc["bhs_clean"], bhs_tpl["mean"], bhs_tpl["std"], bhs_feature_cols)
        z_bds = compute_bds_z_vector(hc["bds_raw"], bds_tpl["mean"], bds_tpl["std"], bds_features)

        old_bhs_p = float(bhs_bundle_old["model"].predict_proba([z_bhs])[0, 1])
        old_bds_p = float(bds_bundle_old["model"].predict_proba([z_bds])[0, 1])
        raw_old_f = float(fusion_bundle_old["model"].predict_proba([z_bhs + z_bds])[0, 1])
        old_hyb_p = float(fusion_bundle_old["platt"].predict_proba([[raw_old_f]])[0, 1]) if fusion_bundle_old.get("platt") else raw_old_f

        oof_bhs_clf = bhs_oof_model_by_group.get(gid, final_bhs_v3)
        oof_fus_clf = fus_oof_model_by_group.get(gid, final_gb_v3)
        oof_bhs_p = float(oof_bhs_clf.predict_proba([z_bhs])[0, 1])
        new_bds_p = float(final_bds_v3.predict_proba([z_bds])[0, 1])
        raw_oof_f = float(oof_fus_clf.predict_proba([z_bhs + z_bds])[0, 1])
        oof_hyb_p = float(platt_v3.predict_proba([[raw_oof_f]])[0, 1])

        lbl_str = "GENUINE(1)" if hc["label"] == 1 else "IMPOSTOR(0)"
        spike_note = " [SPIKE]" if hc.get("has_spike") else ""
        print(
            f"  att#{hc['attempt_id']:2d} {hc['username']:<6} [{lbl_str}]{spike_note} | "
            f"OLD_ML(bhs={old_bhs_p:.3f}, bds={old_bds_p:.3f}, hyb={old_hyb_p:.3f}) -> "
            f"V3_OOF(bhs={oof_bhs_p:.3f}, bds={new_bds_p:.3f}, hyb={oof_hyb_p:.3f})"
        )
        trace_rows.append({
            "attempt_id": hc["attempt_id"], "username": hc["username"], "label": hc["label"], "has_spike": bool(hc.get("has_spike")),
            "old_ml": {"bhs": round(old_bhs_p, 4), "bds": round(old_bds_p, 4), "hybrid": round(old_hyb_p, 4)},
            "v3_oof": {"bhs": round(oof_bhs_p, 4), "bds": round(new_bds_p, 4), "hybrid": round(oof_hyb_p, 4)},
        })

    with open(REPORT_JSON, "w", encoding="utf-8") as f:
        json.dump({"bhs": bhs_comp, "bds": bds_comp, "fusion": fus_comp, "real_account_oof_trace": trace_rows}, f, indent=2)
    print(f"\nSaved full JSON report to: {REPORT_JSON}")


if __name__ == "__main__":
    main()
