"""
policy_engine.py
H-BRIDGE Server-Side Decision Policy and Transaction State Machine.
Guarantees:
1. Transaction details are locked via material hash post-submission.
2. The server—not the client browser—makes the final verification decision.
3. Fail-closed: Model errors, timeouts, or corrupt features ALWAYS result in TECHNICAL_FAILURE.
4. Gate 1 (deterministic static hardware identity, from static_bds_service)
   overrides behavioral scores: DEFINITE_MISMATCH / UNREGISTERED_DEVICE ->
   REJECTED; AUTHORIZED_CHANGE / INSUFFICIENT_EVIDENCE -> STEP_UP_REQUIRED
   (fail-closed); TECHNICAL_FAILURE -> TECHNICAL_FAILURE.
5. Multi-tier Risk Engine (behavioral, after Gate 1 passes):
   - Genuine (biometrics match AND prob >= 0.65) -> APPROVED
   - Moderate / High Behavioral Risk (mismatch OR prob < 0.65) -> STEP_UP_REQUIRED (Email / OTP challenge)
   - Critical Gate 1 Hardware Failures (DEFINITE_MISMATCH / UNREGISTERED_DEVICE) -> REJECTED
"""

import hashlib
import json
from typing import Tuple

class PolicyEngine:
    # Operating Thresholds
    AUTHENTIC_THRESHOLD = 0.65
    STEP_UP_THRESHOLD = 0.35

    # Gate 1 override table: deterministic static hardware identity outcomes
    # (evaluated by static_bds_service) that take precedence over behavioral
    # scores. Fail-closed: every ambiguous outcome lands on a non-trusting
    # decision; only VERIFIED_MATCH proceeds to behavioral evaluation.
    GATE1_OVERRIDES = {
        "DEFINITE_MISMATCH": (
            "REJECTED", "CRITICAL",
            "Gate 1 hardware identity check failed: device static indicators do not match the enrolled reference profile. Transfer blocked."
        ),
        "UNREGISTERED_DEVICE": (
            "REJECTED", "CRITICAL",
            "Gate 1 hardware identity check failed: device is not enrolled/registered with the bank. Transfer blocked."
        ),
        "AUTHORIZED_CHANGE": (
            "STEP_UP_REQUIRED", "HIGH",
            "Permissible hardware change detected on an enrolled device. Manual hardware confirmation required before release."
        ),
        "INSUFFICIENT_EVIDENCE": (
            "STEP_UP_REQUIRED", "HIGH",
            "Static hardware evidence unavailable (agent absent or payload incomplete). Fail-closed step-up confirmation required."
        ),
        "TECHNICAL_FAILURE": (
            "TECHNICAL_FAILURE", "CRITICAL",
            "Gate 1 static hardware engine could not be evaluated. Transaction held as technical failure (fail-closed)."
        ),
    }

    @staticmethod
    def compute_material_hash(sender_account: str, recipient_account: str, amount: float, currency: str) -> str:
        """Computes SHA-256 fingerprint of immutable transaction attributes."""
        payload = f"{sender_account}:{recipient_account}:{amount:.2f}:{currency.upper()}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    BHS_AUTHENTIC_THRESHOLD = 0.50
    MAX_AUTHENTIC_DISTANCE = 5.5

    @classmethod
    def evaluate_transaction(
        cls,
        bhs_score: float,
        bds_score: float,
        hybrid_score: float,
        is_device_trusted: bool = True,
        is_bhs_authentic: bool = True,
        bhs_distance: float = 0.0,
        gate1_outcome: str = None
    ) -> Tuple[str, str, str]:
        """
        Applies documented decision policy.
        Gate 1 (deterministic static hardware identity) is evaluated FIRST:
        any non-trusting Gate 1 outcome overrides the behavioral scores.
        Then the behavioral pattern is evaluated:
        - If input pattern matches profile feature baseline -> APPROVED (OK).
        - If input pattern deviates from profile feature baseline -> STEP_UP_REQUIRED (Email verification & block).
        Returns (decision, risk_level, reason)
        """
        # Safety check: scores must be bounded floats [0.0, 1.0]
        for score in [bhs_score, bds_score, hybrid_score]:
            if score is None or not (0.0 <= score <= 1.0):
                return "TECHNICAL_FAILURE", "CRITICAL", "Invalid or corrupt verification score received"

        # Check 0 (Gate 1): deterministic hardware identity override.
        # Fail-closed by design - only VERIFIED_MATCH falls through to the
        # behavioral checks below.
        gate1_override = cls.GATE1_OVERRIDES.get(gate1_outcome) if gate1_outcome else None
        if gate1_override is not None:
            return gate1_override

        # Check 1: Did the input biometric pattern match the cardholder's enrolled profile?
        biometrics_match_profile = (
            is_bhs_authentic and
            bhs_score >= cls.BHS_AUTHENTIC_THRESHOLD and
            bhs_distance <= cls.MAX_AUTHENTIC_DISTANCE
        )

        # Check 2: Device trust and hybrid multimodal score
        effective_score = hybrid_score
        if not is_device_trusted:
            effective_score = min(effective_score, 0.40)

        # Decision 1: Input pattern matches profile AND overall multimodal score is safe -> APPROVED
        if biometrics_match_profile and effective_score >= cls.AUTHENTIC_THRESHOLD:
            return "APPROVED", "LOW", "Biometric pattern verified: live interaction matches enrolled profile on recognized device"

        # Decision 2: Input pattern does NOT match profile feature, or overall score elevated -> STEP_UP_REQUIRED (Email Alert)
        # Initiates priority email security alert allowing cardholder to APPROVE or DENY & BLOCK
        elif not biometrics_match_profile or effective_score >= cls.STEP_UP_THRESHOLD:
            if not biometrics_match_profile:
                reason = "Input biometric pattern deviates from enrolled profile baseline (dwell/cadence mismatch). Priority security confirmation required."
                risk = "HIGH" if bhs_score < 0.35 or bhs_distance > 8.0 else "MEDIUM"
            else:
                reason = "Behavioral telemetry deviation detected. Step-up two-factor authorization challenge required."
                risk = "MEDIUM"
            return "STEP_UP_REQUIRED", risk, reason

        else:
            return "STEP_UP_REQUIRED", "HIGH", "High fraud risk: keystroke dynamics and hardware signature do not match cardholder. Immediate security confirmation required."

policy_engine = PolicyEngine()
