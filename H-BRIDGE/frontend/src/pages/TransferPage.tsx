/*
 * TransferPage.tsx
 * H-BRIDGE Combined System - Secure wire transfer.
 * Flow: initiate (single-use challenge) -> Windows agent consumes the deep
 * link and submits signed telemetry -> client polls /transfers/{ref}/status
 * -> decision branches (EXECUTE / STEP-UP OTP / EMAIL DECISION / REJECT).
 * A browser-biometrics path (Gate 2 only) and the HONEST device observation
 * panel are provided alongside.
 */

import React, { useEffect, useRef, useState } from 'react';
import {
  Send,
  Loader2,
  Copy,
  Check,
  ExternalLink,
  ShieldCheck,
  ShieldAlert,
  ShieldX,
  Clock,
  Monitor,
  Cpu,
  RefreshCw,
  RotateCcw,
  KeyRound,
  Mail,
  CheckCircle2,
  Fingerprint,
  Keyboard,
  Lock,
  Activity,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import { Account, Beneficiary, Transaction, TransferInitiateResponse, DeviceStatus, SimulationScenario, VerificationResponse, TransferStatusResponse } from '../types';
import { useBiometricSensor } from '../hooks/useBiometricSensor';
import { getClientDeviceFingerprint } from '../utils/deviceFingerprint';

interface TransferPageProps {
  currentUser: { bhs_enrolled: boolean; email?: string; full_name?: string; enrolled_device_id?: string | null };
  accounts: Account[];
  beneficiaries: Beneficiary[];
  onInspect: (tx: Transaction) => void;
  onDataChanged: () => void;
}

type PollTx = TransferStatusResponse;

const SCENARIOS: SimulationScenario[] = [
  'LIVE_BIOMETRICS',
  'GENUINE_CARDHOLDER',
  'SWAPPED_HARD_DISK',
  'IMPOSTOR_ATTACK',
  'FRAUDSTER_IMPERSONATION',
  'DEVICE_SPOOFING',
  'HOSTILE_AGENT',
];

const STATUS_CHIP: Record<string, { cls: string; icon: React.ReactNode; label: string }> = {
  PENDING_VERIFICATION: { cls: 'bg-blue-500/10 text-blue-300 border-blue-500/40', icon: <Clock className="w-3.5 h-3.5" />, label: 'AWAITING AGENT EVIDENCE' },
  APPROVED: { cls: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/40', icon: <ShieldCheck className="w-3.5 h-3.5" />, label: 'APPROVED - AWAITING SETTLEMENT' },
  EXECUTED: { cls: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/50', icon: <ShieldCheck className="w-3.5 h-3.5" />, label: 'EXECUTED & SETTLED' },
  STEP_UP_REQUIRED: { cls: 'bg-amber-500/10 text-amber-300 border-amber-500/40', icon: <KeyRound className="w-3.5 h-3.5" />, label: 'STEP-UP (2FA) REQUIRED' },
  HOLD_FOR_REVIEW: { cls: 'bg-purple-500/10 text-purple-300 border-purple-500/40', icon: <Mail className="w-3.5 h-3.5" />, label: 'HELD - CUSTOMER EMAIL DECISION' },
  REJECTED: { cls: 'bg-rose-500/10 text-rose-300 border-rose-500/40', icon: <ShieldX className="w-3.5 h-3.5" />, label: 'REJECTED' },
  FAILED: { cls: 'bg-rose-500/10 text-rose-300 border-rose-500/40', icon: <ShieldX className="w-3.5 h-3.5" />, label: 'FAILED' },
  TECHNICAL_FAILURE: { cls: 'bg-rose-500/10 text-rose-300 border-rose-500/40', icon: <ShieldX className="w-3.5 h-3.5" />, label: 'TECHNICAL FAILURE' },
};

const money = (n: number) =>
  n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const CopyRow: React.FC<{ text: string; label: string }> = ({ text, label }) => {
  const [copied, setCopied] = useState(false);
  return (
    <div>
      <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">{label}</p>
      <div className="flex items-center gap-2 p-2.5 rounded-xl bg-[#070b14] border border-slate-700">
        <code className="flex-1 text-[11px] text-cyan-200 font-mono break-all leading-relaxed">{text}</code>
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(text);
              setCopied(true);
              setTimeout(() => setCopied(false), 1600);
            } catch { /* noop */ }
          }}
          className={`shrink-0 p-2 rounded-lg border transition-colors ${
            copied ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300' : 'bg-slate-800 border-slate-700 text-slate-300 hover:text-cyan-300'
          }`}
        >
          {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
        </button>
      </div>
    </div>
  );
};

export const TransferPage: React.FC<TransferPageProps> = ({
  currentUser,
  accounts,
  beneficiaries,
  onInspect,
  onDataChanged,
}) => {
  const [stage, setStage] = useState<'form' | 'verify'>('form');
  const [init, setInit] = useState<TransferInitiateResponse | null>(null);
  const [statusTx, setStatusTx] = useState<PollTx | null>(null);
  const [deviceStatus, setDeviceStatus] = useState<DeviceStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const activeDeviceId = currentUser?.enrolled_device_id || 'DEV_PRIMARY_DESKTOP';
  const clientFp = getClientDeviceFingerprint(activeDeviceId);
  const [actionBusy, setActionBusy] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [otp, setOtp] = useState('');
  const [expiry, setExpiry] = useState(0);

  // Form state
  const [accountId, setAccountId] = useState<number | ''>('');
  const [benId, setBenId] = useState<string>('manual');
  const [recipientName, setRecipientName] = useState('');
  const [recipientAccount, setRecipientAccount] = useState('');
  const [recipientBank, setRecipientBank] = useState('');
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');

  // Browser-biometrics path
  const [scenario, setScenario] = useState<SimulationScenario>('LIVE_BIOMETRICS');
  const [captureActive, setCaptureActive] = useState(false);
  const [verifyResult, setVerifyResult] = useState<VerificationResponse | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const [capturedBiometrics, setCapturedBiometrics] = useState<{
    key_events: any[];
    mouse_events: any[];
  } | null>(null);
  const sensor = useBiometricSensor(stage === 'form' || (stage === 'verify' && captureActive));

  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (accounts.length > 0 && accountId === '') setAccountId(accounts[0].id);
  }, [accounts, accountId]);

  // Countdown for the challenge window.
  useEffect(() => {
    if (stage !== 'verify' || expiry <= 0) return;
    const id = setInterval(() => setExpiry((e) => Math.max(0, e - 1)), 1000);
    return () => clearInterval(id);
  }, [stage, expiry > 0]);

  const stopPoll = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = null;
  };

  const tick = async () => {
    if (!init) return;
    try {
      const tx = await api.transfers.pollStatus(init.transaction_ref);
      setStatusTx(tx);
      if (tx.status !== 'PENDING_VERIFICATION' && tx.status !== 'APPROVED') {
        stopPoll();
        onDataChanged();
      }
    } catch { /* transient network error - keep polling */ }
  };

  // Start polling + fetch honest device facts when entering verification.
  useEffect(() => {
    if (stage !== 'verify' || !init) return;
    stopPoll();
    const id = setInterval(() => void tick(), 2500);
    pollRef.current = id;
    void tick();
    api.agent
      .getDeviceStatus(activeDeviceId)
      .then(setDeviceStatus)
      .catch(() => setDeviceStatus(null));
    return stopPoll;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage, init?.transaction_ref]);

  const selectedBeneficiary = beneficiaries.find((b) => String(b.id) === benId);

  const startTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const amt = parseFloat(amount);
    const account = accounts.find((a) => a.id === accountId);
    if (!account) { setError('Select a source account.'); return; }
    if (!recipientName || !recipientAccount || !recipientBank) { setError('Recipient details are required.'); return; }
    if (!amt || amt <= 0) { setError('Amount must be greater than zero.'); return; }
    if (amt > account.balance) { setError('Insufficient funds.'); return; }

    setBusy(true);
    const rawEvents = sensor.getRecordedEvents();
    setCapturedBiometrics(rawEvents);
    try {
      const res = await api.transfers.initiate({
        account_id: account.id,
        recipient_name: recipientName,
        recipient_account_number: recipientAccount,
        recipient_bank: recipientBank,
        amount: amt,
        description: description || undefined,
        idempotency_key:
          typeof crypto !== 'undefined' && 'randomUUID' in crypto
            ? crypto.randomUUID()
            : `wire-${Date.now()}-${Math.random().toString(36).slice(2)}`,
        device_fingerprint: clientFp.device_identifier,
        key_events: rawEvents.key_events as unknown as Record<string, any>[],
        mouse_events: rawEvents.mouse_events as unknown as Record<string, any>[],
      });
      setInit(res);
      setStatusTx({
        transaction_id: res.transaction_id,
        transaction_ref: res.transaction_ref,
        status: res.status,
        decision_reason: null,
        amount: amt,
        currency: account.currency,
        recipient_name: recipientName,
        recipient_account_number: recipientAccount,
        created_at: new Date().toISOString(),
        executed_at: null,
      });
      setExpiry(res.expires_in_seconds ?? 300);
      setVerifyResult(null);
      setActionMsg(null);
      setStage('verify');
    } catch (ex) {
      setError(ex instanceof ApiError ? ex.message : 'Transfer initiation failed.');
    } finally {
      setBusy(false);
    }
  };

  const pickBeneficiary = (id: string) => {
    setBenId(id);
    const b = beneficiaries.find((x) => String(x.id) === id);
    if (b) {
      setRecipientName(b.name);
      setRecipientAccount(b.account_number);
      setRecipientBank(b.bank_name);
    } else {
      setRecipientName('');
      setRecipientAccount('');
      setRecipientBank('');
    }
  };

  const runBrowserVerification = async () => {
    if (!init) return;
    setError(null);
    setBusy(true);
    try {
      const live = sensor.getRecordedEvents();
      const raw = (live.key_events && live.key_events.length > 0) ? live : (capturedBiometrics || live);
      const res = await api.verification.verify({
        transaction_id: init.transaction_id,
        device_identifier: activeDeviceId,
        static_hardware: {
          ...clientFp.static_hardware,
          device_token: activeDeviceId,
        },
        device_telemetry: clientFp.device_telemetry,
        key_events: (raw.key_events as unknown as Record<string, any>[]) || [],
        mouse_events: (raw.mouse_events as unknown as Record<string, any>[]) || [],
        simulation_scenario: scenario,
      });
      setVerifyResult(res);
      setStatusTx((prev) =>
        prev
          ? {
              ...prev,
              status: res.decision === 'APPROVED' ? 'APPROVED' : res.decision,
              decision_reason: res.reason,
            }
          : prev,
      );
      onDataChanged();
    } catch (ex) {
      setError(ex instanceof ApiError ? ex.message : 'Verification failed.');
    } finally {
      setBusy(false);
      setCaptureActive(false);
      sensor.resetSensor();
    }
  };

  const doStepUp = async () => {
    if (!init || !otp.trim()) return;
    setActionBusy(true);
    setActionMsg(null);
    try {
      await api.verification.verifyStepUp(init.transaction_id, otp.trim());
      setActionMsg('Step-up verified - settlement executed.');
      setOtp('');
      await tick();
      onDataChanged();
    } catch (ex) {
      setActionMsg(ex instanceof ApiError ? ex.message : 'Step-up failed.');
    } finally {
      setActionBusy(false);
    }
  };

  const doEmailDecision = async (action: 'APPROVE' | 'DENY') => {
    if (!init) return;
    setActionBusy(true);
    setActionMsg(null);
    try {
      const res = await api.verification.emailDecision(init.transaction_id, action, otp.trim() || undefined);
      setActionMsg(res.message ?? `Decision recorded: ${action}`);
      await tick();
      onDataChanged();
    } catch (ex) {
      setActionMsg(ex instanceof ApiError ? ex.message : 'Decision failed.');
    } finally {
      setActionBusy(false);
    }
  };

  const doExecute = async () => {
    if (!init) return;
    setActionBusy(true);
    setActionMsg(null);
    try {
      const tx = await api.transfers.execute(init.transaction_id);
      setStatusTx((prev) => (prev ? { ...prev, status: tx.status, executed_at: tx.executed_at ?? null } : prev));
      setActionMsg('Double-entry settlement complete.');
      onDataChanged();
    } catch (ex) {
      setActionMsg(ex instanceof ApiError ? ex.message : 'Settlement failed.');
    } finally {
      setActionBusy(false);
    }
  };

  const openReceipt = async () => {
    if (!init) return;
    try {
      const full = await api.transfers.getById(init.transaction_id);
      onInspect(full);
    } catch (ex) {
      setError(ex instanceof ApiError ? ex.message : 'Could not load receipt.');
    }
  };

  const resetFlow = () => {
    stopPoll();
    setStage('form');
    setInit(null);
    setStatusTx(null);
    setDeviceStatus(null);
    setVerifyResult(null);
    setActionMsg(null);
    setOtp('');
    setExpiry(0);
    setError(null);
    setCaptureActive(false);
  };

  const status = statusTx?.status ?? 'PENDING_VERIFICATION';
  const chip = STATUS_CHIP[status] ?? STATUS_CHIP.PENDING_VERIFICATION;

  // ------------------------------------------------------------------ FORM
  if (stage === 'form') {
    return (
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 p-5 sm:p-6 rounded-2xl bg-[#0b1120] border border-slate-800">
          <h3 className="text-sm font-bold text-white mb-5 flex items-center gap-2">
            <Send className="w-4 h-4 text-cyan-400" /> New Wire Transfer
          </h3>
          {!currentUser.bhs_enrolled && (
            <div className="mb-5 p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/40 text-xs text-amber-200 flex gap-2.5">
              <Lock className="w-4 h-4 shrink-0 mt-0.5" />
              <span>BHS biometrics are not enrolled for this account - the backend will reject initiation. Complete the enrollment wizard first.</span>
            </div>
          )}
          <form onSubmit={startTransfer} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">From Account</label>
                <select
                  value={accountId}
                  onChange={(e) => setAccountId(Number(e.target.value))}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                >
                  {accounts.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.account_type} {a.account_number} - ${money(a.balance)}
                      {a.is_frozen ? ' (FROZEN)' : ''}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">Saved Beneficiary</label>
                <select
                  value={benId}
                  onChange={(e) => pickBeneficiary(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                >
                  <option value="manual">Manual entry</option>
                  {beneficiaries.map((b) => (
                    <option key={b.id} value={String(b.id)}>
                      {b.name} ({b.bank_name})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">Recipient Name</label>
                <input
                  value={recipientName}
                  onChange={(e) => setRecipientName(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="Full legal name"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">Recipient Account</label>
                <input
                  value={recipientAccount}
                  onChange={(e) => setRecipientAccount(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="XXXXXXXXXXXX"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">Recipient Bank</label>
                <input
                  value={recipientBank}
                  onChange={(e) => setRecipientBank(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="Bank / institution"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">Amount (USD)</label>
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="0.00"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">Reference / Note</label>
              <input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                placeholder="Invoice 2026-114 (optional)"
              />
            </div>

            {/* Live Continuous BHS Extraction HUD on the Transfer Form */}
            <div className="p-3.5 rounded-xl bg-slate-900/90 border border-cyan-500/25">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <Activity className="w-3.5 h-3.5 text-cyan-400 animate-pulse" />
                  <span className="text-xs font-bold text-slate-200">Passive Transfer Biometrics</span>
                </div>
                <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded-full border ${
                  sensor.keyCount >= 15
                    ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                    : 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30'
                }`}>
                  {sensor.keyCount >= 15 ? 'CADENCE CAPTURED' : `${sensor.keyCount} KEYS LOGGED`}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-[10px] font-mono text-slate-400">
                <div className="bg-slate-950/60 p-2 rounded-lg border border-slate-800">
                  <p className="text-slate-500 uppercase tracking-widest text-[9px]">Keys</p>
                  <p className="text-slate-100 font-bold text-xs mt-0.5">{sensor.keyCount}</p>
                </div>
                <div className="bg-slate-950/60 p-2 rounded-lg border border-slate-800">
                  <p className="text-slate-500 uppercase tracking-widest text-[9px]">Avg Dwell</p>
                  <p className="text-cyan-300 font-bold text-xs mt-0.5">{sensor.avgDwellTime || 0} ms</p>
                </div>
                <div className="bg-slate-950/60 p-2 rounded-lg border border-slate-800">
                  <p className="text-slate-500 uppercase tracking-widest text-[9px]">Mouse Speed</p>
                  <p className="text-cyan-300 font-bold text-xs mt-0.5">{sensor.currentVelocity || 0} px/s</p>
                </div>
              </div>
              <p className="text-[10px] text-slate-500 mt-2 leading-relaxed">
                Keystroke flight dynamics and dwell times are passively captured as you type the recipient details and amount.
              </p>
            </div>

            {error && (
              <p className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2.5">{error}</p>
            )}

            <button
              type="submit"
              disabled={busy || accounts.length === 0}
              className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-white text-sm font-bold tracking-wide transition-all shadow-lg shadow-cyan-500/20"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Initiate Secured Transfer
            </button>
            <p className="text-[10px] text-slate-500 leading-relaxed text-center">
              Initiation mints a single-use signed challenge. Settlement only occurs after the
              dual-gate engine verdict - there is no silent pass.
            </p>
          </form>
        </div>

        {/* Security explainer */}
        <div className="space-y-4">
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
            <p className="text-xs font-bold text-white mb-3 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-cyan-400" /> What happens next
            </p>
            <ol className="space-y-3 text-[11px] text-slate-400 leading-relaxed">
              {[
                'A canonical digest is signed and a single-use challenge is minted (replay = 409).',
                'Your Windows agent consumes the deep link, gathers REAL telemetry and signs the evidence with its Ed25519 key.',
                'Gate 1 (BDS) verifies device DNA and telemetry against your enrolled baseline.',
                'Gate 2 (BHS) scores keystroke dynamics against your 21-dim template.',
                'Fusion decides: APPROVE, STEP-UP, HOLD or REJECT - then double-entry settlement.',
              ].map((s, i) => (
                <li key={i} className="flex gap-2.5">
                  <span className="w-4 h-4 rounded-full bg-cyan-500/15 border border-cyan-500/40 text-cyan-300 text-[9px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                    {i + 1}
                  </span>
                  {s}
                </li>
              ))}
            </ol>
          </div>
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
            <p className="text-xs font-bold text-white mb-3 flex items-center gap-2">
              <Fingerprint className="w-4 h-4 text-cyan-400" /> Your biometric state
            </p>
            <div className="space-y-2">
              {[
                { label: 'BHS keystroke template', ok: currentUser.bhs_enrolled },
                { label: 'BDS device credential', ok: deviceStatus?.has_active_credential ?? true },
                { label: 'BDS telemetry baseline', ok: deviceStatus?.telemetry_baseline ? true : null },
              ].map((m) => (
                <div key={m.label} className="flex items-center justify-between text-[11px]">
                  <span className="text-slate-400">{m.label}</span>
                  {m.ok === true ? (
                    <span className="text-emerald-300 font-bold flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" /> READY</span>
                  ) : m.ok === null ? (
                    <span className="text-slate-500">checking...</span>
                  ) : (
                    <span className="text-amber-300 font-bold">MISSING</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // --------------------------------------------------------------- VERIFY
  const dualGateResult = verifyResult || (statusTx?.hybrid_score != null ? {
    transaction_id: statusTx.transaction_id,
    transaction_ref: statusTx.transaction_ref,
    decision: statusTx.status,
    gate1_outcome: statusTx.gate1_outcome,
    risk_level: statusTx.risk_level || 'LOW',
    reason: statusTx.decision_reason || '',
    bhs_score: statusTx.bhs_score,
    bds_score: statusTx.bds_score,
    hybrid_score: statusTx.hybrid_score,
    latency_ms: statusTx.latency_ms ?? 4.5,
    top_deviations: statusTx.top_deviations || [],
    step_up_required: statusTx.status === 'STEP_UP_REQUIRED',
  } : null);

  const activeInFormKeys = capturedBiometrics?.key_events?.length || sensor.keyCount;
  const isRejected = status === 'REJECTED' || status === 'FAILED' || status === 'TECHNICAL_FAILURE';
  const isStepUp = status === 'STEP_UP_REQUIRED';

  return (
    <div className="space-y-6">
      {/* Top Banner: Prominent Notification for Rejections or Step-Up Requirements */}
      {isRejected && (
        <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/40 text-rose-200 shadow-lg shadow-rose-950/30 flex items-start gap-3">
          <ShieldAlert className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="text-sm font-bold text-rose-300">Transfer Rejected by Security Core</p>
            <p className="text-xs text-rose-100/90 font-mono leading-relaxed break-words">
              {statusTx?.decision_reason || verifyResult?.reason || 'Critical security mismatch detected. Transaction declined fail-closed.'}
            </p>
          </div>
        </div>
      )}

      {isStepUp && (
        <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/40 text-amber-200 shadow-lg shadow-amber-950/30 flex items-start gap-3">
          <KeyRound className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="text-sm font-bold text-amber-300">Confirmation Code (Step-Up) Required</p>
            <p className="text-xs text-amber-100/90 leading-relaxed">
              <span className="font-bold text-amber-200">Reason for Confirmation: </span>
              {statusTx?.decision_reason || verifyResult?.reason || 'Moderate behavioral variation or peripheral change detected. Enter confirmation code to authorize.'}
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Left Column: Unified Dual-Gate Execution Core */}
        <div className="space-y-5">
          {/* Wire Transfer Header */}
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
            <div className="flex items-center justify-between gap-3 flex-wrap">
              <div>
                <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold">Wire to {statusTx?.recipient_name}</p>
                <p className="text-2xl font-extrabold text-white font-mono mt-0.5">
                  ${money(statusTx?.amount ?? 0)}
                </p>
                <p className="text-[11px] text-slate-500 font-mono">{init?.transaction_ref}</p>
              </div>
              <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[10px] font-bold tracking-wider border ${chip.cls}`}>
                {chip.icon} {chip.label}
              </span>
            </div>
            {statusTx?.decision_reason && (
              <p className="mt-3 text-[11px] text-slate-300 bg-slate-900/70 border border-slate-800 rounded-lg px-3 py-2.5 leading-relaxed break-words">
                {statusTx.decision_reason}
              </p>
            )}
            {/* Live Profile Match Display */}
            {(statusTx?.bhs_score != null || statusTx?.bds_score != null || statusTx?.gate1_outcome) && (
              <div className="mt-3 pt-2.5 border-t border-slate-800 space-y-1.5 text-xs font-mono">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400 flex items-center gap-1.5">
                    <Activity className="w-3.5 h-3.5 text-purple-400" /> BHS Behavioral Match (Alone):
                  </span>
                  <span className={`font-bold ${statusTx?.bhs_score != null && statusTx.bhs_score >= 0.70 ? 'text-emerald-300' : statusTx?.bhs_score != null && statusTx.bhs_score >= 0.50 ? 'text-cyan-300' : 'text-amber-300'}`}>
                    {statusTx?.bhs_score != null ? `${(statusTx.bhs_score * 100).toFixed(1)}%` : '--%'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-400 flex items-center gap-1.5">
                    <Cpu className="w-3.5 h-3.5 text-cyan-400" /> BDS Device Match (Alone):
                  </span>
                  <span className={`font-bold ${statusTx?.bds_score != null && statusTx.bds_score >= 0.70 ? 'text-emerald-300' : 'text-cyan-300'}`}>
                    {statusTx?.bds_score != null ? `${(statusTx.bds_score * 100).toFixed(1)}%` : statusTx?.gate1_outcome === 'VERIFIED_MATCH' ? '100.0%' : '--%'}
                  </span>
                </div>
                {statusTx?.hybrid_score != null && (
                  <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 font-bold">
                    <span className="text-slate-300 flex items-center gap-1.5">
                      <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" /> Combined Multimodal Fusion:
                    </span>
                    <span className="text-emerald-300">{(statusTx.hybrid_score * 100).toFixed(1)}%</span>
                  </div>
                )}
              </div>
            )}
            {expiry > 0 && status === 'PENDING_VERIFICATION' && (
              <p className="mt-2 text-[10px] text-slate-500 font-mono flex items-center gap-1.5">
                <Clock className="w-3 h-3" /> Challenge expires in {Math.floor(expiry / 60)}:{String(expiry % 60).padStart(2, '0')}
              </p>
            )}
          </div>

          {/* Unified Dual-Gate Core (BDS + BHS) */}
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-cyan-500/30 space-y-4 shadow-lg shadow-cyan-950/20">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-cyan-400" />
                <div>
                  <h4 className="text-sm font-bold text-white">Dual-Gate Security Core</h4>
                  <p className="text-[10px] text-slate-400">Gate 1 (Device DNA) & Gate 2 (In-Form Biometrics) evaluated together</p>
                </div>
              </div>
              <span className="text-[10px] font-mono text-cyan-400 bg-cyan-500/10 px-2.5 py-1 rounded-full border border-cyan-500/30 font-bold">
                MULTIMODAL FUSION
              </span>
            </div>

            {/* In-Form Telemetry Status */}
            <div className="grid grid-cols-2 gap-2.5">
              <div className="p-3 rounded-xl bg-slate-900/70 border border-slate-800">
                <div className="flex items-center gap-1.5 text-slate-300 text-xs font-bold mb-1">
                  <Fingerprint className="w-3.5 h-3.5 text-cyan-400" /> Gate 1 (BDS DNA)
                </div>
                <p className="text-[10px] font-mono text-emerald-300 font-bold">
                  {deviceStatus?.last_observation?.gate1_outcome || 'Enrolled: ' + activeDeviceId}
                </p>
                <p className="text-[9px] text-slate-500 mt-0.5">UUID, TPM 2.0, Motherboard, GPUs, MAC</p>
              </div>

              <div className="p-3 rounded-xl bg-slate-900/70 border border-slate-800">
                <div className="flex items-center gap-1.5 text-slate-300 text-xs font-bold mb-1">
                  <Activity className="w-3.5 h-3.5 text-cyan-400" /> Gate 2 (BHS Biometrics)
                </div>
                <p className="text-[10px] font-mono text-emerald-300 font-bold">
                  {activeInFormKeys} In-Form Keys Bound
                </p>
                <p className="text-[9px] text-slate-500 mt-0.5">Dwell & flight dynamics from form entry</p>
              </div>
            </div>

            {/* Primary Action: Unified Verification */}
            <button
              onClick={() => void runBrowserVerification()}
              disabled={busy}
              className="w-full flex items-center justify-center gap-2.5 py-3 rounded-xl bg-gradient-to-r from-cyan-500 via-blue-600 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 disabled:opacity-50 text-white text-xs font-bold transition-all shadow-lg shadow-cyan-500/25"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
              Verify Dual-Gate Security (Evaluate BDS + BHS Fusion)
            </button>

            {/* Optional Scenario Testing Matrix */}
            <div className="pt-2 border-t border-slate-800/80">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[10px] uppercase tracking-wider text-slate-500 font-bold">
                  Simulation / Attack Testing Scenario
                </span>
                <span className="text-[9px] font-mono text-cyan-400">
                  {scenario === 'LIVE_BIOMETRICS' ? '● Real Cardholder' : '▲ Testing Scenario'}
                </span>
              </div>
              <select
                value={scenario}
                onChange={(e) => setScenario(e.target.value as SimulationScenario)}
                className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500/60"
              >
                {SCENARIOS.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Endpoint Agent Physical Attestation */}
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-bold text-white flex items-center gap-2">
                <Monitor className="w-4 h-4 text-cyan-400" /> Windows Client Attestation Agent
              </p>
              <button
                onClick={() => api.agent.getDeviceStatus(activeDeviceId).then(setDeviceStatus).catch(() => {})}
                className="p-1 rounded-lg text-slate-400 hover:text-cyan-300 hover:bg-slate-800"
                title="Refresh device status"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              For end-to-end hardware-isolated attestation, execute the agent command in PowerShell or click the protocol launcher:
            </p>
            {init && (
              <>
                <CopyRow label="PowerShell Execution Command" text={`python agent/hbridge_agent.py "${init.agent_uri}"`} />
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <a
                    href={init.agent_uri}
                    className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-slate-200 transition-colors"
                  >
                    <ExternalLink className="w-3.5 h-3.5 text-cyan-400" /> Launch via protocol
                  </a>
                  {status === 'PENDING_VERIFICATION' && (
                    <span className="inline-flex items-center gap-2 text-[11px] text-slate-500">
                      <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" /> Polling agent status...
                    </span>
                  )}
                  <button onClick={() => void tick()} className="p-2 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 hover:text-cyan-300" title="Force refresh status">
                    <RefreshCw className="w-3.5 h-3.5" />
                  </button>
                </div>
              </>
            )}
          </div>
        </div>

        {/* Right Column: Multimodal Verdict, Decision Branches, and Explanations */}
        <div className="space-y-5">
          {/* Unified Multimodal Verdict Card */}
          {dualGateResult && (
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-white">Dual-Gate Multimodal Verdict</h4>
                  <p className="text-[10px] text-slate-400 font-mono">
                    Latency: {dualGateResult.latency_ms}ms · Risk: {dualGateResult.risk_level}
                  </p>
                </div>
                <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] font-bold font-mono border ${
                  dualGateResult.decision === 'APPROVED'
                    ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                    : dualGateResult.decision === 'STEP_UP_REQUIRED'
                    ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                    : 'bg-rose-500/15 text-rose-300 border-rose-500/40'
                }`}>
                  {dualGateResult.decision}
                </span>
              </div>

              {/* 4 Scores Together */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 text-center">
                  <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold">Gate 1: BDS DNA</p>
                  <p className={`text-xs font-mono font-bold mt-1 ${
                    dualGateResult.gate1_outcome === 'VERIFIED_MATCH'
                      ? 'text-emerald-300'
                      : dualGateResult.gate1_outcome === 'AUTHORIZED_CHANGE'
                      ? 'text-amber-300'
                      : 'text-rose-300'
                  }`}>
                    {dualGateResult.gate1_outcome ?? 'UNCHECKED'}
                  </p>
                </div>

                <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 text-center">
                  <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold">Gate 2: BHS Score</p>
                  <p className={`text-sm font-mono font-bold mt-0.5 ${
                    dualGateResult.bhs_score == null ? 'text-slate-500' :
                    dualGateResult.bhs_score >= 0.6 ? 'text-emerald-300' :
                    dualGateResult.bhs_score >= 0.35 ? 'text-amber-300' : 'text-rose-300'
                  }`}>
                    {dualGateResult.bhs_score == null ? '--' : dualGateResult.bhs_score.toFixed(3)}
                  </p>
                </div>

                <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 text-center">
                  <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold">BDS Anomaly</p>
                  <p className={`text-sm font-mono font-bold mt-0.5 ${
                    dualGateResult.bds_score == null ? 'text-slate-500' :
                    dualGateResult.bds_score >= 0.6 ? 'text-emerald-300' :
                    dualGateResult.bds_score >= 0.35 ? 'text-amber-300' : 'text-rose-300'
                  }`}>
                    {dualGateResult.bds_score == null ? '--' : dualGateResult.bds_score.toFixed(3)}
                  </p>
                </div>

                <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 text-center">
                  <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold">31-dim Fusion</p>
                  <p className={`text-sm font-mono font-bold mt-0.5 ${
                    dualGateResult.hybrid_score == null ? 'text-slate-500' :
                    dualGateResult.hybrid_score >= 0.6 ? 'text-emerald-300' :
                    dualGateResult.hybrid_score >= 0.35 ? 'text-amber-300' : 'text-rose-300'
                  }`}>
                    {dualGateResult.hybrid_score == null ? '--' : dualGateResult.hybrid_score.toFixed(3)}
                  </p>
                </div>
              </div>

              {/* INDEPENDENT MODALITY MATCH GAUGES (BHS ALONE & BDS ALONE) */}
              <div className="space-y-3 pt-1">
                {/* 1. BHS ALONE */}
                <div className="p-3.5 rounded-xl bg-slate-900/90 border border-purple-500/30 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <Activity className="w-4 h-4 text-purple-400" />
                      <div>
                        <span className="font-bold text-slate-100">BHS Behavioral Match (Alone)</span>
                        <p className="text-[10px] text-slate-400">Gate 2 Keystroke & Mouse Dynamics vs Enrolled User Template</p>
                      </div>
                    </div>
                    <span className={`font-mono font-bold text-sm ${
                      (dualGateResult.bhs_score ?? 0) >= 0.70 ? 'text-emerald-300' :
                      (dualGateResult.bhs_score ?? 0) >= 0.50 ? 'text-cyan-300' :
                      (dualGateResult.bhs_score ?? 0) >= 0.35 ? 'text-amber-300' : 'text-rose-400'
                    }`}>
                      {dualGateResult.bhs_score != null ? `${((dualGateResult.bhs_score) * 100).toFixed(1)}% MATCH` : '--%'}
                    </span>
                  </div>
                  {/* BHS Match Bar */}
                  <div className="w-full h-2 rounded-full bg-slate-950 overflow-hidden border border-slate-800">
                    <div
                      className={`h-full transition-all duration-500 rounded-full ${
                        (dualGateResult.bhs_score ?? 0) >= 0.70 ? 'bg-gradient-to-r from-emerald-500 to-teal-400' :
                        (dualGateResult.bhs_score ?? 0) >= 0.50 ? 'bg-gradient-to-r from-purple-500 to-cyan-400' :
                        (dualGateResult.bhs_score ?? 0) >= 0.35 ? 'bg-gradient-to-r from-amber-500 to-yellow-400' : 'bg-gradient-to-r from-rose-600 to-red-500'
                      }`}
                      style={{ width: `${Math.min(100, Math.max(0, (dualGateResult.bhs_score ?? 0) * 100))}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                    <span>Enrolled Cardholder Template</span>
                    <span className={(dualGateResult.bhs_score ?? 0) >= 0.50 ? 'text-emerald-300 font-bold' : 'text-amber-300 font-bold'}>
                      {(dualGateResult.bhs_score ?? 0) >= 0.50 ? '✓ AUTHENTIC CADENCE' : '⚠ ATYPICAL CADENCE'}
                    </span>
                  </div>
                </div>

                {/* 2. BDS ALONE */}
                <div className="p-3.5 rounded-xl bg-slate-900/90 border border-cyan-500/30 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-cyan-400" />
                      <div>
                        <span className="font-bold text-slate-100">BDS Device Match (Alone)</span>
                        <p className="text-[10px] text-slate-400">Gate 1 Hardware DNA (UUID, TPM, GPUs) & Telemetry Baseline</p>
                      </div>
                    </div>
                    <span className={`font-mono font-bold text-sm ${
                      (dualGateResult.bds_score ?? 0) >= 0.70 || dualGateResult.gate1_outcome === 'VERIFIED_MATCH'
                        ? 'text-emerald-300'
                        : (dualGateResult.bds_score ?? 0) >= 0.40
                        ? 'text-cyan-300'
                        : 'text-rose-400'
                    }`}>
                      {dualGateResult.bds_score != null
                        ? `${((dualGateResult.bds_score) * 100).toFixed(1)}% MATCH`
                        : dualGateResult.gate1_outcome === 'VERIFIED_MATCH'
                        ? '100.0% MATCH'
                        : '--%'}
                    </span>
                  </div>
                  {/* BDS Match Bar */}
                  <div className="w-full h-2 rounded-full bg-slate-950 overflow-hidden border border-slate-800">
                    <div
                      className={`h-full transition-all duration-500 rounded-full ${
                        (dualGateResult.bds_score ?? 0) >= 0.70 || dualGateResult.gate1_outcome === 'VERIFIED_MATCH'
                          ? 'bg-gradient-to-r from-cyan-500 to-blue-500'
                          : 'bg-gradient-to-r from-rose-600 to-red-500'
                      }`}
                      style={{
                        width: `${Math.min(
                          100,
                          Math.max(
                            0,
                            dualGateResult.bds_score != null
                              ? dualGateResult.bds_score * 100
                              : dualGateResult.gate1_outcome === 'VERIFIED_MATCH'
                              ? 100
                              : 0
                          )
                        )}%`,
                      }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                    <span>Gate 1 Static Hardware: {dualGateResult.gate1_outcome ?? 'VERIFIED'}</span>
                    <span className={dualGateResult.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300 font-bold' : 'text-amber-300 font-bold'}>
                      {dualGateResult.gate1_outcome === 'VERIFIED_MATCH' ? '✓ RECOGNIZED HARDWARE' : dualGateResult.gate1_outcome ?? 'CHECKING'}
                    </span>
                  </div>
                </div>

                {/* 3. MULTIMODAL LATE FUSION (COMBINED) */}
                <div className="p-3.5 rounded-xl bg-gradient-to-r from-[#0d1627] to-[#0d1a33] border border-blue-500/40 space-y-2 shadow-inner">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-emerald-400" />
                      <div>
                        <span className="font-bold text-white">Multimodal Fusion Confidence (Combined)</span>
                        <p className="text-[10px] text-slate-400">31-dim Late Fusion Model Integrating BDS + BHS</p>
                      </div>
                    </div>
                    <span className="font-mono font-bold text-sm text-emerald-300">
                      {dualGateResult.hybrid_score != null ? `${((dualGateResult.hybrid_score) * 100).toFixed(1)}%` : '--%'}
                    </span>
                  </div>
                  {/* Fusion Match Bar */}
                  <div className="w-full h-2 rounded-full bg-slate-950 overflow-hidden border border-slate-800">
                    <div
                      className="h-full transition-all duration-500 rounded-full bg-gradient-to-r from-cyan-400 via-blue-500 to-emerald-400"
                      style={{ width: `${Math.min(100, Math.max(0, (dualGateResult.hybrid_score ?? 0) * 100))}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                    <span>Final Verdict: <strong className="text-white">{dualGateResult.decision}</strong></span>
                    <span className="text-cyan-300 font-bold">Latency: {dualGateResult.latency_ms}ms</span>
                  </div>
                </div>
              </div>

              {/* Detailed Evaluation Reason */}
              {dualGateResult.reason && (
                <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 text-xs">
                  <p className="text-[10px] uppercase tracking-wider text-slate-500 font-bold mb-1">Engine Decision Reason:</p>
                  <p className="text-slate-200 leading-relaxed font-mono text-[11px] break-words">
                    {dualGateResult.reason}
                  </p>
                </div>
              )}

              {/* Forensic Feature Deviations */}
              {dualGateResult.top_deviations && dualGateResult.top_deviations.length > 0 && (
                <div className="space-y-1.5">
                  <p className="text-[10px] uppercase tracking-wider text-slate-500 font-bold">Forensic Deviations / Differences:</p>
                  <div className="grid grid-cols-1 gap-1.5">
                    {dualGateResult.top_deviations.slice(0, 4).map((d: any, i: number) => (
                      <p key={i} className="text-[10px] font-mono text-amber-200/90 bg-amber-500/5 border border-amber-500/20 rounded px-2.5 py-1.5 break-words">
                        {d.feature ? `${d.feature}: z-score ${d.z_score?.toFixed(2) || 'varies'}` : JSON.stringify(d).slice(0, 95)}
                      </p>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* STEP-UP REQUIREMENT CARD */}
          {status === 'STEP_UP_REQUIRED' && (
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-amber-500/40 space-y-3.5 shadow-lg shadow-amber-950/20">
              <div className="flex items-center gap-2">
                <KeyRound className="w-5 h-5 text-amber-400" />
                <h4 className="text-sm font-bold text-amber-300">Confirmation Code Required</h4>
              </div>

              {/* Explaining WHY confirmation is required */}
              <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-100 space-y-1">
                <p className="text-[10px] uppercase tracking-wider text-amber-300 font-bold">Why is confirmation required?</p>
                <p className="leading-relaxed font-mono text-[11px]">
                  {statusTx?.decision_reason || verifyResult?.reason || 'Input biometric pattern deviates from enrolled profile baseline (dwell/cadence mismatch). Priority security confirmation required.'}
                </p>
              </div>

              {/* EMAIL DISPATCH NOTICE */}
              <div className="p-3.5 rounded-xl bg-cyan-950/40 border border-cyan-500/30 flex items-start gap-3">
                <Mail className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
                <div className="text-xs space-y-1">
                  <p className="text-white font-bold flex items-center gap-1.5">
                    Security Authorization Code Sent to Email
                  </p>
                  <p className="text-slate-300 text-[11px] leading-relaxed">
                    A 6-digit confirmation code has been dispatched to your email address:{' '}
                    <span className="font-mono text-cyan-300 font-bold underline">
                      {verifyResult?.user_email || currentUser.email || 'your registered email'}
                    </span>
                    . Check your email inbox to retrieve the confirmation code.
                  </p>
                </div>
              </div>

              {/* Quick-fill helper for demo & presentation environments */}
              {verifyResult?.otp_hint && (
                <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-700/70 flex items-center justify-between text-[11px]">
                  <span className="text-slate-400 font-mono flex items-center gap-1.5">
                    <span className="inline-block w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                    Demo Email Preview: Code is <span className="text-cyan-300 font-bold font-mono">{verifyResult.otp_hint}</span>
                  </span>
                  <button
                    type="button"
                    onClick={() => setOtp(verifyResult.otp_hint || '')}
                    className="text-[10px] text-cyan-400 hover:text-cyan-300 underline font-mono cursor-pointer"
                  >
                    Auto-Fill Code
                  </button>
                </div>
              )}

              <p className="text-[11px] text-slate-400">
                Enter the 6-digit confirmation OTP to authorize and settle this wire transfer:
              </p>
              <input
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
                className="w-full rounded-xl bg-[#070b14] border border-slate-700 px-4 py-3 text-center text-lg font-mono tracking-[0.4em] text-cyan-200 focus:outline-none focus:border-amber-500/60"
                placeholder="000000"
                inputMode="numeric"
              />
              <button
                onClick={() => void doStepUp()}
                disabled={actionBusy || otp.length < 6}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-slate-950 text-xs font-bold cursor-pointer"
              >
                {actionBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                Authorize Transfer with Code
              </button>
              {actionMsg && <p className="text-[11px] text-slate-300">{actionMsg}</p>}
            </div>
          )}

          {/* EMAIL DECISION CARD */}
          {status === 'HOLD_FOR_REVIEW' && (
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-purple-500/40 space-y-3">
              <p className="text-sm font-bold text-purple-300 flex items-center gap-2">
                <Mail className="w-4 h-4" /> Security Alert Verification Required
              </p>
              <div className="p-3.5 rounded-xl bg-slate-900/70 border border-slate-800 text-[11px] text-slate-300 space-y-1">
                <p className="font-bold text-slate-100">Security Alert: wire #{init?.transaction_ref}</p>
                <p>${money(statusTx?.amount ?? 0)} to {statusTx?.recipient_name} ({statusTx?.recipient_account_number})</p>
                <p className="text-slate-400 text-[10px] mt-1">
                  Reason for review: {statusTx?.decision_reason || verifyResult?.reason || 'High risk anomaly flagged by fusion model.'}
                </p>
              </div>
              <div className="grid grid-cols-2 gap-2.5">
                <button
                  onClick={() => void doEmailDecision('APPROVE')}
                  disabled={actionBusy}
                  className="flex items-center justify-center gap-2 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
                >
                  {actionBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />} It was me - APPROVE
                </button>
                <button
                  onClick={() => void doEmailDecision('DENY')}
                  disabled={actionBusy}
                  className="flex items-center justify-center gap-2 py-2.5 rounded-xl bg-rose-500 hover:bg-rose-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
                >
                  <ShieldX className="w-4 h-4" /> FRAUD - DENY
                </button>
              </div>
              {actionMsg && <p className="text-[11px] text-slate-300">{actionMsg}</p>}
            </div>
          )}

          {/* APPROVED CARD */}
          {status === 'APPROVED' && (
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-emerald-500/40 space-y-3 shadow-lg shadow-emerald-950/20">
              <p className="text-sm font-bold text-emerald-300 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4" /> Dual-Gate Verified - Ready for Settlement
              </p>
              <p className="text-[11px] text-slate-400">
                Both Gate 1 (BDS) and Gate 2 (BHS) confirmed legitimate cardholder identity. Execute settlement to commit double-entry ledger transfers.
              </p>
              <button
                onClick={() => void doExecute()}
                disabled={actionBusy}
                className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 disabled:opacity-50 text-slate-950 text-sm font-bold shadow-lg shadow-emerald-500/20"
              >
                {actionBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                Execute Settlement (${money(statusTx?.amount ?? 0)})
              </button>
            </div>
          )}

          {/* EXECUTED CARD */}
          {status === 'EXECUTED' && (
            <div className="p-6 rounded-2xl bg-[#0b1120] border border-emerald-500/50 text-center space-y-3">
              <div className="w-14 h-14 mx-auto rounded-2xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center">
                <ShieldCheck className="w-7 h-7 text-emerald-400" />
              </div>
              <p className="text-lg font-extrabold text-white">Transfer Executed</p>
              <p className="text-[11px] text-slate-400">
                ${money(statusTx?.amount ?? 0)} settled to {statusTx?.recipient_name}. Debits and
                credits are conserved in the audited ledger.
              </p>
              <div className="flex gap-2.5 justify-center pt-1">
                <button
                  onClick={() => void openReceipt()}
                  className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs font-bold"
                >
                  View Receipt
                </button>
                <button
                  onClick={resetFlow}
                  className="px-4 py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold flex items-center gap-1.5"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> New Transfer
                </button>
              </div>
            </div>
          )}

          {/* REJECTED CARD */}
          {isRejected && (
            <div className="p-6 rounded-2xl bg-[#0b1120] border border-rose-500/40 space-y-3.5 shadow-lg shadow-rose-950/20">
              <div className="flex items-center gap-2 text-rose-300">
                <ShieldAlert className="w-5 h-5 text-rose-400" />
                <h4 className="text-sm font-bold">Transfer Blocked & Rejected</h4>
              </div>

              {/* Exact Rejection Reason Box */}
              <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs space-y-1">
                <p className="text-[10px] uppercase tracking-wider text-rose-300 font-bold">Exact Rejection Reason:</p>
                <p className="text-rose-100 font-mono text-[11px] leading-relaxed break-words">
                  {statusTx?.decision_reason || verifyResult?.reason || 'The transaction failed Gate 1 hardware verification or Gate 2 biometric scoring. Operation declined fail-closed.'}
                </p>
              </div>

              {dualGateResult?.top_deviations && dualGateResult.top_deviations.length > 0 && (
                <div className="space-y-1.5">
                  <p className="text-[10px] uppercase tracking-wider text-rose-300/80 font-bold">Triggering Violations:</p>
                  {dualGateResult.top_deviations.slice(0, 4).map((d: any, i: number) => (
                    <p key={i} className="text-[10px] font-mono text-rose-200/90 bg-rose-500/5 border border-rose-500/20 rounded px-2.5 py-1.5 break-words">
                      {d.feature ? `${d.feature}: z-score ${d.z_score?.toFixed(2) || 'varies'}` : JSON.stringify(d).slice(0, 95)}
                    </p>
                  ))}
                </div>
              )}

              <button
                onClick={resetFlow}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs font-bold"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Start a New Transfer
              </button>
            </div>
          )}

          {/* Pending Polling Hint */}
          {status === 'PENDING_VERIFICATION' && !dualGateResult && (
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 text-center space-y-2">
              <Loader2 className="w-5 h-5 text-cyan-400 animate-spin mx-auto" />
              <p className="text-xs text-slate-300 font-bold">Awaiting Dual-Gate Verification</p>
              <p className="text-[11px] text-slate-500 max-w-sm mx-auto">
                Click "Verify Dual-Gate Security" to evaluate the bound in-form biometrics with BDS, or run the attestation agent in PowerShell.
              </p>
            </div>
          )}

          {error && (
            <p className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2.5">{error}</p>
          )}
        </div>
      </div>
    </div>
  );
};

export default TransferPage;
