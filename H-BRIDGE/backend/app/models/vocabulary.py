"""
vocabulary.py
Centralized value register for the Phase 2 receipt-lifecycle vocabulary.

Work package T4 (G0). Every entry carries a grounding label:

- FROZEN DDL     byte-grounded in the rev_003 migration constants
                 (CHECK constraints / column domains of
                 alembic/versions/rev_003_receipt_lifecycle.py).
                 Authoritative; tests cross-check these literals.
- MODEL          grounded in the synced SQLAlchemy model definitions
                 (app/models/*.py) and the live rev_002 schema.
- RECORDED       recorded from the governing consolidated authorization
                 review (HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW
                 v1.0.1 with Amendments A1-A2). The review is not a repo
                 artifact; the verbatim register text is scheduled to land
                 in the Phase 2 implementation spec via the T6 sync. Entries
                 labeled RECORDED are the recorded register values, pending
                 that verbatim sync.
- REPO-EVIDENCE  grounded by a repository-wide code scan (value observed in
                 shipped application code on 2026-11-18).

No value in this module is invented: anything not grounded by one of the
labels above is deliberately absent.

T4 CLOSURE (2026-11-18): the three reconstruction flags recorded at G0 —
(1) SecurityEvent code<->severity assignments, (2) the RECEIPT_PENDING
outcome binding, (3) the ROLLED_OVER active/superseded partition — are
RESOLVED from repository evidence and the recorded decisions, per the
user's instruction, because the verbatim section 3.6 register text of the
consolidated review was not available for transcription. See
SECURITY_EVENT_CODE_SEVERITY, OUTCOME_RECEIPT_PENDING and
SUPERSEDED_EXCLUSION_REASON_CODES below, and the T4 Closure Report in
docs/audit/ for the executed evidence.
"""

# ---------------------------------------------------------------------------
# Settlement receipt lifecycle (FROZEN DDL: settlement_receipts CHECK domains)
# ---------------------------------------------------------------------------

#: Receipt lifecycle states. The only permitted transition is
#: UNCONSUMED -> CONSUMED (trigger trg_receipts_lifecycle R1); receipts are
#: born UNCONSUMED with no consumption marker (trg_receipts_no_failure_marker)
#: and are non-destructive records that cannot be deleted
#: (trg_receipts_no_delete).
RECEIPT_STATUS_UNCONSUMED = "UNCONSUMED"
RECEIPT_STATUS_CONSUMED = "CONSUMED"
RECEIPT_STATUSES = (
    RECEIPT_STATUS_UNCONSUMED,
    RECEIPT_STATUS_CONSUMED,
)

# ---------------------------------------------------------------------------
# Transaction data provenance origins (FROZEN DDL: transactions.data_origin
# CHECK domain; backfill server default)
# ---------------------------------------------------------------------------

DATA_ORIGIN_PRODUCTION = "PRODUCTION"
DATA_ORIGIN_SEED = "SEED"
DATA_ORIGIN_TEST = "TEST"
DATA_ORIGIN_IMPORT = "IMPORT"
DATA_ORIGIN_UNVERIFIED = "UNVERIFIED"
DATA_ORIGINS = (
    DATA_ORIGIN_PRODUCTION,
    DATA_ORIGIN_SEED,
    DATA_ORIGIN_TEST,
    DATA_ORIGIN_IMPORT,
    DATA_ORIGIN_UNVERIFIED,
)
#: Backfill/creation default for rows predating Phase 2 provenance capture.
DEFAULT_DATA_ORIGIN = DATA_ORIGIN_UNVERIFIED
#: data_origin is immutable once assigned
#: (trigger trg_transactions_origin_immutable).

# ---------------------------------------------------------------------------
# Evidence tiers (MODEL: TIER_2A/TIER_2B in adaptive.py + spec §2;
# RECORDED: UNCLASSIFIED added by the Phase 2 register)
# ---------------------------------------------------------------------------

EVIDENCE_TIER_2A_STEP_UP = "TIER_2A_STEP_UP"
EVIDENCE_TIER_2B_PASSIVE = "TIER_2B_PASSIVE"
#: RECORDED: register value for evidence that has not yet been tier-classified.
EVIDENCE_TIER_UNCLASSIFIED = "UNCLASSIFIED"
EVIDENCE_TIERS = (
    EVIDENCE_TIER_2A_STEP_UP,
    EVIDENCE_TIER_2B_PASSIVE,
    EVIDENCE_TIER_UNCLASSIFIED,
)

# ---------------------------------------------------------------------------
# Evidence exclusion reason codes
# (RECORDED: active register; MODEL/SPEC: superseded historical codes)
# ---------------------------------------------------------------------------

#: RECORDED active register: evidence excluded because the transaction was
#: not a live settlement (not attested by the settlement path).
EXCLUSION_ORIGIN_NOT_LIVE_SETTLEMENT = "ORIGIN_NOT_LIVE_SETTLEMENT"
#: RECORDED active register: evidence excluded because no consumed settlement
#: receipt attestation exists for its transaction.
EXCLUSION_ORIGIN_NO_SETTLEMENT_RECEIPT = "ORIGIN_NO_SETTLEMENT_RECEIPT"
#: RECORDED active register (partition reconciled 2026-11-18). Authority: the
#: frozen T6 G0 sync note of HBRIDGE_PHASE2_IMPLEMENTATION_SPEC_v1.0.1.md —
#: item 2 (active exclusion register = ORIGIN_NOT_LIVE_SETTLEMENT |
#: ORIGIN_NO_SETTLEMENT_RECEIPT | ROLLED_OVER; the SUPERSEDED historical-only
#: list is exactly STEP_UP_FAILED/STEP_UP_EXPIRED/STEP_UP_ABANDONED/
#: FRAUD_DISPUTED) and item 4 (the §5 cycle state machine's ROLLED_OVER
#: cycle-status usage is superseded) — corroborated by the model comment in
#: app/models/adaptive.py. Meaning: evidence excluded because its source
#: cycle was rolled over (superseded by a later cycle before eligibility).
#: Partition — ONE literal, TWO disjoint roles: ROLLED_OVER is ACTIVE as an
#: exclusion reason code (it appears in ACTIVE_EXCLUSION_REASON_CODES below;
#: Phase 3+ ingestion may write it) and SUPERSEDED as an adaptive-cycle
#: status (the status domain ADAPTIVE_CYCLE_STATUSES no longer contains it).
#: No separate identifier is required: the roles live in disjoint columns,
#: neither column has a DB CHECK domain (register-level constraint only),
#: and no preserved data carries the superseded role. See the ROLLED_OVER
#: Reconciliation Report (docs/audit/) for the executed evidence.
EXCLUSION_ROLLED_OVER = "ROLLED_OVER"
ACTIVE_EXCLUSION_REASON_CODES = (
    EXCLUSION_ORIGIN_NOT_LIVE_SETTLEMENT,
    EXCLUSION_ORIGIN_NO_SETTLEMENT_RECEIPT,
    EXCLUSION_ROLLED_OVER,
)

#: Superseded historical codes (Phase 2 spec v1.0.1 §2 and the pre-T2 model
#: comments): readable for historical decoding only; never written by active
#: paths. The registry repurposed rollover from a cycle status to an exclusion
#: code and moved step-up lifecycle outcomes to the step-up consumption state.
#: NOTE: ROLLED_OVER is NOT among the superseded exclusion codes — its
#: exclusion-code role is ACTIVE (frozen T6 sync note item 2); only its
#: cycle-status role is superseded (item 4).
SUPERSEDED_EXCLUSION_STEP_UP_FAILED = "STEP_UP_FAILED"
SUPERSEDED_EXCLUSION_STEP_UP_EXPIRED = "STEP_UP_EXPIRED"
SUPERSEDED_EXCLUSION_STEP_UP_ABANDONED = "STEP_UP_ABANDONED"
SUPERSEDED_EXCLUSION_FRAUD_DISPUTED = "FRAUD_DISPUTED"
SUPERSEDED_EXCLUSION_REASON_CODES = (
    SUPERSEDED_EXCLUSION_STEP_UP_FAILED,
    SUPERSEDED_EXCLUSION_STEP_UP_EXPIRED,
    SUPERSEDED_EXCLUSION_STEP_UP_ABANDONED,
    SUPERSEDED_EXCLUSION_FRAUD_DISPUTED,
)
ALL_EXCLUSION_REASON_CODES = ACTIVE_EXCLUSION_REASON_CODES + SUPERSEDED_EXCLUSION_REASON_CODES

# ---------------------------------------------------------------------------
# Evidence lifecycle statuses (MODEL: adaptive.py EvidenceTransaction)
# ---------------------------------------------------------------------------

EVIDENCE_STATUS_COLLECTING = "COLLECTING"
EVIDENCE_STATUS_MATURING = "MATURING"
EVIDENCE_STATUS_ELIGIBLE = "ELIGIBLE"
EVIDENCE_STATUS_EXCLUDED = "EXCLUDED"
EVIDENCE_STATUS_DISPUTED = "DISPUTED"
EVIDENCE_STATUSES = (
    EVIDENCE_STATUS_COLLECTING,
    EVIDENCE_STATUS_MATURING,
    EVIDENCE_STATUS_ELIGIBLE,
    EVIDENCE_STATUS_EXCLUDED,
    EVIDENCE_STATUS_DISPUTED,
)
#: Evidence rows carrying an exclusion marker are terminal (marker immutable,
#: row undeletable: trg_evidence_marker_row_terminal / trg_evidence_marker_no_delete).

# ---------------------------------------------------------------------------
# Outcomes (RECORDED)
# ---------------------------------------------------------------------------

#: RECORDED: outcome value for a settled payload whose receipt attestation is
#: pending consumption. T4 CLOSURE (2026-11-18): this value has NO binding in
#: the G0-migrated schema — no column, CHECK domain or server default admits or
#: stores it — and a repository-wide scan found no active consumer (the
#: `outcome` fields in shipped code are Gate-1 outcomes such as VERIFIED_MATCH,
#: a different concept, not this register value). The value is therefore
#: finalized as RECORDED-only, deliberately unbound in G0; any DB binding is a
#: Phase 3+ receipt-service concern and must not be retro-fitted into the G0
#: schema.
OUTCOME_RECEIPT_PENDING = "RECEIPT_PENDING"

# ---------------------------------------------------------------------------
# Adaptive cycle statuses (MODEL: adaptive.py AdaptiveCycle; frozen T6 sync
# note item 4: ROLLED_OVER's cycle-status role is SUPERSEDED — repurposed
# into the exclusion register; the active statuses are the four below)
# ---------------------------------------------------------------------------

CYCLE_STATUS_COLLECTING = "COLLECTING"
CYCLE_STATUS_MATURING = "MATURING"
CYCLE_STATUS_EVALUATED = "EVALUATED"
CYCLE_STATUS_ABORTED = "ABORTED"
ADAPTIVE_CYCLE_STATUSES = (
    CYCLE_STATUS_COLLECTING,
    CYCLE_STATUS_MATURING,
    CYCLE_STATUS_EVALUATED,
    CYCLE_STATUS_ABORTED,
)

# ---------------------------------------------------------------------------
# Adaptive clock states (FROZEN DDL: adaptive_clock_state CHECK domain)
# ---------------------------------------------------------------------------

CLOCK_STATE_UNINITIALIZED = "UNINITIALIZED"
CLOCK_STATE_ACTIVE = "ACTIVE"
ADAPTIVE_CLOCK_STATES = (
    CLOCK_STATE_UNINITIALIZED,
    CLOCK_STATE_ACTIVE,
)
#: The table is a database-enforced zero-or-one-row singleton keyed to the
#: constant 'ADAPTIVE_CLOCK'; G0 creates it EMPTY (no initialization).

# ---------------------------------------------------------------------------
# Adaptive proposal statuses (MODEL: adaptive.py AdaptiveProposal)
# ---------------------------------------------------------------------------

PROPOSAL_STATUS_PENDING_APPROVAL = "PENDING_APPROVAL"
PROPOSAL_STATUS_APPROVED = "APPROVED"
PROPOSAL_STATUS_REJECTED = "REJECTED"
PROPOSAL_STATUS_EXPIRED = "EXPIRED"
ADAPTIVE_PROPOSAL_STATUSES = (
    PROPOSAL_STATUS_PENDING_APPROVAL,
    PROPOSAL_STATUS_APPROVED,
    PROPOSAL_STATUS_REJECTED,
    PROPOSAL_STATUS_EXPIRED,
)

# ---------------------------------------------------------------------------
# Transaction state machine (MODEL: transaction.py module docstring)
# ---------------------------------------------------------------------------

TRANSACTION_STATUS_PENDING_VERIFICATION = "PENDING_VERIFICATION"
TRANSACTION_STATUS_APPROVED = "APPROVED"
TRANSACTION_STATUS_STEP_UP_REQUIRED = "STEP_UP_REQUIRED"
TRANSACTION_STATUS_HOLD_FOR_REVIEW = "HOLD_FOR_REVIEW"
TRANSACTION_STATUS_EXECUTED = "EXECUTED"
TRANSACTION_STATUS_REJECTED = "REJECTED"
TRANSACTION_STATUS_FAILED = "FAILED"
TRANSACTION_STATUS_TECHNICAL_FAILURE = "TECHNICAL_FAILURE"
TRANSACTION_STATUSES = (
    TRANSACTION_STATUS_PENDING_VERIFICATION,
    TRANSACTION_STATUS_APPROVED,
    TRANSACTION_STATUS_STEP_UP_REQUIRED,
    TRANSACTION_STATUS_HOLD_FOR_REVIEW,
    TRANSACTION_STATUS_EXECUTED,
    TRANSACTION_STATUS_REJECTED,
    TRANSACTION_STATUS_FAILED,
    TRANSACTION_STATUS_TECHNICAL_FAILURE,
)

# ---------------------------------------------------------------------------
# Security audit event vocabulary
# ---------------------------------------------------------------------------

#: MODEL: security.py SecurityEvent.severity column domain.
SECURITY_EVENT_SEVERITY_INFO = "INFO"
SECURITY_EVENT_SEVERITY_WARNING = "WARNING"
SECURITY_EVENT_SEVERITY_HIGH = "HIGH"
SECURITY_EVENT_SEVERITY_CRITICAL = "CRITICAL"
SECURITY_EVENT_SEVERITIES = (
    SECURITY_EVENT_SEVERITY_INFO,
    SECURITY_EVENT_SEVERITY_WARNING,
    SECURITY_EVENT_SEVERITY_HIGH,
    SECURITY_EVENT_SEVERITY_CRITICAL,
)

#: REPO-EVIDENCE register: every security_events.event_type literal observed in
#: shipped application code (AST scan of 2026-11-18), with the emitting
#: module(s). T4 CLOSURE: the register now includes USER_CREATED, which the
#: scan found emitted at app/api/admin.py (admin user-creation endpoint, role
#: == "ADMIN" branch emits ADMIN_USER_CREATED, else USER_CREATED) but which
#: was absent from the recorded register — 35 registered codes became 36
#: de-facto codes; hardware inspection & mismatch additions expanded this to 40.
#: Severity assignments are frozen in
#: SECURITY_EVENT_CODE_SEVERITY below. (app/api/admin.py line ~73 is a
#: response mapping on the audit read path, not an emission site.)
SECURITY_EVENT_CODES = {
    "ACCOUNT_CREATED": ("app/api/admin.py",),
    "ACCOUNT_STATUS_CHANGE": ("app/api/admin.py",),
    "ADMIN_APPROVED_HARDWARE_UPDATE": ("app/api/admin.py",),
    "ADMIN_LOCKED_USER_FOR_INSPECTION": ("app/api/admin.py",),
    "ADMIN_USER_CREATED": ("app/api/admin.py",),
    "AGENT_CREDENTIAL_ENROLLED": ("app/api/agent.py",),
    "AGENT_ENROLLMENT_SIGNATURE_REJECTED": ("app/api/agent.py",),
    "AGENT_ENROLLMENT_STARTED": ("app/api/agent.py",),
    "BHS_KEYSTROKE_ENROLLED": ("app/api/enrollment.py",),
    "BHS_MOUSE_ENROLLED": ("app/api/enrollment.py",),
    "CUSTOMER_CONFIRMED_HARDWARE_INSPECTION": ("app/api/auth.py",),
    "DEMO_ENVIRONMENT_RESET": ("app/api/admin.py",),
    "DEVICE_ACTIVATED": ("app/api/enrollment.py",),
    "DEVICE_AUTO_PAIRED_LOCAL": ("app/api/enrollment.py",),
    "DEVICE_PAIRING_COMPLETED": ("app/api/enrollment.py",),
    "EMAIL_VERIFICATION_APPROVED": ("app/api/verification.py",),
    "ENROLLMENT_COMPLETED": ("app/api/auth.py",),
    "FRAUD_BLOCKED_BY_USER": ("app/api/verification.py",),
    "FRAUD_REJECTED": ("app/api/verification.py",),
    "HARDWARE_MISMATCH_REJECTED": ("app/api/verification.py",),
    "LOGIN_FAILED": ("app/api/auth.py",),
    "LOGIN_SUCCESS": ("app/api/auth.py",),
    "LOGOUT": ("app/api/auth.py",),
    "PROFILE_ADAPTIVE_UPDATE": ("app/services/profile_governance_service.py",),
    "PROFILE_SUPERVISOR_APPROVED": ("app/services/profile_governance_service.py", "app/services/mlops_service.py"),
    "PROFILE_SUPERVISOR_REJECTED": ("app/services/profile_governance_service.py",),
    "PROFILE_UPDATE_PENDING_SUPERVISOR": ("app/services/profile_governance_service.py",),
    "PROFILE_UPDATE_RATE_LIMITED": ("app/services/profile_governance_service.py",),
    "STEP_UP_CHALLENGED": ("app/api/verification.py",),
    "STEP_UP_SUCCESS": ("app/api/verification.py",),
    "SYSTEM_INITIALIZED": ("app/database/seed.py",),
    "TELEMETRY_BASELINE_ENROLLED": ("app/api/enrollment.py",),
    "TRANSACTION_ADMIN_APPROVED": ("app/api/admin.py",),
    "TRANSACTION_ADMIN_REJECTED": ("app/api/admin.py",),
    "TRANSACTION_EXECUTED": ("app/database/seed.py",),
    "TRANSFER_EXECUTED": ("app/api/transfers.py",),
    "TRANSFER_INITIATED": ("app/api/transfers.py",),
    "USER_CREATED": ("app/api/admin.py",),
    "VERIFICATION_APPROVED": ("app/api/verification.py",),
    "VERIFICATION_TECHNICAL_FAILURE": ("app/api/verification.py",),
}

#: REPO-EVIDENCE severity assignment table (T4 CLOSURE, 2026-11-18): for each
#: registered code, the severity literals emitted by its call site(s). Grounded
#: by the repository-wide AST scan of shipped app/ code (every Call carrying
#: both event_type and severity keywords) recorded in the T4 Closure Report;
#: nothing invented. Two sites are dynamic and were resolved by reading them:
#: - ACCOUNT_STATUS_CHANGE (app/api/admin.py): dual severity — WARNING when
#:   freezing, INFO when unfreezing — encoded as the tuple ("WARNING", "INFO").
#: - ADMIN_USER_CREATED | USER_CREATED (app/api/admin.py): the event_type is a
#:   role-conditional IfExp but the severity is the constant INFO.
#: Values are tuples of the possible severities; single-severity codes carry a
#: one-element tuple. Note: SECURITY_EVENT_SEVERITY_HIGH is a valid model
#: domain value but no registered code currently emits it.
SECURITY_EVENT_CODE_SEVERITY = {
    "ACCOUNT_CREATED": ("INFO",),
    "ACCOUNT_STATUS_CHANGE": ("WARNING", "INFO"),
    "ADMIN_APPROVED_HARDWARE_UPDATE": ("INFO",),
    "ADMIN_LOCKED_USER_FOR_INSPECTION": ("WARNING",),
    "ADMIN_USER_CREATED": ("INFO",),
    "AGENT_CREDENTIAL_ENROLLED": ("INFO",),
    "AGENT_ENROLLMENT_SIGNATURE_REJECTED": ("WARNING",),
    "AGENT_ENROLLMENT_STARTED": ("INFO",),
    "BHS_KEYSTROKE_ENROLLED": ("INFO",),
    "BHS_MOUSE_ENROLLED": ("INFO",),
    "CUSTOMER_CONFIRMED_HARDWARE_INSPECTION": ("INFO",),
    "DEMO_ENVIRONMENT_RESET": ("WARNING",),
    "DEVICE_ACTIVATED": ("INFO",),
    "DEVICE_AUTO_PAIRED_LOCAL": ("INFO",),
    "DEVICE_PAIRING_COMPLETED": ("INFO",),
    "EMAIL_VERIFICATION_APPROVED": ("INFO",),
    "ENROLLMENT_COMPLETED": ("INFO",),
    "FRAUD_BLOCKED_BY_USER": ("CRITICAL",),
    "FRAUD_REJECTED": ("CRITICAL",),
    "HARDWARE_MISMATCH_REJECTED": ("CRITICAL",),
    "LOGIN_FAILED": ("WARNING",),
    "LOGIN_SUCCESS": ("INFO",),
    "LOGOUT": ("INFO",),
    "PROFILE_ADAPTIVE_UPDATE": ("INFO",),
    "PROFILE_SUPERVISOR_APPROVED": ("WARNING",),
    "PROFILE_SUPERVISOR_REJECTED": ("WARNING",),
    "PROFILE_UPDATE_PENDING_SUPERVISOR": ("WARNING",),
    "PROFILE_UPDATE_RATE_LIMITED": ("INFO",),
    "STEP_UP_CHALLENGED": ("WARNING",),
    "STEP_UP_SUCCESS": ("INFO",),
    "SYSTEM_INITIALIZED": ("INFO",),
    "TELEMETRY_BASELINE_ENROLLED": ("INFO",),
    "TRANSACTION_ADMIN_APPROVED": ("INFO",),
    "TRANSACTION_ADMIN_REJECTED": ("WARNING",),
    "TRANSACTION_EXECUTED": ("INFO",),
    "TRANSFER_EXECUTED": ("INFO",),
    "TRANSFER_INITIATED": ("INFO",),
    "USER_CREATED": ("INFO",),
    "VERIFICATION_APPROVED": ("INFO",),
    "VERIFICATION_TECHNICAL_FAILURE": ("CRITICAL",),
}

# ---------------------------------------------------------------------------
# Compatibility rules (trigger-registry semantics; RECORDED + FROZEN DDL)
# ---------------------------------------------------------------------------
COMPATIBILITY_RULES = (
    "An evidence row WITHOUT an exclusion marker (exclusion_reason_code IS NULL) "
    "claims production eligibility and requires a consumed settlement receipt "
    "attestation (registry T1/T3); rows carrying a marker are excluded.",
    "An evidence row carrying an exclusion marker is terminal: the marker cannot "
    "be changed, replaced, or cleared, and the row cannot be deleted (T4/T8).",
    "Receipts are born UNCONSUMED with no consumption marker; the only lifecycle "
    "transition is UNCONSUMED -> CONSUMED with an atomic, complete consumption "
    "marker set at or after settled_at; consumption fields and receipt identity "
    "columns are immutable once consumed; receipts cannot be deleted (T2/T5/T6/T7/T9).",
    "transactions.data_origin is immutable once assigned; rows predating Phase 2 "
    "backfill as UNVERIFIED (trigger trg_transactions_origin_immutable + default).",
    "Superseded exclusion codes are readable for historical decoding only and are "
    "never written by active paths.",
    "Step-up challenges carry an atomic consumption lifecycle (consumed/consumed_at) "
    "for replay protection; the partial unique index uq_stepup_single_consumable "
    "allows at most one unconsumed challenge per transaction.",
)


def is_active_exclusion_reason(code: str) -> bool:
    """True when `code` is an active register exclusion code."""
    return code in ACTIVE_EXCLUSION_REASON_CODES
