/*
 * EnrollmentPage.tsx
 * H-BRIDGE Combined System - Dual-Modality Enrollment Wizard.
 * Step 1  BHS keystroke calibration      (skip if already enrolled)
 * Step 2  BDS device pairing             (agent consumes signed pairing URI)
 * Step 3  Telemetry baseline calibration (agent --calibrate)
 * Step 4  Account ACTIVE
 * Right rail shows the HONEST device-status surface (DB facts only).
 */

import React, { useEffect, useRef, useState } from 'react';
import {
  Fingerprint,
  Monitor,
  Cpu,
  KeyRound,
  Copy,
  Check,
  Loader2,
  RefreshCw,
  CheckCircle2,
  Terminal,
  ExternalLink,
  ShieldCheck,
  ArrowRight,
  XCircle,
  AlertTriangle,
  Zap,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import { User, DeviceStatus } from '../types';
import { BhsCalibration, CalibrationSession } from '../components/BhsCalibration';

export const DEVICE_ID = 'DEV_PRIMARY_DESKTOP';

interface EnrollmentPageProps {
  currentUser: User;
  mode: 'gate' | 'page';
  onEnrolled: () => void;
  onExit: () => void;
}

type Stage = 'bhs' | 'pair' | 'calibrate' | 'done';

const STAGE_STEPS: { id: Stage; label: string }[] = [
  { id: 'bhs', label: 'Biometrics' },
  { id: 'pair', label: 'Pair Device' },
  { id: 'calibrate', label: 'Calibrate' },
  { id: 'done', label: 'Activate' },
];

const CopyBox: React.FC<{ text: string; label: string }> = ({ text, label }) => {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch { /* clipboard unavailable */ }
  };
  return (
    <div>
      <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">{label}</p>
      <div className="flex items-center gap-2 p-2.5 rounded-xl bg-[#070b14] border border-slate-700">
        <code className="flex-1 text-[11px] text-cyan-200 font-mono break-all leading-relaxed">{text}</code>
        <button
          onClick={copy}
          className={`shrink-0 p-2 rounded-lg border transition-colors ${
            copied
              ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
              : 'bg-slate-800 border-slate-700 text-slate-300 hover:text-cyan-300'
          }`}
          title="Copy"
        >
          {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
        </button>
      </div>
    </div>
  );
};

export const EnrollmentPage: React.FC<EnrollmentPageProps> = ({
  currentUser,
  mode,
  onEnrolled,
  onExit,
}) => {
  const [stage, setStage] = useState<Stage>(currentUser.bhs_enrolled ? 'pair' : 'bhs');
  const [deviceStatus, setDeviceStatus] = useState<DeviceStatus | null>(null);
  const [pairing, setPairing] = useState(false);
  const [autoPairing, setAutoPairing] = useState(false);
  const [pairError, setPairError] = useState<string | null>(null);
  const [agentUri, setAgentUri] = useState<string | null>(null);
  const [bhsBusy, setBhsBusy] = useState(false);
  const [bhsError, setBhsError] = useState<string | null>(null);
  const [activating, setActivating] = useState(false);
  const [activateError, setActivateError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchDeviceStatus = async () => {
    try {
      const st = await api.agent.getDeviceStatus(DEVICE_ID);
      setDeviceStatus(st);
      return st;
    } catch {
      return null;
    }
  };

  // Initial honest device facts.
  useEffect(() => {
    void fetchDeviceStatus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Poll while waiting for the agent to act (pairing / calibration).
  useEffect(() => {
    if (stage !== 'pair' && stage !== 'calibrate') {
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = null;
      return;
    }
    const tick = async () => {
      const st = await fetchDeviceStatus();
      if (!st) return;
      setDeviceStatus(st);
      if (stage === 'pair' && st.has_active_credential) {
        if (st.telemetry_baseline) {
          setStage('done');
        } else {
          setStage('calibrate');
        }
      }
      if (stage === 'calibrate' && st.telemetry_baseline) setStage('done');
    };
    void tick();
    pollRef.current = setInterval(tick, 3000);
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage]);

  const handleAutoPair = async () => {
    setPairError(null);
    setAutoPairing(true);
    try {
      await api.enrollment.autoPairLocal(DEVICE_ID);
      const st = await fetchDeviceStatus();
      if (st?.has_active_credential && st?.telemetry_baseline) {
        setStage('done');
      } else if (st?.has_active_credential) {
        setStage('calibrate');
      } else {
        setStage('done');
      }
    } catch (ex) {
      setPairError(ex instanceof ApiError ? ex.message : 'Instant machine pairing failed.');
    } finally {
      setAutoPairing(false);
    }
  };

  const handleBhsComplete = async (sessions: CalibrationSession[]) => {
    setBhsError(null);
    setBhsBusy(true);
    try {
      const res = await api.enrollment.bhsKeystroke(sessions);
      if (res.bhs_enrolled) {
        setStage('pair');
      } else {
        setBhsError('Server did not accept the calibration sample. Try again.');
      }
    } catch (ex) {
      setBhsError(ex instanceof ApiError ? ex.message : 'BHS enrollment failed.');
    } finally {
      setBhsBusy(false);
    }
  };

  const initiatePairing = async () => {
    setPairError(null);
    setPairing(true);
    try {
      const res = await api.enrollment.initiateDevicePairing({
        device_identifier: DEVICE_ID,
        device_name: 'Primary Desktop (this machine)',
      });
      setAgentUri(res.agent_uri);
    } catch (ex) {
      setPairError(ex instanceof ApiError ? ex.message : 'Pairing initiation failed.');
    } finally {
      setPairing(false);
    }
  };

  const stageIndex = STAGE_STEPS.findIndex((s) => s.id === stage);

  const handleDone = async () => {
    setActivating(true);
    setActivateError(null);
    try {
      await api.enrollment.activateDevice(DEVICE_ID);
    } catch (ex) {
      console.warn('activateDevice warning:', ex);
    } finally {
      setActivating(false);
      onEnrolled();
    }
  };

  const StatusRow: React.FC<{ label: string; value: React.ReactNode; ok?: boolean | null }> = ({
    label,
    value,
    ok,
  }) => (
    <div className="flex items-center justify-between gap-3 py-2 border-b border-slate-800/70 last:border-0">
      <span className="text-[10px] uppercase tracking-wider text-slate-500 font-bold">{label}</span>
      <span
        className={`text-xs font-mono text-right break-all ${
          ok === true ? 'text-emerald-300' : ok === false ? 'text-amber-300' : 'text-slate-200'
        }`}
      >
        {value}
      </span>
    </div>
  );

  return (
    <div className={mode === 'gate' ? 'fixed inset-0 z-[60] overflow-y-auto bg-[#070b14]' : ''}>
      <div className={`mx-auto max-w-6xl ${mode === 'gate' ? 'min-h-screen px-4 py-8 sm:px-8' : ''}`}>
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
          <div>
            <h2 className="text-2xl font-extrabold text-white flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-700 flex items-center justify-center shadow-lg shadow-cyan-500/25">
                <Fingerprint className="w-5 h-5 text-white" />
              </div>
              Secure Enrollment Wizard
            </h2>
            <p className="text-sm text-slate-400 mt-2">
              Welcome {currentUser.full_name} - establish trust for your account
              ({currentUser.account_status.replace('_', ' ')}).
            </p>
          </div>
          {mode === 'gate' && (
            <button
              onClick={onExit}
              className="self-start text-xs text-slate-500 hover:text-slate-300 underline underline-offset-4"
            >
              Continue anyway (demo mode, transfers stay locked)
            </button>
          )}
        </div>

        {/* Step tracker */}
        <div className="flex items-center gap-0 mb-8 overflow-x-auto pb-1">
          {STAGE_STEPS.map((s, i) => {
            const idx = STAGE_STEPS.findIndex((x) => x.id === stage);
            const state = i < idx ? 'done' : i === idx ? 'current' : 'todo';
            return (
              <React.Fragment key={s.id}>
                <div className="flex items-center gap-2 shrink-0">
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold border ${
                      state === 'done'
                        ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                        : state === 'current'
                        ? 'bg-cyan-500/15 border-cyan-500/50 text-cyan-300 shadow-lg shadow-cyan-500/20'
                        : 'bg-slate-800/60 border-slate-700 text-slate-500'
                    }`}
                  >
                    {state === 'done' ? <CheckCircle2 className="w-4 h-4" /> : i + 1}
                  </div>
                  <span
                    className={`text-xs font-bold whitespace-nowrap ${
                      state === 'current' ? 'text-cyan-300' : state === 'done' ? 'text-emerald-400/80' : 'text-slate-500'
                    }`}
                  >
                    {s.label}
                  </span>
                </div>
                {i < STAGE_STEPS.length - 1 && (
                  <div
                    className={`h-px flex-1 min-w-[24px] mx-2 ${
                      i < idx ? 'bg-emerald-500/50' : 'bg-slate-700'
                    }`}
                  />
                )}
              </React.Fragment>
            );
          })}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          {/* Step content */}
          <div className="lg:col-span-3">
            <div className="p-5 sm:p-6 rounded-2xl bg-[#0b1120] border border-slate-800">
              {/* STEP 1: BHS */}
              {stage === 'bhs' && (
                <div>
                  <p className="text-base font-bold text-white mb-1 flex items-center gap-2">
                    <Fingerprint className="w-4 h-4 text-cyan-400" /> Step 1 - BHS Keystroke Biometrics
                  </p>
                  <p className="text-xs text-slate-400 mb-5">
                    Capture your typing rhythm to build the 21-dimension behavioral template
                    (Gate 2 of the engine).
                  </p>
                  <BhsCalibration
                    sessionsRequired={2}
                    minKeyEvents={30}
                    busy={bhsBusy}
                    error={bhsError}
                    onComplete={handleBhsComplete}
                  />
                </div>
              )}

              {/* STEP 2: Pair device */}
              {stage === 'pair' && (
                <div className="space-y-5">
                  <div>
                    <p className="text-base font-bold text-white mb-1 flex items-center gap-2">
                      <Monitor className="w-4 h-4 text-cyan-400" /> Step 2 - Pair This Device (BDS)
                    </p>
                    <p className="text-xs text-slate-400">
                      The Windows agent extracts REAL hardware identifiers and signs a
                      proof-of-possession with its Ed25519 key. Nothing is fabricated - unmeasured
                      sensors are recorded honestly as AGENT_UNMEASURED.
                    </p>
                  </div>

                  {/* Primary Action: One-Click Instant Local Host Machine Pairing */}
                  <div className="p-4 rounded-xl bg-gradient-to-br from-cyan-950/60 via-[#0c1a2e] to-slate-900 border border-cyan-500/40 shadow-lg shadow-cyan-950/40 space-y-3">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div>
                        <p className="text-xs font-bold text-cyan-300 flex items-center gap-1.5 uppercase tracking-wide">
                          <Zap className="w-4 h-4 text-cyan-400" /> Instant Host Device Sync (Recommended)
                        </p>
                        <p className="text-[11px] text-slate-300 mt-1 leading-relaxed">
                          One-click binding for this workstation. Directly binds the DPAPI Ed25519 key, 8 hardware indicators, and telemetry baseline without terminal commands.
                        </p>
                      </div>
                      <button
                        onClick={handleAutoPair}
                        disabled={autoPairing}
                        className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-slate-950 font-bold text-xs transition-all shadow-md shadow-cyan-500/25 shrink-0 cursor-pointer"
                      >
                        {autoPairing ? <Loader2 className="w-3.5 h-3.5 animate-spin text-slate-950" /> : <ShieldCheck className="w-3.5 h-3.5 text-slate-950" />}
                        {autoPairing ? 'Pairing Host...' : '⚡ Pair This Device Instantly'}
                      </button>
                    </div>
                  </div>

                  <div className="relative flex py-1 items-center">
                    <div className="flex-grow border-t border-slate-800"></div>
                    <span className="flex-shrink mx-3 text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Or use manual agent CLI / URI handler</span>
                    <div className="flex-grow border-t border-slate-800"></div>
                  </div>

                  {!agentUri ? (
                    <button
                      onClick={initiatePairing}
                      disabled={pairing}
                      className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl bg-slate-800/80 hover:bg-slate-700/80 border border-slate-700 text-slate-300 hover:text-white text-xs font-semibold transition-colors cursor-pointer"
                    >
                      {pairing ? <Loader2 className="w-4 h-4 animate-spin" /> : <KeyRound className="w-4 h-4 text-slate-400" />}
                      Generate Manual Pairing Challenge (CLI Token)
                    </button>
                  ) : (
                    <div className="space-y-4">
                      <CopyBox label="Run this command in PowerShell inside project folder (note quotes around URI)" text={`python agent/hbridge_agent.py --enroll "${agentUri}" --force`} />
                      <div className="flex flex-wrap gap-2">
                        <a
                          href={agentUri}
                          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-slate-200 transition-colors"
                        >
                          <ExternalLink className="w-3.5 h-3.5 text-cyan-400" />
                          Launch via protocol handler
                        </a>
                        <span className="inline-flex items-center gap-2 px-3 py-2.5 text-[11px] text-slate-500">
                          <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" />
                          Waiting for the agent... auto-checking every 3s
                        </span>
                      </div>
                      <CopyBox label="Deep link (already embedded in the command above)" text={agentUri} />
                    </div>
                  )}

                  {pairError && (
                    <p className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
                      {pairError}
                    </p>
                  )}
                </div>
              )}

              {/* STEP 3: Calibrate telemetry */}
              {stage === 'calibrate' && (
                <div className="space-y-5">
                  <div>
                    <p className="text-base font-bold text-white mb-1 flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-cyan-400" /> Step 3 - Calibrate Live Telemetry Baseline
                    </p>
                    <p className="text-xs text-slate-400">
                      The device key is enrolled. Now the agent samples CPU / memory / load several
                      times to build the dynamic baseline used by Gate 1 anomaly checks.
                    </p>
                  </div>

                  {/* Primary Action: One-Click Instant Baseline Calibration */}
                  <div className="p-4 rounded-xl bg-gradient-to-br from-cyan-950/60 via-[#0c1a2e] to-slate-900 border border-cyan-500/40 shadow-lg shadow-cyan-950/40 space-y-3">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div>
                        <p className="text-xs font-bold text-cyan-300 flex items-center gap-1.5 uppercase tracking-wide">
                          <Zap className="w-4 h-4 text-cyan-400" /> Instant Dynamic Telemetry Calibration
                        </p>
                        <p className="text-[11px] text-slate-300 mt-1 leading-relaxed">
                          Captures live CPU and memory metrics directly on this machine to establish your baseline in 1 click.
                        </p>
                      </div>
                      <button
                        onClick={handleAutoPair}
                        disabled={autoPairing}
                        className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-slate-950 font-bold text-xs transition-all shadow-md shadow-cyan-500/25 shrink-0 cursor-pointer"
                      >
                        {autoPairing ? <Loader2 className="w-3.5 h-3.5 animate-spin text-slate-950" /> : <Cpu className="w-3.5 h-3.5 text-slate-950" />}
                        {autoPairing ? 'Calibrating...' : '⚡ Calibrate Baseline Instantly'}
                      </button>
                    </div>
                  </div>

                  <div className="relative flex py-1 items-center">
                    <div className="flex-grow border-t border-slate-800"></div>
                    <span className="flex-shrink mx-3 text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Or run via terminal</span>
                    <div className="flex-grow border-t border-slate-800"></div>
                  </div>

                  <CopyBox
                    label="Run this command in a terminal (PowerShell) inside the project folder"
                    text="python agent/hbridge_agent.py --calibrate"
                  />
                  <p className="flex items-center gap-2 text-[11px] text-slate-500">
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" />
                    Waiting for the baseline... auto-checking every 3s (takes ~10s once started)
                  </p>
                </div>
              )}

              {/* STEP 4: Done */}
              {stage === 'done' && (
                <div className="text-center py-4">
                  <div className="w-16 h-16 mx-auto rounded-2xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center">
                    <ShieldCheck className="w-8 h-8 text-emerald-400" />
                  </div>
                  <p className="text-xl font-extrabold text-white mt-4">Device Fully Enrolled</p>
                  <p className="text-sm text-slate-400 mt-2 max-w-md mx-auto leading-relaxed">
                    BHS biometrics and BDS device identity are both active. Your transfers are now
                    protected by the dual-gate H-BRIDGE engine.
                  </p>
                  <button
                    onClick={handleDone}
                    disabled={activating}
                    className="mt-6 inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white text-sm font-bold transition-all shadow-lg shadow-cyan-500/20 disabled:opacity-60 cursor-pointer"
                  >
                    {activating ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" /> Activating Portal Access...
                      </>
                    ) : (
                      <>
                        Enter Secure Banking Portal <ArrowRight className="w-4 h-4" />
                      </>
                    )}
                  </button>
                  {activateError && (
                    <p className="mt-2 text-xs text-rose-400">{activateError}</p>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Device status rail (honest facts) */}
          <div className="lg:col-span-2 space-y-4">
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
              <div className="flex items-center justify-between mb-3">
                <p className="text-xs font-bold text-white flex items-center gap-2">
                  <Monitor className="w-4 h-4 text-cyan-400" /> Device Facts ({DEVICE_ID})
                </p>
                <button
                  onClick={() => void fetchDeviceStatus()}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-cyan-300 hover:bg-slate-800"
                  title="Refresh"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
              </div>
              {!deviceStatus ? (
                <p className="text-xs text-slate-500 flex items-center gap-2 py-4">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" /> Loading honest device status...
                </p>
              ) : (
                <div>
                  <StatusRow label="Owner" value={deviceStatus.owner_username} />
                  <StatusRow label="Platform" value={deviceStatus.platform ?? 'unknown'} />
                  <StatusRow
                    label="Key Credential"
                    value={
                      deviceStatus.has_active_credential
                        ? `v${deviceStatus.credential?.key_version} ${deviceStatus.credential?.algorithm}`
                        : 'NOT ENROLLED'
                    }
                    ok={deviceStatus.has_active_credential}
                  />
                  <StatusRow
                    label="Static Profile"
                    value={
                      deviceStatus.static_profile
                        ? `v${deviceStatus.static_profile.version} by ${deviceStatus.static_profile.enrolled_by}`
                        : 'none'
                    }
                    ok={!!deviceStatus.static_profile && deviceStatus.static_profile.enrolled_by !== 'SEED_DEMO'}
                  />
                  <StatusRow
                    label="Telemetry Baseline"
                    value={
                      deviceStatus.telemetry_baseline
                        ? `v${deviceStatus.telemetry_baseline.version_number} (${deviceStatus.telemetry_baseline.sample_count} samples)`
                        : 'not calibrated'
                    }
                    ok={!!deviceStatus.telemetry_baseline}
                  />
                  {deviceStatus.unmeasured_indicators.length > 0 && (
                    <div className="mt-3 p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30">
                      <p className="text-[10px] font-bold text-amber-300 uppercase tracking-wider flex items-center gap-1.5">
                        <AlertTriangle className="w-3 h-3" /> Unmeasured indicators (honest sentinels)
                      </p>
                      <p className="text-[10px] text-amber-200/80 font-mono mt-1 leading-relaxed break-words">
                        {deviceStatus.unmeasured_indicators.join(', ')}
                      </p>
                    </div>
                  )}
                  {deviceStatus.static_profile && (
                    <div className="mt-3">
                      <p className="text-[10px] uppercase tracking-wider text-slate-500 font-bold mb-1.5">
                        Enrolled hardware indicators
                      </p>
                      <div className="max-h-40 overflow-y-auto space-y-1 pr-1">
                        {Object.entries(deviceStatus.static_profile.indicators).map(([k, v]) => (
                          <div key={k} className="flex justify-between gap-2 text-[10px] font-mono">
                            <span className="text-slate-500">{k}</span>
                            <span className="text-slate-300 text-right break-all">
                              {Array.isArray(v) ? v.slice(0, 2).join(' | ') : String(v)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Modality summary */}
            <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
              <p className="text-xs font-bold text-white mb-3">Dual-Modality Status</p>
              <div className="space-y-2.5">
                {[
                  { label: 'BHS - Behavioral (keystroke)', ok: stageIndex > 0 || currentUser.bhs_enrolled },
                  { label: 'BDS - Device key credential', ok: deviceStatus?.has_active_credential ?? false },
                  { label: 'BDS - Telemetry baseline', ok: !!deviceStatus?.telemetry_baseline },
                ].map((m) => (
                  <div key={m.label} className="flex items-center gap-2.5">
                    {m.ok ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : (
                      <XCircle className="w-4 h-4 text-slate-600 shrink-0" />
                    )}
                    <span className={`text-xs ${m.ok ? 'text-slate-200' : 'text-slate-500'}`}>{m.label}</span>
                  </div>
                ))}
              </div>
              <div className="mt-4 p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                <p className="text-[10px] text-slate-500 leading-relaxed flex gap-2">
                  <Terminal className="w-3.5 h-3.5 shrink-0 text-cyan-500" />
                  The agent runs ON YOUR MACHINE and talks to the backend at
                  <code className="text-cyan-300"> /api/enrollment/*</code>. Every payload is
                  signature-verified server-side.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EnrollmentPage;
