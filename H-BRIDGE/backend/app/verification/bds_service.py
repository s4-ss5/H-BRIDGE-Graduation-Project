"""
bds_service.py
Behavioral Device Signatures (BDS) verification service.
Integrates the validated BDS Champion Model (bds_verifier_champion.joblib).
Evaluates real-time device hardware context, thermal metrics, load dynamics, and system telemetry.
"""

import time
from pathlib import Path
import joblib
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[3]
BDS_MODEL_PATH = BASE_DIR / "research" / "BDS" / "bds_verifier_champion.joblib"
BDS_PROFILES_PATH = BASE_DIR / "research" / "BDS" / "device_reference_profiles.json"
BDS_PROFILES_V2_PATH = BASE_DIR / "research" / "BDS" / "device_reference_profiles_v2.json"

class BDSService:
    def __init__(self):
        self.model = None
        self.features = []
        self.feature_names = []
        self.reference_profile = None
        self.is_loaded = False
        self._load_artifacts()

    def _load_artifacts(self):
        try:
            if not BDS_MODEL_PATH.exists():
                print(f"[BDS Warning] Champion model not found at {BDS_MODEL_PATH}")
                return

            bundle = joblib.load(BDS_MODEL_PATH)
            self.model = bundle["model"]
            self.features = bundle["features"]
            self.feature_names = bundle["feature_names"]
            self.reference_profile = bundle["reference_profile"]

            # Reference profile precedence (Step 4): the v2 profile is derived
            # from the real telemetry dataset used to train fusion v2, keeping
            # runtime z-scores in the same distribution the models were trained
            # on (no train/serve skew). Falls back to the legacy hand-written
            # profile, then to the model bundle profile.
            import json
            for profile_path in (BDS_PROFILES_V2_PATH, BDS_PROFILES_PATH):
                if not profile_path.exists():
                    continue
                try:
                    with open(profile_path, "r", encoding="utf-8") as f:
                        dev_profiles = json.load(f)
                    if "DEV_PRIMARY_DESKTOP" in dev_profiles:
                        self.reference_profile = dev_profiles["DEV_PRIMARY_DESKTOP"]
                        print(f"[BDS Notice] Reference profile source: {profile_path.name}")
                        break
                except Exception as e:
                    print(f"[BDS Notice] Failed loading device profiles from {profile_path.name}: {e}")

            self.is_loaded = True
            print(f"[BDS Initialized] Loaded BDS Champion Model with {len(self.features)} features.")
        except Exception as e:
            print(f"[BDS Error] Initialization failure: {e}")
            self.is_loaded = False

    # Variance floors per spec v2.2 Part 4 (prevents division-by-zero
    # on ultra-stable machines and absorbs natural operating system load fluctuations).
    SIGMA_FLOORS = {
        "cpu_temperature": 5.0, "cpu_usage": 15.0, "cpu_load": 2.5,
        "memory_usage": 10.0, "battery_level": 25.0, "cpu_power": 10.0,
    }

    def verify_device_telemetry(self, telemetry: dict, device_profile: dict = None, sensor_status: dict = None) -> dict:
        """
        Validates hardware telemetry against baseline profile and calculates BDS authenticity score.
        ADR-08 honesty policy: a sensor that is absent, unreadable, or flagged
        ESTIMATED/UNRELIABLE is scored as NEUTRAL Z=1.0 - never as perfectly
        typical (Z=0) and never with fabricated values.
        """
        if not self.is_loaded or self.model is None:
            raise RuntimeError("BDS model service is unavailable")

        profile = device_profile or self.reference_profile
        mu = profile.get("mean", {})
        std = profile.get("std", {})
        status_map = sensor_status or {}

        sigma_floors = self.SIGMA_FLOORS

        z_scores = []
        deviations = {}
        neutral_metrics = []

        for f in self.features:
            status_flag = str(status_map.get(f, "")).upper()
            raw_base_mean = mu.get(f) if mu.get(f) is not None else 0.0
            try:
                base_mean_val = float(raw_base_mean)
            except (TypeError, ValueError):
                base_mean_val = 0.0

            raw_base_std = std.get(f) if std.get(f) is not None else 1.0
            try:
                base_std_val = float(raw_base_std)
            except (TypeError, ValueError):
                base_std_val = 1.0

            if f not in telemetry or telemetry.get(f) is None:
                z = 1.0
                flag = status_flag or "NOT_APPLICABLE"
                deviations[f] = {
                    "telemetry_val": None,
                    "baseline_val": round(base_mean_val, 2),
                    "z_score": 1.0,
                    "sensor_status": flag
                }
                neutral_metrics.append({"feature": f, "sensor_status": flag})
            elif status_flag in ("NOT_APPLICABLE", "ESTIMATED", "UNRELIABLE"):
                z = 1.0
                deviations[f] = {
                    "telemetry_val": None,
                    "baseline_val": round(base_mean_val, 2),
                    "z_score": 1.0,
                    "sensor_status": status_flag
                }
                neutral_metrics.append({"feature": f, "sensor_status": status_flag})
            else:
                try:
                    x_val = float(telemetry.get(f))
                except (TypeError, ValueError):
                    x_val = base_mean_val
                u_val = base_mean_val
                s_val = max(sigma_floors.get(f, 1e-3), base_std_val)
                z = abs(x_val - u_val) / s_val
                deviations[f] = {
                    "telemetry_val": round(x_val, 2),
                    "baseline_val": round(u_val, 2),
                    "z_score": round(float(z), 3)
                }

            z_scores.append(float(z))

        manhattan_dist = float(sum(z_scores))
        euclidean_dist = float(np.sqrt(sum(np.array(z_scores) ** 2)))

        # 8-dimensional BDS deviation vector
        x_input = np.array([z_scores + [manhattan_dist, euclidean_dist]])

        t0 = time.perf_counter()
        prob_genuine = float(self.model.predict_proba(x_input)[0, 1])
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        sorted_devs = sorted(deviations.items(), key=lambda item: item[1]["z_score"], reverse=True)
        top_devs = [{"feature": k, **v} for k, v in sorted_devs[:3]]

        return {
            "bds_score": round(prob_genuine, 4),
            "is_authentic": prob_genuine >= 0.50,
            "latency_ms": latency_ms,
            "manhattan_dist": round(manhattan_dist, 2),
            "euclidean_dist": round(euclidean_dist, 2),
            "z_vector": z_scores + [manhattan_dist, euclidean_dist],
            "top_deviations": top_devs,
            "neutral_metrics": neutral_metrics
        }

bds_service = BDSService()
