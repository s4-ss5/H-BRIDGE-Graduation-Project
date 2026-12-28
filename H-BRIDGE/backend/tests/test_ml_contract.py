"""
test_ml_contract.py
Canonical Test: TC-ML-01
Scope: Phase 0B Baseline Stabilization & Classifier Contract Verification

Verifies:
1. Champion hybrid fusion model artifact lineage: RandomForestClassifier (150 trees, max depth 7).
2. Platt calibration is None on active production model (ADR-001).
3. Input dimension is strictly 31 features (23 BHS + 8 BDS).
4. Feature name register and feature ordering match authoritative contract exactly.
"""

import sys
from pathlib import Path
import joblib
import pytest
from sklearn.ensemble import RandomForestClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "research" / "fusion" / "hbridge_fusion_v2.joblib"


def test_tc_ml_01_champion_model_lineage_and_parameters():
    """Verify runtime champion model is RandomForestClassifier with 150 estimators and max_depth 7."""
    assert MODEL_PATH.exists(), f"Model binary not found at {MODEL_PATH}"
    artifact = joblib.load(MODEL_PATH)

    assert isinstance(artifact, dict), "Expected dict artifact envelope"
    assert "model" in artifact, "Missing 'model' key in artifact"

    clf = artifact["model"]
    assert isinstance(clf, RandomForestClassifier), f"Expected RandomForestClassifier, got {type(clf)}"
    assert clf.n_estimators == 150, f"Expected 150 estimators, got {clf.n_estimators}"
    assert clf.max_depth == 7, f"Expected max_depth 7, got {clf.max_depth}"
    assert artifact.get("platt") is None, f"Production champion must have platt=None (uncalibrated), got {artifact.get('platt')}"


def test_tc_ml_01_feature_dimensions_and_counts():
    """Verify 31-dimensional serving vector: 23 BHS (21 raw + 2 derived) + 8 BDS (6 raw + 2 derived)."""
    artifact = joblib.load(MODEL_PATH)

    assert artifact.get("fused_dim") == 31, f"Expected fused_dim 31, got {artifact.get('fused_dim')}"
    assert artifact.get("bhs_dim") == 23, f"Expected bhs_dim 23, got {artifact.get('bhs_dim')}"
    assert artifact.get("bds_dim") == 8, f"Expected bds_dim 8, got {artifact.get('bds_dim')}"

    assert len(artifact.get("bhs_features", [])) == 21, "Must have exactly 21 raw BHS features"
    assert len(artifact.get("bds_features", [])) == 6, "Must have exactly 6 raw BDS features"


def test_tc_ml_01_feature_labels_order():
    """Verify exact 31 feature names and sequence in serving vector."""
    artifact = joblib.load(MODEL_PATH)
    labels = artifact.get("feature_labels", [])
    assert len(labels) == 31

    expected_labels = [
        # 21 BHS z-scores
        'bhs_dwell_mean_z', 'bhs_dwell_std_z', 'bhs_dwell_median_z', 'bhs_dwell_iqr_z',
        'bhs_flight_mean_z', 'bhs_flight_std_z', 'bhs_flight_median_z', 'bhs_flight_iqr_z',
        'bhs_zero_flight_ratio_z', 'bhs_key_rate_z', 'bhs_total_key_time_z',
        'bhs_dwell_flight_ratio_z', 'bhs_traj_mean_z', 'bhs_traj_std_z', 'bhs_traj_sum_z',
        'bhs_mouse_vel_mean_z', 'bhs_mouse_vel_std_z', 'bhs_mouse_straight_mean_z',
        'bhs_movement_count_z', 'bhs_dwell_count_z', 'bhs_flight_count_z',
        # 2 BHS derived distance metrics
        'bhs_manhattan', 'bhs_euclidean',
        # 6 BDS z-scores
        'bds_cpu_temperature_z', 'bds_cpu_usage_z', 'bds_cpu_load_z',
        'bds_memory_usage_z', 'bds_battery_level_z', 'bds_cpu_power_z',
        # 2 BDS derived distance metrics
        'bds_manhattan', 'bds_euclidean'
    ]

    assert labels == expected_labels, "Feature labels sequence mismatch with contract"
