/*
 * services/api.ts
 * H-BRIDGE Combined System - Complete typed API client.
 * Covers EVERY endpoint the combined system exposes:
 *   auth (login/enroll/logout/me/demo-users)
 *   accounts (me/{id}/beneficiaries add+list)
 *   transfers (initiate with challenge, status polling, execute, history)
 *   verification (telemetry, challenge info, verify, step-up, email-decision)
 *   agent (enroll start/confirm, challenge bundle, HONEST device-status)
 *   enrollment (BHS calibration, device pairing, telemetry baseline)
 *   admin (SOC stream, metrics, profiles, ADR-12 governance, hardware diff)
 */

import {
  Account,
  AgentEnrollConfirmResponse,
  AgentEnrollStartResponse,
  BehaviorProfileRow,
  Beneficiary,
  DemoUser,
  DevicePairingCompleteResponse,
  DevicePairingInitiateResponse,
  DeviceStatus,
  DeviceStaticProfileRow,
  DeviceTelemetry,
  EnrollmentStatusResult,
  HardwareDiff,
  ModelMetrics,
  PendingReviewRow,
  ProfileUpdateRow,
  SecurityEvent,
  TokenResponse,
  Transaction,
  TransferInitiateResponse,
  TransferStatusResponse,
  EmailDecisionResponse,
  User,
  VerificationResponse,
  AdminAccount,
  AdminUser,
  AdminTransaction,
  TransactionForensicDetails,
  CreateAdminUserPayload,
  CreateAccountPayload,
  UserAdaptivePatterns,
  AdaptiveUpdateResult,
  HardwareAlert,
  InspectionStatusResponse,
} from '../types';

const API_BASE_URL = typeof window !== 'undefined'
  ? (window.location.port === '5173' ? 'http://127.0.0.1:8000/api' : `${window.location.origin}/api`)
  : 'http://127.0.0.1:8000/api';

export class ApiError extends Error {
  public status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

class ApiClient {
  private getToken(): string | null {
    return localStorage.getItem('hbridge_token');
  }

  public setToken(token: string) {
    localStorage.setItem('hbridge_token', token);
  }

  public clearToken() {
    localStorage.removeItem('hbridge_token');
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const token = this.getToken();
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...((options.headers as Record<string, string>) || {}),
    };
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers });

    if (response.status === 204) return undefined as T;

    let data: any = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      const detail = data?.detail;
      let message = `Request failed (HTTP ${response.status})`;
      if (typeof detail === 'string') message = detail;
      else if (detail) message = JSON.stringify(detail);
      throw new ApiError(message, response.status);
    }
    return data as T;
  }

  private get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint);
  }

  private post<T>(endpoint: string, body?: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  }

  private patch<T>(endpoint: string, body?: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'PATCH',
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  }

  // ------------------------------------------------------------------
  // Auth & Session
  // ------------------------------------------------------------------
  auth = {
    login: (username: string, password: string) =>
      this.post<TokenResponse>('/auth/login', { username, password }).then((res) => {
        this.setToken(res.access_token);
        return res;
      }),

    enroll: (payload: {
      username: string;
      email: string;
      full_name: string;
      password: string;
      phone_number?: string;
      date_of_birth?: string;
      street_address?: string;
      city?: string;
      postal_code?: string;
      calibration_sessions: { key_events: Record<string, any>[]; mouse_events: Record<string, any>[] }[];
      device_info?: Record<string, any>;
      collect_agent_hardware?: boolean;
    }) =>
      this.post<TokenResponse>('/auth/enroll', payload).then((res) => {
        this.setToken(res.access_token);
        return res;
      }),

    logout: () => this.post<void>('/auth/logout').catch(() => undefined),

    getMe: () => this.get<User>('/auth/me'),

    getDemoUsers: () => this.get<DemoUser[]>('/auth/demo-users'),

    getInspectionStatus: () => this.get<InspectionStatusResponse>('/auth/inspection-status'),

    confirmInspection: (lockId: number, liveHardware?: Record<string, any>) =>
      this.post<{ status: string; message: string }>('/auth/confirm-inspection', {
        lock_id: lockId,
        live_hardware: liveHardware,
      }),
  };

  // ------------------------------------------------------------------
  // Accounts
  // ------------------------------------------------------------------
  accounts = {
    getMyAccounts: () => this.get<Account[]>('/accounts/me'),
    getBeneficiaries: () => this.get<Beneficiary[]>('/accounts/beneficiaries/list'),
    addBeneficiary: (payload: {
      name: string;
      account_number: string;
      bank_name: string;
      category?: string;
    }) => this.post<Beneficiary>('/accounts/beneficiaries/add', payload),
  };

  // ------------------------------------------------------------------
  // Transfers
  // ------------------------------------------------------------------
  transfers = {
    initiate: (payload: {
      account_id: number;
      recipient_name: string;
      recipient_account_number: string;
      recipient_bank: string;
      amount: number;
      description?: string;
      idempotency_key: string;
      device_fingerprint?: string;
      key_events?: Record<string, any>[];
      mouse_events?: Record<string, any>[];
    }) => this.post<TransferInitiateResponse>('/transfers/initiate', payload),

    pollStatus: (transactionRef: string) =>
      this.get<TransferStatusResponse>(`/transfers/${transactionRef}/status`),

    getById: (transactionId: number | string) =>
      this.get<Transaction>(`/transfers/${transactionId}`),

    execute: (transactionId: number) =>
      this.post<Transaction>(`/transfers/${transactionId}/execute`),

    getHistory: (status?: string, search?: string) => {
      const params = new URLSearchParams();
      if (status && status !== 'ALL') params.append('status', status);
      if (search) params.append('search', search);
      const qs = params.toString();
      return this.get<Transaction[]>(`/transfers${qs ? `?${qs}` : ''}`);
    },
  };

  // ------------------------------------------------------------------
  // Verification (dual-modality engine)
  // ------------------------------------------------------------------
  verification = {
    getLiveTelemetry: () => this.get<DeviceTelemetry>('/verification/telemetry'),

    getChallengeInfo: (challengeId: string) =>
      this.get<any>(`/verification/challenge/${challengeId}`),

    submitAgentTelemetry: (payload: any) =>
      this.post<VerificationResponse>('/verification/telemetry/submit', payload),

    verify: (payload: {
      transaction_id: number;
      device_identifier?: string;
      device_telemetry?: Record<string, any>;
      static_hardware?: Record<string, any>;
      key_events: Record<string, any>[];
      mouse_events: Record<string, any>[];
      simulation_scenario?: string;
    }) => this.post<VerificationResponse>('/verification/verify', payload),

    verifyStepUp: (transactionId: number, otpCode: string) =>
      this.post<any>('/verification/step-up-verify', {
        transaction_id: transactionId,
        otp_code: otpCode,
      }),

    emailDecision: (transactionId: number, action: 'APPROVE' | 'DENY', otpCode?: string) =>
      this.post<EmailDecisionResponse>('/verification/email-decision', {
        transaction_id: transactionId,
        action,
        otp_code: otpCode || undefined,
      }),
  };

  // ------------------------------------------------------------------
  // Windows Agent (enrollment + honest device facts)
  // ------------------------------------------------------------------
  agent = {
    enrollStart: (payload: { device_identifier: string; device_name?: string; public_key_hex: string }) =>
      this.post<AgentEnrollStartResponse>('/agent/enroll/start', payload),

    enrollConfirm: (payload: {
      device_identifier: string;
      nonce: string;
      public_key_hex: string;
      signature: string;
      storage_type?: string;
    }) => this.post<AgentEnrollConfirmResponse>('/agent/enroll/confirm', payload),

    getChallenge: (challengeId: string) => this.get<any>(`/agent/challenge/${challengeId}`),

    /** HONEST device facts (signed enrollment + last signed observation). */
    getDeviceStatus: (deviceIdentifier: string) =>
      this.get<DeviceStatus>(`/agent/device-status/${encodeURIComponent(deviceIdentifier)}`),
  };

  // ------------------------------------------------------------------
  // Dual-Modality Enrollment
  // ------------------------------------------------------------------
  enrollment = {
    bhsKeystroke: (calibrationSessions: { key_events: Record<string, any>[]; mouse_events: Record<string, any>[] }[]) =>
      this.post<EnrollmentStatusResult>('/enrollment/bhs-keystroke', {
        calibration_sessions: calibrationSessions,
      }),

    bhsMouse: (trajectories: Record<string, any>[]) =>
      this.post<EnrollmentStatusResult>('/enrollment/bhs-mouse', { trajectories }),

    initiateDevicePairing: (payload: { device_identifier: string; device_name?: string }) =>
      this.post<DevicePairingInitiateResponse>('/enrollment/device-pairing/initiate', payload),

    completeDevicePairing: (payload: {
      device_identifier: string;
      nonce: string;
      public_key_hex: string;
      signature: string;
      static_hardware: Record<string, any>;
      storage_type?: string;
    }) => this.post<DevicePairingCompleteResponse>('/enrollment/device-pairing/complete', payload),

    telemetryBaseline: (payload: {
      device_identifier: string;
      mean_vector: Record<string, number>;
      std_vector: Record<string, number>;
      sample_count?: number;
      missingness_mask?: string[];
      agent_nonce?: string;
      agent_signature?: string;
    }) => this.post<EnrollmentStatusResult>('/enrollment/telemetry-baseline', payload),

    activateDevice: (deviceIdentifier: string = 'DEV_PRIMARY_DESKTOP') =>
      this.post<{ status: string; bds_enrolled: boolean; account_status: string }>(
        '/enrollment/activate-device',
        { device_identifier: deviceIdentifier }
      ),

    autoPairLocal: (deviceIdentifier: string = 'DEV_PRIMARY_DESKTOP') =>
      this.post<{
        status: string;
        device_identifier: string;
        key_version?: number;
        bhs_enrolled: boolean;
        bds_enrolled: boolean;
        account_status: string;
        has_active_credential: boolean;
      }>('/enrollment/auto-pair-local', { device_identifier: deviceIdentifier }),
  };

  // ------------------------------------------------------------------
  // Admin & SOC (incl. ADR-12 governance)
  // ------------------------------------------------------------------
  admin = {
    getSecurityEvents: (severity?: string, limit: number = 50) => {
      const params = new URLSearchParams();
      if (severity && severity !== 'ALL') params.append('severity', severity);
      params.append('limit', String(limit));
      return this.get<SecurityEvent[]>(`/admin/security-events?${params.toString()}`);
    },

    getMetrics: () => this.get<ModelMetrics>('/admin/metrics'),

    getProfiles: () => this.get<BehaviorProfileRow[]>('/admin/profiles'),

    getProfileUpdates: (status?: string) =>
      this.get<ProfileUpdateRow[]>(`/admin/profile-updates${status ? `?status=${encodeURIComponent(status)}` : ''}`),

    getProfileUpdateDetails: (ledgerId: number) =>
      this.get<any>(`/admin/profile-updates/${ledgerId}/details`),

    approveProfileUpdate: (ledgerId: number) =>
      this.post<any>(`/admin/profile-updates/${ledgerId}/approve`),

    rejectProfileUpdate: (ledgerId: number) =>
      this.post<any>(`/admin/profile-updates/${ledgerId}/reject`),

    getUserHardwareHistory: (userId: number) =>
      this.get<any>(`/admin/users/${userId}/hardware-history`),

    getDeviceProfiles: () => this.get<DeviceStaticProfileRow[]>('/admin/device-profiles'),

    getPendingReviews: () => this.get<PendingReviewRow[]>('/admin/reviews/pending'),

    getHardwareDiff: (deviceId: string) =>
      this.get<HardwareDiff>(`/admin/devices/${encodeURIComponent(deviceId)}/hardware-diff`),

    approveHardware: (deviceId: string) =>
      this.post<any>(`/admin/devices/${encodeURIComponent(deviceId)}/approve-hardware`),

    revokeKey: (deviceId: string, reason?: string) =>
      this.post<any>(
        `/admin/devices/${encodeURIComponent(deviceId)}/revoke-key${reason ? `?reason=${encodeURIComponent(reason)}` : ''}`,
      ),

    resetDemo: () => this.post<any>('/admin/reset-demo'),

    getAccounts: () => this.get<AdminAccount[]>('/admin/accounts'),

    updateAccountStatus: (accountId: number, isFrozen: boolean) =>
      this.patch<{ id: number; account_number: string; is_frozen: boolean; message: string }>(
        `/admin/accounts/${accountId}/status`,
        { is_frozen: isFrozen },
      ),

    createAccount: (payload: CreateAccountPayload) =>
      this.post<any>('/admin/accounts', payload),

    getUsers: () => this.get<AdminUser[]>('/admin/users'),

    createAdminUser: (payload: CreateAdminUserPayload) =>
      this.post<any>('/admin/users', payload),

    getAllTransactions: (status?: string, search?: string) => {
      const params = new URLSearchParams();
      if (status && status !== 'ALL') params.set('status', status);
      if (search && search.trim()) params.set('search', search.trim());
      const qs = params.toString();
      return this.get<AdminTransaction[]>(`/admin/transactions${qs ? `?${qs}` : ''}`);
    },

    getTransactionDetails: (txId: number) =>
      this.get<TransactionForensicDetails>(`/admin/transactions/${txId}/details`),

    acceptTransaction: (txId: number) =>
      this.post<any>(`/admin/transactions/${txId}/accept`),

    rejectTransaction: (txId: number, reason?: string) =>
      this.post<any>(`/admin/transactions/${txId}/reject`, { reason }),

    getUserAdaptivePatterns: (userId: number) =>
      this.get<UserAdaptivePatterns>(`/admin/users/${userId}/adaptive-patterns`),

    executeUserAdaptiveUpdate: (
      userId: number,
      reason?: string,
      selectedPatternId?: string,
      targetPattern?: {
        dwell_ms?: number;
        flight_ms?: number;
        cpu_usage?: number;
        memory_usage?: number;
        key_rate?: number;
      }
    ) =>
      this.post<AdaptiveUpdateResult>(`/admin/users/${userId}/adaptive-update`, {
        reason,
        selected_pattern_id: selectedPatternId,
        target_pattern: targetPattern,
      }),

    executeUserAdaptiveReject: (userId: number, reason?: string) =>
      this.post<any>(`/admin/users/${userId}/adaptive-reject`, { reason }),

    getHardwareAlerts: () => this.get<HardwareAlert[]>('/admin/hardware-alerts'),

    lockUserForInspection: (
      userId: number,
      payload: {
        reason?: string;
        transaction_ref?: string;
        amount?: number;
        observed_hardware?: Record<string, any>;
      }
    ) =>
      this.post<{ success: boolean; lock_id: number; status: string; message: string }>(
        `/admin/users/${userId}/lock-for-inspection`,
        payload
      ),

    approveHardwareInspectionUpdate: (lockId: number) =>
      this.post<{ success: boolean; message: string; new_version: number; status: string }>(
        `/admin/inspection/${lockId}/approve-hardware-update`
      ),

    dismissHardwareInspection: (lockId: number) =>
      this.post<{ success: boolean; message: string }>(`/admin/inspection/${lockId}/dismiss`),
  };
}

export const api = new ApiClient();
export default api;
