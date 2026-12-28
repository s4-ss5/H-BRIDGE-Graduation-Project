"""
models package initialization.
Exports the full unified relational model set:
- 20 baseline tables (Phase 0B schema; the restricted rev_001 bootstrap set)
- 9 adaptive tables (Phase 1, rev_002)
- 2 Phase 2 receipt-lifecycle tables (rev_003): settlement_receipts,
  adaptive_clock_state

Importing this package registers every model on Base.metadata so that
cross-table relationships and composite foreign keys resolve (e.g.
fk_receipts_evidence_attestation references evidence_transactions).
rev_001's bootstrap behavior is unaffected by additions here: its create_all
is restricted to its own 20 EXPECTED_BASELINE_TABLES.
"""

from app.models.user import User, UserSession
from app.models.account import Account, Beneficiary, AccountLedger
from app.models.transaction import Transaction, TransactionChallenge, EnrollmentChallenge, Device
from app.models.device_profile import (
    DeviceCredential,
    DeviceProfile,
    IndicatorRecord,
    DeviceTelemetryBaseline,
    DeviceStaticProfile,
    ProfileUpdateLedger
)
from app.models.verification import VerificationAttempt, BHSProfile
from app.models.security import BehaviorProfile, SecurityEvent, StepUpChallenge, HardwareInspectionLock
from app.models.adaptive import (
    AdaptiveCycle,
    AdaptiveProfile,
    EvidenceTransaction,
    AdaptiveProposal,
    ProposalApproval,
    ProfileActivationIntent,
    ReconciliationLease,
    QuarantineRecord,
    OutboxEvent
)
from app.models.receipts import SettlementReceipt, AdaptiveClockState

# Restricted runtime bootstrap set: the 20 Phase 0B baseline tables.
# Single source for the application's startup/seed create_all (main.py,
# seed.py). Mirrors rev_001_baseline.EXPECTED_BASELINE_TABLES (the alembic
# side is byte-frozen and cannot import from here; the AC-1 migration tests
# cross-check both lists for set equality). Runtime create_all must stay
# restricted to this set so that a fresh database remains migration-shaped:
# adaptive and receipt-lifecycle tables belong to the alembic revision chain
# (rev_002 / rev_003) and are created WITH their indexes and triggers only by
# the migrations, never by ORM create_all.
BASELINE_TABLE_NAMES = (
    'users',
    'sessions',
    'device_static_profiles',
    'profile_update_ledger',
    'security_events',
    'step_up_challenges',
    'accounts',
    'beneficiaries',
    'enrollment_challenges',
    'devices',
    'bhs_profiles',
    'behavior_profiles',
    'transactions',
    'device_credentials',
    'device_profiles',
    'device_telemetry_baselines',
    'account_ledgers',
    'transaction_challenges',
    'indicator_records',
    'verification_attempts',
)
