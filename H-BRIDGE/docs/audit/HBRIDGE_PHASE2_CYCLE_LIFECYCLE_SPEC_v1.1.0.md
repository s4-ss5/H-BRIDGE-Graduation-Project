# H-BRIDGE — Phase 2 Cycle Lifecycle Specification (v1.1.0)
## Discrete 21-Day Epochs, Low-Frequency Rollovers, Maturation Cooling Windows & Atomic Counter Contracts
### Document Reference: HBRIDGE-PHASE2-CYCLE-SPEC-v1.1.0

| Metadata Field | Value |
|---|---|
| **Project** | H-BRIDGE (Hybrid Biometric Device-Bound Risk-Scoring Gateway Engine) |
| **Component** | Phase 2: Discrete Cycle Lifecycle Subsystem |
| **Document Version** | 1.1.0 (Post-Audit Correction Pass) |
| **Date** | 2026-11-18 |
| **Authoring Body** | H-BRIDGE Architecture & Verification Group |
| **Governing Plan** | Master Plan v1.4.5 § Timing / ADR-013 |
| **Verification State** | **SPECIFICATION CORRECTED (Implementation Awaiting Authorization)** |

---

## 1. Finding F06: Cycle Lifecycle Specification

### 1.1 Architectural Rationale & Governing Policy
In accordance with Master Plan v1.4.5 § Timing and ADR-013, continuous rolling sliding windows are completely replaced by an **Epochal Collection Cycle State Machine**. This guarantees deterministic, auditable, and reproducible statistical sampling boundaries across all users and devices.

---

## 2. Cycle Lifecycle State Machine Specification

```mermaid
stateDiagram-v2
    [*] --> COLLECTING: Initial Provisioning (Day 0)
    COLLECTING --> COLLECTING: Ingest Evidence (Days 0–21)
    
    COLLECTING --> MATURING: T >= closes_at AND tier_2a_count >= 15
    COLLECTING --> ROLLED_OVER: T >= closes_at AND tier_2a_count < 15 AND extension_count < 2
    
    ROLLED_OVER --> COLLECTING: Apply 21-Day Extension (closes_at += 21d, ext++)
    
    COLLECTING --> FINAL_COOLING: T >= closes_at (Day 63) AND tier_2a_count < 15 AND extension_count == 2
    FINAL_COOLING --> ABORTED: 72h Dispute Elapsed -> CLOSED_INSUFFICIENT_EVIDENCE
    
    MATURING --> EVALUATED: T >= maturation_due_at (72h Cooling Complete, No Fraud)
    MATURING --> ABORTED: Fraud Disputed by User/Bank
    
    EVALUATED --> [*]: Phase 3 Weighted Welford Accumulation
    ABORTED --> [*]: Retain Baseline Profile Unaltered
```

---

## 3. Detailed Boundary Transition Rules

### 3.1 Initial Cycle Provisioning ($T_0$)
- **Trigger:** Evidence ingestion event for a `(user_id, device_identifier)` pair with no active `COLLECTING` cycle.
- **Cycle Attribute Initialization:**
  - `id`: Server-generated UUIDv4 string.
  - `user_id`: Integer from authenticated session.
  - `device_identifier`: String(64) from verified device binding.
  - `cycle_number`: $\max(\text{existing cycle numbers for user/device}) + 1$ (defaults to 1).
  - `started_at`: UTC timestamp $T_0$.
  - `closes_at`: Exactly $T_0 + 21\text{ calendar days}$ ($T_0 + 1,814,400\text{ seconds}$).
  - `maturation_due_at`: Exactly $\text{closes\_at} + 72\text{ hours}$ ($\text{closes\_at} + 259,200\text{ seconds}$).
  - `status`: `'COLLECTING'`.
  - `sample_count`: 0.
  - `tier_2a_count`: 0.
  - `tier_2b_count`: 0.
  - `created_at`: Current UTC timestamp.

### 3.2 Atomic Sample Counter Updates
During evidence ingestion, counters are updated atomically within the same database transaction:
- **Tier 2A Evidence Admitted:**  
  `tier_2a_count = tier_2a_count + 1`  
  `sample_count = sample_count + 1`
- **Tier 2B Passive Evidence Admitted:**  
  `tier_2b_count = tier_2b_count + 1`  
  `sample_count = sample_count + 1`  
  *(Note: `tier_2a_count` is NOT modified).*
- **Excluded Evidence:**  
  Neither counter is modified. Evidence is persisted with `status = 'EXCLUDED'`.

### 3.3 Boundary Evaluation at $T \ge \text{closes\_at}$
When the current time reaches or exceeds `closes_at`:

#### Case 1: Minimum Evidence Threshold Satisfied (`tier_2a_count >= 15`)
- Status transitions from `'COLLECTING'` $\rightarrow$ `'MATURING'`.
- `maturation_due_at` is stamped as $\text{current\_time} + 72\text{ hours}$ (259,200 seconds).
- **Evidence Freezing:** Cycle immediately stops accepting new evidence. Any late-arriving evidence for this device automatically triggers the provisioning of Cycle $(N+1)$.

#### Case 2: Low-Frequency User Rollover (`tier_2a_count < 15` and $\text{extensions} < 2$)
- Cycle enters `'ROLLED_OVER'` state and immediately extends its collection window:
  - `closes_at = closes_at + 21\text{ calendar days}` (+1,814,400 seconds).
  - `maturation_due_at = closes_at + 72\text{ hours}`.
  - `status` returns to `'COLLECTING'`.
  - Extension counter increments: $\text{extension\_count} = \text{extension\_count} + 1$.
- Historical samples accumulated in Days 0–21 are **preserved without reset**.

#### Case 3: Maximum Extension Ceiling Reached ($\text{Day 63}$ reached, $\text{tier\_2a\_count} < 15$, $\text{extensions} == 2$)
- After two 21-day extensions (maximum 3 collection epochs = 63 total calendar days), the cycle cannot be extended further.
- The cycle enters a final 72-hour dispute cooling window.
- Upon completion of the 72 hours, if `tier_2a_count` remains below 15:
  - Cycle status transitions to `'ABORTED'`.
  - Machine-readable outcome: `CLOSED_INSUFFICIENT_EVIDENCE`.
  - **Zero Profile Mutations:** No candidate profile proposal is generated.
  - The user's active baseline profile remains completely untouched.
  - The next transaction provisions a fresh Cycle $(N+1)$.

### 3.4 Maturation Cooling Window Evaluation ($T \ge \text{maturation\_due_at}$)
- Cycle must remain in `'MATURING'` status for at least 72 hours.
- Any evaluation call prior to `maturation_due_at` raises `MaturationWindowViolationException`.
- At $T \ge \text{maturation\_due_at}$:
  - The service checks for active security disputes or fraud flags in `security_events` linked to this user/device.
  - If fraud disputes exist: status transitions to `'ABORTED'`.
  - If clean: status transitions to `'EVALUATED'`. The cycle is sealed and ready for Phase 3 Weighted Welford statistical accumulation.

---

## 4. Concurrent Boundary Evaluation Protection

To prevent concurrent worker calls from double-extending or prematurely closing a cycle:
```sql
UPDATE adaptive_cycles
SET status = 'MATURING',
    maturation_due_at = :maturation_timestamp
WHERE id = :cycle_id
  AND status = 'COLLECTING'
  AND closes_at <= :current_timestamp
  AND tier_2a_count >= 15;
```
If the row count is 0, the worker knows that another process has already transitioned the cycle, preventing race conditions.

---
*End of Phase 2 Cycle Lifecycle Specification (HBRIDGE-PHASE2-CYCLE-SPEC-v1.1.0)*
