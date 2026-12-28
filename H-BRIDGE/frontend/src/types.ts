/*
 * types.ts
 * H-BRIDGE Combined System - Complete Frontend Domain Contracts.
 * Every interface mirrors the actual backend response schemas exactly
 * (auth, accounts, transfers, verification, agent, enrollment, admin).
 */

// ---------------------------------------------------------------------------
// Identity & Account Lifecycle
// ---------------------------------------------------------------------------

export type UserRole = 'CUSTOMER' | 'ADMIN';

export type AccountStatus = 'PENDING_ENROLLMENT' | 'ACTIVE' | 'SUSPENDED' | 'FROZEN';

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  phone_number?: string;
  role: UserRole;
  bhs_enrolled: boolean;
  bds_enrolled: boolean;
  account_status: AccountStatus;
  bhs_template_id?: number | null;
  enrolled_device_id?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user_id: number;
  username: string;
  full_name: string;
  role: UserRole;
  bhs_enrolled: boolean;
  bds_enrolled: boolean;
  account_status: AccountStatus;
}

export interface DemoUser {
  id: number;
  username: string;
  full_name: string;
  email: string;
  role: UserRole;
  bhs_template_id: number | null;
  accounts_count: number;
}

// ---------------------------------------------------------------------------
// Banking
// ---------------------------------------------------------------------------

export type AccountType = 'CHECKING' | 'SAVINGS' | 'INVESTMENT';

export interface Account {
  id: number;
  user_id: number;
  account_number: string;
  account_type: AccountType;
  currency: string;
  balance: number;
  is_frozen: boolean;
  created_at: string;
}

export interface Beneficiary {
  id: number;
  user_id: number;
  name: string;
  account_number: string;
  bank_name: string;
  routing_number?: string | null;
  category: string;
  avatar_color: string;
  is_trusted: boolean;
  created_at: string;
}

export type TransactionStatus =
  | 'PENDING_VERIFICATION'
  | 'APPROVED'
  | 'STEP_UP_REQUIRED'
  | 'REJECTED'
  | 'EXECUTED'
  | 'HOLD_FOR_REVIEW'
  | 'FAILED'
  | 'TECHNICAL_FAILURE';

export interface Transaction {
  id: number;
  transaction_ref: string;
  account_id: number;
  recipient_name: string;
  recipient_account_number: string;
  recipient_bank: string;
  amount: number;
  currency: string;
  description?: string | null;
  status: TransactionStatus;
  decision_reason?: string | null;
  material_hash?: string | null;
  idempotency_key?: string | null;
  device_fingerprint?: string | null;
  created_at: string;
  executed_at?: string | null;
}

export interface TransferInitiateResponse {
  transaction_id: number;
  transaction_ref: string;
  challenge_id: string;
  nonce: string;
  tx_digest: string;
  agent_uri: string;
  status: TransactionStatus;
  expires_in_seconds: number;
}

/** Shape returned by GET /transfers/{ref}/status (note: transaction_id, not id). */
export interface TransferStatusResponse {
  transaction_id: number;
  transaction_ref: string;
  status: TransactionStatus;
  decision_reason: string | null;
  amount: number;
  currency: string;
  recipient_name: string;
  recipient_account_number: string;
  created_at: string;
  executed_at: string | null;
  gate1_outcome?: string | null;
  bhs_score?: number | null;
  bds_score?: number | null;
  hybrid_score?: number | null;
  risk_level?: string | null;
  latency_ms?: number | null;
  top_deviations?: any[] | null;
}

/** Shape returned by POST /verification/email-decision. */
export interface EmailDecisionResponse {
  status: string;
  message: string;
  transaction_ref: string;
}

// ---------------------------------------------------------------------------
// Verification (dual-modality engine)
// ---------------------------------------------------------------------------

export type Decision = 'APPROVED' | 'STEP_UP_REQUIRED' | 'REJECTED' | 'HOLD_FOR_REVIEW' | 'TECHNICAL_FAILURE';
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export type SimulationScenario =
  | 'LIVE_BIOMETRICS'
  | 'GENUINE_CARDHOLDER'
  | 'SWAPPED_HARD_DISK'
  | 'IMPOSTOR_ATTACK'
  | 'FRAUDSTER_IMPERSONATION'
  | 'DEVICE_SPOOFING'
  | 'HOSTILE_AGENT';

export interface HardwareAlert {
  alert_id: number;
  event_id: number;
  lock_id: number | null;
  lock_status: 'NONE' | 'PENDING_USER_CONFIRMATION' | 'CONFIRMED' | 'APPROVED' | 'DISMISSED';
  user_id: number;
  username: string;
  full_name: string;
  phone_number: string;
  email: string;
  transaction_ref: string;
  amount: number | null;
  timestamp: string;
  reason: string;
  changed_components: string[];
  observed_hardware: Record<string, any>;
  enrolled_hardware: Record<string, any>;
  confirmed_hardware: Record<string, any> | null;
  confirmed_at: string | null;
}

export interface InspectionStatusResponse {
  is_locked: boolean;
  lock_id: number | null;
  reason?: string;
  transaction_ref?: string;
  amount?: number;
  admin_name?: string;
  created_at?: string;
  phone_number?: string;
}

export interface VerificationDeviation {
  feature: string;
  [key: string]: any;
}

export interface VerificationResponse {
  transaction_id: number;
  transaction_ref: string;
  decision: Decision;
  gate1_outcome?: string | null;
  risk_level: RiskLevel;
  reason: string;
  bhs_score?: number | null;
  bds_score?: number | null;
  hybrid_score?: number | null;
  latency_ms: number;
  top_deviations: VerificationDeviation[];
  step_up_required: boolean;
  otp_hint?: string | null;
  user_email?: string | null;
  security_email_sent?: boolean;
}

export interface DeviceTelemetry {
  cpu_temperature: number | null;
  cpu_usage: number | null;
  cpu_load: number | null;
  memory_usage: number | null;
  battery_level: number | null;
  cpu_power: number | null;
  is_plugged?: boolean | null;
  sensor_status?: Record<string, string>;
  device_identifier?: string;
  platform?: string;
}

export interface KeyStrokeEvent {
  code?: string;
  key?: string;
  type: 'keydown' | 'keyup';
  timestamp: number;
  dwell?: number;
  flight?: number;
  [key: string]: any;
}

export interface MouseKinematicEvent {
  x: number;
  y: number;
  timestamp: number;
  type?: string;
  [key: string]: any;
}

// ---------------------------------------------------------------------------
// Agent (honest device-status surface - DB facts only, never fabricated)
// ---------------------------------------------------------------------------

export interface DeviceCredentialInfo {
  key_version: number;
  algorithm: string;
  storage_type: string;
  is_revoked: boolean;
  created_at: string | null;
}

export interface DeviceStatus {
  device_identifier: string;
  device_name: string;
  platform: string | null;
  owner_username: string;
  is_trusted: boolean;
  bds_enrolled: boolean;
  credential: DeviceCredentialInfo | null;
  has_active_credential: boolean;
  static_profile: {
    version: number;
    enrolled_by: string;
    last_updated: string | null;
    indicators: Record<string, string | string[]>;
  } | null;
  unmeasured_indicators: string[];
  telemetry_baseline: {
    version_number: number;
    sample_count: number;
    last_calibrated_at: string | null;
  } | null;
  last_observation: {
    timestamp: string | null;
    gate1_outcome: string | null;
    decision: string | null;
    observed_telemetry: Record<string, any> | null;
  } | null;
}

export interface AgentEnrollStartResponse {
  device_identifier: string;
  nonce: string;
  expires_in_seconds: number;
  message: string;
}

export interface AgentEnrollConfirmResponse {
  status: string;
  device_identifier: string;
  key_version: number;
  message: string;
}

// ---------------------------------------------------------------------------
// Dual-Modality Enrollment
// ---------------------------------------------------------------------------

export interface DevicePairingInitiateResponse {
  device_identifier: string;
  nonce: string;
  agent_uri: string;
  expires_in_seconds: number;
}

export interface DevicePairingCompleteResponse {
  status: string;
  device_identifier: string;
  key_version: number;
  bhs_enrolled: boolean;
  bds_enrolled: boolean;
  account_status: AccountStatus;
}

export interface EnrollmentStatusResult {
  status: string;
  bhs_enrolled: boolean;
  bds_enrolled: boolean;
  account_status: AccountStatus;
  template_id?: number;
}

// ---------------------------------------------------------------------------
// Admin / SOC / Governance (ADR-12)
// ---------------------------------------------------------------------------

export interface SecurityEvent {
  id: number;
  event_type: string;
  severity: 'INFO' | 'WARNING' | 'CRITICAL' | string;
  user_id: number | null;
  device_identifier: string | null;
  description: string;
  timestamp: string;
}

export interface ModelInfo {
  name: string;
  version: string;
  architecture: string;
  features_dim: number;
  loaded: boolean;
}

export interface ModelMetrics {
  status: string;
  models: { bhs: ModelInfo; bds: ModelInfo; fusion: ModelInfo };
  scientific_evaluation: Record<string, any>;
  runtime_telemetry: {
    total_transactions_processed: number;
    transfers_executed: number;
    fraud_attempts_blocked: number;
    step_up_challenges_triggered: number;
    mean_inference_latency_ms: number;
    production_sla: string;
  };
}

export interface BehaviorProfileRow {
  id: number;
  user_id: number;
  profile_type: string;
  version: number;
  sample_count: number;
  is_active: boolean;
  last_updated: string;
  last_update_reason: string;
}

export interface ProfileUpdateRow {
  id: number;
  user_id: number;
  profile_type: string;
  old_version: number | null;
  new_version: number | null;
  update_reason_code: string;
  max_mean_shift_sigma: number | null;
  delta_bound_sigma: number | null;
  status: string;
  tx_ref: string | null;
  signature_verified: boolean;
  created_at: string;
}

export interface DeviceStaticProfileRow {
  id: number;
  device_identifier: string;
  device_name: string;
  version: number;
  status: string;
  is_active: boolean;
  enrolled_by: string;
  update_reason_code: string;
  signature_verified: boolean;
  last_updated: string;
}

export interface PendingReviewRow {
  id: number;
  transaction_ref: string;
  account_id: number;
  amount: number;
  currency: string;
  recipient_name: string;
  recipient_account: string;
  device_fingerprint: string | null;
  decision_reason: string | null;
  created_at: string;
}

export interface HardwareDiff {
  device_id: string;
  baseline_version: number;
  observed_indicators: Record<string, any>;
  baseline_indicators: Record<string, any>;
  mismatches: any[];
  verdict: 'MATCH' | 'AUTHORIZED_DIFF' | 'UNAUTHORIZED_CHANGE';
}

export interface AdminAccount {
  id: number;
  user_id: number;
  account_number: string;
  account_type: string;
  currency: string;
  balance: number;
  is_frozen: boolean;
  created_at: string | null;
  owner_username: string;
  owner_full_name: string;
  owner_email: string;
  owner_role: string;
}

export interface AdminUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
  account_status: string;
  bhs_enrolled: boolean;
  bds_enrolled: boolean;
  is_active: boolean;
  accounts_count: number;
  created_at: string | null;
}

export interface AdminTransaction {
  id: number;
  transaction_ref: string;
  account_id: number;
  sender_username: string;
  sender_account_number: string;
  recipient_name: string;
  recipient_account_number: string;
  recipient_bank: string;
  amount: number;
  currency: string;
  description: string | null;
  status: TransactionStatus | string;
  decision_reason: string | null;
  device_fingerprint: string | null;
  created_at: string | null;
  executed_at: string | null;
}

export interface TransactionVerificationForensics {
  id: number;
  bhs_score: number | null;
  bds_score: number | null;
  hybrid_score: number | null;
  decision: string;
  risk_level: string;
  latency_ms: number;
  gate1_outcome: string | null;
  bhs_model_version: string;
  bds_model_version: string;
  fusion_model_version: string;
  top_deviations: Array<{ feature: string; deviation_sigma?: number; z_score?: number; observed?: number; baseline?: number }> | Record<string, any>;
  bhs_features: Record<string, any>;
  bds_features: Record<string, any>;
  timestamp: string | null;
}

export interface TransactionDeviceInfo {
  id: number;
  device_identifier: string;
  device_name: string;
  platform: string;
  browser: string;
  is_trusted: boolean;
  last_verified_at: string | null;
}

export interface TransactionForensicDetails {
  transaction: AdminTransaction;
  verification: TransactionVerificationForensics | null;
  device: TransactionDeviceInfo | null;
}

export interface CreateAdminUserPayload {
  username: string;
  password: string;
  full_name: string;
  email: string;
  role: string;
  initial_balance?: number;
}

export interface CreateAccountPayload {
  user_id: number;
  account_type: string;
  currency: string;
  initial_balance: number;
}

export interface CandidatePattern {
  id: string;
  title: string;
  tag: string;
  is_most_repeated: boolean;
  frequency_pct: number;
  sample_count: number;
  dwell_ms: number;
  flight_ms: number;
  cpu_usage: number;
  memory_usage: number;
  key_rate?: number;
  static_hardware?: {
    motherboard_serial: string;
    smbios_uuid: string;
    gpu_names?: string;
    processor_id?: string;
  };
  is_hardware_changed?: boolean;
  hardware_status?: 'VERIFIED_MATCH' | 'COMPONENT_CHANGED' | string;
  changed_components?: string[];
  description: string;
}

export interface UserAdaptivePatterns {
  user_id: number;
  username: string;
  full_name: string;
  email: string;
  bhs_profile: {
    id: number;
    version: number;
    sample_count: number;
    last_updated: string | null;
    signature_verified: boolean;
    update_reason_code: string;
    enrolled_dwell_ms: number;
    enrolled_flight_ms: number;
  };
  bds_baseline: {
    id: number;
    device_identifier: string;
    device_name: string;
    version_number: number;
    sample_count: number;
    mean_vector: Record<string, any>;
    last_calibrated_at: string | null;
    enrolled_cpu_usage: number;
    enrolled_memory_usage: number;
  };
  patterns: {
    total_transactions: number;
    average_amount: number;
    min_amount: number;
    max_amount: number;
    most_repeated_recipients: Array<{ recipient: string; count: number; percentage: number }>;
    avg_dwell_time_ms: number;
    avg_flight_time_ms: number;
    avg_cpu_usage: number;
    avg_memory_usage: number;
    verified_attempts_count: number;
  };
  comparison: {
    bhs_dwell: { enrolled: number; observed: number; diff: number; status: string };
    bhs_flight: { enrolled: number; observed: number; diff: number; status: string };
    bds_cpu: { enrolled: number; observed: number; diff: number; status: string };
    bds_memory: { enrolled: number; observed: number; diff: number; status: string };
    workstation_binding: {
      enrolled_device: string;
      active_device: string;
      enrolled_motherboard?: string;
      observed_motherboard?: string;
      enrolled_uuid?: string;
      observed_uuid?: string;
      enrolled_gpu?: string;
      observed_gpu?: string;
      is_hardware_changed?: boolean;
      hardware_status?: string;
      changed_components?: string[];
      match: boolean;
    };
    overall_stability: string;
  };
  candidate_patterns?: CandidatePattern[];
  pending_updates: Array<{
    id: number;
    profile_type: string;
    old_version: number | null;
    new_version: number | null;
    update_reason_code: string;
    max_mean_shift_sigma: number | null;
    status: string;
    created_at: string | null;
  }>;
  recent_transactions: Array<{
    id: number;
    transaction_ref: string;
    amount: number;
    recipient_name: string;
    recipient_account_number: string;
    recipient_bank: string;
    status: string;
    created_at: string | null;
    matching_score?: number | null;
    bhs_score?: number | null;
    bds_score?: number | null;
    risk_level?: string | null;
    gate1_outcome?: string | null;
    device_identifier?: string | null;
    bhs_info?: {
      dwell_ms?: number | null;
      flight_ms?: number | null;
      key_rate?: number | null;
    };
    bds_info?: {
      cpu_usage?: number | null;
      memory_usage?: number | null;
      device_identifier?: string | null;
      motherboard_serial?: string | null;
      smbios_uuid?: string | null;
      gpu_names?: string | null;
    };
  }>;
  mlops?: {
    drift_status: string;
    max_shift_sigma: number;
    calibrated_features_count: number;
    requires_supervisor_approval: boolean;
  };
}

export interface AdaptiveUpdateResult {
  status: string;
  user_id: number;
  username: string;
  bhs_old_version: number;
  bhs_new_version: number;
  bds_old_version: number;
  bds_new_version: number;
  message: string;
}
