"""
fusion_service.py
Multimodal Feature-Level Fusion service (H-BRIDGE).
Concatenates:
  - 23 BHS template-relative biometric deviation features
  - 8 BDS hardware/OS telemetry deviation features
Into a unified 31-dimensional feature vector.
Invokes the Champion Hybrid Verifier Model (hbridge_fusion_champion.joblib).
"""

import time
from pathlib import Path
import joblib
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[3]
FUSION_MODEL_PATH = BASE_DIR / "research" / "fusion" / "hbridge_fusion_champion.joblib"

class FusionService:
    def __init__(self):
        self.model = None
        self.feature_labels = []
        self.bhs_dim = 23
        self.bds_dim = 8
        self.fused_dim = 31
        self.is_loaded = False
        self._load_artifacts()

    def _load_artifacts(self):
        try:
            if not FUSION_MODEL_PATH.exists():
                print(f"[Fusion Warning] Model not found at {FUSION_MODEL_PATH}")
                return

            bundle = joblib.load(FUSION_MODEL_PATH)
            self.model = bundle["model"]
            self.feature_labels = bundle["feature_labels"]
            self.bhs_dim = bundle["bhs_dim"]
            self.bds_dim = bundle["bds_dim"]
            self.fused_dim = bundle["fused_dim"]
            self.is_loaded = True
            print(f"[Fusion Initialized] Loaded Multimodal Champion Model (31-dim).")
        except Exception as e:
            print(f"[Fusion Error] Initialization failure: {e}")
            self.is_loaded = False

    def fuse_and_verify(self, bhs_z_vector: list, bds_z_vector: list) -> dict:
        """
        Executes feature-level fusion by vector concatenation and scores with Hybrid Verifier.
        """
        if not self.is_loaded or self.model is None:
            raise RuntimeError("H-BRIDGE Multimodal Fusion service is unavailable")

        if len(bhs_z_vector) != self.bhs_dim:
            raise ValueError(f"Invalid BHS vector dimension: expected {self.bhs_dim}, got {len(bhs_z_vector)}")
        if len(bds_z_vector) != self.bds_dim:
            raise ValueError(f"Invalid BDS vector dimension: expected {self.bds_dim}, got {len(bds_z_vector)}")

        fused_vector = np.array([bhs_z_vector + bds_z_vector])

        t0 = time.perf_counter()
        prob_genuine = float(self.model.predict_proba(fused_vector)[0, 1])
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "hybrid_score": round(prob_genuine, 4),
            "confidence_pct": round(prob_genuine * 100.0, 1),
            "fraud_risk_pct": round((1.0 - prob_genuine) * 100.0, 1),
            "fused_dim": self.fused_dim,
            "latency_ms": latency_ms,
            "fused_vector": (bhs_z_vector + bds_z_vector)
        }

fusion_service = FusionService()
