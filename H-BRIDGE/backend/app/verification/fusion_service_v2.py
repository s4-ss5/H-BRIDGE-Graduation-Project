"""
fusion_service_v2.py
Multimodal Feature-Level Fusion service - Champion v2 (H-BRIDGE Step 3 artifact).

Loads hbridge_fusion_v2.joblib produced by HBRIDGE_STEP3_FUSION_V2:
  - GradientBoostingClassifier (200 trees, depth 3) trained with grouped
    (by-user) partitioning, per-device telemetry baselines and neutral-Z
    missingness handling (see STEP3_REPORT.md).
  - Platt calibration fitted on dedicated calibration users; all reported
    scores are CALIBRATED probabilities P(genuine | x).

Same fuse_and_verify() interface as fusion_service.py (v1) so the API layer
can switch models without touching the request flow. The v1 service remains
available untouched for A/B comparison.
"""

import time
from pathlib import Path
import joblib
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[3]
FUSION_V2_MODEL_PATH = BASE_DIR / "research" / "fusion" / "hbridge_fusion_v2.joblib"


class FusionServiceV2:
    def __init__(self):
        self.model = None
        self.platt = None
        self.model_name = None
        self.feature_labels = []
        self.bhs_dim = 23
        self.bds_dim = 8
        self.fused_dim = 31
        self.is_loaded = False
        self._load_artifacts()

    def _load_artifacts(self):
        try:
            if not FUSION_V2_MODEL_PATH.exists():
                print(f"[FusionV2 Warning] Model not found at {FUSION_V2_MODEL_PATH}")
                return

            bundle = joblib.load(FUSION_V2_MODEL_PATH)
            self.model = bundle["model"]
            self.platt = bundle.get("platt")
            self.model_name = bundle.get("model_name", "unknown")
            self.feature_labels = bundle["feature_labels"]
            self.bhs_dim = bundle["bhs_dim"]
            self.bds_dim = bundle["bds_dim"]
            self.fused_dim = bundle["fused_dim"]
            self.is_loaded = True
            print(f"[FusionV2 Initialized] Loaded {self.model_name} champion "
                  f"({self.fused_dim}-dim, Platt-calibrated).")
        except Exception as e:
            print(f"[FusionV2 Error] Initialization failure: {e}")
            self.is_loaded = False

    def fuse_and_verify(self, bhs_z_vector: list, bds_z_vector: list) -> dict:
        if not self.is_loaded or self.model is None:
            raise RuntimeError("H-BRIDGE Fusion v2 service is unavailable")

        if len(bhs_z_vector) != self.bhs_dim:
            raise ValueError(f"Invalid BHS vector dimension: expected {self.bhs_dim}, got {len(bhs_z_vector)}")
        if len(bds_z_vector) != self.bds_dim:
            raise ValueError(f"Invalid BDS vector dimension: expected {self.bds_dim}, got {len(bds_z_vector)}")

        fused_vector = np.array([bhs_z_vector + bds_z_vector])

        t0 = time.perf_counter()
        raw_prob = float(self.model.predict_proba(fused_vector)[0, 1])
        if self.platt is not None:
            prob_genuine = float(self.platt.predict_proba(np.array([[raw_prob]]))[0, 1])
        else:
            prob_genuine = raw_prob
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "hybrid_score": round(prob_genuine, 4),
            "raw_score": round(raw_prob, 4),
            "confidence_pct": round(prob_genuine * 100.0, 1),
            "fraud_risk_pct": round((1.0 - prob_genuine) * 100.0, 1),
            "model_name": self.model_name,
            "calibrated": self.platt is not None,
            "fused_dim": self.fused_dim,
            "latency_ms": latency_ms,
            "fused_vector": (bhs_z_vector + bds_z_vector)
        }


fusion_service_v2 = FusionServiceV2()
