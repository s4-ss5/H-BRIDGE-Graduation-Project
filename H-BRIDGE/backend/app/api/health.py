"""
health.py
System and Model health check endpoints.
"""

from fastapi import APIRouter
from app.verification.bds_service import bds_service
from app.verification.bhs_service import bhs_service
from app.verification.fusion_service import fusion_service
from app.verification.fusion_service_v2 import fusion_service_v2
from app.verification.static_bds_service import static_bds_service

router = APIRouter(prefix="/api/health", tags=["Health"])

@router.get("")
def health_check():
    return {
        "status": "HEALTHY",
        "system": "H-BRIDGE Core Banking & Fraud Prevention Engine",
        "environment": "Desktop Production Simulation",
        "bhs_service_active": bhs_service.is_loaded,
        "bds_service_active": bds_service.is_loaded,
        "fusion_service_active": fusion_service.is_loaded,
        "fusion_v2_service_active": fusion_service_v2.is_loaded,
        "static_bds_service_active": static_bds_service.is_loaded
    }

@router.get("/models")
def models_health():
    return {
        "bhs": {
            "loaded": bhs_service.is_loaded,
            "feature_count": len(bhs_service.feature_cols),
            "enrolled_users_count": len(bhs_service.enrolled_templates)
        },
        "bds": {
            "loaded": bds_service.is_loaded,
            "feature_count": len(bds_service.features),
            "reference_profile_loaded": bds_service.reference_profile is not None
        },
        "fusion": {
            "loaded": fusion_service.is_loaded,
            "fused_dimensions": fusion_service.fused_dim
        },
        "gate1_static": {
            "loaded": static_bds_service.is_loaded,
            "enrolled_devices": len(static_bds_service.profiles)
        },
        "fusion_v2": {
            "loaded": fusion_service_v2.is_loaded,
            "model_name": fusion_service_v2.model_name,
            "fused_dimensions": fusion_service_v2.fused_dim,
            "platt_calibrated": fusion_service_v2.platt is not None
        }
    }
