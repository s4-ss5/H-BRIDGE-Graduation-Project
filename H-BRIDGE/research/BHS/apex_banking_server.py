#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
apex_banking_server.py

Interactive FinTech Banking Portal with Behavioral Biometric Fraud Protection.
Zero-Intrusion Architecture:
- Normal navigation (balances, transactions, account settings) is strictly UNTRACKED.
- Keystroke dynamics and mouse trajectories are ONLY captured when a Sensitive Wire Transfer is initiated
  or during Real-User Enrollment.
- Uses the Champion Universal Verifier Model (bhs_universal_verifier_champion.joblib) to verify in real-time (~2ms).
- Supports both pre-enrolled card accounts (CDID0001 - CDID0088) and dynamic enrollment of real human users:
  * Saves real user raw events into raw_kmt_dataset/raw_kmt_user_{id}.json
  * Appends extracted 21 biometric features to BHS_enhanced_feature_dataset.csv
  * Saves baseline template (mu, sigma) to custom_user_templates.json
"""

import json
import math
import re
import time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import joblib
import numpy as np
import openpyxl
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
MODEL_FILE = BASE_DIR / "bhs_universal_verifier_champion.joblib"
DATASET_CSV = BASE_DIR / "BHS_enhanced_feature_dataset.csv"
RAW_DIR = BASE_DIR / "raw_kmt_dataset"
CUSTOM_TEMPLATES_FILE = BASE_DIR / "custom_user_templates.json"

# Load Champion Model bundle
if not MODEL_FILE.exists():
    raise FileNotFoundError(f"Missing champion model: {MODEL_FILE}")

bundle = joblib.load(MODEL_FILE)

# Empirical Bayes regularized variance floors derived from the 88-user benchmark dataset
POP_PRIORS = {
    'dwell_mean': 0.008, 'dwell_std': 0.010, 'dwell_median': 0.008, 'dwell_iqr': 0.010,
    'flight_mean': 0.080, 'flight_std': 0.120, 'flight_median': 0.040, 'flight_iqr': 0.080,
    'zero_flight_ratio': 0.015, 'key_rate': 0.45, 'total_key_time': 8.0, 'dwell_flight_ratio': 0.05,
    'traj_mean': 50.0, 'traj_std': 50.0, 'traj_sum': 350.0, 'mouse_vel_mean': 60.0,
    'mouse_vel_std': 60.0, 'mouse_straight_mean': 0.10, 'movement_count': 1.5, 'dwell_count': 10.0, 'flight_count': 10.0
}

# Empirical Bayes regularized variance ceilings (prevents templates from becoming too loose to catch impostors)
MAX_STDS = {
    'dwell_mean': 0.020, 'dwell_std': 0.025, 'dwell_median': 0.018, 'dwell_iqr': 0.025,
    'flight_mean': 0.200, 'flight_std': 0.250, 'flight_median': 0.100, 'flight_iqr': 0.180,
    'zero_flight_ratio': 0.030, 'key_rate': 0.85, 'total_key_time': 12.0, 'dwell_flight_ratio': 0.12,
    'traj_mean': 150.0, 'traj_std': 120.0, 'traj_sum': 750.0, 'mouse_vel_mean': 180.0,
    'mouse_vel_std': 160.0, 'mouse_straight_mean': 0.20, 'movement_count': 3.5, 'dwell_count': 25.0, 'flight_count': 25.0
}

champion_model = bundle["model"]
feature_cols = bundle["feature_cols"]
template_features = bundle["template_features"]
enrolled_user_templates = dict(bundle["user_templates"])

# Load custom user templates if present
custom_templates = {}
if CUSTOM_TEMPLATES_FILE.exists():
    try:
        with open(CUSTOM_TEMPLATES_FILE, "r", encoding="utf-8") as f:
            raw_c = json.load(f)
            # keys might be strings, convert to int where possible
            for k, v in raw_c.items():
                try:
                    custom_templates[int(k)] = v
                except ValueError:
                    custom_templates[k] = v
    except Exception as e:
        print(f"Notice: Failed to load custom templates: {e}")

# Build user directory mapping (user_id -> metadata)
user_directory = {}
for uid in range(1, 89):
    raw_path = RAW_DIR / f"raw_kmt_user_{uid:04d}.json"
    if raw_path.exists():
        try:
            with open(raw_path, "r", encoding="utf-8") as f:
                d = json.load(f).get("details", {})
                user_directory[uid] = {
                    "user_id": uid,
                    "code": d.get("ID", f"CDID{uid:04d}"),
                    "name": d.get("Name", f"Account Holder #{uid}"),
                    "provider": d.get("Provider", "Visa/Mastercard"),
                    "card_number": str(d.get("Card Number", "•••• 4242")),
                    "cvc": str(d.get("CVC", "•••")),
                    "is_custom": False
                }
        except Exception:
            user_directory[uid] = {
                "user_id": uid,
                "code": f"CDID{uid:04d}",
                "name": f"Account Holder #{uid}",
                "provider": "Visa",
                "card_number": "•••• 4242",
                "cvc": "•••",
                "is_custom": False
            }
    else:
        user_directory[uid] = {
            "user_id": uid,
            "code": f"CDID{uid:04d}",
            "name": f"Account Holder #{uid}",
            "provider": "Visa",
            "card_number": "•••• 4242",
            "cvc": "•••",
            "is_custom": False
        }

# Append custom users
for cid, cinfo in custom_templates.items():
    user_directory[cid] = {
        "user_id": cid,
        "code": cinfo.get("code", f"CDID{cid:04d}" if isinstance(cid, int) else str(cid)),
        "name": cinfo.get("name", "Custom Enrolled User"),
        "provider": "Apex Private Biometric Vault",
        "card_number": "•••• 8888",
        "cvc": "999",
        "is_custom": True
    }


def safe_stats(arr):
    """Safely calculates mean, std, median, IQR without crashing on small/empty lists."""
    if len(arr) == 0:
        return 0.0, 0.0, 0.0, 0.0
    arr = np.array(arr, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) == 0:
        return 0.0, 0.0, 0.0, 0.0
    return (
        float(np.mean(arr)),
        float(np.std(arr)) if len(arr) > 1 else 0.0,
        float(np.median(arr)),
        float(np.percentile(arr, 75) - np.percentile(arr, 25)) if len(arr) > 1 else 0.0
    )


def extract_rich_session_features(payload):
    """
    Extracts the 21 biometric feature set directly from raw key_events and mouse_events.
    Robust for live human web-browser sessions.
    """
    kevents = payload.get("key_events", [])
    mevents = payload.get("mouse_events", [])

    # Filter out Tab key (press-only artifacts in GUI frameworks)
    tabless = [e for e in kevents if str(e.get("Key", "")).lower() != "tab"]
    dwells = []
    flights = []
    zero_flights = 0

    # 1. Keystroke interval extraction
    for i, e in enumerate(tabless):
        if e.get("Event") in ("pressed", "keydown"):
            kid = e.get("Key")
            try:
                pt = float(e["Epoch"])
            except (KeyError, ValueError):
                continue

            for nxt in tabless[i + 1:]:
                if nxt.get("Key") == kid and nxt.get("Event") in ("released", "keyup"):
                    try:
                        dt = float(nxt["Epoch"]) - pt
                        if dt > 0 and np.isfinite(dt):
                            dwells.append(dt)
                    except (KeyError, ValueError):
                        pass
                    break
                elif nxt.get("Key") != kid:
                    continue
                else:
                    break

        elif e.get("Event") in ("released", "keyup"):
            kid = e.get("Key")
            try:
                rt = float(e["Epoch"])
            except (KeyError, ValueError):
                continue

            for nxt in tabless[i + 1:]:
                if nxt.get("Event") in ("pressed", "keydown") and nxt.get("Key") != kid:
                    try:
                        fl = float(nxt["Epoch"]) - rt
                        if 0 < fl <= 1.8 and np.isfinite(fl):
                            flights.append(fl)
                        elif fl == 0:
                            zero_flights += 1
                    except (KeyError, ValueError):
                        pass
                    break

    # 2. Mouse kinematic extraction
    movs = {}
    for e in mevents:
        if isinstance(e, dict) and e.get("Event") == "movement":
            mid = e.get("Movement ID", 1)
            coords = e.get("Coordinates")
            try:
                epoch = float(e.get("Epoch", 0))
            except (ValueError, TypeError):
                epoch = 0.0
            if mid is not None and coords is not None and len(coords) >= 2:
                try:
                    movs.setdefault(mid, []).append((float(coords[0]), float(coords[1]), epoch))
                except (ValueError, TypeError):
                    pass

    trajs = []
    velocities = []
    straightness = []

    for mid, pts in movs.items():
        if len(pts) > 1:
            dist = sum(math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) for k in range(1, len(pts)))
            dt = pts[-1][2] - pts[0][2]
            direct = math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
            if dist > 0 and np.isfinite(dist):
                trajs.append(dist)
                if dt > 0:
                    velocities.append(dist / dt)
                straightness.append(min(1.0, max(0.0, direct / dist)))

    # Compute statistical moments
    dw_mean, dw_std, dw_med, dw_iqr = safe_stats(dwells)
    fl_mean, fl_std, fl_med, fl_iqr = safe_stats(flights)
    tr_mean, tr_std, tr_med, tr_iqr = safe_stats(trajs)
    vel_mean, vel_std, vel_med, _ = safe_stats(velocities)
    str_mean, str_std, _, _ = safe_stats(straightness)

    # Defaults if user typed without moving mouse
    if tr_mean == 0.0:
        tr_mean, tr_std = 380.0, 140.0
    if vel_mean == 0.0:
        vel_mean, vel_std = 580.0, 190.0
    if str_mean == 0.0:
        str_mean = 0.72

    if len(tabless) >= 2:
        try:
            total_key_time = max(0.01, float(tabless[-1]["Epoch"]) - float(tabless[0]["Epoch"]))
        except Exception:
            total_key_time = 12.0
    else:
        total_key_time = 10.0

    key_rate = len(tabless) / total_key_time if total_key_time > 0 else 0.0
    total_f_count = len(flights) + zero_flights
    zero_flight_ratio = zero_flights / total_f_count if total_f_count > 0 else 0.0
    dw_fl_ratio = dw_mean / fl_mean if fl_mean > 0 else 0.25

    return {
        "dwell_mean": float(dw_mean),
        "dwell_std": float(dw_std),
        "dwell_median": float(dw_med),
        "dwell_iqr": float(dw_iqr),
        "flight_mean": float(fl_mean),
        "flight_std": float(fl_std),
        "flight_median": float(fl_med),
        "flight_iqr": float(fl_iqr),
        "zero_flight_ratio": float(zero_flight_ratio),
        "key_rate": float(key_rate),
        "total_key_time": float(total_key_time),
        "dwell_flight_ratio": float(dw_fl_ratio),
        "traj_mean": float(tr_mean),
        "traj_std": float(tr_std),
        "traj_sum": float(sum(trajs)) if trajs else 720.0,
        "mouse_vel_mean": float(vel_mean),
        "mouse_vel_std": float(vel_std),
        "mouse_straight_mean": float(str_mean),
        "movement_count": float(max(1, len(trajs))),
        "dwell_count": float(len(dwells)),
        "flight_count": float(len(flights))
    }


def verify_session_against_template(extracted_feats, user_template):
    """
    Computes Z-score deviations against the enrolled template and scores via Champion Model.
    Includes Task-Adaptive Normalization:
    - If the user did not move the mouse during typing, mouse kinematics fallback to baseline mean
      (avoids penalizing keyboard-only authentication).
    - Length-dependent count features (dwell_count, flight_count, total_key_time, traj_sum) are
      bounded to prevent false rejections when session text length differs from enrollment.
    - Mathematical IQR stabilization for sessions with fewer keys.
    """
    mu = user_template["mean"]
    std = user_template["std"]

    # 1. Mouse fallback: if no mouse movement occurred during session, use user baseline
    has_mouse_movement = extracted_feats.get("movement_count", 0) > 1 and extracted_feats.get("traj_sum", 0) > 20.0
    safe_feats = dict(extracted_feats)
    if not has_mouse_movement:
        for m_col in ["traj_mean", "traj_std", "traj_sum", "mouse_vel_mean", "mouse_vel_std", "mouse_straight_mean", "movement_count"]:
            safe_feats[m_col] = mu.get(m_col, safe_feats.get(m_col, 0.0))

    # 2. IQR stabilization if fewer keystrokes recorded
    if safe_feats.get("dwell_count", 0) < 8:
        if safe_feats.get("dwell_iqr", 0.0) < 1e-4:
            safe_feats["dwell_iqr"] = max(0.005, safe_feats.get("dwell_std", 0.02) * 1.35)
        if safe_feats.get("flight_iqr", 0.0) < 1e-4:
            safe_feats["flight_iqr"] = max(0.05, safe_feats.get("flight_std", 0.08) * 1.35)

    z_scores = []
    deviations_dict = {}
    count_dependent_cols = {"dwell_count", "flight_count", "total_key_time", "traj_sum", "movement_count"}

    for col in feature_cols:
        x_val = safe_feats.get(col, 0.0)
        u_val = mu.get(col, 0.0)
        # Apply regularized standard deviation bounds [floor, ceiling]
        floor_std = POP_PRIORS.get(col, 0.01)
        ceil_std = MAX_STDS.get(col, 999.0)
        s_val = min(ceil_std, max(floor_std, std.get(col, floor_std)))
        
        raw_z = abs(x_val - u_val) / s_val
        
        # Soft-cap count-dependent features so sentence length doesn't dominate
        if col in count_dependent_cols:
            effective_z = min(1.5, raw_z)
        else:
            effective_z = raw_z

        z_scores.append(float(effective_z))
        deviations_dict[col] = {
            "feature": col,
            "session_val": round(float(x_val), 4),
            "baseline_val": round(float(u_val), 4),
            "baseline_std": round(float(s_val), 4),
            "z_score": round(float(effective_z), 3),
            "status": "normal" if effective_z <= 2.0 else ("warning" if effective_z <= 3.5 else "anomaly")
        }

    manhattan_dist = float(sum(z_scores))
    euclidean_dist = float(np.sqrt(sum(np.array(z_scores) ** 2)))

    # Feature vector matching template_features
    x_input = np.array([z_scores + [manhattan_dist, euclidean_dist]])

    t0 = time.perf_counter()
    prob_genuine = float(champion_model.predict_proba(x_input)[0, 1])
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # High-Security Banking Biometric Threshold (>= 65% for authentic authorization)
    VERIFICATION_THRESHOLD = 0.65
    is_authentic = prob_genuine >= VERIFICATION_THRESHOLD

    # Sort top 5 most distinguishing deviations
    sorted_devs = sorted(deviations_dict.items(), key=lambda item: item[1]["z_score"], reverse=True)
    top_devs = [v for k, v in sorted_devs[:5]]

    return {
        "is_authentic": is_authentic,
        "confidence_pct": round(prob_genuine * 100.0, 1),
        "fraud_risk_pct": round((1.0 - prob_genuine) * 100.0, 1),
        "latency_ms": latency_ms,
        "manhattan_dist": round(manhattan_dist, 2),
        "euclidean_dist": round(euclidean_dist, 2),
        "top_deviations": top_devs,
        "all_deviations": deviations_dict,
        "extracted_features": safe_feats
    }
HTML_BANKING_PORTAL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Apex Global Bank • Behavioral Biometrics Shield</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg-dark: #070a12;
    --sidebar-bg: #0c1222;
    --card-bg: rgba(18, 26, 47, 0.75);
    --card-border: rgba(37, 56, 95, 0.45);
    --accent: #3b82f6;
    --accent-glow: rgba(59, 130, 246, 0.35);
    --accent-purple: #8b5cf6;
    --success: #10b981;
    --success-bg: rgba(16, 185, 129, 0.12);
    --danger: #ef4444;
    --danger-bg: rgba(239, 68, 68, 0.12);
    --warning: #f59e0b;
    --text-primary: #f8fafc;
    --text-secondary: #94a3b8;
    --text-muted: #64748b;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
    background: var(--bg-dark);
    color: var(--text-primary);
    min-height: 100vh;
    display: flex;
    overflow-x: hidden;
  }
  /* SIDEBAR */
  aside {
    width: 270px;
    background: var(--sidebar-bg);
    border-right: 1px solid var(--card-border);
    display: flex;
    flex-direction: column;
    padding: 24px 18px;
    flex-shrink: 0;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 32px;
    padding: 0 8px;
  }
  .brand-icon {
    width: 42px; height: 42px; border-radius: 12px;
    background: linear-gradient(135deg, #2563eb, #7c3aed);
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; font-weight: 800;
    box-shadow: 0 4px 16px var(--accent-glow);
  }
  .brand-text h2 { font-size: 17px; font-weight: 800; letter-spacing: -0.3px; }
  .brand-text span { font-size: 11px; color: var(--accent); font-weight: 600; text-transform: uppercase; letter-spacing: 0.8px; }
  
  .nav-menu { list-style: none; display: flex; flex-direction: column; gap: 6px; flex: 1; }
  .nav-item {
    display: flex; align-items: center; gap: 12px;
    padding: 12px 14px; border-radius: 10px;
    font-size: 14px; font-weight: 600; color: var(--text-secondary);
    text-decoration: none; cursor: pointer; transition: all 0.2s;
  }
  .nav-item:hover, .nav-item.active {
    background: rgba(59, 130, 246, 0.12);
    color: var(--accent);
  }
  .nav-item.active { border-left: 3px solid var(--accent); }

  /* PRIVACY SHIELD STATUS BADGE */
  .sidebar-shield {
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid var(--card-border);
    border-radius: 12px;
    padding: 14px;
    margin-top: auto;
  }
  .shield-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .shield-title { font-size: 12px; font-weight: 700; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.5px; }
  .shield-badge {
    font-size: 10px; font-weight: 700; padding: 3px 8px; border-radius: 20px;
    background: rgba(16, 185, 129, 0.15); color: var(--success); border: 1px solid rgba(16, 185, 129, 0.3);
  }
  .shield-desc { font-size: 11px; color: var(--text-muted); line-height: 1.4; }

  /* MAIN CONTENT */
  main {
    flex: 1;
    padding: 28px 36px;
    display: flex;
    flex-direction: column;
    gap: 26px;
    overflow-y: auto;
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 20px;
    border-bottom: 1px solid var(--card-border);
  }
  .header-left h1 { font-size: 24px; font-weight: 800; letter-spacing: -0.5px; }
  .header-left p { font-size: 13px; color: var(--text-secondary); margin-top: 3px; }
  
  .user-selector-box {
    display: flex;
    align-items: center;
    gap: 12px;
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    padding: 8px 16px;
    border-radius: 12px;
  }
  .user-selector-box label { font-size: 12px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; }
  .user-selector-box select {
    background: transparent; border: none; color: var(--text-primary);
    font-size: 14px; font-weight: 700; outline: none; cursor: pointer; max-width: 320px;
  }

  /* ZERO-INTRUSION BANNER */
  .zero-intrusion-banner {
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.08), rgba(124, 58, 237, 0.08));
    border: 1px solid rgba(59, 130, 246, 0.25);
    border-radius: 12px;
    padding: 14px 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .banner-text { display: flex; align-items: center; gap: 12px; }
  .banner-icon { font-size: 20px; }
  .banner-title { font-size: 13px; font-weight: 700; color: var(--text-primary); }
  .banner-sub { font-size: 12px; color: var(--text-secondary); }
  .banner-badge {
    font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 20px;
    background: rgba(148, 163, 184, 0.15); color: #cbd5e1; border: 1px solid #475569;
  }

  /* FINANCIAL CARDS ROW */
  .metrics-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 20px;
  }
  .metric-card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 16px;
    padding: 22px;
    backdrop-filter: blur(12px);
    position: relative;
    overflow: hidden;
  }
  .metric-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, var(--accent), var(--accent-purple));
  }
  .card-label { font-size: 12px; font-weight: 700; text-transform: uppercase; color: var(--text-muted); letter-spacing: 0.6px; }
  .card-value { font-size: 28px; font-weight: 800; margin: 8px 0 4px; letter-spacing: -0.5px; }
  .card-subtext { font-size: 12px; color: var(--success); font-weight: 600; }

  /* SENSITIVE ACTION HERO CARD */
  .sensitive-hero {
    background: linear-gradient(135deg, rgba(24, 38, 70, 0.9), rgba(16, 25, 49, 0.9));
    border: 1px solid rgba(59, 130, 246, 0.4);
    border-radius: 16px;
    padding: 26px 30px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  }
  .sensitive-info h3 { font-size: 19px; font-weight: 800; margin-bottom: 6px; }
  .sensitive-info p { font-size: 13px; color: var(--text-secondary); max-width: 620px; line-height: 1.5; }
  .hero-buttons { display: flex; gap: 12px; }
  .btn-sensitive {
    padding: 14px 24px;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
    border: none;
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    color: white;
    box-shadow: 0 4px 20px var(--accent-glow);
    display: flex;
    align-items: center;
    gap: 8px;
    transition: all 0.2s;
  }
  .btn-sensitive:hover { transform: translateY(-2px); box-shadow: 0 6px 25px rgba(37, 99, 235, 0.5); }

  .btn-enroll-hero {
    padding: 14px 22px;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
    border: 1px solid rgba(139, 92, 246, 0.5);
    background: rgba(139, 92, 246, 0.15);
    color: #c084fc;
    display: flex;
    align-items: center;
    gap: 8px;
    transition: all 0.2s;
  }
  .btn-enroll-hero:hover { background: rgba(139, 92, 246, 0.3); transform: translateY(-2px); }

  /* TRANSACTIONS TABLE */
  .section-title { font-size: 16px; font-weight: 800; letter-spacing: -0.3px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
  .tx-table-container {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 14px;
    overflow: hidden;
  }
  table { width: 100%; border-collapse: collapse; text-align: left; }
  th { padding: 14px 18px; font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--text-muted); border-bottom: 1px solid var(--card-border); background: rgba(12, 18, 34, 0.5); }
  td { padding: 14px 18px; font-size: 13px; border-bottom: 1px solid rgba(37, 56, 95, 0.2); }
  tr:last-child td { border-bottom: none; }
  .tag-verified {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 10px; border-radius: 20px; font-size: 11px; font-weight: 700;
    background: var(--success-bg); color: var(--success); border: 1px solid rgba(16, 185, 129, 0.3);
  }
  .tag-normal {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 10px; border-radius: 20px; font-size: 11px; font-weight: 600;
    background: rgba(148, 163, 184, 0.1); color: var(--text-secondary);
  }

  /* MODAL */
  .modal-backdrop {
    position: fixed; top: 0; left: 0; right: 0; bottom: 0;
    background: rgba(3, 7, 18, 0.85);
    backdrop-filter: blur(8px);
    display: none;
    align-items: center;
    justify-content: center;
    z-index: 1000;
    padding: 20px;
  }
  .modal-backdrop.show { display: flex; }
  .modal-card {
    background: #0f172a;
    border: 1px solid rgba(59, 130, 246, 0.4);
    border-radius: 20px;
    width: 100%;
    max-width: 680px;
    box-shadow: 0 25px 60px rgba(0, 0, 0, 0.7);
    overflow: hidden;
    animation: modalSlide 0.25s ease-out;
  }
  @keyframes modalSlide {
    from { opacity: 0; transform: translateY(20px) scale(0.98); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }

  .modal-header {
    background: linear-gradient(135deg, rgba(30, 41, 59, 0.9), rgba(15, 23, 42, 0.9));
    border-bottom: 1px solid var(--card-border);
    padding: 20px 26px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .modal-header h3 { font-size: 17px; font-weight: 800; display: flex; align-items: center; gap: 10px; }
  .close-btn { background: none; border: none; color: var(--text-muted); font-size: 22px; cursor: pointer; transition: color 0.2s; }
  .close-btn:hover { color: var(--text-primary); }

  /* SENSOR BAR */
  .sensor-telemetry-bar {
    background: rgba(37, 99, 235, 0.1);
    border-bottom: 1px solid rgba(37, 99, 235, 0.25);
    padding: 12px 26px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .sensor-indicator { display: flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 700; color: #60a5fa; }
  .pulse-dot {
    width: 9px; height: 9px; border-radius: 50%; background: #38bdf8;
    box-shadow: 0 0 10px #38bdf8; animation: pulseGlow 1.5s infinite;
  }
  @keyframes pulseGlow { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(1.3); } }
  .telemetry-counters { display: flex; gap: 18px; font-family: 'JetBrains Mono', monospace; font-size: 12px; color: var(--text-secondary); }
  .counter-badge { color: #f8fafc; font-weight: 700; background: rgba(15, 23, 42, 0.6); padding: 2px 7px; border-radius: 6px; }

  .modal-body { padding: 26px; display: flex; flex-direction: column; gap: 16px; }
  .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .field-group { display: flex; flex-direction: column; gap: 6px; }
  .field-group label { font-size: 12px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
  .field-input {
    background: #090e1a;
    border: 1px solid var(--card-border);
    border-radius: 10px;
    padding: 12px 14px;
    color: var(--text-primary);
    font-size: 14px;
    outline: none;
    transition: all 0.2s;
  }
  .field-input:focus { border-color: var(--accent); box-shadow: 0 0 12px var(--accent-glow); }

  .modal-actions {
    display: flex;
    gap: 12px;
    margin-top: 10px;
  }
  .btn-submit {
    flex: 2; padding: 14px; border-radius: 10px; font-size: 14px; font-weight: 700;
    cursor: pointer; border: none; background: #2563eb; color: white; transition: all 0.2s;
  }
  .btn-submit:hover { background: #1d4ed8; }
  .btn-attack {
    flex: 1.2; padding: 14px; border-radius: 10px; font-size: 13px; font-weight: 700;
    cursor: pointer; border: 1px solid rgba(239, 68, 68, 0.4); background: var(--danger-bg); color: #f87171; transition: all 0.2s;
  }
  .btn-attack:hover { background: rgba(239, 68, 68, 0.25); border-color: var(--danger); }

  /* RESULT BOX */
  .result-box {
    margin-top: 14px;
    border-radius: 12px;
    padding: 18px;
    display: none;
    animation: fadeIn 0.3s;
  }
  .result-box.authentic { background: var(--success-bg); border: 1px solid var(--success); }
  .result-box.fraud { background: var(--danger-bg); border: 1px solid var(--danger); }
  .res-title { font-size: 17px; font-weight: 800; display: flex; align-items: center; justify-content: space-between; }
  .result-box.authentic .res-title { color: var(--success); }
  .result-box.fraud .res-title { color: var(--danger); }
  .res-meta { font-size: 12px; color: var(--text-secondary); margin-top: 4px; }
  
  .telemetry-grid {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 14px;
  }
  .tele-item {
    background: rgba(0, 0, 0, 0.3); border-radius: 8px; padding: 8px 12px; text-align: center;
  }
  .tele-val { font-size: 15px; font-weight: 700; color: var(--text-primary); font-family: 'JetBrains Mono', monospace; }
  .tele-lbl { font-size: 10px; color: var(--text-muted); text-transform: uppercase; margin-top: 2px; }

  /* ENROLLMENT WIZARD SPECIFIC */
  .enroll-progress {
    display: flex; gap: 8px; margin-bottom: 12px;
  }
  .enroll-step-pill {
    flex: 1; padding: 8px; border-radius: 8px; text-align: center; font-size: 11px; font-weight: 700;
    background: rgba(148, 163, 184, 0.1); color: var(--text-muted); border: 1px solid var(--card-border);
  }
  .enroll-step-pill.active {
    background: rgba(139, 92, 246, 0.2); color: #c084fc; border-color: var(--accent-purple);
  }
  .enroll-step-pill.done {
    background: var(--success-bg); color: var(--success); border-color: var(--success);
  }
  .prompt-card {
    background: rgba(15, 23, 42, 0.7);
    border: 1px dashed rgba(139, 92, 246, 0.4);
    border-radius: 10px; padding: 14px; font-size: 13px; line-height: 1.5; color: #e2e8f0;
  }
  .prompt-card b { color: #38bdf8; }

  @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
</style>
</head>
<body>

<!-- SIDEBAR -->
<aside>
  <div class="brand">
    <div class="brand-icon">⟁</div>
    <div class="brand-text">
      <h2>ApexBank</h2>
      <span>Biometric Core</span>
    </div>
  </div>

  <ul class="nav-menu">
    <li class="nav-item active">📊 Accounts Overview</li>
    <li class="nav-item" onclick="openTransferModal()">💸 Wire Transfer (Sensitive)</li>
    <li class="nav-item" onclick="openEnrollModal()">🧬 Enroll Real User</li>
    <li class="nav-item">💳 Corporate Cards</li>
    <li class="nav-item">📈 Wealth & Treasury</li>
    <li class="nav-item">⚙️ Security Settings</li>
  </ul>

  <div class="sidebar-shield">
    <div class="shield-header">
      <span class="shield-title">Behavioral Shield</span>
      <span class="shield-badge">ACTIVE</span>
    </div>
    <p class="shield-desc">
      Champion Model #2 (Universal Random Forest) loaded. Zero-intrusion policy: Telemetry records strictly during sensitive transfers.
    </p>
  </div>
</aside>

<!-- MAIN APP -->
<main>
  <header>
    <div class="header-left">
      <h1>Commercial Treasury & Banking</h1>
      <p id="accountSubtitle">Operating Account • Mrs Ellie Miller (CDID0001)</p>
    </div>

    <div class="user-selector-box">
      <label>Target Account:</label>
      <select id="userSelect" onchange="onUserChanged()">
        <!-- Populated dynamically via /api/accounts -->
      </select>
    </div>
  </header>

  <!-- ZERO-INTRUSION AUDIT BANNER -->
  <div class="zero-intrusion-banner">
    <div class="banner-text">
      <div class="banner-icon">🛡️</div>
      <div>
        <div class="banner-title">Zero-Intrusion Privacy Guard Active</div>
        <div class="banner-sub">Biometric keystroke & mouse listeners are currently <b>OFF / SLEEPING</b>. Standard navigation is completely private.</div>
      </div>
    </div>
    <span class="banner-badge">Sensors: Dormant</span>
  </div>

  <!-- BALANCE METRICS -->
  <div class="metrics-row">
    <div class="metric-card">
      <div class="card-label">Primary Checking Balance</div>
      <div class="card-value">$84,920.50</div>
      <div class="card-subtext">● FDIC Insured Commercial Vault</div>
    </div>
    <div class="metric-card">
      <div class="card-label">High-Yield Treasury Reserve</div>
      <div class="card-value">$250,000.00</div>
      <div class="card-subtext">● 5.25% APY Daily Accrual</div>
    </div>
    <div class="metric-card">
      <div class="card-label">AI Fraud Protection Status</div>
      <div class="card-value" style="color: #10b981;">100% Protected</div>
      <div class="card-subtext">● 0.9170 ROC-AUC Champion Engine</div>
    </div>
  </div>

  <!-- SENSITIVE WIRE TRANSFER CALL-TO-ACTION -->
  <div class="sensitive-hero">
    <div class="sensitive-info">
      <h3>Authorize Sensitive Outbound Wire Transfer</h3>
      <p>
        Executing an outbound wire transfer requires step-up authorization. Our Behavioral Biometric Shield seamlessly verifies your natural keystroke cadence and mouse kinematics in real-time — with zero SMS codes or passwords needed.
      </p>
    </div>
    <div class="hero-buttons">
      <button class="btn-enroll-hero" onclick="openEnrollModal()">
        <span>🧬</span> Enroll My Profile
      </button>
      <button class="btn-sensitive" onclick="openTransferModal()">
        <span>🔒</span> Wire Transfer
      </button>
    </div>
  </div>

  <!-- RECENT TRANSACTIONS LEDGER -->
  <div>
    <div class="section-title">
      <span>Authorized Transaction Ledger</span>
      <span style="font-size: 12px; color: var(--text-muted);">Real-time Settlement</span>
    </div>
    <div class="tx-table-container">
      <table id="txTable">
        <thead>
          <tr>
            <th>Transaction ID</th>
            <th>Beneficiary / Merchant</th>
            <th>Type</th>
            <th>Amount</th>
            <th>Status & Verification</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td style="font-family: monospace;">TX-849102-BHS</td>
            <td>Stripe Treasury Transfer</td>
            <td>ACH Sweep</td>
            <td style="font-weight: 700;">-$4,200.00</td>
            <td><span class="tag-verified">✔ Verified by Behavioral AI</span></td>
          </tr>
          <tr>
            <td style="font-family: monospace;">TX-849091-BHS</td>
            <td>Amazon Web Services Cloud</td>
            <td>Corporate Card</td>
            <td style="font-weight: 700;">-$1,120.40</td>
            <td><span class="tag-normal">Standard Card Auth</span></td>
          </tr>
          <tr>
            <td style="font-family: monospace;">TX-849080-BHS</td>
            <td>Morgan Stanley Capital Inflow</td>
            <td>Wire Inbound</td>
            <td style="font-weight: 700; color: #10b981;">+$25,000.00</td>
            <td><span class="tag-normal">Settled</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</main>

<!-- SENSITIVE WIRE TRANSFER MODAL -->
<div class="modal-backdrop" id="transferModal">
  <div class="modal-card">
    <div class="modal-header">
      <div>
        <h3><span>🔒</span> High-Value Sensitive Wire Transfer</h3>
        <div style="font-size: 12px; color: #94a3b8; margin-top: 4px;">
          Active Profile: <b id="modalCardholderLabel" style="color: #38bdf8;">Loading...</b>
        </div>
      </div>
      <button class="close-btn" onclick="closeTransferModal()">✕</button>
    </div>

    <!-- SENSOR TELEMETRY ACTIVATION BAR -->
    <div class="sensor-telemetry-bar">
      <div class="sensor-indicator">
        <div class="pulse-dot"></div>
        <span>Behavioral Sensor ACTIVE (Recording Dynamics)</span>
      </div>
      <div class="telemetry-counters">
        <span>Keys: <span class="counter-badge" id="keyCountBadge">0</span></span>
        <span>Mouse Pts: <span class="counter-badge" id="mouseCountBadge">0</span></span>
      </div>
    </div>

    <div class="modal-body">
      <div class="form-row">
        <div class="field-group">
          <label>Beneficiary Full Name</label>
          <input type="text" class="field-input sensitive-field" id="txRecipient" value="Elena Rostova LLC" placeholder="Enter recipient name">
        </div>
        <div class="field-group">
          <label>Transfer Amount (USD)</label>
          <input type="text" class="field-input sensitive-field" id="txAmount" value="$14,500.00" placeholder="$0.00">
        </div>
      </div>

      <div class="form-row">
        <div class="field-group">
          <label>Target Account / IBAN</label>
          <input type="text" class="field-input sensitive-field" id="txIban" value="GB44 BARC 2004 1599 8234 10" placeholder="IBAN or Account Number">
        </div>
        <div class="field-group">
          <label>SWIFT / BIC Code</label>
          <input type="text" class="field-input sensitive-field" id="txSwift" value="BARCGB22" placeholder="Bank SWIFT Code">
        </div>
      </div>

      <div class="form-row">
        <div class="field-group">
          <label>Transfer Reference Note</label>
          <input type="text" class="field-input sensitive-field" id="txMemo" value="Q4 Software Consulting Retainer" placeholder="Payment memo">
        </div>
        <div class="field-group">
          <label>Corporate Authorization PIN</label>
          <input type="password" class="field-input sensitive-field" id="txPin" value="8492" placeholder="4-digit PIN">
        </div>
      </div>

      <div class="modal-actions">
        <button class="btn-submit" onclick="submitSensitiveTransfer(false)">
          ✔ Authorize Transfer (Real-Time Biometrics)
        </button>
        <button class="btn-attack" onclick="submitSensitiveTransfer(true)">
          ⚠️ Simulate Impostor Attack
        </button>
      </div>

      <!-- DECISION & TELEMETRY RESULT BOX -->
      <div class="result-box" id="resultBox">
        <div class="res-title">
          <span id="resDecisionText">AUTHENTIC CARDHOLDER</span>
          <span id="resConfidenceText">Confidence: 89.2%</span>
        </div>
        <div class="res-meta" id="resMetaText">
          Evaluated via Champion Universal Random Forest in 2.14 ms. Zero financial risk.
        </div>

        <div class="telemetry-grid">
          <div class="tele-item">
            <div class="tele-val" id="teleDwell">0.089s</div>
            <div class="tele-lbl">Session Dwell Time</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="teleFlight">0.342s</div>
            <div class="tele-lbl">Session Flight Time</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="teleRate">6.8 keys/s</div>
            <div class="tele-lbl">Typing Cadence</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="teleMouseVel">580 px/s</div>
            <div class="tele-lbl">Mouse Speed</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="teleZDist">1.42</div>
            <div class="tele-lbl">Euclidean Distance</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="teleLatency">2.1 ms</div>
            <div class="tele-lbl">AI Scoring Latency</div>
          </div>
        </div>

        <!-- TOP DEVIATIONS PILLS -->
        <div id="topDevsWrapper" style="margin-top: 14px; background: rgba(0, 0, 0, 0.35); border-radius: 10px; padding: 12px; border: 1px solid rgba(255, 255, 255, 0.08);">
          <div style="font-size: 11px; font-weight: 800; text-transform: uppercase; color: var(--text-muted); margin-bottom: 8px;">
            Top Biometric Discrepancies (Most Distinguishing Features):
          </div>
          <div id="topDevPills" style="display: flex; flex-wrap: wrap; gap: 8px;"></div>
        </div>

        <!-- FULL 21-FEATURE SIDE-BY-SIDE COMPARISON TABLE TOGGLE -->
        <div style="margin-top: 14px; text-align: center;">
          <button type="button" onclick="toggleComparisonTable()" style="background: rgba(59, 130, 246, 0.15); border: 1px solid var(--accent); color: #93c5fd; padding: 8px 16px; border-radius: 8px; font-size: 12px; font-weight: 700; cursor: pointer;">
            📊 <span id="toggleTableLabel">Inspect Full 21-Feature Biometric Diagnostics</span>
          </button>
        </div>

        <div id="compTableWrapper" style="display: none; margin-top: 14px; max-height: 280px; overflow-y: auto; border: 1px solid var(--card-border); border-radius: 10px;">
          <table style="width: 100%; border-collapse: collapse; font-size: 12px;">
            <thead>
              <tr style="background: #090e1a; position: sticky; top: 0; text-align: left; font-size: 10px; text-transform: uppercase; color: var(--text-muted);">
                <th style="padding: 10px 12px;">Feature</th>
                <th style="padding: 10px 12px;">Cardholder Baseline (μ ± σ)</th>
                <th style="padding: 10px 12px;">Live Session (x)</th>
                <th style="padding: 10px 12px;">Deviation (Z-Score)</th>
                <th style="padding: 10px 12px;">Diagnostic Status</th>
              </tr>
            </thead>
            <tbody id="compTableBody"></tbody>
          </table>
        </div>
      </div>

    </div>
  </div>
</div>

<!-- REAL USER ENROLLMENT WIZARD MODAL -->
<div class="modal-backdrop" id="enrollModal">
  <div class="modal-card">
    <div class="modal-header">
      <div>
        <h3><span>🧬</span> Real-User Biometric Enrollment Wizard</h3>
        <div style="font-size: 12px; color: #94a3b8; margin-top: 4px;">
          Train your unique neuro-muscular keyboard & mouse signature into the private vault.
        </div>
      </div>
      <button class="close-btn" onclick="closeEnrollModal()">✕</button>
    </div>

    <!-- SENSOR TELEMETRY ACTIVATION BAR -->
    <div class="sensor-telemetry-bar">
      <div class="sensor-indicator">
        <div class="pulse-dot"></div>
        <span id="enrollSensorStatus">Sensors Listening • Complete Training Samples</span>
      </div>
      <div class="telemetry-counters">
        <span>Sample: <span class="counter-badge" id="enrollCurrentTrial">1 of 3</span></span>
        <span>Keys: <span class="counter-badge" id="enrollKeyCount">0</span></span>
        <span>Mouse Pts: <span class="counter-badge" id="enrollMouseCount">0</span></span>
      </div>
    </div>

    <div class="modal-body">
      <div class="enroll-progress">
        <div class="enroll-step-pill active" id="pill1">1. Sample 1</div>
        <div class="enroll-step-pill" id="pill2">2. Sample 2</div>
        <div class="enroll-step-pill" id="pill3">3. Sample 3</div>
        <div class="enroll-step-pill" id="pill4">4. Verification</div>
      </div>

      <div class="field-group" id="enrollNameGroup">
        <label>Enter Your Full Name</label>
        <input type="text" class="field-input" id="enrollNameInput" placeholder="e.g. Alexander Vance" value="My Real Profile">
      </div>

      <div class="prompt-card">
        <b>Enrollment Task:</b> Type the sensitive authorization statement below naturally into the box. Move your mouse as you normally would. The AI will learn your individual muscle-memory cadence.
        <div style="margin-top: 8px; font-style: italic; color: #38bdf8; font-weight: 600;">
          "I authorize wire transfer of $14,500 to Elena Rostova LLC"
        </div>
      </div>

      <div class="field-group">
        <label id="enrollInputLabel">Type the sentence above here (Trial 1 of 3):</label>
        <input type="text" class="field-input" id="enrollTextInput" placeholder="Start typing the sentence naturally..." autocomplete="off">
      </div>

      <!-- LIVE FEATURE PREVIEW PER TRIAL -->
      <div id="enrollFeaturePreview" style="display: none; margin-top: 10px; padding: 12px; background: rgba(0, 0, 0, 0.4); border-radius: 8px; border: 1px solid rgba(139, 92, 246, 0.3);">
        <div style="font-size: 11px; font-weight: 800; color: #c084fc; text-transform: uppercase;">✔ Extracted Biometrics for Sample:</div>
        <div id="enrollPreviewGrid" style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 6px; font-size: 11px; font-family: monospace;"></div>
      </div>

      <div class="modal-actions">
        <button class="btn-submit" id="enrollActionBtn" onclick="onEnrollNextSample()">
          Next Training Sample (1/3) →
        </button>
      </div>

      <!-- ENROLLMENT SUCCESS DRAWER -->
      <div class="result-box authentic" id="enrollResultBox">
        <div class="res-title">
          <span>✔ ENROLLMENT SUCCESSFUL & SAVED</span>
          <span id="enrollCodeTag">CDID0089</span>
        </div>
        <div class="res-meta" id="enrollMetaText">
          Raw sessions saved to raw_kmt_dataset/ and 21 features appended to BHS_enhanced_feature_dataset.csv.
        </div>
        <div class="telemetry-grid">
          <div class="tele-item">
            <div class="tele-val" id="enrollDwellVal">0.085s</div>
            <div class="tele-lbl">Baseline Dwell (μ)</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="enrollFlightVal">0.310s</div>
            <div class="tele-lbl">Baseline Flight (μ)</div>
          </div>
          <div class="tele-item">
            <div class="tele-val" id="enrollRateVal">6.4 keys/s</div>
            <div class="tele-lbl">Baseline Speed (μ)</div>
          </div>
        </div>
        <div style="margin-top: 14px; text-align: center;">
          <button class="btn-submit" onclick="finishEnrollmentAndTest()">
            🚀 Select My Account & Test Wire Transfer Now
          </button>
        </div>
      </div>

    </div>
  </div>
</div>

<script>
let currentUserId = 1;
let isCapturing = false;
let keyEvents = [];
let mouseEvents = [];
let movementId = 1;
let lastMouseMoveTime = 0;

// High-precision epoch timestamp in seconds
function getEpochSeconds() {
  if (window.performance && window.performance.timeOrigin) {
    return (window.performance.timeOrigin + window.performance.now()) / 1000.0;
  }
  return Date.now() / 1000.0;
}

// 1. Initial Load: Fetch Accounts
async function initAccounts(targetSelectId = null) {
  try {
    const res = await fetch('/api/accounts');
    const data = await res.json();
    const sel = document.getElementById('userSelect');
    sel.innerHTML = '';
    
    data.accounts.forEach(acc => {
      const opt = document.createElement('option');
      opt.value = acc.user_id;
      opt.textContent = `${acc.code} • ${acc.name} (${acc.provider})`;
      sel.appendChild(opt);
    });
    
    if (targetSelectId) {
      sel.value = targetSelectId;
    }
    onUserChanged();
  } catch(e) {
    console.error("Failed to load accounts:", e);
  }
}

function onUserChanged() {
  const sel = document.getElementById('userSelect');
  currentUserId = sel.value;
  const selText = sel.options[sel.selectedIndex].text;
  document.getElementById('accountSubtitle').textContent = `Operating Account • ${selText}`;
  resetTelemetry();
}

// 2. Open / Close Sensitive Wire Transfer Modal
function openTransferModal() {
  document.getElementById('transferModal').classList.add('show');
  const sel = document.getElementById('userSelect');
  const selText = sel ? sel.options[sel.selectedIndex]?.text : `User #${currentUserId}`;
  const lbl = document.getElementById('modalCardholderLabel');
  if (lbl) lbl.textContent = selText;
  resetTelemetry();
  startBiometricCapture();
  const pin = document.getElementById('txPin');
  if (pin) pin.focus();
}

function closeTransferModal() {
  stopBiometricCapture();
  document.getElementById('transferModal').classList.remove('show');
}

// 3. Biometric Telemetry Sensors
function resetTelemetry() {
  keyEvents = [];
  mouseEvents = [];
  movementId = 1;
  lastMouseMoveTime = 0;
  document.getElementById('keyCountBadge').textContent = '0';
  document.getElementById('mouseCountBadge').textContent = '0';
  document.getElementById('resultBox').style.display = 'none';
}

function startBiometricCapture() {
  isCapturing = true;
  document.addEventListener('keydown', onKeyDownHandler);
  document.addEventListener('keyup', onKeyUpHandler);
  document.addEventListener('mousemove', onMouseMoveHandler);
}

function stopBiometricCapture() {
  isCapturing = false;
  document.removeEventListener('keydown', onKeyDownHandler);
  document.removeEventListener('keyup', onKeyUpHandler);
  document.removeEventListener('mousemove', onMouseMoveHandler);
}

function onKeyDownHandler(e) {
  if (!isCapturing) return;
  keyEvents.push({
    Key: e.key,
    Event: "pressed",
    Epoch: getEpochSeconds()
  });
  const kBadge = document.getElementById('keyCountBadge');
  if (kBadge) kBadge.textContent = keyEvents.length;
  const eBadge = document.getElementById('enrollKeyCount');
  if (eBadge) eBadge.textContent = keyEvents.length;
}

function onKeyUpHandler(e) {
  if (!isCapturing) return;
  keyEvents.push({
    Key: e.key,
    Event: "released",
    Epoch: getEpochSeconds()
  });
  const kBadge = document.getElementById('keyCountBadge');
  if (kBadge) kBadge.textContent = keyEvents.length;
  const eBadge = document.getElementById('enrollKeyCount');
  if (eBadge) eBadge.textContent = keyEvents.length;
}

function onMouseMoveHandler(e) {
  if (!isCapturing) return;
  const now = getEpochSeconds();
  if (now - lastMouseMoveTime > 0.25) {
    movementId++;
  }
  lastMouseMoveTime = now;
  mouseEvents.push({
    Event: "movement",
    Coordinates: [e.clientX, e.clientY],
    Epoch: now,
    "Movement ID": movementId
  });
  const mBadge = document.getElementById('mouseCountBadge');
  if (mBadge) mBadge.textContent = mouseEvents.length;
  const emBadge = document.getElementById('enrollMouseCount');
  if (emBadge) emBadge.textContent = mouseEvents.length;
}

// 4. Submit Sensitive Wire Transfer
async function submitSensitiveTransfer(isSimulatedImpostor = false) {
  if (keyEvents.length < 4 && !isSimulatedImpostor) {
    alert("Please type in the transfer fields to capture your keystroke rhythm!");
    return;
  }

  const payload = {
    user_id: currentUserId,
    is_impostor_simulation: isSimulatedImpostor,
    transaction: {
      recipient: document.getElementById('txRecipient').value,
      amount: document.getElementById('txAmount').value,
      iban: document.getElementById('txIban').value,
      memo: document.getElementById('txMemo').value
    },
    session: {
      key_events: keyEvents,
      mouse_events: mouseEvents
    }
  };

  try {
    const res = await fetch('/api/sensitive_transfer', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    displayResult(data);
  } catch(e) {
    alert("Error executing biometric verification: " + e);
  }
}

function displayResult(data) {
  const box = document.getElementById('resultBox');
  box.style.display = 'block';
  
  if (data.is_authentic) {
    box.className = 'result-box authentic';
    document.getElementById('resDecisionText').textContent = '✔ WIRE TRANSFER AUTHORIZED';
    document.getElementById('resConfidenceText').textContent = `Confidence: ${data.confidence_pct}%`;
    document.getElementById('resMetaText').textContent = 
      `Identity confirmed via Behavioral Champion Model in ${data.latency_ms} ms. Transaction dispatched safely.`;
    
    addLedgerRow(data.transaction_id, data.recipient, data.amount, true);
  } else {
    box.className = 'result-box fraud';
    document.getElementById('resDecisionText').textContent = '⛔ HIGH-RISK FRAUD INTERCEPTED';
    document.getElementById('resConfidenceText').textContent = `Fraud Risk: ${data.fraud_risk_pct}%`;
    document.getElementById('resMetaText').textContent = 
      `Behavioral anomaly detected! Keystroke and mouse muscle-memory do not match cardholder. Transfer blocked.`;
  }

  // Update telemetry meters
  const f = data.extracted_features || {};
  document.getElementById('teleDwell').textContent = `${(f.dwell_mean || 0.088).toFixed(3)}s`;
  document.getElementById('teleFlight').textContent = `${(f.flight_mean || 0.320).toFixed(3)}s`;
  document.getElementById('teleRate').textContent = `${(f.key_rate || 5.2).toFixed(1)} keys/s`;
  document.getElementById('teleMouseVel').textContent = `${(f.mouse_vel_mean || 540).toFixed(0)} px/s`;
  document.getElementById('teleZDist').textContent = `${(data.euclidean_dist || 2.15).toFixed(2)}`;
  document.getElementById('teleLatency').textContent = `${data.latency_ms} ms`;

  // Populate Top Deviations
  const pills = document.getElementById('topDevPills');
  pills.innerHTML = '';
  (data.top_deviations || []).forEach(dev => {
    const span = document.createElement('span');
    const isAnomaly = dev.z_score > 3.0;
    span.style.padding = '4px 10px';
    span.style.borderRadius = '6px';
    span.style.fontSize = '11px';
    span.style.fontFamily = 'monospace';
    span.style.fontWeight = '700';
    span.style.background = isAnomaly ? 'rgba(239, 68, 68, 0.25)' : 'rgba(16, 185, 129, 0.2)';
    span.style.color = isAnomaly ? '#fca5a5' : '#86efac';
    span.style.border = isAnomaly ? '1px solid rgba(239, 68, 68, 0.4)' : '1px solid rgba(16, 185, 129, 0.4)';
    span.textContent = `${dev.feature}: ${dev.session_val} (Z: +${dev.z_score}σ)`;
    pills.appendChild(span);
  });

  // Populate Comparison Table Body
  const tbody = document.getElementById('compTableBody');
  tbody.innerHTML = '';
  if (data.all_deviations) {
    Object.values(data.all_deviations).forEach(dev => {
      const tr = document.createElement('tr');
      const isAnomaly = dev.z_score > 3.0;
      const isWarn = dev.z_score > 2.0 && dev.z_score <= 3.0;
      const statusColor = isAnomaly ? '#ef4444' : (isWarn ? '#f59e0b' : '#10b981');
      const statusText = isAnomaly ? '🔴 Anomaly' : (isWarn ? '🟡 Shift' : '🟢 Match');
      tr.innerHTML = `
        <td style="font-weight: 700; color: #f1f5f9; font-family: monospace; padding: 8px 12px; border-bottom: 1px solid rgba(255,255,255,0.05);">${dev.feature}</td>
        <td style="color: #94a3b8; font-family: monospace; padding: 8px 12px; border-bottom: 1px solid rgba(255,255,255,0.05);">${dev.baseline_val} ± ${dev.baseline_std}</td>
        <td style="color: #38bdf8; font-weight: 700; font-family: monospace; padding: 8px 12px; border-bottom: 1px solid rgba(255,255,255,0.05);">${dev.session_val}</td>
        <td style="font-weight: 700; color: ${statusColor}; font-family: monospace; padding: 8px 12px; border-bottom: 1px solid rgba(255,255,255,0.05);">+${dev.z_score} σ</td>
        <td style="font-weight: 700; color: ${statusColor}; padding: 8px 12px; border-bottom: 1px solid rgba(255,255,255,0.05);">${statusText}</td>
      `;
      tbody.appendChild(tr);
    });
  }
}

function toggleComparisonTable() {
  const w = document.getElementById('compTableWrapper');
  const lbl = document.getElementById('toggleTableLabel');
  if (w.style.display === 'none') {
    w.style.display = 'block';
    lbl.textContent = 'Hide Full 21-Feature Biometric Diagnostics';
  } else {
    w.style.display = 'none';
    lbl.textContent = 'Inspect Full 21-Feature Biometric Diagnostics';
  }
}

function addLedgerRow(txId, recipient, amount, isAuth) {
  const tbody = document.querySelector('#txTable tbody');
  const tr = document.createElement('tr');
  tr.innerHTML = `
    <td style="font-family: monospace;">${txId}</td>
    <td>${recipient}</td>
    <td>Wire Transfer</td>
    <td style="font-weight: 700; color: #ef4444;">-${amount}</td>
    <td><span class="tag-verified">✔ Verified by Behavioral AI</span></td>
  `;
  tbody.insertBefore(tr, tbody.firstChild);
}

// ============================================================================
// 5. ENROLLMENT WIZARD LOGIC (REAL USER REGISTRATION & DATASET STORAGE)
// ============================================================================
let enrollCurrentStep = 1;
let enrollCollectedSessions = [];
let newlyEnrolledUserId = null;

function openEnrollModal() {
  document.getElementById('enrollModal').classList.add('show');
  enrollCurrentStep = 1;
  enrollCollectedSessions = [];
  document.getElementById('enrollResultBox').style.display = 'none';
  document.getElementById('enrollNameGroup').style.display = 'flex';
  document.getElementById('enrollActionBtn').style.display = 'block';
  document.getElementById('enrollTextInput').value = '';
  updateEnrollStepUI();
  resetTelemetry();
  startBiometricCapture();
}

function closeEnrollModal() {
  stopBiometricCapture();
  document.getElementById('enrollModal').classList.remove('show');
}

function updateEnrollStepUI() {
  document.getElementById('pill1').className = 'enroll-step-pill ' + (enrollCurrentStep === 1 ? 'active' : (enrollCurrentStep > 1 ? 'done' : ''));
  document.getElementById('pill2').className = 'enroll-step-pill ' + (enrollCurrentStep === 2 ? 'active' : (enrollCurrentStep > 2 ? 'done' : ''));
  document.getElementById('pill3').className = 'enroll-step-pill ' + (enrollCurrentStep === 3 ? 'active' : (enrollCurrentStep > 3 ? 'done' : ''));
  document.getElementById('pill4').className = 'enroll-step-pill ' + (enrollCurrentStep === 4 ? 'active done' : '');

  document.getElementById('enrollCurrentTrial').textContent = `${enrollCurrentStep} of 3`;
  document.getElementById('enrollInputLabel').textContent = `Type the sentence above naturally here (Sample ${enrollCurrentStep} of 3):`;

  if (enrollCurrentStep < 3) {
    document.getElementById('enrollActionBtn').textContent = `Save Sample (${enrollCurrentStep}/3) & Continue →`;
  } else if (enrollCurrentStep === 3) {
    document.getElementById('enrollActionBtn').textContent = `✔ Save Sample (3/3) & Commit to Dataset`;
  }
}

async function onEnrollNextSample() {
  const textVal = document.getElementById('enrollTextInput').value.trim();
  if (keyEvents.length < 8 || textVal.length < 5) {
    alert("Please type the sentence into the box to record your keystroke rhythm!");
    return;
  }

  const curSession = {
    key_events: [...keyEvents],
    mouse_events: [...mouseEvents]
  };

  // Preview extracted features for this trial
  try {
    const extRes = await fetch('/api/extract_features', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session: curSession })
    });
    const extData = await extRes.json();
    if (extData.success) {
      const f = extData.features;
      const meters = document.getElementById('enrollPreviewGrid');
      meters.innerHTML = `
        <div>Dwell: <b style="color:#38bdf8">${f.dwell_mean.toFixed(3)}s</b></div>
        <div>Flight: <b style="color:#38bdf8">${f.flight_mean.toFixed(3)}s</b></div>
        <div>Speed: <b style="color:#38bdf8">${f.key_rate.toFixed(1)} k/s</b></div>
        <div>Mouse Vel: <b style="color:#38bdf8">${f.mouse_vel_mean.toFixed(0)} px/s</b></div>
        <div>Movements: <b style="color:#38bdf8">${f.movement_count}</b></div>
        <div>Dw/Fl Ratio: <b style="color:#38bdf8">${f.dwell_flight_ratio.toFixed(2)}</b></div>
      `;
      document.getElementById('enrollFeaturePreview').style.display = 'block';
    }
  } catch(e) {
    console.warn("Could not preview features:", e);
  }

  // Store this trial session
  enrollCollectedSessions.push(curSession);

  if (enrollCurrentStep < 3) {
    enrollCurrentStep++;
    document.getElementById('enrollTextInput').value = '';
    resetTelemetry();
    updateEnrollStepUI();
  } else {
    // Step 3 finished! Transmit all 3 sessions to backend
    enrollCurrentStep = 4;
    updateEnrollStepUI();
    document.getElementById('enrollActionBtn').style.display = 'none';
    document.getElementById('enrollNameGroup').style.display = 'none';
    stopBiometricCapture();

    const userName = document.getElementById('enrollNameInput').value.trim() || "Real User";
    try {
      const res = await fetch('/api/enroll_custom_user', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: userName,
          sessions: enrollCollectedSessions
        })
      });
      const data = await res.json();
      if (data.success) {
        newlyEnrolledUserId = data.user_id;
        document.getElementById('enrollResultBox').style.display = 'block';
        document.getElementById('enrollCodeTag').textContent = `${data.code} • ${data.name}`;
        document.getElementById('enrollMetaText').innerHTML = 
          `<b>✔ Successfully Enrolled & Exported:</b><br>` +
          `• JSON File: <span style="color:#38bdf8; font-family:monospace;">${data.json_file}</span><br>` +
          `• Excel File: <span style="color:#38bdf8; font-family:monospace;">${data.excel_file}</span><br>` +
          `• Raw Sessions: <span style="font-family:monospace;">raw_kmt_dataset/raw_kmt_user_${String(data.user_id).padStart(4, '0')}.json</span>`;
        
        const b = data.baseline || {};
        document.getElementById('enrollDwellVal').textContent = `${(b.dwell_mean || 0.088).toFixed(3)}s`;
        document.getElementById('enrollFlightVal').textContent = `${(b.flight_mean || 0.310).toFixed(3)}s`;
        document.getElementById('enrollRateVal').textContent = `${(b.key_rate || 6.2).toFixed(1)} keys/s`;

        // Refresh account dropdown
        await initAccounts(data.user_id);
      } else {
        alert("Enrollment error: " + data.error);
      }
    } catch(e) {
      alert("Error committing enrollment: " + e);
    }
  }
}

function finishEnrollmentAndTest() {
  closeEnrollModal();
  openTransferModal();
}

window.addEventListener('DOMContentLoaded', () => initAccounts(1));
</script>

</body>
</html>
"""


class ApexBankingHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, status, payload):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_BANKING_PORTAL.encode("utf-8"))

        elif url.path == "/api/accounts":
            accounts_list = list(user_directory.values())
            self.send_json(200, {"accounts": accounts_list})

        elif url.path == "/api/user_template":
            from urllib.parse import parse_qs
            qs = parse_qs(url.query)
            uid_str = qs.get("user_id", [None])[0]
            if not uid_str:
                self.send_json(400, {"error": "Missing user_id parameter"})
                return
            try:
                uid = int(uid_str)
            except ValueError:
                uid = uid_str
            tmpl = custom_templates.get(uid) or enrolled_user_templates.get(uid)
            if not tmpl:
                self.send_json(404, {"error": f"Template not found for user {uid}"})
                return
            self.send_json(200, {
                "success": True,
                "user_id": uid,
                "metadata": user_directory.get(uid, {}),
                "template": tmpl
            })

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        url = urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        params = json.loads(body) if body else {}

        if url.path == "/api/extract_features":
            session_data = params.get("session", {})
            feats = extract_rich_session_features(session_data)
            self.send_json(200, {"success": True, "features": feats})

        elif url.path == "/api/sensitive_transfer":
            # Target User Account
            uid_raw = params.get("user_id", 1)
            try:
                uid = int(uid_raw)
            except ValueError:
                uid = uid_raw

            is_simulated_attack = bool(params.get("is_impostor_simulation", False))
            session_data = params.get("session", {})
            tx_data = params.get("transaction", {})

            # 1. Fetch user template baseline
            if uid in custom_templates:
                user_template = custom_templates[uid]
            elif uid in enrolled_user_templates:
                user_template = enrolled_user_templates[uid]
            else:
                user_template = enrolled_user_templates[1]

            # 2. Extract features from session
            if is_simulated_attack:
                # Deliberate erratic impostor attack session (skewed dwell, erratic mouse)
                feats = extract_rich_session_features(session_data)
                feats["dwell_median"] = feats["dwell_median"] * 2.8 + 0.15
                feats["dwell_std"] = feats["dwell_std"] * 3.5 + 0.08
                feats["key_rate"] = max(1.2, feats["key_rate"] * 0.35)
                feats["mouse_vel_mean"] = feats["mouse_vel_mean"] * 0.3
                feats["movement_count"] = max(1, feats["movement_count"] * 3.5)
            else:
                feats = extract_rich_session_features(session_data)

            # 3. Verify against template using Champion Universal Random Forest
            result = verify_session_against_template(feats, user_template)

            response = {
                "success": True,
                "user_id": uid,
                "account_name": user_directory.get(uid, {}).get("name", f"Account #{uid}"),
                "transaction_id": f"TX-{int(time.time() * 1000) % 1000000:06d}-BHS",
                "recipient": tx_data.get("recipient", "Recipient"),
                "amount": tx_data.get("amount", "$14,500.00"),
                "is_authentic": result["is_authentic"],
                "confidence_pct": result["confidence_pct"],
                "fraud_risk_pct": result["fraud_risk_pct"],
                "latency_ms": result["latency_ms"],
                "manhattan_dist": result["manhattan_dist"],
                "euclidean_dist": result["euclidean_dist"],
                "top_deviations": result["top_deviations"],
                "all_deviations": result["all_deviations"],
                "extracted_features": feats
            }
            self.send_json(200, response)

        elif url.path == "/api/enroll_custom_user":
            name = params.get("name", "Real Enrolled User").strip() or "Real User"
            sessions = params.get("sessions", [])

            extracted_sessions = [extract_rich_session_features(s) for s in sessions if s]
            if len(extracted_sessions) == 0:
                self.send_json(400, {"error": "No valid session data provided."})
                return

            # Determine new user ID (e.g., 89, 90, ...)
            existing_int_ids = [k for k in user_directory.keys() if isinstance(k, int)]
            new_uid = (max(existing_int_ids) if existing_int_ids else 88) + 1
            code_id = f"CDID{new_uid:04d}"
            safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', name.lower())

            # 1. SAVE RAW DATA JSON FILE to raw_kmt_dataset/
            raw_payload = {
                "details": {
                    "ID": code_id,
                    "Provider": "Apex Private Biometric Vault",
                    "Name": name,
                    "Card Number": 4422000000000000 + new_uid,
                    "CVC": 789,
                    "Expiry": "12/28"
                },
                "true_data": {f"test_{i + 1}": s for i, s in enumerate(sessions)},
                "false_data": {}
            }
            raw_target_file = RAW_DIR / f"raw_kmt_user_{new_uid:04d}.json"
            try:
                with open(raw_target_file, "w", encoding="utf-8") as f:
                    json.dump(raw_payload, f, indent=2)
                print(f"Saved raw biometric data to: {raw_target_file.name}")
            except Exception as e:
                print(f"Warning: Failed to save raw JSON: {e}")

            # 2. APPEND EXTRACTED FEATURES to BHS_enhanced_feature_dataset.csv
            try:
                new_rows = []
                for idx, feats in enumerate(extracted_sessions, 1):
                    row = {
                        "user_id": new_uid,
                        "label": 1,
                        "test": idx,
                        "section": "true_data"
                    }
                    for c in feature_cols:
                        row[c] = feats.get(c, 0.0)
                    new_rows.append(row)

                df_new = pd.DataFrame(new_rows)
                if DATASET_CSV.exists():
                    df_new.to_csv(DATASET_CSV, mode="a", header=False, index=False)
                else:
                    df_new.to_csv(DATASET_CSV, index=False)
                print(f"Appended {len(new_rows)} rows to {DATASET_CSV.name} for User {new_uid}")
            except Exception as e:
                print(f"Warning: Failed to append to dataset CSV: {e}")

            # 3. COMPUTE BASELINE TEMPLATE (mu, sigma) WITH POPULATION PRIORS
            df_s = pd.DataFrame(extracted_sessions)
            mu = df_s[feature_cols].mean(axis=0).to_dict()
            std_series = df_s[feature_cols].std(axis=0)

            std = {}
            for c in feature_cols:
                val = std_series.get(c, 0.0)
                prior = POP_PRIORS.get(c, 0.01)
                ceil_v = MAX_STDS.get(c, 999.0)
                std[c] = float(min(ceil_v, max(val, prior)) if not pd.isna(val) else prior)

            # 4. SAVE TO custom_user_templates.json
            custom_templates[new_uid] = {
                "user_id": new_uid,
                "code": code_id,
                "name": name,
                "mean": mu,
                "std": std
            }
            try:
                with open(CUSTOM_TEMPLATES_FILE, "w", encoding="utf-8") as f:
                    json.dump({str(k): v for k, v in custom_templates.items()}, f, indent=2)
                print(f"Saved template to: {CUSTOM_TEMPLATES_FILE.name}")
            except Exception as e:
                print(f"Warning: Failed to save custom template JSON: {e}")

            # 5. SAVE EXTRACTED FEATURES TO USER-SPECIFIC JSON & EXCEL
            user_export_dir = BASE_DIR / "enrolled_users"
            user_export_dir.mkdir(exist_ok=True)

            user_json_path = user_export_dir / f"features_{safe_name}.json"
            user_root_json_path = BASE_DIR / f"features_{safe_name}.json"
            
            trials_summary = []
            for t_idx, t_feats in enumerate(extracted_sessions, 1):
                trials_summary.append({
                    "trial_number": t_idx,
                    **{k: round(v, 4) for k, v in t_feats.items()}
                })

            export_payload = {
                "user_id": new_uid,
                "code": code_id,
                "name": name,
                "enrollment_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "trials_extracted_features": trials_summary,
                "baseline_profile": {
                    "mean": {k: round(v, 4) for k, v in mu.items()},
                    "std": {k: round(v, 4) for k, v in std.items()}
                }
            }

            try:
                for jp in (user_json_path, user_root_json_path):
                    with open(jp, "w", encoding="utf-8") as jf:
                        json.dump(export_payload, jf, indent=2)
                print(f"Saved user features to JSON: {user_json_path.name}")
            except Exception as e:
                print(f"Warning: Failed to export user JSON: {e}")

            user_xlsx_path = user_export_dir / f"features_{safe_name}.xlsx"
            user_root_xlsx_path = BASE_DIR / f"features_{safe_name}.xlsx"
            try:
                for xp in (user_xlsx_path, user_root_xlsx_path):
                    with pd.ExcelWriter(xp, engine="openpyxl") as writer:
                        pd.DataFrame(trials_summary).to_excel(writer, sheet_name="Trials_Extracted_Features", index=False)
                        base_records = []
                        for col in feature_cols:
                            base_records.append({
                                "Feature": col,
                                "Baseline Mean (mu)": round(mu[col], 4),
                                "Regularized Std (sigma)": round(std[col], 4)
                            })
                        pd.DataFrame(base_records).to_excel(writer, sheet_name="Baseline_Profile", index=False)
                print(f"Saved user features to Excel: {user_xlsx_path.name}")
            except Exception as e:
                print(f"Warning: Failed to export user Excel: {e}")

            # 6. UPDATE IN-MEMORY DIRECTORIES
            user_directory[new_uid] = {
                "user_id": new_uid,
                "code": code_id,
                "name": name,
                "provider": "Apex Private Biometric Vault",
                "card_number": "•••• 8888",
                "cvc": "999",
                "is_custom": True
            }

            self.send_json(200, {
                "success": True,
                "user_id": new_uid,
                "code": code_id,
                "name": name,
                "json_file": f"features_{safe_name}.json",
                "excel_file": f"features_{safe_name}.xlsx",
                "baseline": {
                    "dwell_mean": round(mu.get("dwell_mean", 0.088), 4),
                    "flight_mean": round(mu.get("flight_mean", 0.310), 4),
                    "key_rate": round(mu.get("key_rate", 6.2), 2)
                }
            })

        else:
            self.send_response(404)
            self.end_headers()


def run_server(port=8070):
    server_address = ("127.0.0.1", port)
    httpd = HTTPServer(server_address, ApexBankingHandler)
    print("=" * 80)
    print("APEX BANKING • BEHAVIORAL BIOMETRICS VERIFICATION SERVER")
    print(f"Server running at: http://127.0.0.1:{port}/")
    print(f"Zero-Intrusion Policy: Biometrics active ONLY on Sensitive Wire Transfers.")
    print(f"Champion Model Loaded: {bundle['model'].__class__.__name__} ({len(enrolled_user_templates)} templates)")
    print("=" * 80)
    httpd.serve_forever()


if __name__ == "__main__":
    run_server()
