> **FREEZE NOTICE — G0 work package T5, effective 2026-11-18.**
> This document is frozen as the controlling execution-plan reference
> baseline for the recorded G0 authorization
> (`HBRIDGE-CONSOLIDATED-FINAL-G0-AUTHORIZATION-REVIEW` v1.0.1, Amendments
> A1–A2; work packages T1–T7 plus the AC-1 verification subset). The body
> below this header is unchanged verbatim from the pre-freeze draft; later
> corrections must be published as a NEW version and must never be made by
> editing this file. The freeze does not alter the document's own status
> text: v1.4.5 remains a Committee Review Draft and becomes authoritative
> only through the approval path its §11 describes. The G0 execution does
> not constitute that approval.

# H-BRIDGE --- Adaptive Profile Implementation Execution Plan

## Corrected Master Plan v1.4.5 --- Committee Review Draft

**Document reference:** `HBRIDGE-IMPL-PLAN-v1.4.5-DRAFT`\
**Supersedes for review:** v1.4.4 (does not become authoritative until
formally approved)\
**Project:** H-BRIDGE --- Hybrid Biometric Device-Bound Risk-Scoring
Gateway Engine\
**Baseline commit reported by the audit:**
`948b317f06a13d34c25e1bd72e1444e9d2d6d300`\
**Reported repository state:** `master`, 29 modified tracked files,
untracked `docs/` directory\
**Reported test baseline:** 61 passed, 0 failed, 0 skipped\
**Reported database baseline:** 20 existing tables, 0 adaptive tables\
**Current authorization:** Phase 0A documented as closed; Phase 0B
awaits formal written authorization; Phases 1--10 are not authorized.

> **Status and evidence warning:** This is a corrected engineering plan
> derived from the ten documents in
> `HBRIDGE_INDEPENDENT_ENGINEERING_AUDIT_DOCUMENTS.zip`. It is not proof
> that the repository currently matches the documents, and it does not
> authorize code changes. The audit reports test and inspection results,
> but the ZIP does not contain every underlying executable artifact
> needed to reproduce them. All reported results must remain labelled
> "reported/previously observed" until the actual scripts, logs,
> database, model artifacts, and hashes are independently checked.

------------------------------------------------------------------------

# 1. Executive decision

## 1.1 What is accepted as the intended architecture

1.  The runtime hybrid inference contract remains **31 dimensions**: 23
    BHS dimensions plus 8 BDS dimensions.
2.  The adaptive profile stores statistics for **27 raw features**: 21
    BHS plus 6 BDS.
3.  The four derived distances---BHS Manhattan, BHS Euclidean, BDS
    Manhattan, and BDS Euclidean---are recalculated during inference.
    They are not independently accumulated in the adaptive profile.
4.  The inspected model artifact is reported to contain a
    `RandomForestClassifier` with 150 estimators and maximum depth 7;
    the reported `platt` entry is `None`. Random Forest remains the
    runtime champion until a separately approved model release replaces
    it.
5.  Per-user/device profile adaptation is separate from global model
    retraining.
6.  Tier 2A step-up-verified evidence is the only evidence eligible to
    update the active candidate accumulator. Tier 2B passive evidence is
    monitoring-only in the initial release.
7.  Failed, expired, and abandoned step-up evidence is retained with an
    exclusion status and reason. It is never silently deleted and never
    contributes to positive adaptation.
8.  SQLite WAL is limited to a single-host deployment with one active
    background worker. This is not a distributed multi-host database
    architecture.
9.  Profile activation uses a durable intent, external compare-and-swap
    (CAS), idempotency, and reconciliation. It is not described as
    distributed two-phase commit.
10. A profile update must never change the banking settlement invariant:
    rejected, failed, or technically failed transactions do not debit
    accounts; profile adaptation cannot itself approve or settle a
    transfer.

## 1.2 Authorization decision

**The immediate project state is:**

-   Phase 0A: audit phase reported closed; archive and evidence
    provenance still require committee confirmation.
-   Phase 0B: recommended for authorization only after the prerequisites
    in Section 5 are satisfied.
-   Phases 1--10: blocked.
-   Commercial FAR certification: outside the academic implementation
    authorization and requires a separate prospective validation
    campaign.

No implementation agent may infer authorization from the existence of
this document.

------------------------------------------------------------------------

# 2. Scope, terminology, and non-goals

## 2.1 Terms

-   **BHS:** Behavioral Human Signature.
-   **BDS:** Behavioral Device Signature.
-   **Profile generation:** An immutable version of the user/device
    adaptive baseline.
-   **Evidence event:** A transaction or telemetry event considered for
    profile statistics.
-   **Tier 2A:** Step-up-verified evidence. This demonstrates control of
    the challenged factor under the specified challenge protocol; it
    does not independently prove physiological identity.
-   **Tier 2B:** Passive evidence. Monitoring-only in the initial
    release.
-   **Maker:** Authorized person who creates or submits a proposal.
-   **Checker:** Different authorized person who reviews and
    approves/rejects the proposal.
-   **CAS:** Compare-and-swap operation that changes a value only if its
    expected prior generation/version matches.
-   **Fencing token:** Monotonically increasing token used to reject
    stale worker operations.
-   **BOLA:** Broken Object Level Authorization; access to an object the
    caller is not authorized to access.
-   **Shadow mode:** The system computes and records decisions/metrics
    but does not change active profiles or transaction outcomes.

## 2.2 In scope

-   Safe repository/environment stabilization.
-   Adaptive schema and data ownership constraints.
-   Evidence eligibility and epoch lifecycle.
-   Weighted sufficient statistics and statistical proposal gates.
-   Dual-control approval and cryptographic signatures.
-   Single-host worker, activation intent, external CAS, and recovery.
-   Modality-scoped quarantine and immutable forward rollback.
-   Administrative APIs and operational monitoring.
-   Offline MLOps evaluation.
-   A 45-calendar-day shadow soak.
-   A controlled canary only after all prior gates and explicit
    approval.

## 2.3 Explicit non-goals

-   Replacing the existing Random Forest model during the
    adaptive-profile implementation.
-   Updating model weights or retraining the global classifier whenever
    an individual profile changes.
-   Treating OTP as proof of human identity.
-   Enabling Tier 2B passive evidence to change active profile means in
    the initial release.
-   Running SQLite WAL over NFS, SMB/CIFS, or other network filesystems.
-   Claiming commercial FAR compliance from the existing 88-person,
    single-session academic dataset.
-   Allowing an adaptive profile update to authorize a financial
    transfer or bypass the existing transaction policy.

------------------------------------------------------------------------

# 3. Immutable feature and model contracts

## 3.1 Inference vector

The serving contract remains exactly 31 ordered dimensions:

  Component                      Dimensions Treatment
  ---------------------------- ------------ ---------------------------------------------
  BHS raw features                       21 Adaptable statistics
  BHS derived distances                   2 Recomputed at inference
  BDS raw telemetry features              6 Adaptable statistics
  BDS derived distances                   2 Recomputed at inference
  **Total**                          **31** **Never silently change model input shape**

The implementation must obtain the exact feature names, order, units,
normalizers, missingness behavior, and derived-distance definitions from
the authoritative graduation report and actual serving code. The feature
table in v1.4.4 is a proposed contract, not a substitute for checking
those sources.

## 3.2 Adaptive profile

Store exactly 27 raw-feature statistic records per profile generation
(21 BHS + 6 BDS), subject to the schema representation selected in Phase
1.

Do not store the four derived distance metrics as independent adaptive
statistics. At inference, recompute them from the current observation
and the selected profile generation using the exact existing formulas.

## 3.3 Missing values

The v1.4.4 documents specify a `z = 1.0` missingness sentinel. Before
implementing it, Phase 0B must verify that this matches the existing
model training/serving normalizer and graduation report. If confirmed,
preserve it exactly and test: - missing value versus literal zero; -
missing value versus a measured value whose standardized score is 1.0; -
missingness propagation into derived distances; - no accidental update
of a missing feature's accumulator; - stable feature order and
dimensionality.

If the existing pipeline uses a different sentinel or mask convention,
stop and raise an ADR change. Do not force `z = 1.0` into the model
contract without parity evidence.

## 3.4 Model lineage

The runtime champion remains the verified Random Forest artifact unless
a separately approved model change is completed. The audit reports 150
trees, maximum depth 7, and `platt = None`; the actual binary and its
full SHA-256 must be rechecked before release.

Gradient Boosting and probability calibration are offline candidates
only. A model candidate must not replace runtime inference merely
because an MLOps pipeline successfully trains it.

------------------------------------------------------------------------

# 4. Statistical specification and limits

## 4.1 Weight semantics

The accumulator uses **reliability weights**, not frequency weights.
This interpretation must be stated in code comments, schema metadata,
test fixtures, and the ADR.

Initial policy:

-   Tier 2A eligible evidence: `w = 1.0`.
-   Tier 2B passive evidence: `w = 0.0` in the active candidate
    accumulator and routed to a separate monitoring accumulator.
-   Failed, expired, abandoned, malformed, replayed, or otherwise
    ineligible evidence: excluded from positive adaptation; preserve its
    audit record.

Do not introduce a fractional Tier 2B weight such as `0.10` in the
active accumulator unless a new approved ADR defines its statistical
meaning, threat model, and validation. The current accepted ADR-006
policy is Tier 2B monitoring-only.

## 4.2 Weighted sufficient statistics

For positive reliability weights (w_j), define:

\[ W = `\sum`{=tex}\_j w_j,`\qquad `{=tex}W_2 = `\sum`{=tex}\_j w_j\^2
\]

\[ `\mu`{=tex}*w = `\frac{\sum_j w_jx_j}{W}`{=tex},`\qquad`{=tex}
M*{2,w} = `\sum`{=tex}\_j w_j(x_j-`\mu`{=tex}\_w)\^2 \]

For reliability weights, the proposed unbiased weighted sample variance
is:

\[ s_w\^2 = `\frac{M_{2,w}}{W-W_2/W}`{=tex} \]

when (W-W_2/W \> 0). Effective sample size is:

\[ n\_{`\mathrm{eff}`{=tex}} = `\frac{W^2}{W_2}`{=tex} \]

The implementation must reject invalid weights (negative, NaN,
infinite), handle zero total weight, and define missing-feature
behavior.

For groups A and B:

\[
W=W_A+W_B,`\quad `{=tex}W_2=W\_{2,A}+W\_{2,B},`\quad `{=tex}`\delta`{=tex}=`\mu`{=tex}\_B-`\mu`{=tex}\_A
\]

\[ `\mu`{=tex}=`\mu`{=tex}\_A+`\delta`{=tex}`\frac{W_B}{W}`{=tex} \]

\[ M_2=M\_{2,A}+M\_{2,B}+`\delta`{=tex}\^2`\frac{W_AW_B}{W}`{=tex} \]

The online update, batch calculation, and parallel merge must agree
within a declared floating-point tolerance across deterministic and
randomized test cases.

**Important limitation:** These formulas are appropriate for the
declared reliability-weight interpretation. They must not be described
as universally correct for frequency weights or arbitrary probability
weights.

## 4.3 Raw accumulator preservation

Persist raw (W), (W_2), (`\mu`{=tex}*w), and (M*{2,w}) without clipping
or overwriting them.

Inference-time variance is a derived projection only:

\[ `\sigma`{=tex}\^2\_{`\mathrm{inf}`{=tex},i} =
`\operatorname{clamp}`{=tex}(s_i^2,`\sigma`{=tex}^2\_{`\min`{=tex},i},`\sigma`{=tex}\^2\_{`\max`{=tex},i})
\]

The proposed v1.4.4 limits are (10\^{-4}) and (25.0). They remain
provisional until feature units and baseline normalizers are verified.
Clamping must never rewrite the stored raw (M_2) or the historical
profile generation.

## 4.4 Drift distance

The proposed diagonal standardized RMS metric is:

\[ D\_{`\mathrm{RMS}`{=tex}}= `\sqrt{
\frac{1}{d_{\mathrm{elig}}}
\sum_{i\in\mathcal{F}_{\mathrm{elig}}}
\left(
\frac{\mu_{\mathrm{prop},i}-\mu_{\mathrm{base},i}}
{\max(\sigma_{\mathrm{base},i},\sigma_{\mathrm{floor},i})}
\right)^2
}`{=tex} \]

Only finite, eligible features are included. The minimum eligible
dimension count is provisionally 15.

The v1.4.4 threshold `0.40` is a **candidate engineering threshold**,
not a proven production operating point. The reported 10,000-iteration
Gaussian null simulation is useful evidence but does not establish
performance under correlated features, real longitudinal change,
missingness, device changes, or adversarial drift.

Policy: 1. Use `0.40` in offline tests and shadow evaluation only. 2.
Record the exact feature mask, baseline scales, sample counts, and
metric version with every proposal. 3. Calibrate the threshold on a
predeclared held-out validation protocol. 4. Do not automatically
activate a profile based on this threshold. 5. If the empirical
calibration fails, stop and revise the threshold through an ADR rather
than silently changing it.

This is a diagonal standardized distance, **not Mahalanobis distance**.

## 4.5 Feature-level tests and FDR

The plan proposes two-sided Welch tests followed by Benjamini--Hochberg
at (q=0.10), plus a separate policy rejecting proposals with more than
three significant features.

Before implementation, the statistical owner must specify: - the exact
null hypothesis for each feature; - how reliability-weighted variances
and effective sample sizes enter the test; - the degrees-of-freedom
approximation; - minimum effective sample sizes; - handling of
zero/near-zero variance and missing features; - dependence assumptions
among the 27 features; - the rule used when p-values are invalid or
assumptions fail.

Benjamini--Hochberg's error-control guarantee depends on assumptions
about dependence. If those assumptions are not justified for the feature
set, the statistical owner must approve a dependence-robust alternative
or a validated resampling method. Do not claim that merely applying BH
makes invalid p-values valid.

The "more than three significant features" rule is a separate safety
policy; it is not implied by FDR q=0.10.

## 4.6 Statistical evidence levels

-   Existing N=88 single-session academic cohort: preliminary academic
    evaluation only.
-   Existing data do not establish longitudinal behavioral drift,
    multi-device generalization, or commercial FAR.
-   The zero-failure one-sided 95% Clopper--Pearson upper bound is
    approximately 3.35% at 88 independent Bernoulli trials.
-   A target of 0.10% with zero observed false accepts requires
    approximately 2,995 independent trials under the stated binomial
    assumptions. Use **at least 3,000 independent impostor trials** as a
    prospective target, not "3,000 subjects" unless the protocol
    actually enrolls 3,000 independent subjects.
-   Repeated trials from the same subject/device are not automatically
    independent. The prospective protocol must account for clustering
    and dependence.

Commercial certification is a separate future evidence gate, not a
result of completing the academic implementation phases.

------------------------------------------------------------------------

# 5. Governance prerequisites before Phase 0B

Phase 0B may start only after all conditions below are documented.

1.  **Committee approval:** dated written approval of ADR-001 through
    ADR-016, including the model lineage decision and statistical weight
    semantics.
2.  **Versioned document package:** plan, ADRs, discrepancy register,
    traceability matrix, readiness checklist, canonical test inventory,
    execution log, and evidence manifest are committed or otherwise
    immutably archived with full hashes.
3.  **Repository preservation:** preserve the reported 29 modified
    tracked files and untracked `docs/` directory. No reset, checkout,
    clean, stash-pop, or broad formatting operation may overwrite them.
4.  **Recovery point:** create and verify a repository backup/checkpoint
    and a separate database backup. Record exact paths and hashes.
5.  **Baseline revalidation:** rerun the existing test suite and record
    full output, environment, command, timestamp, and exit code.
6.  **EWMA scope approval:** identify every legacy update call path and
    approve the exact containment change. The flag must disable profile
    mutation only; it must not disable verification, transaction
    approval, ledger settlement, or unrelated security controls.
7.  **Phase boundary:** Phase 0B must not create any of the nine
    adaptive tables and must not activate adaptive profile updates.
8.  **Change authorization:** name the responsible implementer,
    reviewer, rollback owner, and permitted files/commands.

If any prerequisite fails, Phase 0B remains blocked.

------------------------------------------------------------------------

# 6. Phase definitions, dependencies, and acceptance gates

All phases are sequential. A phase is not passed because its code exists
or its document says "complete." It passes only when its tests,
evidence, independent review, and written authorization are complete.

## Phase 0A --- Read-only architecture audit and baseline verification

**Status:** Reported closed; archive/evidence confirmation remains a
governance action.\
**Purpose:** Inspect the repository, database, tests, model artifacts,
existing profile mutation paths, and project report without changing
application code or schemas.

**Scope** - Record Git branch, commit, and dirty working-tree state. -
Run the existing test suite. - Inspect the SQLite schema and confirm the
reported 20-table baseline. - Inspect model artifacts and confirm actual
estimator class, parameters, feature count/order, and calibration
state. - Trace the verification-to-profile-update call graph and the
banking ledger commit path. - Audit plan mathematics, database
constraints, worker semantics, and schedule arithmetic. - Produce audit,
discrepancy, remediation, ADR, traceability, readiness, test inventory,
execution log, and evidence manifest.

**Exit evidence** - Full test output: reported 61 passed, 0 failed, 0
skipped. - Schema dump and database hash. - Model inspection output and
full model hash. - Call-graph evidence for all legacy profile mutation
paths. - Ledger invariant test output. - Full hashes for every document
and evidence artifact. - Git diff/status proving no application source
or schema changes occurred during the audit.

**Gate:** Phase 0A can be accepted as a read-only audit only after the
committee verifies the underlying evidence. It does not authorize Phase
0B.

## Phase 0B --- Environment stabilization, dependency pinning, and safety containment

**Authorization:** Pending formal committee approval.\
**Purpose:** Make the existing baseline reproducible and disable unsafe
legacy profile mutation before building the new adaptive subsystem.

**Tasks** 1. Preserve the working tree and establish verified recovery
copies. 2. Re-run all 61 baseline tests before changing anything. 3.
Identify all legacy EWMA/profile mutation entry points by code search
and call-graph inspection. 4. Add/enable
`ENABLE_ADAPTIVE_PROFILE_UPDATES = False` at the correct central
enforcement point, with tests proving every legacy mutation path is
blocked. 5. Prove verification and banking settlement remain operational
while profile mutation is disabled. 6. Generate a deterministic
dependency lock with exact versions and hashes for the supported
Python/OS environment. 7. Qualify an RFC 8785 JSON Canonicalization
Scheme implementation against official test vectors. Do not assume a
similarly named JSON serializer is JCS-compliant. 8. Verify SQLite WAL
behavior on the target Windows host and document that the deployment is
single-host only. 9. Establish Alembic migration history safely.

**Alembic baseline rule** - For an existing database, validate a schema
fingerprint against the expected 20-table baseline, then stamp the
correct baseline revision without recreating or altering the existing
tables. - For a fresh database, the migration chain must be able to
create the original 20-table schema from an empty database. - Do not use
one unconditional no-op migration that only works for an already-created
database. - Phase 0B must create zero adaptive tables.

**Required tests/evidence** - `TC-QA-01`: all existing baseline tests
pass. - `TC-EWMA-01`: every legacy profile mutation path is disabled. -
`TC-DEP-01`: RFC 8785 official test vectors pass. - `TC-DEP-02`: SQLite
WAL and supported locking behavior verified. - `TC-MIG-01`: existing DB
is safely stamped; fresh DB bootstrap creates the expected baseline;
schema fingerprint matches. - `TC-FIN-01`:
failed/rejected/technical-failure transactions never debit; disabling
adaptation does not affect approved transaction settlement. - Lockfile
and hash manifest. - Before/after schema dump showing exactly 20 tables
and zero adaptive tables.

**Exit gate** - No loss or overwrite of the 29 pre-existing modified
files. - No banking settlement regression. - No adaptive tables
created. - All baseline and Phase 0B tests pass. - Reviewer signs the
evidence package.

## Phase 1 --- Adaptive relational schema and authorization foundation

**Dependency:** Phase 0B accepted.\
**Purpose:** Create the nine adaptive tables and enforce ownership and
object-level access boundaries from the first adaptive data access.

**Nine tables** 1. `adaptive_profiles` 2. `adaptive_cycles` 3.
`evidence_transactions` 4. `adaptive_proposals` 5. `proposal_approvals`
6. `profile_activation_intents` 7. `reconciliation_lease` 8.
`quarantine_records` 9. `outbox_events`

**Required database properties** - Composite ownership keys must bind
every relevant profile, user, and device relationship. - Foreign keys
must reference actual unique/primary-key tuples. - Unique partial index
permits only one active profile per user-device pair. - Proposal base
generation and candidate generation must be constrained. - Fencing
tokens must exist on every row/event whose mutation is
worker-controlled. - Activation intents must reference the exact
candidate profile identity/hash, not merely a version number. - Evidence
status and exclusion reason must be retained. - Audit records and
profile generations must be immutable by application policy and database
constraints where feasible. - Foreign-key enforcement must be enabled on
every connection. - Migration downgrade behavior must be explicitly
defined; destructive downgrade of production evidence is prohibited.

**Security foundation** - Implement reusable object-level authorization
policy before exposing any admin endpoint. - Test cross-user and
cross-device access at the service/repository boundary now; repeat
HTTP-level BOLA tests when routes are implemented in Phase 7. - Server
derives actor identity from validated authentication context, never from
a client-supplied reviewer ID.

**Required tests** - `TC-SCH-01`, `TC-DB-01` through `TC-DB-04`,
`TC-FEAT-01`. - Add explicit negative tests for cross-tenant
insert/update, foreign-key violations, duplicate active profiles, and
ownership changes. - Add `TC-AUTH-FOUNDATION-01` for object-level policy
enforcement before route exposure.

**Exit gate** - Existing 20 tables preserved; nine adaptive tables
added; expected total 29. - Schema dump, migration logs, foreign-key
check, index inspection, and negative-test outputs archived. - No route
can expose adaptive data without object-level authorization.

## Phase 2 --- Evidence ingestion, eligibility, and epoch lifecycle

**Dependency:** Phase 1 accepted.\
**Purpose:** Define which events can contribute to a profile and enforce
deterministic collection/maturation windows.

**Evidence rules** - Tier 2A: single-use challenge, CSPRNG-generated
challenge identifier/nonce, transaction-digest binding,
freshness/expiry, replay prevention, rate limiting, and recorded
outcome. A successful OTP proves possession/control of the challenged
factor, not human identity. - Tier 2B: passive monitoring only; no
active profile mean/variance update in the initial release. - Failed,
expired, abandoned, replayed, malformed, or otherwise ineligible
evidence is retained as `EXCLUDED` with a machine-readable reason. -
Positive adaptation query must explicitly filter eligible evidence;
default-deny is required.

**Cycle lifecycle** Keep cycle state separate from proposal state.

Cycle states: `COLLECTING → MATURING → EVALUATING → CLOSED`

Additional terminal outcome: `CLOSED_INSUFFICIENT_EVIDENCE`

Proposal states are separately defined in Phase 3/4 and must not be
conflated with cycle states.

**Timing** 1. Collect for 21 calendar days. 2. Close the collection
window. 3. Apply a 72-hour maturation/dispute window. 4. Evaluate
evidence after maturation. 5. If fewer than 15 eligible observations
remain, extend collection by 21 days. 6. Permit at most two extensions
(maximum three collection windows total). 7. After the final extension,
run a final 72-hour maturation period. 8. If the minimum evidence
threshold is still not met, close as `CLOSED_INSUFFICIENT_EVIDENCE`; do
not create a proposal.

All timestamps must be timezone-aware and stored consistently (UTC
recommended). Clock injection must make lifecycle tests deterministic.

**Required tests** - `TC-CYCLE-01` through `TC-CYCLE-03`. - `TC-ELIG-01`
through `TC-ELIG-03`. - Add challenge expiry, replay,
transaction-binding, rate-limit, and recovery tests. - Test each
extension boundary and the final insufficient-evidence outcome.

**Exit gate** - No failed evidence is deleted. - No Tier 2B event enters
the active accumulator. - No cycle skips maturation. - No proposal is
generated below the eligibility threshold.

## Phase 3 --- Weighted statistics and proposal drift evaluation

**Dependency:** Phase 2 accepted.\
**Purpose:** Implement tested accumulators and generate proposals
without automatically activating them.

**Tasks** - Implement weighted online accumulation and parallel
merges. - Preserve raw (W,W_2,`\mu`{=tex}\_w,M_2). - Project bounded
inference variance separately. - Define and test minimum effective
sample size and missing-feature behavior. - Implement diagonal
standardized RMS using eligible features and declared scale floors. -
Implement the approved feature-level statistical tests and FDR
procedure. - Record all calculation versions and evidence provenance in
each proposal. - Keep the 0.40 RMS threshold in shadow/proposal
evaluation until empirical calibration is approved. - Reject/hold
proposals with invalid statistics, insufficient eligible dimensions,
failed calibration, or policy violations.

**Proposal states** At minimum:
`CREATED → PENDING_REVIEW → APPROVED/REJECTED/EXPIRED`

Activation states belong to the activation-intent state machine, not the
statistical proposal state.

**Required tests** - `TC-MATH-01` through `TC-MATH-05`. - `TC-PROP-01`
through `TC-PROP-04`. - Tests for invalid weights, zero total weight,
extreme values, numeric stability, correlated-feature simulation,
missingness, low effective sample size, and reproducibility. -
Statistical auditor signs the p-value/df/dependence specification before
the FDR gate is enabled.

**Exit gate** - Online, batch, and parallel results agree within
declared tolerance. - Raw accumulators remain unchanged by inference
clamping. - Drift and FDR decisions are reproducible. - No automatic
activation path exists.

## Phase 4 --- Maker-checker governance and cryptographic signatures

**Dependency:** Phase 3 accepted.\
**Purpose:** Require independent human approval and bind approval to the
exact candidate being activated.

**Signed approval payload must bind** - proposal ID and canonical
proposal hash; - user ID and device ID; - base profile generation; -
candidate profile generation and candidate content hash; - decision
(approve/reject); - maker identity and checker identity; -
nonce/challenge ID; - issue time and expiry; - key identifier and key
status/revocation state; - idempotency/replay identifier.

The server derives reviewer identity and roles from validated JWT
claims. The request body must not override actor identity. Maker and
checker must be distinct people/accounts under the approved identity
policy.

Canonicalization must be RFC 8785 JCS. Ed25519 signs the canonical byte
sequence. Key rotation, revocation, expiry, replay, and signature
verification failures must fail closed.

**Required tests** - `TC-GOV-01` through `TC-GOV-05`. - Official JCS
test vectors. - Altered payload, stale nonce, expired approval, revoked
key, duplicate request, cross-tenant proposal, and maker-self-approval
tests.

**Exit gate** - Every approval is cryptographically bound to the exact
candidate and base generation. - No client-supplied reviewer ID is
trusted. - No maker can approve their own proposal. - Full audit event
exists for approve/reject/expiry.

## Phase 5 --- Single-host worker, fencing, activation intent, and reconciliation

**Dependency:** Phase 4 accepted.\
**Purpose:** Activate an approved profile safely despite process crashes
and retries.

**Worker boundary** - One active worker instance on one host. - SQLite
WAL is not treated as a multi-host distributed lock service. - Lease
acquisition/renewal is transactional. - Fencing tokens are monotonically
increasing and checked on every local mutation and outbox completion. -
Every external side effect must be protected by expected-generation CAS
and idempotency. If the external trust anchor cannot reject stale
generations/tokens, the design is not safe for activation and must be
revised.

**Activation intent states** 1. `INTENT_STAGED` 2.
`EXTERNAL_CAS_PENDING` 3. `EXTERNAL_COMMITTED` 4. `LOCAL_COMMITTED` 5.
`FINALIZED` 6. `RECONCILIATION_REQUIRED`

The durable intent stores the exact profile identity, base generation,
candidate generation/hash, external operation ID, idempotency key,
worker fencing token, and current state.

**Recovery requirements** - Crash before external CAS. - Crash
during/after external CAS with unknown response. - External CAS succeeds
but local commit fails. - Local commit succeeds but finalization
fails. - Lease expires while old worker is paused. - Retry arrives with
same idempotency key. - Competing candidate uses stale expected
generation. - Trust anchor unavailable or returns conflict.

Do not claim true 2PC. The protocol is durable intent + external CAS +
reconciliation.

**Required tests** - `TC-ARCH-01` through `TC-ARCH-03`. - `TC-INTENT-01`
and `TC-INTENT-02`. - `TC-SEC-01` and `TC-SEC-02`. - Add a crash-point
matrix test covering every state transition and stale external call.

**Exit gate** - No stale worker can commit a local or external
generation. - Every ambiguous operation is reconciled
deterministically. - Duplicate retries are idempotent. - No active
pointer references a candidate that was not externally committed and
locally finalized.

## Phase 6 --- Modality-scoped quarantine and immutable forward rollback

**Dependency:** Phase 5 accepted.\
**Purpose:** Contain a faulty modality and recover safely without
rewriting history.

**Quarantine** - Scope is one user-device pair and one modality (BHS or
BDS). - BHS quarantine does not disable BDS checks. - BDS quarantine
does not disable BHS checks. - Every enable/disable action records
actor, reason, scope, time, prior state, and authorization. - Quarantine
does not delete evidence or rewrite historical profile generations.

**Rollback** - Historical generations remain immutable. - Rollback
creates a new forward generation whose content is copied from a selected
known-good prior generation. - The new generation records its
parent/source generation, reason, actor, approval, and content hash. -
Use the term **modality-aware forward rollback through an immutable
profile-version DAG**. Do not call this "bivariate rollback" unless the
algorithm actually uses bivariate statistics.

**Required tests** - `TC-QR-01` through `TC-QR-03`. - `TC-LINE-01` and
`TC-LINE-02`. - Cross-device isolation, modality independence, tamper
attempts, and rollback-of-rollback tests.

**Exit gate** - No historical profile row is modified. - Quarantine
scope cannot leak to another user/device. - A rollback creates a new,
auditable generation.

## Phase 7 --- Administrative APIs, authorization, observability, and performance

**Dependency:** Phase 6 accepted.\
**Purpose:** Expose approved operations through secured administrative
APIs.

**Eight planned routes** - `GET /api/v1/profiles/active` -
`GET /api/v1/proposals/pending` -
`POST /api/v1/proposals/{id}/approve` -
`POST /api/v1/proposals/{id}/reject` -
`POST /api/v1/profiles/rollback` - `POST /api/v1/quarantine/enable` -
`POST /api/v1/quarantine/disable` - `GET /api/v1/audit/lineage`

The exact route naming and response schema must be reconciled with the
existing FastAPI route conventions before implementation.

**Security** - Authentication and object-level authorization on every
route. - Tenant/user/device scope enforced server-side. - Maker-checker
rules enforced in the service layer, not only the UI. - Rate limiting
and audit logging for sensitive actions. - No internal BHS/BDS detail
exposed to ordinary banking customers. - No route bypasses the existing
transaction risk/settlement controls.

**Performance** The proposed targets are p95 ≤ 35 ms and p99 ≤ 50 ms for
the specified adaptive administrative operation. They are not meaningful
until the benchmark declares: - exact endpoint and latency boundary; -
hardware/OS/Python/database versions; - warm/cold cache conditions; -
request payload and response size; - concurrency and arrival rate; -
sample count and duration; - database size and WAL checkpoint state; -
whether authentication and database work are included.

The existing plan's 100 concurrent connections / 10,000 requests can be
a benchmark scenario, not a universal production guarantee.

**Availability** Use a measured SLO (the audit suggests 99.9%) with a
defined measurement window and error budget. Do not claim 100%
availability.

**Required tests** - `TC-API-01`, `TC-API-02`, `TC-PERF-01`. - Repeat
BOLA tests at HTTP level for every route and every object type. -
Authorization failure, rate-limit, malformed input, audit completeness,
and safe error-response tests.

**Exit gate** - All eight routes meet their security and functional
contracts. - Benchmark methodology and raw latency histogram are
archived. - SLO and operational runbook are approved.

## Phase 8 --- Offline MLOps evaluation and model governance

**Dependency:** Phase 7 accepted.\
**Purpose:** Evaluate future global model candidates independently from
profile adaptation.

**Rules** - Existing Random Forest remains runtime champion until a
separate model release is approved. - Profile updates do not trigger
global retraining. - Retraining runs offline and uses a reproducible
dataset/feature/model version. - Split design must prevent subject
leakage and address device/session/time leakage. GroupKFold by subject
alone may be insufficient. - Evaluate candidate calibration rather than
assuming Platt calibration exists. - Record model code hash, dataset
hash, feature schema hash, training configuration, random seeds,
metrics, calibration results, and artifact hash. - Register candidate in
a model registry (MLflow if selected and qualified). - Require human
approval before staging/canary and preserve rollback to the prior
artifact.

**Required tests** - `TC-ML-02`: 31D inference contract remains
unchanged by profile adaptation; clarify that derived distance values
may change when the selected profile changes, while vector shape/order
and model contract do not. - `TC-ML-03`: subject/session/device/time
leakage checks. - `TC-MLOPS-01`, `TC-MLOPS-02`, `TC-REG-01`. -
Candidate-versus-champion evaluation and calibration report.

**Exit gate** - No runtime model replacement without signed
model-release approval. - Model lineage and rollback are reproducible. -
No commercial performance claim from the current academic dataset.

## Phase 9 --- 45-calendar-day shadow soak

**Dependency:** Phase 8 accepted. This phase is sequential, not
concurrent with Phase 8.\
**Duration:** At least 45 uninterrupted calendar days after the shadow
build is frozen and the soak start is formally recorded.

**Mode** - Shadow-only. - No adaptive profile activation. - No effect on
transaction approval, rejection, or settlement. - Record proposed
changes, drift metrics, missingness, evidence eligibility, errors,
resource use, and reconciliation behavior.

**Measures** - Process crash/restart count. - Deadlocks, database lock
failures, and reconciliation backlog. - Memory trend and resource
usage. - Proposal volume and reasons for rejection/hold. - Empirical
false proposal rejection rate with a defined denominator and confidence
interval. - Drift distribution by user/device/modality. - Evidence
exclusion rates and reason distribution. - Audit-log completeness and
hash verification.

The proposed FPR \< 2% must be defined precisely (what is a false
rejection, what is the denominator, and what constitutes known-stable
behavior). It must be evaluated on suitable labelled/controlled data,
not inferred from unlabelled production traffic.

**Exit gate** - 45 calendar days completed. - No unresolved critical
security, integrity, or financial defect. - All metrics meet predeclared
limits. - Independent reviewer accepts the raw logs and analysis. - Any
threshold or code change restarts or formally invalidates the affected
soak interval.

## Phase 10 --- Controlled canary and production authorization

**Dependency:** Phase 9 accepted and explicit production authorization.\
**Purpose:** Gradually enable profile activation under strict
monitoring.

**Stages** 1. 5% eligible population. 2. 25% eligible population. 3.
100% of the explicitly approved eligible population.

Each stage requires a minimum observation window, minimum event count,
predeclared stop thresholds, and written approval before progression.
The actual duration and sample size must be set from measured traffic;
do not invent them.

**Immediate rollback/stop conditions** - Any unauthorized profile
activation. - Any cross-user/device ownership violation. - Any stale
worker or duplicate activation. - Any mismatch between external trust
anchor and local active generation. - Any financial ledger invariant
failure. - Critical security event or unreconciled activation intent. -
Drift/rejection metric exceeds approved limit. - Sustained service SLO
breach.

**Financial safety** The adaptive profile is a risk signal, not an
independent ledger command. Existing transaction authorization and
settlement rules remain authoritative. Only approved transfers may
commit; rejected and technical-failure transfers must not debit.

**Exit gate** - Canary evidence accepted at each stage. - Rollback
procedure exercised. - Operations, security, database, and project
authorities sign final release. - Production authorization recorded
separately from technical test completion.

------------------------------------------------------------------------

# 7. Corrected sequential schedule and effort accounting

## 7.1 Calendar schedule

The v1.4.4 schedule placed Phase 9 at weeks 12.0--18.4 while Phase 8
occupied weeks 13.0--14.5. That contradicts the stated sequential-gate
policy. The corrected schedule below is strictly sequential and treats
the 45-day soak as elapsed calendar time.

The schedule is measured from the start of authorized Phase 0B; Phase 0A
is already reported complete and is not counted in this forward
schedule.

  -------------------------------------------------------------------------
  Phase                Planned elapsed   Cumulative elapsed Dependency
                              duration                 time 
  --------------- -------------------- -------------------- ---------------
  0B                        1.50 weeks           1.50 weeks Written
                                                            committee
                                                            authorization

  1                         1.50 weeks           3.00 weeks 0B accepted

  2                         1.50 weeks           4.50 weeks 1 accepted

  3                         1.50 weeks           6.00 weeks 2 accepted

  4                         1.50 weeks           7.50 weeks 3 accepted

  5                         1.50 weeks           9.00 weeks 4 accepted

  6                          1.00 week          10.00 weeks 5 accepted

  7                          1.00 week          11.00 weeks 6 accepted

  8                         1.50 weeks          12.50 weeks 7 accepted

  9                   45 calendar days          18.93 weeks 8 accepted
                          (6.43 weeks)                      

  10              2.00 weeks (planning          20.93 weeks 9 accepted +
                             estimate)                      release
                                                            approval
  -------------------------------------------------------------------------

**Forward implementation duration:** approximately 20.93 weeks from
Phase 0B authorization, excluding Phase 0A. This is a planning estimate,
not a guaranteed delivery date. Phase 10 may take longer if its required
canary sample sizes or observation windows are not met.

## 7.2 Engineering-hour reconciliation

The phase-hour values listed in v1.4.4 sum to **1,460 hours**, not
1,480:

  Phase                                                      Listed effort
  -------------------------------------------------------- ---------------
  0A (completed audit effort)                                        120 h
  0B                                                                 120 h
  1                                                                  140 h
  2                                                                  140 h
  3                                                                  160 h
  4                                                                  140 h
  5                                                                  160 h
  6                                                                  120 h
  7                                                                  120 h
  8                                                                  140 h
  9                                                                  140 h
  10                                                                 100 h
  **Subtotal**                                                 **1,460 h**
  Explicit contingency reserve (not assigned to a phase)              20 h
  **Planning envelope**                                        **1,480 h**

The 20-hour reserve is an explicit planning allowance, not completed
work and not a phase deliverable. The project manager must validate
staffing capacity and actual time records. Calendar duration and
team-hours are different measures; do not infer one from the other.

------------------------------------------------------------------------

# 8. Canonical verification and traceability corrections

## 8.1 Existing inventory

The supplied inventory contains 59 numbered canonical test cases.
Preserve their IDs where possible; do not renumber tests casually
because the IDs are referenced by the traceability matrix and execution
log.

## 8.2 Required corrections

1.  **R28 / TC-STAT-02 mismatch:** R28 references `TC-STAT-02`, but no
    such test exists in the 59-test inventory. Do not claim zero orphan
    tests until this is resolved. Define a separate prospective external
    validation gate, e.g. `EXT-STAT-01`, for the future ≥3,000
    independent impostor-trial campaign. It is not one of the 59
    implementation tests.
2.  **Phase 9 dependency:** Update all documents to show Phase 9 depends
    on Phase 8 and starts only after Phase 8 acceptance.
3.  **R25 security timing:** Object-level authorization is a Phase 1
    foundation requirement. HTTP route-level BOLA testing is repeated in
    Phase 7. Split the service-level foundation test from the HTTP
    endpoint test rather than implying all API routes exist in Phase 1.
4.  **Phase 0B versus Phase 1 migration:** Phase 0B establishes/stamps
    the original schema baseline and creates zero adaptive tables. Phase
    1 creates the nine adaptive tables.
5.  **TC-STAT-01 phase:** Keep N=88 academic confidence-bound
    calculation as a baseline/reporting test, not as evidence of
    commercial FAR.
6.  **TC-PLAN-01:** Recalculate from the corrected schedule and hour
    table. Its result must be a generated arithmetic check, not a
    manually asserted "passed" status.
7.  **TC-ML-02 wording:** Assert the 31D feature contract (shape, order,
    types, normalizer and model compatibility) is invariant. Do not
    assert that profile updates leave derived distance values
    numerically unchanged.
8.  **Activation coverage:** Add a crash-point test matrix covering all
    six activation states and every external/local failure boundary.
9.  **Challenge security coverage:** Explicitly test expiry, replay,
    transaction-digest binding, one-time use, rate limiting, and
    recovery.
10. **Ledger coverage:** Test approved transfer commits and
    rejected/failed/technical-failure transfers do not debit; test both
    before and after the adaptive flag is disabled.
11. **Evidence provenance:** Each "PASSED" entry must point to a real
    artifact (test output, script, report, schema dump, or signed
    reviewer record). A specification or placeholder filename is not
    execution evidence.
12. **Inventory count:** Recount the actual test rows after changes. The
    external prospective validation gate is separately identified and
    must not be silently counted as a runnable implementation test.

## 8.3 Required test status vocabulary

Use only: - `NOT IMPLEMENTED` - `IMPLEMENTED — NOT EXECUTED` - `PASSED`
(with evidence reference) - `FAILED` (with evidence reference) -
`BLOCKED` (with reason) - `NOT APPLICABLE` (with signed rationale)

Do not use "verified," "validated," or "complete" without naming the
scope and evidence.

------------------------------------------------------------------------

# 9. Evidence, release, and audit requirements

Every phase produces an evidence bundle containing:

1.  Phase ID, version, date, implementer, reviewer, and authorization
    reference.
2.  Git commit before and after; branch; full `git status`; diff
    summary.
3.  Commands executed, exact environment, exit codes, stdout/stderr,
    timestamps.
4.  Test IDs and raw test reports.
5.  Database schema/version dump where relevant.
6.  SHA-256 full hashes (64 hexadecimal characters) for every artifact.
7.  Relevant logs, metrics, and benchmark datasets.
8.  Known limitations, deviations, and unresolved risks.
9.  Reviewer decision and signed phase exit record.

Hash prefixes are not sufficient for a cryptographic evidence manifest.
If an artifact is unavailable, mark it `MISSING`; do not fabricate a
hash or claim verification.

------------------------------------------------------------------------

# 10. Risk register and stop-work conditions

Stop the phase and request review if any of the following occurs:

-   A pre-existing dirty file is overwritten, discarded, or unexpectedly
    reformatted.
-   The 31D model feature contract or model artifact changes without
    approval.
-   The migration alters existing banking tables unexpectedly.
-   An adaptive table is created during Phase 0B.
-   The legacy profile mutation flag affects transaction verification or
    settlement.
-   A failed/rejected transaction debits an account.
-   Failed/abandoned evidence is deleted.
-   Tier 2B evidence enters the active accumulator without an approved
    ADR.
-   A reviewer identity is accepted from the request body.
-   A stale worker can mutate local or external state.
-   An activation intent cannot be deterministically reconciled.
-   A profile generation is overwritten instead of creating a new
    immutable generation.
-   A cross-user/device object can be read or changed.
-   A model is replaced without release approval.
-   A test is marked passed without reproducible evidence.
-   A phase begins without written authorization.

------------------------------------------------------------------------

# 11. Immediate next action

**Do not start Phase 0B until the following package is reviewed and
approved:**

1.  This corrected plan v1.4.5 draft.
2.  ADRs v1.0.3, with any required clarifications to weight semantics,
    single-host worker fencing, and statistical-test assumptions.
3.  Corrected traceability matrix resolving R28/TC-STAT-02 and R25 phase
    timing.
4.  Corrected readiness checklist with sequential Phase 8 → Phase 9
    dependency.
5.  Corrected canonical inventory and test status evidence.
6.  Full evidence manifest with complete SHA-256 values and actual
    artifact locations.
7.  Formal committee minutes authorizing Phase 0B and naming the
    responsible implementer/reviewer.

After approval, execute only Phase 0B. Do not implement the nine
adaptive tables or any Phase 1--10 functionality until Phase 0B has
passed its exit gate and Phase 1 has been separately authorized.

------------------------------------------------------------------------

# Appendix A --- Document reconciliation changes made in this draft

  -------------------------------------------------------------------------
  Area                    v1.4.4 issue            v1.4.5 correction
  ----------------------- ----------------------- -------------------------
  Phase sequencing        Phase 9 overlapped      Phase 9 follows Phase 8
                          Phase 8 despite         
                          sequential policy       

  Calendar duration       20.4 weeks did not      20.93 weeks from Phase 0B
                          include a sequential    start, excluding
                          45-day soak             completed Phase 0A

  Effort arithmetic       Listed phase hours      1,460 phase hours +
                          total 1,460, not 1,480  explicit 20-hour reserve

  Test traceability       R28 points to missing   Separate future
                          TC-STAT-02              `EXT-STAT-01`
                                                  certification gate

  Weighted evidence       General weighted        Reliability-weight
                          equations conflicted    semantics; Tier 2A=1,
                          with Tier 2B            Tier 2B=0 in active
                          monitoring-only         accumulator

  Cycle/proposal state    Cycle and proposal      Separate state machines
                          outcomes were mixed     

  Rollover                Extension/maturation    Up to two 21-day
                          sequence ambiguous      extensions, each followed
                                                  by 72-hour maturation;
                                                  then
                                                  insufficient-evidence
                                                  closure

  Statistical claims      Gaussian simulation     0.40 remains
                          treated too strongly as provisional/shadow-only
                          calibration             pending held-out
                                                  calibration

  Welch/BH                Degrees of freedom and  Must be specified and
                          dependence assumptions  approved before FDR gate
                          absent                  is enabled

  Migration baseline      Existing DB stamping    Validate-and-stamp
                          and fresh DB creation   existing DB; create
                          not distinguished       baseline schema for fresh
                                                  DB

  Object authorization    Phase 1 and Phase 7     Service-level
                          responsibilities        authorization foundation
                          unclear                 in Phase 1; HTTP BOLA
                                                  tests in Phase 7

  Worker fencing          Local SQL fencing could External CAS must also
                          be mistaken for         reject stale
                          external fencing        generations/operations

  Rollback terminology    "Bivariate" could imply "Modality-aware forward
                          bivariate statistics    rollback through
                                                  immutable profile-version
                                                  DAG"

  31D invariance          Could be misread as     Contract shape/order
                          derived values never    stays invariant; derived
                          changing                values may change with
                                                  profile

  Evidence manifest       Hash prefixes and       Full hashes and actual
                          absent artifacts        artifact references
                                                  required
  -------------------------------------------------------------------------

# Appendix B --- Decisions that still require explicit committee confirmation

1.  Confirm that the 27 adaptive feature definitions and exact order
    match the real serving pipeline.
2.  Confirm that `z=1.0` is the correct missingness sentinel in the
    existing pipeline.
3.  Approve reliability-weight semantics and Tier 2A/Tier 2B separation.
4.  Approve the statistical test, degrees-of-freedom, dependence, and
    FDR methodology.
5.  Approve or revise the provisional RMS threshold after held-out
    calibration.
6.  Confirm the exact SQLite/Alembic baseline strategy for both existing
    and fresh databases.
7.  Confirm the external trust-anchor CAS can reject stale generations
    and safely handle idempotent retries.
8.  Approve the 45-day soak metrics and their denominators.
9.  Decide whether Phase 10 production cutover is within the
    graduation-project scope or whether the academic deliverable ends in
    shadow/canary demonstration.
10. Approve the prospective external validation protocol before making
    any commercial FAR claim.

------------------------------------------------------------------------

**End of corrected execution plan v1.4.5 --- Committee Review Draft**
