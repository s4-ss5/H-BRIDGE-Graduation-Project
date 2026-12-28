"""
receipts.py
SQLAlchemy models for the Phase 2 receipt-lifecycle schema additions:
- SettlementReceipt: settlement receipt attestation ledger (separate from
  financial settlement; keyed integrity tag; lifecycle UNCONSUMED -> CONSUMED only).
- AdaptiveClockState: DB-enforced at-most-one-row singleton for the adaptive
  clock (zero or one row; if a row exists its key must be 'ADAPTIVE_CLOCK').

Governing Specifications: HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW
v1.0.1 with Amendments A1-A2 (work package T2 - declarative definitions only),
ADR-016.

Declarative definitions mirror the authoritative rev_003 DDL exactly:
settlement_receipts has NO token column and NO devices composite FK (not in the
frozen register); NULLability beyond the register is not added.
"""

from sqlalchemy import (
    CHAR, CheckConstraint, Column, DateTime, ForeignKey,
    ForeignKeyConstraint, Integer, String, Text,
)

from app.database.session import Base


class SettlementReceipt(Base):
    """Settlement receipt attestation for delivered transaction payloads.

    Lifecycle: UNCONSUMED (born state, no consumption marker) -> CONSUMED
    (consumed_at + consumed_by_evidence_id set atomically). Receipts are
    non-destructive records: identity columns and the integrity tag are
    immutable; deletion is refused by trg_receipts_no_delete.
    """
    __tablename__ = "settlement_receipts"

    transaction_id = Column(
        Integer, ForeignKey("transactions.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    user_id = Column(Integer, nullable=True)
    device_identifier = Column(String(64), nullable=True)
    settled_at = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=True)
    consumed_at = Column(DateTime, nullable=True)
    consumed_by_evidence_id = Column(String(36), nullable=True)
    integrity_tag = Column(CHAR(64), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('UNCONSUMED', 'CONSUMED')",
        ),
        CheckConstraint(
            "(status = 'UNCONSUMED' AND consumed_at IS NULL AND consumed_by_evidence_id IS NULL) "
            "OR (status = 'CONSUMED' AND consumed_at IS NOT NULL AND consumed_by_evidence_id IS NOT NULL)",
        ),
        ForeignKeyConstraint(
            ["consumed_by_evidence_id", "transaction_id"],
            ["evidence_transactions.id", "evidence_transactions.transaction_id"],
            name="fk_receipts_evidence_attestation",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )


class AdaptiveClockState(Base):
    """Singleton adaptive clock state (database-enforced zero-or-one-row).

    G0 creates the table EMPTY; initialization/anchoring is a later-phase
    adaptive-subsystem action. The PRIMARY KEY + CHECK accept only the constant
    'ADAPTIVE_CLOCK', so at most one row can ever exist; an empty table is a
    valid, permitted state.
    """
    __tablename__ = "adaptive_clock_state"

    clock_singleton_key = Column(Text, primary_key=True, nullable=False)
    state = Column(Text, nullable=False, server_default="UNINITIALIZED")
    anchored_at = Column(DateTime, nullable=True)
    anchored_updated_at = Column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "clock_singleton_key = 'ADAPTIVE_CLOCK'",
        ),
        CheckConstraint(
            "state IN ('UNINITIALIZED', 'ACTIVE')",
        ),
        CheckConstraint(
            "(state = 'UNINITIALIZED' AND anchored_at IS NULL AND anchored_updated_at IS NULL) "
            "OR (state = 'ACTIVE' AND anchored_at IS NOT NULL)",
        ),
    )
