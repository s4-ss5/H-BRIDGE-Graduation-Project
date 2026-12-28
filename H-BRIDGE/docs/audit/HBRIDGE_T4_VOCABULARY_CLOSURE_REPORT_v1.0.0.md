# HBRIDGE T4 VOCABULARY CLOSURE REPORT v1.0.0

| Field | Value |
|---|---|
| Report ID | HBRIDGE-T4-VOCABULARY-CLOSURE-REPORT |
| Version | 1.0.0 |
| Date | 2026-11-18 |
| Scope | G0 finalization — T4 vocabulary closure only (three reconstruction flags, vocabulary.py sync, superseded-code emission verification, executed test evidence) |
| Authority | User instruction (2026-11-18): execute G0 finalization tasks; resolve the three pending T4 vocabulary reconstructions from **repo evidence only**; do not modify the live database; do not run Alembic against the live database; do not begin Phase 2 |
| Parent report | `HBRIDGE_PHASE2_FINAL_PRE_AUTHORIZATION_VERIFICATION_REPORT.md` (addendum §10.4 updated PENDING → RESOLVED by this closure) |

---

## 1. Executive summary

The three T4 reconstruction flags recorded at G0 were **RESOLVED** from
repository evidence and the recorded decisions, per the user's explicit
instruction, because the verbatim §3.6 register text of the consolidated
authorization review (HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW
v1.0.1) was never available in the repository for transcription. Grounding
labels in `app/models/vocabulary.py` were updated accordingly
(REPO-EVIDENCE + recorded decisions); **nothing was invented**.

Resolution outcomes:

1. **SecurityEvent code↔severity assignments** — resolved and frozen as the
   new `SECURITY_EVENT_CODE_SEVERITY` table (36 codes). The resolution
   surfaced a register correction: the prior register held **35** codes
   (the earlier "36" was an overcount); the scan found one additional
   de-facto code, `USER_CREATED`, which is now registered (**36 de-facto
   codes**).
2. **`RECEIPT_PENDING` binding** — finalized **unbound**: no G0-migrated
   schema binding and no repository consumer exist; any DB binding is a
   Phase 3+ receipt-service concern.
3. **`ROLLED_OVER` partition** — finalized per the recorded decision
   (confirmed 2026-11-18): ACTIVE as an evidence exclusion reason code,
   SUPERSEDED as an adaptive-cycle status.

Executed verification: new suite `tests/test_vocabulary.py` **12/12
passed**; AC-1 suite re-confirmed **25/25**; parity `PARITY RESULT: ALL
PASS`; guard smoke `GUARD SMOKE OK` (python exit 0); live-DB hash unchanged
`55e482f98a9e07cac44b84f519a198c483ce6ae2466434025e62fe4c8c0c7c11`.

---

## 2. Resolution 1 — SecurityEvent code↔severity assignments

### 2.1 Method (executed)

Repository-wide **AST scan** of `H-BRIDGE/backend/app/**/*.py`: every `Call`
node carrying **both** `event_type` and `severity` keyword arguments (this
captures both the `SecurityEvent(...)` construction form and the
`audit_service.log(...)` helper form). Non-Constant `event_type`/`severity`
values were flagged as dynamic sites and resolved by reading the code.
Comments are not AST constants, so comment-only mentions are naturally
excluded.

Scan date: 2026-11-18. Results: **33 constant-severity sites** + **3 dynamic
sites**.

### 2.3 Register correction (executed finding)

- The register in vocabulary.py held **35** codes (cross-diff of register
  vs scan: `register size: 35`).
- The scan emitted **36 distinct codes**: all 35 registered codes were
  found in shipped code (`in register, not found in scan: []`), plus one
  **unregistered** code: `USER_CREATED` (`found in scan, not in register:
  ['USER_CREATED']`).
- `USER_CREATED` is emitted at `app/api/admin.py` (admin user-creation
  endpoint) as the else-branch of a role-conditional IfExp:
  `event_type="ADMIN_USER_CREATED" if role == "ADMIN" else "USER_CREATED"`,
  severity `"INFO"` (constant). It was added to `SECURITY_EVENT_CODES`
  with emitting module `("app/api/admin.py",)`.
- The `app/api/admin.py` line-73 site was verified to be a **response
  mapping** on the audit read path (`SecurityEventResponse(...)`), not an
  emission site — no assignment there.

### 2.3 Resolved severity table (nothing invented)

`SECURITY_EVENT_CODE_SEVERITY` (36 entries; values are tuples of possible
severities):

| Severity | Codes |
|---|---|
| CRITICAL (×3) | `FRAUD_BLOCKED_BY_USER`, `FRAUD_REJECTED`, `VERIFICATION_TECHNICAL_FAILURE` (all app/api/verification.py) |
| WARNING — single (×8) | `AGENT_ENROLLMENT_SIGNATURE_REJECTED` (agent.py), `DEMO_ENVIRONMENT_RESET` (admin.py), `LOGIN_FAILED` (auth.py), `PROFILE_SUPERVISOR_APPROVED` (profile_governance_service.py), `PROFILE_SUPERVISOR_REJECTED` (profile_governance_service.py), `PROFILE_UPDATE_PENDING_SUPERVISOR` (profile_governance_service.py), `STEP_UP_CHALLENGED` (verification.py), `TRANSACTION_ADMIN_REJECTED` (admin.py) |
| WARNING/INFO — dual (×1) | `ACCOUNT_STATUS_CHANGE` (admin.py) — `severity="WARNING" if payload.is_frozen else "INFO"` → WARNING when freezing, INFO when unfreezing |
| INFO (×24) | all remaining codes, including `ADMIN_USER_CREATED` and `USER_CREATED` (constant INFO at the role-conditional site) |

Notes grounded by the scan:

- `HIGH` is a valid severity domain value (`security.py` model comment:
  `"INFO", "WARNING", "HIGH", "CRITICAL"`) but **no registered code emits
  it**. The domain itself is MODEL-grounded by comment — `severity` is a
  plain `String(20)` column with **no DB CHECK constraint**, and
  `event_type` is `String(60)` with no constraint either; in G0 the
  register table is the only constraint on these vocabularies.
- Two sites are dynamic; both were resolved by reading the code, and the
  IfExp-aware AST test (`test_register_matches_shipped_emissions_exactly`)
  asserts the register EQUALS the shipped emission triples exactly —
  guarding future drift in both directions.

---

## 3. Resolution 2 — `RECEIPT_PENDING` binding (finalized unbound)

Executed scan findings:

- **No DB binding:** no G0-migrated schema column, CHECK domain or server
  default admits or stores the value; `RECEIPT_PENDING` appears nowhere in
  the rev_003 DDL constants (asserted by
  `test_receipt_pending_finalized_unbound`).
- **No repository consumer:** no active app module references the constant
  (AST scan; asserted by the same test). The `outcome` fields found in
  shipped code are **Gate-1 outcomes** (`VERIFIED_MATCH`,
  `AUTHORIZED_CHANGE`, `TECHNICAL_FAILURE`, …) produced by the verification
  policy engine — a different concept from this register value.
- **Finalization:** `OUTCOME_RECEIPT_PENDING` remains `RECORDED`-grounded
  and is deliberately **unbound in G0**. Any DB binding is a Phase 3+
  receipt-service concern and must not be retro-fitted into the G0 schema.

---

## 4. Resolution 3 — `ROLLED_OVER` partition (reconciled 2026-11-18; authority cited)

- **Authority (frozen, hash-pinned `9c2c6143…` in §10.2 of the parent
  report):** `HBRIDGE_PHASE2_IMPLEMENTATION_SPEC_v1.0.1.md` G0 sync note
  **item 2** — the active exclusion register is
  `ORIGIN_NOT_LIVE_SETTLEMENT | ORIGIN_NO_SETTLEMENT_RECEIPT | ROLLED_OVER`,
  and the SUPERSEDED historical-decoding-only list is exactly
  `STEP_UP_FAILED` / `STEP_UP_EXPIRED` / `STEP_UP_ABANDONED` /
  `FRAUD_DISPUTED` (spec §1.3 line 88 is the marked in-body copy of the
  same correction) — and **item 4** — the §5 cycle state machine's
  `ROLLED_OVER` cycle-status usage is superseded; active cycle statuses are
  `COLLECTING | MATURING | EVALUATED | ABORTED`.
- **Corroboration:** `app/models/adaptive.py` model comment ("Active
  register (recorded from the consolidated review …): the ORIGIN_* codes +
  ROLLED_OVER") and the original T4 RECORDED register — two independent
  transcriptions, identical content.
- `ROLLED_OVER` is **ACTIVE** as an evidence exclusion reason code
  (`ACTIVE_EXCLUSION_REASON_CODES`; Phase 3+ ingestion may write it).
- `ROLLED_OVER` is **SUPERSEDED** as an adaptive-cycle status: absent from
  `ADAPTIVE_CYCLE_STATUSES`; the pre-G0 state machines and schema-contract
  usages are historical narrative only.
- **One literal, two disjoint roles — no separate identifiers** (rationale
  and executed evidence: Reconciliation Note, §11).
- Asserted by `test_rolled_over_partition_is_active_code_not_cycle_status`
  (including the direct assertion that `ROLLED_OVER` is not in
  `SUPERSEDED_EXCLUSION_REASON_CODES`).

---

## 5. Superseded-code emission verification (clean result)

The four superseded exclusion codes (`STEP_UP_FAILED`, `STEP_UP_EXPIRED`,
`STEP_UP_ABANDONED`, `FRAUD_DISPUTED`) appear **only** in:

- `app/models/vocabulary.py` — the register definitions themselves; and
- `app/models/adaptive.py` — a comment documenting the historical-decoding
  rule.

**No active code path writes them.** This is now a standing executable
assertion: `test_no_superseded_code_in_active_code` (AST scan over all
`app/**/*.py` excluding vocabulary.py; comments naturally ignored).

---

## 6. Changed files and hashes (SHA-256)

| File | Change | SHA-256 |
|---|---|---|
| `H-BRIDGE/backend/app/models/vocabulary.py` | Module docstring T4-closure note; `SECURITY_EVENT_CODES` comment updated + `USER_CREATED` added (35 → 36 codes); new `SECURITY_EVENT_CODE_SEVERITY` table; `OUTCOME_RECEIPT_PENDING` finalized unbound; `ROLLED_OVER` partition language finalized | `a04cab6124b725b43317bf0d57f5c7caa24b97a428e88bfe2c14a3a903f5e395` |
| `H-BRIDGE/backend/tests/test_vocabulary.py` | **New** — closure verification suite (12 tests) | `2364ee72de1151123890de82a65d094401bfbb7705e74bebbcf61d4b6d339b2d` |
| `H-BRIDGE/docs/audit/HBRIDGE_PHASE2_FINAL_PRE_AUTHORIZATION_VERIFICATION_REPORT.md` | §10.2 T4 row hashes updated; §10.4 flags RESOLVED with evidence; §10.8 item 1 → documented limitation | `414db4e20e673f0ebaa7523e59fd09e966110b22779f7b67c8d23a57541902bf` |
| `H-BRIDGE/docs/audit/HBRIDGE_T4_VOCABULARY_CLOSURE_REPORT_v1.0.0.md` | **New** — this report | (self; hash to be recorded by the next audit action if pinned) |

Pre-closure vocabulary.py hash (superseded): `acd6708ee6974a46bb614399951df7a38a1e97d8054f9aec74958fd3bfa4a8ae`.

*The hashes above are the closure-state values pinned in parent report
§10.2. The ROLLED_OVER reconciliation (§11) subsequently edited
vocabulary.py and test_vocabulary.py; post-reconciliation hashes are
recorded in §11.*

---

## 7. Test commands and actual results (executed)

All commands executed in workdir `H-BRIDGE/backend` (Python 3.12.1 /
pytest 9.1.1 / SQLAlchemy 2.0.25 / alembic 1.20.1 / SQLite 3.43.1).

| Command | Actual result |
|---|---|
| `python -m pytest tests/test_vocabulary.py -v` | **12 passed** in 1.15 s (12/12, 0 failed) |
| `python -m pytest tests/test_rev003_migration.py -v` | **25 passed** in 14.62 s (AC-1 baseline re-confirmed) |
| `python "C:\Users\User\AppData\Local\Temp\opencode\parity_t2.py"` | `PARITY RESULT: ALL PASS` (31 tables registered; semantic parity of both new tables + all 6 column triples) |
| `python "C:\Users\User\AppData\Local\Temp\opencode\smoke_guard.py"` | `GUARD SMOKE OK` — all 7 scenarios; python exit code **0** (verified via `PYEXIT=0`; a first PowerShell-hosted run displayed a cosmetic `Exit code: 1` caused by PowerShell 5.1 promoting stderr INFO records to NativeCommandError, not by the script) |

### What the 12 vocabulary tests assert (all executed)

1. **Frozen-DDL cross-checks:** receipt statuses, clock states and data
   origins are exactly the rev_003 CHECK domains (parsed from the DDL
   constants).
2. **Behavioral DDL enforcement (in-memory SQLite):** rev_003 DDL executed;
   valid register values accepted; invalid status/state/origin rejected
   with `IntegrityError`; `data_origin` server default `UNVERIFIED`
   applied; the born-UNCONSUMED receipt rule enforced.
3. **Partition tests:** active/superseded exclusion codes disjoint,
   complete, ≤ VARCHAR(40); `ROLLED_OVER` active as code, absent from
   cycle statuses; `is_active_exclusion_reason` behavior.
4. **`RECEIPT_PENDING` unbound:** no constant consumer in app/ outside
   vocabulary.py; absent from all rev_003 DDL constants.
5. **Code↔severity consistency:** severity-table keys == code-register
   keys (36); all values non-empty tuples within the model domain;
   `ACCOUNT_STATUS_CHANGE` dual; `HIGH` emitted by no code.
6. **Register-accuracy AST scan:** the (code, severity, module) triples
   collected from shipped app/ code (IfExp-aware) are EXACTLY the register
   expanded — no phantom codes, no missing codes, no module drift.
7. **Superseded-code static scan:** no superseded exclusion code constant
   in any active app module.

---

## 8. Live-database assurance (read-only)

- Live DB: `H-BRIDGE/backend/data/hbridge_bank.db` — opened read-only
  (hash check only). SHA-256 after all closure work:
  `55e482f98a9e07cac44b84f519a198c483ce6ae2466434025e62fe4c8c0c7c11`
  (**unchanged**, matches the post-remediation state recorded in §10.7 of
  the parent report).
- No Alembic migration was run against the live database during this
  closure (all migration testing is tempfile-based in the AC-1 suite).
- Forensic snapshot `C:\Users\User\AppData\Local\Temp\opencode\hbridge_bank_corrupted_20261118_0526.db`
  and `data/backups/` snapshots untouched.

---

## 9. Unresolved findings and limitations (honest disclosure)

1. **§3.6 grounding limitation (documented, not resolved away):** the
   verbatim §3.6 register text was never available; the resolutions are
   REPO-EVIDENCE/recorded-decision grounded per the user's instruction. If
   the verbatim text surfaces later, reconcile it against
   `SECURITY_EVENT_CODE_SEVERITY` via `tests/test_vocabulary.py` — any
   disagreement would be a finding against the shipped code, not against
   the register.
2. **Register was silently incomplete before closure:** the pre-closure
   register (35 codes) missed `USER_CREATED`; the register's own
   "every observed literal" claim was wrong until this scan. Corrected;
   the register-accuracy test now enforces exact equality continuously.
3. **Severity domain is comment-grounded:** `SecurityEvent.severity` has no
   DB CHECK (and `event_type` none either); the four-value severity domain
   and the code register are application-level constraints only in G0.
   `HIGH` is defined but emitted by no code — dead domain value,
   observation only.
4. **Dynamic emission sites:** two call sites are conditional
   (`ACCOUNT_STATUS_CHANGE` dual severity; `ADMIN_USER_CREATED`|
   `USER_CREATED` role-conditional). Both are resolved and encoded in the
   register; the IfExp-aware test guards them.
5. **Inherited from the parent report (unchanged by this closure):** (a)
   applying `alembic upgrade head` to the live database still requires its
   own authorization (models-ahead-of-schema skew persists by design at
   rev_002); (b) D-OPEN-07 Option B approval sentence still OPEN; (c) the
   59-test canonical inventory's non-migration tests were not re-run in
   this closure.

---

## 10. Cross-updates applied to the parent report

- §10.2: T4 artifact-hash row updated to the closure-final vocabulary.py
  hash + the new test file hash (pre-closure hash retained for lineage).
- §10.4: re-titled `(RESOLVED — repo-evidence, 2026-11-18)`; all three
  flags resolved with the executed evidence and the 35/36-count correction.
- §10.8: item 1 re-worded from "pending the authoritative text" to
  "UNAVAILABLE; documented limitation; reconciliation path defined".
- Parent report new SHA-256: `414db4e20e673f0ebaa7523e59fd09e966110b22779f7b67c8d23a57541902bf`.

## 11. Reconciliation Note — ROLLED_OVER classification (added 2026-11-18)

A focused reconciliation was requested because the T4 classification
("ACTIVE as exclusion code, SUPERSEDED as cycle status") was read against a
prior decision recalled as "superseded historical-only code". Executed
findings (full evidence trail:
`HBRIDGE_T4_ROLLED_OVER_RECONCILIATION_REPORT_v1.0.0.md`):

1. **No repository record classifies the exclusion code `ROLLED_OVER` as
   superseded/historical-only.** The superseded list is enumerated four
   times (frozen T6 sync note item 2; spec §1.3 line 88; adaptive.py model
   comment; `SUPERSEDED_EXCLUSION_REASON_CODES`) and never includes it.
   The recalled "historical-only" decision matches the **cycle-status
   role** (T6 sync note item 4), not the exclusion code.
2. The standing classification is therefore **confirmed, not overridden**:
   one literal, two disjoint roles (ACTIVE exclusion code / SUPERSEDED
   cycle status). No separate identifiers — the frozen authority
   deliberately reused the literal ("the register repurposes rollover as
   an EXCLUSION code"), the domains never co-occur, neither column has a
   DB CHECK, and the live DB holds zero rows in either table (read-only
   probe).
3. Precision edits applied after the classification was established:
   vocabulary.py comments now cite the frozen T6 sync note items 2/4 as
   authority; the partition test gained the direct
   `ROLLED_OVER ∉ SUPERSEDED_EXCLUSION_REASON_CODES` assertion; §4 above
   was reworded with citations. No classification value was changed; the
   frozen T6 spec and the parent report were not edited.

**Post-reconciliation hashes:** vocabulary.py
`41fa3a12a1429050169b9ee86f5c122b46e184b8285000bc877777e415cbd777`;
test_vocabulary.py
`65d463e513332b6b5e69ca9362a9ee14d12746e7c814c04ac8fae1a919bfea67`
(pre-reconciliation values remain pinned in parent report §10.2 and in
§6 above; refresh §10.2 only via an authorized audit action).
`tests/test_vocabulary.py` re-run after the edits: **12 passed**.

---

*End of T4 Vocabulary Closure Report v1.0.0 (G0 finalization + ROLLED_OVER reconciliation, 2026-11-18).*
