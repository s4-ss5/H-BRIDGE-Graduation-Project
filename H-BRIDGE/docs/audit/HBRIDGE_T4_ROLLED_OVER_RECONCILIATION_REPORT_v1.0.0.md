# HBRIDGE T4 ROLLED_OVER RECONCILIATION REPORT v1.0.0

| Field | Value |
|---|---|
| Report ID | HBRIDGE-T4-ROLLED-OVER-RECONCILIATION |
| Version | 1.0.0 |
| Date | 2026-11-18 |
| Scope | Focused reconciliation of the ROLLED_OVER classification only. No live-database modification; no migrations run. |
| Trigger | Apparent conflict: the T4 Closure Report classifies ROLLED_OVER as ACTIVE (exclusion code) / SUPERSEDED (cycle status), while a previously recorded decision was recalled as classifying ROLLED_OVER as a superseded historical-only code. |
| Verdict | **Standing classification CONFIRMED, not overridden.** One literal, two disjoint roles. The recalled "historical-only" decision matches the cycle-status role, not the exclusion code. No repo record classifies the exclusion code ROLLED_OVER as historical-only. |

---

## 1. Exact source of the previously recorded decision(s)

The repo contains **four independent, mutually consistent decision records** for
the exclusion register, and **one record** for the cycle-status role. None of
them classifies the exclusion code `ROLLED_OVER` as superseded/historical-only.

### 1.1 Exclusion register — ROLLED_OVER is ACTIVE (four records)

1. **Frozen T6 spec sync note, item 2** —
   `H-BRIDGE/docs/audit/HBRIDGE_PHASE2_IMPLEMENTATION_SPEC_v1.0.1.md`
   lines 18–22 (FREEZE NOTICE effective 2026-11-18; file hash-pinned
   `9c2c61438bdbf5c40178999fdccd902b1dd8a3bc40fe01d5a26b0cda1ffa1999` in the
   parent report §10.2):
   > "§1.3 below: `exclusion_reason_code` values are updated to the ACTIVE
   > register — `ORIGIN_NOT_LIVE_SETTLEMENT` | `ORIGIN_NO_SETTLEMENT_RECEIPT`
   > | `ROLLED_OVER`. The codes `STEP_UP_FAILED`, `STEP_UP_EXPIRED`,
   > `STEP_UP_ABANDONED`, and `FRAUD_DISPUTED` are SUPERSEDED: readable for
   > historical decoding only, never written by active paths."

2. **Same spec, §1.3 line 88** — the marked in-body copy of the same
   correction (identical register and identical four-code superseded list;
   "authoritative register: `backend/app/models/vocabulary.py`").

3. **Model comment, `app/models/adaptive.py` lines 118–122** — recorded from
   the consolidated review:
   > "Superseded historical codes (never written by active paths, readable
   > for historical decoding only): STEP_UP_FAILED, STEP_UP_EXPIRED,
   > STEP_UP_ABANDONED, FRAUD_DISPUTED. Active register (recorded from the
   > consolidated review; centralized in app/models/vocabulary.py): the
   > ORIGIN_* codes + ROLLED_OVER."

4. **Original T4 register** (pre-closure `vocabulary.py`, RECORDED label) —
   `ROLLED_OVER` in `ACTIVE_EXCLUSION_REASON_CODES` from first authoring.

### 1.2 Cycle-status role — ROLLED_OVER is SUPERSEDED (one record)

5. **Frozen T6 spec sync note, item 4** (same file, lines 26–29):
   > "§5's cycle state machine used `ROLLED_OVER` as a cycle status; the
   > register repurposes rollover as an EXCLUSION code for evidence whose
   > source cycle is superseded before eligibility. Active cycle statuses:
   > `COLLECTING`, `MATURING`, `EVALUATED`, `ABORTED`."

   The spec §5 body (lines 228–229) retains the old state machine verbatim as
   historical narrative, governed by item 4's correction.

### 1.3 Where "ROLLED_OVER = superseded historical-only" actually appears

Only as the **cycle-status role**, in pre-G0 artifacts superseded on this
point by T6 item 4 (lineage inventory; **not edited**):

| Artifact | Location | Usage |
|---|---|---|
| `HBRIDGE_PHASE1_PHASE2_CONSOLIDATED_MASTER_REPORT.md` (both copies) | lines 912/913, 1300/1302, 1355, 1716, 1780 | ROLLED_OVER as cycle status in the pre-G0 state machine/register |
| `HBRIDGE_PHASE2_DATABASE_SCHEMA_CONTRACT.md` | lines 38, 102 | "Uses COLLECTING, MATURING, EVALUATED, ROLLED_OVER" |
| `HBRIDGE_PHASE2_CYCLE_LIFECYCLE_SPEC_v1.1.0.md` | lines 32–34, 87 | ROLLED_OVER cycle-status transitions |
| `HBRIDGE_PHASE2_CANONICAL_TEST_INVENTORY_v1.0.1.md` | lines 72, 101 | expected results "status remains 'COLLECTING' (or 'ROLLED_OVER')" |
| `HBRIDGE_ADAPTIVE_PROFILE_IMPLEMENTATION_EXECUTION_PLAN_v1.4.2/v1.4.3` | line 181 / 197 | DDL comment listing ROLLED_OVER in the status domain |
| `HBRIDGE_PHASE2_SPECIFICATION_RECONCILIATION_REPORT.md` | line 60 | "status becomes 'ROLLED_OVER'" |

**Search performed:** `ROLLED_OVER` across the entire workspace (48 matches,
all classified above). **No artifact pairs `ROLLED_OVER` with the
superseded/historical-decoding language for the exclusion register.** The
consolidated G0 authorization review itself is not a repo artifact
(documented limitation).

---

## 2. Repository evidence supporting the classification

1. **Frozen, hash-pinned T6 authority** (§1.1 items 1–2 above) — the G0
   reference baseline for exactly this question.
2. **Two independent transcriptions of the same decision** (adaptive.py
   comment; original T4 RECORDED register) — identical content.
3. **DB reality (read-only probes, executed):**
   - `adaptive_cycles.status` and `evidence_transactions.exclusion_reason_code`
     have **no CHECK domain** in rev_002 (`rev_002_adaptive_tables.py`
     lines 63/123: plain `String(20)`/`String(40)` with server defaults) nor
     in rev_003's rebuild DDL — both vocabularies are **register-level
     constraints only**.
   - Live DB `hbridge_bank.db` (opened `mode=ro`): `adaptive_cycles` = **0
     rows**, `evidence_transactions` = **0 rows** — **no preserved data
     carries either role of ROLLED_OVER**; "historical decoding" is a no-op
     for every preserved artifact.
4. **No active writer:** no active code path writes any exclusion code today
   (ingestion is Phase 3+, outside G0); the active/superseded distinction
   governs what Phase 3+ ingestion may write.

---

## 3. Determination

**ROLLED_OVER is one literal identifier carrying two distinct roles in two
disjoint domains:**

| Role | Domain / column | Classification | Permitted writer |
|---|---|---|---|
| Exclusion reason code | `evidence_transactions.exclusion_reason_code` (VARCHAR(40), no CHECK) | **ACTIVE** register member | Phase 3+ ingestion |
| Adaptive cycle status | `adaptive_cycles.status` (VARCHAR(20), no CHECK) | **SUPERSEDED** (removed from the active domain; pre-G0 usages are historical narrative) | no one (no code path, no data) |

**Separate identifiers are NOT required**, because:

1. The frozen T6 authority deliberately **reused** the literal ("the register
   **repurposes** rollover as an EXCLUSION code") rather than minting a new
   one — introducing a different identifier now would silently override the
   frozen baseline.
2. The two roles live in **disjoint columns that never co-occur**; no decode
   ambiguity is possible at the data level.
3. Neither column is DB-CHECK-constrained; the register is the single
   constraint and it documents the partition explicitly.
4. Zero rows carry either role in any preserved state — there is no data that
   could require disambiguating identifiers.

---

## 4. Non-override statement

- **No classification value was changed.** The standing partition was
  **confirmed** against the frozen authority; nothing was reinterpreted to
  match either the recalled premise or the T4 wording.
- The premise "the previously recorded decision classifies ROLLED_OVER as a
  superseded historical-only code" is **not supported by any repository
  record** for the exclusion code; it matches the cycle-status role only.
- **Conditional conflict clause:** if a verbatim record exists (e.g., from
  the non-repo consolidated G0 review) that classifies the *exclusion code*
  ROLLED_OVER as historical-only, that would be a genuine conflict with the
  frozen T6 spec. Per the spec's own freeze rule, such a change must be
  published as a NEW spec version and reconciled through the register and
  tests — **not** by editing the frozen file or the register silently. Please
  provide that record if it exists; until then the frozen baseline governs.
- **Not edited (deliberately):** the frozen T6 spec; the parent verification
  report (its §10.4 statement is consistent with the confirmed
  classification; its §10.2 T4-row pins remain the pre-reconciliation
  hashes — see §6); all pre-G0 lineage artifacts listed in §1.3.

---

## 5. Corrections applied (only after the classification was established)

| Artifact | Change | Type |
|---|---|---|
| `app/models/vocabulary.py` | ROLLED_OVER comment now cites frozen T6 sync note items 2/4 as authority and states the one-literal/two-roles partition; superseded-codes comment gains "ROLLED_OVER is NOT among the superseded exclusion codes"; cycle-status section comment cites item 4 | precision/citation only — **no value changed** |
| `tests/test_vocabulary.py` | `test_rolled_over_partition_is_active_code_not_cycle_status` gains the direct assertion `"ROLLED_OVER" not in SUPERSEDED_EXCLUSION_REASON_CODES` | assertion added |
| `HBRIDGE_T4_VOCABULARY_CLOSURE_REPORT_v1.0.0.md` | §4 reworded with authority citations; §6 hash-lineage note; §11 Reconciliation Note appended | documentation |

### Executed verification after the corrections

- `python -m pytest tests/test_vocabulary.py -v` (workdir
  `H-BRIDGE/backend`) → **12 passed** in 1.16 s, 0 failed.

### Hash lineage (SHA-256)

| File | Pre-reconciliation (pinned in parent §10.2 / closure §6) | Post-reconciliation (authoritative) |
|---|---|---|
| `H-BRIDGE/backend/app/models/vocabulary.py` | `a04cab6124b725b43317bf0d57f5c7caa24b97a428e88bfe2c14a3a903f5e395` | `41fa3a12a1429050169b9ee86f5c122b46e184b8285000bc877777e415cbd777` |
| `H-BRIDGE/backend/tests/test_vocabulary.py` | `2364ee72de1151123890de82a65d094401bfbb7705e74bebbcf61d4b6d339b2d` | `65d463e513332b6b5e69ca9362a9ee14d12746e7c814c04ac8fae1a919bfea67` |

Parent-report §10.2 still pins the pre-reconciliation values (labeled
"T4-closure final"); refreshing it is an authorized-audit follow-up and was
deliberately not done here, per the reconciliation scope.

---

## 6. Live-database assurance (read-only)

- Live DB opened **read-only** (`mode=ro` URI) for the two count probes in
  §2.3 only. SHA-256 after the reconciliation:
  `55e482f98a9e07cac44b84f519a198c483ce6ae2466434025e62fe4c8c0c7c11`
  (**unchanged**).
- No migration was run; the frozen T6 spec and pre-G0 lineage artifacts were
  not modified.

---

## 7. Open items from this reconciliation

1. **Conditional:** provide the verbatim record of the recalled
   "historical-only" decision if it exists outside the repo (consolidated
   review); it would then require a NEW spec version and a register/test
   reconciliation — not a silent edit.
2. Parent-report §10.2 T4-row hash refresh (post-reconciliation values) —
   awaiting an authorized audit action.
3. Stale pre-G0 lineage (§1.3 table) retains ROLLED_OVER-as-status language;
   superseded by T6 item 4 on record. The canonical test inventory's
   TC-CYCLE expectations referencing `'ROLLED_OVER'` as a status belong to
   the 59-test inventory whose non-migration tests were not re-claimed.

---

*End of ROLLED_OVER Reconciliation Report v1.0.0 (2026-11-18).*
