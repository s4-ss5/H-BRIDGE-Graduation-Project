"""
bhs_service.py
Behavioral Human Signatures (BHS) verification service.
Integrates the validated Champion Universal Verifier Model (bhs_universal_verifier_champion.joblib).
Extracts 21 keystroke dynamics and mouse kinematic features directly from browser interaction events.
"""

import json
import math
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[3]
MODEL_PATH = BASE_DIR / "research" / "BHS" / "bhs_universal_verifier_champion.joblib"
TEMPLATES_PATH = BASE_DIR / "research" / "BHS" / "custom_user_templates.json"

class BHSService:
    def __init__(self):
        self.model = None
        self.feature_cols = []
        self.template_features = []
        self.enrolled_templates = {}
        self.is_loaded = False
        self._load_artifacts()

    def _load_artifacts(self):
        try:
            if not MODEL_PATH.exists():
                print(f"[BHS Warning] Champion model not found at {MODEL_PATH}")
                return

            bundle = joblib.load(MODEL_PATH)
            self.model = bundle["model"]
            self.feature_cols = bundle["feature_cols"]
            self.template_features = bundle["template_features"]
            self.enrolled_templates = dict(bundle["user_templates"])

            if TEMPLATES_PATH.exists():
                try:
                    import json
                    with open(TEMPLATES_PATH, "r", encoding="utf-8") as f:
                        custom = json.load(f)
                        for k, v in custom.items():
                            try:
                                self.enrolled_templates[int(k)] = v
                            except ValueError:
                                self.enrolled_templates[k] = v
                except Exception as e:
                    print(f"[BHS Notice] Failed loading custom templates: {e}")

            # Balanced intra-user standard deviation bounds aligned with BHS champion model training
            self.std_floors = {
                "dwell_mean": 0.030, "dwell_std": 0.030, "dwell_median": 0.030, "dwell_iqr": 0.030,
                "flight_mean": 0.105, "flight_std": 0.095, "flight_median": 0.095, "flight_iqr": 0.095,
                "zero_flight_ratio": 0.045, "key_rate": 0.75, "total_key_time": 10.0, "dwell_flight_ratio": 0.15,
                "traj_mean": 150.0, "traj_std": 120.0, "traj_sum": 650.0, "mouse_vel_mean": 180.0,
                "mouse_vel_std": 140.0, "mouse_straight_mean": 0.15, "movement_count": 4.0,
                "dwell_count": 10.0, "flight_count": 10.0
            }
            for t in self.enrolled_templates.values():
                if isinstance(t, dict) and "std" in t:
                    for col, fl in self.std_floors.items():
                        current_val = float(t["std"].get(col, 0.0))
                        if current_val <= 0.0:
                            t["std"][col] = fl
                        else:
                            # Floor only RAISES small values; never shrinks legitimate variance
                            t["std"][col] = max(current_val, fl)

            self.is_loaded = True
            print(f"[BHS Initialized] Loaded Champion Model with {len(self.enrolled_templates)} templates.")
        except Exception as e:
            print(f"[BHS Error] Initialization failure: {e}")
            self.is_loaded = False

    @staticmethod
    def _safe_stats(arr):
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

    def extract_rich_features(self, key_events, mouse_events) -> dict:
        """
        Extracts the standardized 21 BHS features from raw UI interaction events.
        Includes neuromuscular inter-key flight filtering and kinematic stroke segmentation.
        Supports both uppercase ({Key, Event, Epoch}) and lowercase ({key, type, timestamp}) formats,
        as well as both second and millisecond timestamp representations.
        """
        tabless = [e for e in key_events if str(e.get("Key") if e.get("Key") is not None else e.get("key", "")).lower() != "tab"]
        dwells = []
        flights = []
        zero_flights = 0

        # Keystroke intervals
        for i, e in enumerate(tabless):
            event_type = (e.get("Event") or e.get("type") or "").lower()
            kid = e.get("Key") if e.get("Key") is not None else e.get("key")
            try:
                raw_pt = e.get("Epoch") if e.get("Epoch") is not None else e.get("timestamp", 0.0)
                pt = float(raw_pt)
            except (ValueError, TypeError):
                continue

            if event_type in ("pressed", "keydown"):
                for nxt in tabless[i + 1:]:
                    nxt_kid = nxt.get("Key") if nxt.get("Key") is not None else nxt.get("key")
                    nxt_type = (nxt.get("Event") or nxt.get("type") or "").lower()
                    if nxt_kid == kid and nxt_type in ("released", "keyup"):
                        try:
                            raw_nxt_pt = nxt.get("Epoch") if nxt.get("Epoch") is not None else nxt.get("timestamp", 0.0)
                            dt = float(raw_nxt_pt) - pt
                            if dt > 5.0:
                                dt /= 1000.0
                            if 0.02 < dt < 1.2: # Neuromuscular dwell time filter
                                dwells.append(dt)
                        except (ValueError, TypeError):
                            pass
                        break
                    elif nxt_kid != kid:
                        continue
                    else:
                        break

            elif event_type in ("released", "keyup"):
                for nxt in tabless[i + 1:]:
                    nxt_kid = nxt.get("Key") if nxt.get("Key") is not None else nxt.get("key")
                    nxt_type = (nxt.get("Event") or nxt.get("type") or "").lower()
                    if nxt_type in ("pressed", "keydown") and nxt_kid != kid:
                        try:
                            raw_nxt_pt = nxt.get("Epoch") if nxt.get("Epoch") is not None else nxt.get("timestamp", 0.0)
                            fl = float(raw_nxt_pt) - pt
                            if fl > 5.0:
                                fl /= 1000.0
                            # Inter-key flight filter: true neuromuscular transitions are < 0.95s
                            # Pauses > 0.95s are cognitive/form pauses, not neuromuscular transitions
                            if 0.01 <= fl < 0.95:
                                flights.append(fl)
                            elif fl < 0.01 and fl >= 0:
                                zero_flights += 1
                        except (ValueError, TypeError):
                            pass
                        break

        # Mouse Kinematics: Extract raw points and segment into natural movement strokes
        raw_pts = []
        for e in mouse_events:
            if isinstance(e, dict):
                ev = (e.get("Event") or e.get("type") or "").lower()
                if ev in ("movement", "mousemove"):
                    coords = e.get("Coordinates")
                    if not coords:
                        coords = [e.get("x", 0.0), e.get("y", 0.0)]
                    try:
                        raw_ep = e.get("Epoch") if e.get("Epoch") is not None else e.get("timestamp", 0.0)
                        epoch = float(raw_ep)
                    except (ValueError, TypeError):
                        epoch = 0.0
                    if coords and len(coords) >= 2:
                        raw_pts.append((float(coords[0]), float(coords[1]), epoch))

        # Segment raw points into natural movement strokes (pause > 0.12s or jump > 280px marks stroke boundary)
        strokes = []
        curr_stroke = []
        for pt in raw_pts:
            if not curr_stroke:
                curr_stroke.append(pt)
            else:
                dt = pt[2] - curr_stroke[-1][2]
                if dt > 5.0:
                    dt /= 1000.0
                dx = pt[0] - curr_stroke[-1][0]
                dy = pt[1] - curr_stroke[-1][1]
                dist_step = math.hypot(dx, dy)
                if dt > 0.12 or dist_step > 280.0:
                    if len(curr_stroke) > 1:
                        strokes.append(curr_stroke)
                    curr_stroke = [pt]
                else:
                    curr_stroke.append(pt)
        if len(curr_stroke) > 1:
            strokes.append(curr_stroke)

        trajs = []
        velocities = []
        straightness = []

        for pts in strokes:
            if len(pts) > 1:
                dist = sum(math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) for k in range(1, len(pts)))
                dt = pts[-1][2] - pts[0][2]
                if dt > 5.0:
                    dt /= 1000.0
                direct = math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
                # Filter micro-jitters and guard against sub-frame mouse teleport velocity spikes
                if 12.0 < dist < 1500.0:
                    trajs.append(dist)
                    if dt >= 0.03:
                        vel = dist / dt
                        if vel <= 2500.0:
                            velocities.append(vel)
                    straightness.append(min(1.0, max(0.0, direct / dist)))

        dw_mean, dw_std, dw_med, dw_iqr = self._safe_stats(dwells)
        fl_mean, fl_std, fl_med, fl_iqr = self._safe_stats(flights)
        tr_mean, tr_std, tr_med, tr_iqr = self._safe_stats(trajs)
        vel_mean, vel_std, vel_med, _ = self._safe_stats(velocities)
        str_mean, str_std, _, _ = self._safe_stats(straightness)

        # Compute active keystroke burst rate: invariant to idle pauses between form fields
        if dwells and flights:
            active_burst_time = sum(dwells) + sum(flights)
            key_rate = len(dwells) / max(0.4, active_burst_time)
            total_key_time = active_burst_time
        elif len(tabless) >= 2:
            try:
                total_key_time = max(0.5, float(tabless[-1]["Epoch"]) - float(tabless[0]["Epoch"]))
            except Exception:
                total_key_time = 0.0
            key_rate = len(tabless) / max(0.5, total_key_time) if total_key_time > 0 else 0.0
        else:
            total_key_time = 0.0
            key_rate = 0.0

        total_f_count = len(flights) + zero_flights
        zero_flight_ratio = zero_flights / total_f_count if total_f_count > 0 else 0.0
        dw_fl_ratio = dw_mean / fl_mean if fl_mean > 0 else 0.0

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
            "traj_sum": float(sum(trajs)) if trajs else 0.0,
            "mouse_vel_mean": float(vel_mean),
            "mouse_vel_std": float(vel_std),
            "mouse_straight_mean": float(str_mean),
            "movement_count": float(len(trajs)),
            "dwell_count": float(len(dwells)),
            "flight_count": float(len(flights))
        }

    def verify_against_template(self, features: dict, template: dict) -> dict:
        """
        Computes template-relative deviations and scores with BHS Champion Model.
        Clips task-dependent volume z-scores to prevent form-length artifacts.
        """
        if not self.is_loaded or self.model is None:
            raise RuntimeError("BHS model service is unavailable")

        mu = template.get("mean", {})
        std = template.get("std", {})

        z_scores = []
        deviations = {}

        # Task-dependent volume counters vary with form fields filled, not neuromuscular biometrics
        VOLUME_COLS = {"total_key_time", "dwell_count", "flight_count", "traj_sum", "movement_count"}
        MOUSE_KINEMATIC_COLS = {"traj_mean", "traj_std", "traj_sum", "mouse_vel_mean", "mouse_vel_std", "mouse_straight_mean", "movement_count"}
        # Legacy single-session floor defaults that masked fast-typing deviations if persisted in older DB profiles
        LEGACY_INFLATED_DEFAULTS = {
            "dwell_std": 0.050,
            "flight_mean": 0.200, "flight_std": 0.250,
            "flight_median": 0.150, "flight_iqr": 0.200,
            "zero_flight_ratio": 0.050, "key_rate": 1.0,
        }
        FAST_SPEED_LATENCY_COLS = {"flight_mean", "flight_median", "dwell_mean", "dwell_median"}
        has_mouse = bool(features.get("movement_count", 0.0) >= 3 and features.get("traj_std", 0.0) > 10.0)

        for col in self.feature_cols:
            x_val = float(features.get(col, 0.0) or 0.0)
            u_val = float(mu.get(col, 0.0) or 0.0)
            fl = self.std_floors.get(col, 0.025)
            s_raw = float(std.get(col, fl) or fl)
            if col in LEGACY_INFLATED_DEFAULTS and abs(s_raw - LEGACY_INFLATED_DEFAULTS[col]) <= 1e-4:
                s_val = fl
            else:
                s_val = max(fl, s_raw)
            # Symmetric proportional bound when typing faster than baseline (prevents zero-floor compression)
            if col in FAST_SPEED_LATENCY_COLS and x_val < u_val and u_val > 0.0:
                s_val = min(s_val, max(fl * 0.55, 0.35 * u_val))
            raw_z = abs(x_val - u_val) / s_val

            # Bound task-dependent interaction length variations (form fields vs full paragraphs)
            if col in VOLUME_COLS:
                z = min(0.3, raw_z)
            elif not has_mouse and col in MOUSE_KINEMATIC_COLS:
                # Keyboard-focused transaction without mouse navigation: neutral kinematic bound
                z = min(0.3, raw_z)
            else:
                # Moderate 0.75x softening when session variance is tighter than baseline
                # (avoids false friction on genuine users without forgiving fast/robotic impostors like 0.5x)
                if col in ("dwell_std", "flight_std", "flight_iqr") and x_val < u_val:
                    raw_z *= 0.75
                # Soft-margin cap at 3.0 sigma to prevent single-feature blowout (e.g. from cognitive pauses)
                z = min(3.0, raw_z)

            z_scores.append(float(z))
            deviations[col] = {
                "session_val": round(float(x_val), 3),
                "baseline_val": round(float(u_val), 3),
                "z_score": round(float(z), 3)
            }

        manhattan_dist = float(sum(z_scores))
        euclidean_dist = float(np.sqrt(sum(np.array(z_scores) ** 2)))

        # 23-dimensional vector matching template_features
        x_input = np.array([z_scores + [manhattan_dist, euclidean_dist]])

        t0 = time.perf_counter()
        prob_genuine = float(self.model.predict_proba(x_input)[0, 1])
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        sorted_devs = sorted(deviations.items(), key=lambda item: item[1]["z_score"], reverse=True)
        top_devs = [{"feature": k, **v} for k, v in sorted_devs[:5]]

        return {
            "bhs_score": round(prob_genuine, 4),
            "is_authentic": prob_genuine >= 0.50,
            "latency_ms": latency_ms,
            "manhattan_dist": round(manhattan_dist, 2),
            "euclidean_dist": round(euclidean_dist, 2),
            "z_vector": z_scores + [manhattan_dist, euclidean_dist],
            "top_deviations": top_devs
        }

    def enroll_new_template(self, user_id: int, user_code: str, name: str, session_feature_dicts: list) -> dict:
        """
        Calculates mean and standard deviation across enrollment sessions (Operation 7),
        applies population variance floors to prevent small-sample collapse,
        and registers the new template in memory and disk.
        """
        if not session_feature_dicts:
            raise ValueError("At least one enrollment session is required")

        means = {}
        stds = {}

        for col in self.feature_cols:
            vals = [float(s.get(col, 0.0)) for s in session_feature_dicts]
            mu = float(np.mean(vals))
            if len(vals) > 1:
                sigma = float(np.std(vals, ddof=1))
            else:
                sigma = 0.0
            floor = self.std_floors.get(col, 0.05)
            sigma = max(sigma, floor)
            means[col] = mu
            stds[col] = sigma

        template = {
            "user_id": user_id,
            "code": user_code,
            "name": name,
            "mean": means,
            "std": stds
        }

        self.enrolled_templates[user_id] = template

        # Save to custom_user_templates.json
        try:
            custom_data = {}
            if TEMPLATES_PATH.exists():
                with open(TEMPLATES_PATH, "r", encoding="utf-8") as f:
                    try:
                        custom_data = json.load(f)
                    except Exception:
                        custom_data = {}
            custom_data[str(user_id)] = template
            with open(TEMPLATES_PATH, "w", encoding="utf-8") as f:
                json.dump(custom_data, f, indent=2)
        except Exception as e:
            print(f"[BHS Enrollment Error] Failed writing custom templates: {e}")

        return template

bhs_service = BHSService()

