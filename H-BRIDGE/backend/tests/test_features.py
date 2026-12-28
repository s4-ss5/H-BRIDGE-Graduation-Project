"""
test_features.py
Canonical Test: TC-FEAT-02
Scope: Phase 0B Baseline Stabilization & Feature Normalization Robustness

Verifies:
1. ADR-002: Missing or disabled hardware sensors receive neutral sentinel normalization z = 1.0.
2. Unreliable/estimated sensors receive neutral sentinel normalization z = 1.0.
3. Variance floored at sigma >= 1e-3 prevents division-by-zero on zero-variance features.
4. Fusion vector with neutral sentinels processes cleanly through RandomForestClassifier without NaNs.
"""

import sys
import math
from pathlib import Path
import pytest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.verification.bds_service import bds_service
from app.verification.fusion_service_v2 import fusion_service_v2


def test_tc_feat_02_missing_sensor_neutral_sentinel():
    """Verify that completely absent telemetry features receive z = 1.0 sentinel."""
    # Empty telemetry dictionary
    result = bds_service.verify_device_telemetry(telemetry={})

    # z_vector contains 6 raw z-scores + 2 distance metrics
    raw_z_scores = result["z_vector"][:6]
    for i, z_val in enumerate(raw_z_scores):
        assert z_val == 1.0, f"Expected neutral z=1.0 for missing feature index {i}, got {z_val}"

    # Verify all 6 features recorded in neutral_metrics
    assert len(result["neutral_metrics"]) == 6
    neutral_feature_names = {m["feature"] for m in result["neutral_metrics"]}
    assert neutral_feature_names == {"cpu_temperature", "cpu_usage", "cpu_load", "memory_usage", "battery_level", "cpu_power"}


def test_tc_feat_02_unreliable_sensor_status_neutral_sentinel():
    """Verify that sensors flagged as UNRELIABLE or ESTIMATED receive z = 1.0 sentinel."""
    telemetry = {
        "cpu_temperature": 85.0,  # Far outside baseline
        "cpu_usage": 99.0,
        "sensor_status": {
            "cpu_temperature": "UNRELIABLE",
            "cpu_usage": "ESTIMATED"
        }
    }
    result = bds_service.verify_device_telemetry(telemetry=telemetry, sensor_status=telemetry["sensor_status"])

    # Features 0 (cpu_temperature) and 1 (cpu_usage) must be 1.0
    assert result["z_vector"][0] == 1.0, f"Expected 1.0 for UNRELIABLE cpu_temperature, got {result['z_vector'][0]}"
    assert result["z_vector"][1] == 1.0, f"Expected 1.0 for ESTIMATED cpu_usage, got {result['z_vector'][1]}"


def test_tc_feat_02_zero_variance_sigma_floor():
    """Verify that zero standard deviation in reference profile does not trigger division by zero."""
    zero_std_profile = {
        "bds_mean": {"cpu_temperature": 45.0, "cpu_usage": 20.0},
        "bds_std": {"cpu_temperature": 0.0, "cpu_usage": 0.0}  # Degenerate zero variance
    }
    telemetry = {"cpu_temperature": 50.0, "cpu_usage": 25.0}

    result = bds_service.verify_device_telemetry(telemetry=telemetry, device_profile=zero_std_profile)
    for i in range(6):
        z_val = result["z_vector"][i]
        assert not math.isnan(z_val), f"NaN produced at index {i}"
        assert not math.isinf(z_val), f"Inf produced at index {i}"
        assert z_val > 0.0


def test_tc_feat_02_neutral_fusion_inference_stability():
    """Verify that a fusion vector composed of neutral sentinels evaluates without error."""
    # 23-dim BHS vector: 21 raw z-scores + 2 derived distances (Manhattan, Euclidean)
    raw_bhs = [1.0] * 21
    bhs_manhattan = float(sum(raw_bhs))
    bhs_euclidean = float(np.sqrt(sum(np.array(raw_bhs) ** 2)))
    bhs_z_vector = raw_bhs + [bhs_manhattan, bhs_euclidean]
    assert len(bhs_z_vector) == 23

    # 8-dim BDS vector: 6 raw z-scores + 2 derived distances (Manhattan, Euclidean)
    raw_bds = [1.0] * 6
    bds_manhattan = float(sum(raw_bds))
    bds_euclidean = float(np.sqrt(sum(np.array(raw_bds) ** 2)))
    bds_z_vector = raw_bds + [bds_manhattan, bds_euclidean]
    assert len(bds_z_vector) == 8

    fusion_res = fusion_service_v2.fuse_and_verify(bhs_z_vector, bds_z_vector)

    assert "hybrid_score" in fusion_res
    assert "confidence_pct" in fusion_res
    assert not math.isnan(fusion_res["hybrid_score"])
    assert 0.0 <= fusion_res["hybrid_score"] <= 1.0
