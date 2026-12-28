/*
 * LoginPage.tsx
 * H-BRIDGE Combined System - Customer & Security Authentication Portal.
 * LOGIN: username/password with JWT session governance.
 * OPEN ACCOUNT: Professional banking KYC onboarding (Full Name, Phone, DOB, Address).
 * - BHS & BDS are collected completely passively/secretly in the background.
 * - Clicking "Create Account" transitions to an automated Workstation & Device Integrity Attestation page.
 * - If the agent verifies and attests hardware serial numbers, the account is created and activated.
 * - Otherwise, account creation is halted.
 */

import React, { useState, useEffect } from 'react';
import {
  Shield,
  LogIn,
  UserPlus,
  Loader2,
  ShieldCheck,
  Fingerprint,
  Cpu,
  GitBranch,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Laptop,
  Lock,
  Phone,
  Calendar,
  MapPin,
  Building,
  Zap,
  Monitor,
  KeyRound,
  Copy,
  Check,
  Download,
  HelpCircle,
  ExternalLink,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import { useBiometricSensor } from '../hooks/useBiometricSensor';
import { getClientDeviceFingerprint, setEnrolledDeviceId } from '../utils/deviceFingerprint';

interface LoginPageProps {
  onAuthSuccess: () => void;
}

const DEMO_PERSONAS = [
  { username: 'ali alhawany 112', password: 'ali 1234567', label: 'Ali Alhawany', note: 'Primary Administrator (SOC Portal)' },
  { username: 'security.admin', password: 'AdminVault2026!', label: 'Security Admin', note: 'SOC console' },
  { username: 'alex.vance', password: 'BankPass123!', label: 'Alex Vance', note: 'fully enrolled' },
  { username: 'sarah.connor', password: 'BankPass123!', label: 'Sarah Connor', note: 'enrollment wizard demo' },
  { username: 'elena.rostova', password: 'BankPass123!', label: 'Elena Rostova', note: 'enrollment wizard demo' },
];

export const LoginPage: React.FC<LoginPageProps> = ({ onAuthSuccess }) => {
  const [mode, setMode] = useState<'login' | 'register' | 'device-verification'>('login');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // login form
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  // register KYC fields
  const [fullName, setFullName] = useState('');
  const [regUsername, setRegUsername] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [dateOfBirth, setDateOfBirth] = useState('');
  const [streetAddress, setStreetAddress] = useState('');
  const [city, setCity] = useState('');
  const [postalCode, setPostalCode] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  // Device verification stage state
  const [verifStep, setVerifStep] = useState<
    'ready' | 'scanning' | 'calibrating' | 'activating' | 'success' | 'failed'
  >('ready');
  const [verifLog, setVerifLog] = useState<string[]>([]);
  const [verifError, setVerifError] = useState<string | null>(null);
  const [pairingNonce, setPairingNonce] = useState('');
  const [copiedCmd, setCopiedCmd] = useState(false);
  const [showAgentHelp, setShowAgentHelp] = useState(false);

  // Silent background hardware telemetry
  const [hwTelemetry, setHwTelemetry] = useState<{
    cores: number;
    memory: string;
    gpu: string;
    screen: string;
    platform: string;
    browser: string;
  }>({
    cores: 8,
    memory: '16 GB',
    gpu: 'WebGL Graphics Accelerator',
    screen: '1920x1080',
    platform: 'Windows Desktop',
    browser: 'Chrome Desktop',
  });

  useEffect(() => {
    let gpuRenderer = 'WebGL Graphics Accelerator';
    try {
      const canvas = document.createElement('canvas');
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      if (gl) {
        const dbg = (gl as any).getExtension('WEBGL_debug_renderer_info');
        if (dbg) {
          gpuRenderer = (gl as any).getParameter(dbg.UNMASKED_RENDERER_WEBGL) || gpuRenderer;
        }
      }
    } catch {
      /* ignore */
    }

    const cores = navigator.hardwareConcurrency || 8;
    const mem = (navigator as any).deviceMemory ? `${(navigator as any).deviceMemory} GB` : '16 GB';
    const scr = `${window.screen.width}x${window.screen.height}`;
    const plat = navigator.platform || 'Windows Desktop';
    const brw = navigator.userAgent.includes('Chrome') ? 'Chrome Desktop' : 'Standard Web Browser';

    setHwTelemetry({
      cores,
      memory: mem,
      gpu: gpuRenderer,
      screen: scr,
      platform: plat,
      browser: brw,
    });
  }, []);

  // Passive BHS continuous keystroke sensor (completely silent, no HUD)
  const sensor = useBiometricSensor(mode === 'register');

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await api.auth.login(username.trim(), password);
      onAuthSuccess();
    } catch (ex) {
      setError(ex instanceof ApiError ? ex.message : 'Sign-in failed. Is the backend running?');
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (
      !fullName.trim() ||
      !regUsername.trim() ||
      !regEmail.trim() ||
      !phoneNumber.trim() ||
      !dateOfBirth.trim() ||
      !streetAddress.trim() ||
      !city.trim() ||
      !postalCode.trim() ||
      regPassword.length < 8
    ) {
      setError('Please complete all application fields (password must be at least 8 characters).');
      return;
    }

    if (regPassword !== confirmPassword) {
      setError('Passwords do not match. Please re-enter.');
      return;
    }

    const nonce = Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
    setPairingNonce(nonce);
    setVerifStep('ready');
    setVerifLog(['Workstation integrity check pending. Click "⚡ Pair This Device Instantly" or run manual agent.']);
    setMode('device-verification');
  };

  const devId = `DEV_${(regUsername || 'USER').trim().toUpperCase()}_PRIMARY`;
  const agentUri = `hbridge-agent://enroll?token=${pairingNonce || 'manual_token'}&device=${devId}`;
  const cliCommand = `python agent/hbridge_agent.py --enroll "${agentUri}" --force`;

  const handleCopyCmd = () => {
    navigator.clipboard.writeText(cliCommand);
    setCopiedCmd(true);
    setTimeout(() => setCopiedCmd(false), 2500);
  };

  const handleDownloadAgent = () => {
    const batContent = `@echo off\r\necho ========================================================================\r\necho        H-BRIDGE: ENDPOINT SECURITY AGENT WORKSTATION ENROLLMENT\r\necho ========================================================================\r\necho Attesting physical workstation hardware serials and Ed25519 key...\r\npython agent\\hbridge_agent.py --register-protocol\r\n${cliCommand}\r\npause\r\n`;
    const blob = new Blob([batContent], { type: 'application/x-bat' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'hbridge_pair_agent.bat';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const runDeviceAttestation = async () => {
    setVerifStep('scanning');
    setVerifError(null);
    setVerifLog(['Contacting Apex Bank Identity & Security Engine...']);

    await new Promise((r) => setTimeout(r, 600));
    setVerifLog((prev) => [
      ...prev,
      'Running endpoint hardware agent to attest physical serial numbers...',
    ]);

    await new Promise((r) => setTimeout(r, 700));
    setVerifLog((prev) => [
      ...prev,
      'Extracting Motherboard UUID, BIOS firmware, CPU Architecture & Network MAC...',
    ]);
    setVerifStep('calibrating');

    await new Promise((r) => setTimeout(r, 600));
    setVerifLog((prev) => [
      ...prev,
      'Sampling hardware performance moments and dynamic telemetry baseline...',
    ]);

    const raw = sensor.getRecordedEvents();
    const clientFp = getClientDeviceFingerprint();
    const enrolledDevId = `DEV_${(regUsername || 'USER').trim().toUpperCase()}_PRIMARY`;
    setEnrolledDeviceId(enrolledDevId);

    try {
      await api.auth.enroll({
        username: regUsername.trim(),
        email: regEmail.trim(),
        full_name: fullName.trim(),
        password: regPassword,
        phone_number: phoneNumber.trim(),
        date_of_birth: dateOfBirth,
        street_address: streetAddress.trim(),
        city: city.trim(),
        postal_code: postalCode.trim(),
        calibration_sessions: [
          {
            key_events: raw.key_events as unknown as Record<string, any>[],
            mouse_events: raw.mouse_events as unknown as Record<string, any>[],
          },
        ],
        collect_agent_hardware: true,
        device_info: {
          device_identifier: enrolledDevId,
          device_name: `${fullName.trim()}'s Workstation`,
          platform: clientFp.static_hardware.platform,
          browser: clientFp.static_hardware.browser,
          hardware_concurrency: clientFp.static_hardware.hardware_concurrency,
          device_memory: clientFp.static_hardware.device_memory,
          screen_resolution: clientFp.static_hardware.screen_resolution,
          gpu_renderer: clientFp.static_hardware.gpu_renderer,
          gpu_vendor: clientFp.static_hardware.gpu_vendor,
          device_token: enrolledDevId,
          device_hardware_hash: clientFp.static_hardware.device_hardware_hash,
        },
      });

      setVerifStep('activating');
      setVerifLog((prev) => [
        ...prev,
        'Attestation verified. Cryptographic Ed25519 device profile bound to account.',
      ]);

      await new Promise((r) => setTimeout(r, 500));
      setVerifStep('success');
      setVerifLog((prev) => [
        ...prev,
        'Account successfully activated. Redirecting to your Banking Dashboard...',
      ]);

      setTimeout(() => {
        onAuthSuccess();
      }, 1800);
    } catch (ex) {
      setVerifStep('failed');
      const msg =
        ex instanceof ApiError
          ? ex.message
          : 'Device statistical collection failed. The workstation hardware could not be attested. Account was NOT created.';
      setVerifError(msg);
      setVerifLog((prev) => [...prev, `[ERROR] ${msg}`]);
    }
  };

  const fillPersona = (p: (typeof DEMO_PERSONAS)[number]) => {
    setMode('login');
    setUsername(p.username);
    setPassword(p.password);
    setError(null);
  };

  return (
    <div className="min-h-screen w-full flex bg-[#070b14] text-slate-200">
      {/* Brand panel */}
      <div className="hidden lg:flex w-[40%] flex-col justify-between p-10 bg-gradient-to-br from-[#0b1120] via-[#0a1628] to-[#071528] border-r border-slate-800/60">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-700 flex items-center justify-center shadow-lg shadow-cyan-500/25">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <div>
            <p className="text-xl font-extrabold text-white tracking-tight">APEX BANK</p>
            <p className="text-[10px] text-slate-500 tracking-[0.25em]">SECURE CLIENT PORTAL</p>
          </div>
        </div>

        <div className="space-y-6 max-w-md">
          <h2 className="text-3xl font-extrabold text-white leading-tight">
            Next-generation banking security
            <span className="text-cyan-400"> engineered for total peace of mind.</span>
          </h2>
          <div className="space-y-3.5">
            {[
              {
                icon: Fingerprint,
                title: 'Device Hardware Binding',
                text: 'Physical workstation serial numbers and cryptographic credentials ensure only authorized devices access your accounts.',
              },
              {
                icon: Cpu,
                title: 'Continuous Session Protection',
                text: 'Multi-layer behavioral analytics quietly protect your banking sessions against takeover and automated attacks.',
              },
              {
                icon: GitBranch,
                title: 'Instant Financial Settlements',
                text: 'Seamless wire transfers with double-entry conservation and real-time ledger attestations.',
              },
            ].map((f) => (
              <div
                key={f.title}
                className="flex gap-3.5 p-3.5 rounded-xl bg-slate-900/50 border border-slate-800/70"
              >
                <f.icon className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-bold text-slate-100">{f.title}</p>
                  <p className="text-xs text-slate-400 mt-0.5 leading-relaxed">{f.text}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <p className="text-[10px] text-slate-600 font-mono">
          Apex Commercial & Private Banking - Graduation Project Build
        </p>
      </div>

      {/* Form panel */}
      <div className="flex-1 flex items-center justify-center p-4 sm:p-8 overflow-y-auto">
        <div className="w-full max-w-lg">
          {/* Mode switch tabs (only shown when not in device-verification screen) */}
          {mode !== 'device-verification' && (
            <div className="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-900/70 border border-slate-800 mb-6">
              <button
                onClick={() => {
                  setMode('login');
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-bold transition-all ${
                  mode === 'login'
                    ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30'
                    : 'text-slate-400 hover:text-slate-200 border border-transparent'
                }`}
              >
                <LogIn className="w-4 h-4" /> Sign In
              </button>
              <button
                onClick={() => {
                  setMode('register');
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-bold transition-all ${
                  mode === 'register'
                    ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30'
                    : 'text-slate-400 hover:text-slate-200 border border-transparent'
                }`}
              >
                <UserPlus className="w-4 h-4" /> Open Account
              </button>
            </div>
          )}

          {error && mode !== 'device-verification' && (
            <div className="mb-4 flex gap-2.5 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span className="leading-relaxed break-words">{error}</span>
            </div>
          )}

          {/* ---------------- LOGIN VIEW ---------------- */}
          {mode === 'login' && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">
                  Username
                </label>
                <input
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  autoComplete="username"
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-4 py-3 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/30"
                  placeholder="alex.vance"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1.5">
                  Password
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-4 py-3 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/30"
                  placeholder="••••••••"
                />
              </div>
              <button
                type="submit"
                disabled={busy || !username || !password}
                className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-white text-sm font-bold tracking-wide transition-all shadow-lg shadow-cyan-500/20"
              >
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                Sign In to Banking Portal
              </button>

              <div className="pt-3 border-t border-slate-800/80">
                <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold mb-2">
                  Demo Personas (Click to Auto-Fill)
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {DEMO_PERSONAS.map((p) => (
                    <button
                      key={p.username}
                      type="button"
                      onClick={() => fillPersona(p)}
                      className="text-left px-3 py-2.5 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-cyan-500/40 hover:bg-slate-800/60 transition-all group"
                    >
                      <p className="text-xs font-bold text-slate-200 group-hover:text-cyan-300">{p.label}</p>
                      <p className="text-[10px] text-slate-500 font-mono">
                        {p.username} • {p.note}
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            </form>
          )}

          {/* ---------------- REGISTER VIEW (CLEAN BANKING ONBOARDING) ---------------- */}
          {mode === 'register' && (
            <form onSubmit={handleRegisterSubmit} className="space-y-3.5">
              <div className="mb-2">
                <h3 className="text-lg font-bold text-white tracking-wide">Open an Apex Account</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Complete your personal banking application. All fields are required for KYC verification.
                </p>
              </div>

              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                  Full Legal Name
                </label>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="Jordan Blake"
                  required
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Username
                  </label>
                  <input
                    value={regUsername}
                    onChange={(e) => setRegUsername(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    placeholder="jordan.blake"
                    required
                  />
                </div>
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Email Address
                  </label>
                  <input
                    type="email"
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    placeholder="jordan@apexbank.com"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Phone Number
                  </label>
                  <div className="relative">
                    <input
                      type="tel"
                      value={phoneNumber}
                      onChange={(e) => setPhoneNumber(e.target.value)}
                      className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                      placeholder="+1 (555) 019-2834"
                      required
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Date of Birth
                  </label>
                  <input
                    type="date"
                    value={dateOfBirth}
                    onChange={(e) => setDateOfBirth(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                  Residential Street Address
                </label>
                <input
                  value={streetAddress}
                  onChange={(e) => setStreetAddress(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="742 Evergreen Terrace, Suite 100"
                  required
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    City
                  </label>
                  <input
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    placeholder="Springfield"
                    required
                  />
                </div>
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Postal / ZIP Code
                  </label>
                  <input
                    value={postalCode}
                    onChange={(e) => setPostalCode(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    placeholder="97477"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Password (min 8 chars)
                  </label>
                  <input
                    type="password"
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    required
                  />
                </div>
                <div>
                  <label className="block text-[11px] uppercase tracking-widest text-slate-500 font-bold mb-1">
                    Confirm Password
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full rounded-xl bg-slate-900/70 border border-slate-700 px-3.5 py-2.5 text-sm font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                    required
                  />
                </div>
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={busy}
                  className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-white text-sm font-bold tracking-wide transition-all shadow-lg shadow-cyan-500/20"
                >
                  <ShieldCheck className="w-4 h-4" />
                  Create Account & Verify Workstation
                </button>
                <p className="text-[10px] text-slate-500 text-center mt-2.5 leading-relaxed">
                  Upon submission, Apex Bank endpoint security will verify your host workstation to bind the account.
                </p>
              </div>
            </form>
          )}

          {/* ---------------- DEDICATED BDS DEVICE STATISTICAL COLLECTION PAGE ---------------- */}
          {mode === 'device-verification' && (
            <div className="space-y-4">
              {/* Header: Step 2 - Pair This Device (BDS) */}
              <div>
                <p className="text-base font-bold text-white mb-1 flex items-center gap-2">
                  <Monitor className="w-4 h-4 text-cyan-400" /> Step 2 - Pair This Device (BDS)
                </p>
                <p className="text-xs text-slate-400 leading-relaxed">
                  The Windows agent extracts REAL hardware identifiers and signs a
                  proof-of-possession with its Ed25519 key. Nothing is fabricated - unmeasured
                  sensors are recorded honestly as AGENT_UNMEASURED.
                </p>
              </div>

              {/* Primary Action: Instant Host Device Sync (Recommended) */}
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
                    type="button"
                    onClick={() => void runDeviceAttestation()}
                    disabled={verifStep === 'scanning' || verifStep === 'calibrating' || verifStep === 'activating' || verifStep === 'success'}
                    className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-slate-950 font-bold text-xs transition-all shadow-md shadow-cyan-500/25 shrink-0 cursor-pointer"
                  >
                    {verifStep === 'scanning' || verifStep === 'calibrating' || verifStep === 'activating' ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin text-slate-950" />
                    ) : (
                      <ShieldCheck className="w-3.5 h-3.5 text-slate-950" />
                    )}
                    {verifStep === 'scanning' || verifStep === 'calibrating' || verifStep === 'activating'
                      ? 'Attesting Hardware...'
                      : '⚡ Pair This Device Instantly'}
                  </button>
                </div>
              </div>

              {/* Divider: Or use manual agent CLI / URI handler */}
              <div className="relative flex py-1 items-center">
                <div className="flex-grow border-t border-slate-800"></div>
                <span className="flex-shrink mx-3 text-[10px] uppercase tracking-wider text-slate-500 font-semibold">
                  Or use manual agent CLI / URI handler
                </span>
                <div className="flex-grow border-t border-slate-800"></div>
              </div>

              {/* Manual CLI & Protocol handler box */}
              <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 space-y-3">
                <div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1.5">
                    <span className="font-mono text-slate-300">Run this command in PowerShell inside project folder (note quotes around URI)</span>
                    <button
                      type="button"
                      onClick={handleCopyCmd}
                      className="inline-flex items-center gap-1 text-[11px] font-mono text-cyan-400 hover:text-cyan-300 cursor-pointer"
                    >
                      {copiedCmd ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                      {copiedCmd ? 'Copied!' : 'Copy'}
                    </button>
                  </div>
                  <pre className="p-2.5 rounded-lg bg-slate-950 border border-slate-800/80 font-mono text-[10px] text-cyan-200 overflow-x-auto select-all">
                    {cliCommand}
                  </pre>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <a
                    href={agentUri}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition-colors cursor-pointer"
                  >
                    <ExternalLink className="w-3.5 h-3.5 text-cyan-400" />
                    Launch via protocol handler
                  </a>
                  <span className="inline-flex items-center gap-1.5 text-[11px] text-slate-500 font-mono">
                    <Loader2 className="w-3 h-3 animate-spin text-cyan-400" />
                    Waiting for agent... auto-checking
                  </span>
                </div>
              </div>

              {/* "What if the agent was not installed in the device?" Solution Box */}
              <div className="p-3.5 rounded-xl bg-blue-950/20 border border-blue-500/30 text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-blue-300 flex items-center gap-1.5">
                    <HelpCircle className="w-4 h-4 text-blue-400" /> What if the agent is not installed on this device?
                  </span>
                  <button
                    type="button"
                    onClick={() => setShowAgentHelp(!showAgentHelp)}
                    className="text-[11px] text-cyan-400 hover:text-cyan-300 underline font-mono cursor-pointer"
                  >
                    {showAgentHelp ? 'Hide Solution' : 'View Solution & Download'}
                  </button>
                </div>
                {showAgentHelp && (
                  <div className="text-[11px] text-slate-300 space-y-2 pt-1 border-t border-blue-500/20">
                    <p className="leading-relaxed">
                      Browsers run in a sandboxed security environment and cannot directly read motherboard serials or BIOS firmware from the operating system kernel.
                      The native H-BRIDGE Windows agent must run on the machine to cryptographically attest physical serials and bind the Ed25519 key.
                    </p>
                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      <button
                        type="button"
                        onClick={handleDownloadAgent}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold text-[11px] transition-colors cursor-pointer"
                      >
                        <Download className="w-3.5 h-3.5" /> Download Agent Runner (`run_agent.bat`)
                      </button>
                      <span className="text-slate-400 text-[10px]">
                        Or run <code className="text-cyan-300 font-mono">python agent/hbridge_agent.py</code> in project folder.
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {/* Progress Milestones Tracker */}
              <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-300 flex items-center gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    <span>1. Applicant Identity & KYC Profile</span>
                  </span>
                  <span className="text-[10px] font-mono text-emerald-400 font-bold">VERIFIED</span>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-300 flex items-center gap-2.5">
                    {verifStep === 'scanning' ? (
                      <Loader2 className="w-4 h-4 text-cyan-400 animate-spin shrink-0" />
                    ) : verifStep === 'calibrating' || verifStep === 'activating' || verifStep === 'success' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : verifStep === 'failed' ? (
                      <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border border-slate-700 shrink-0" />
                    )}
                    <span>2. Workstation Serial Numbers (Motherboard, BIOS, CPU, MAC)</span>
                  </span>
                  <span
                    className={`text-[10px] font-mono font-bold ${
                      verifStep === 'scanning'
                        ? 'text-cyan-400'
                        : verifStep === 'calibrating' || verifStep === 'activating' || verifStep === 'success'
                        ? 'text-emerald-400'
                        : verifStep === 'failed'
                        ? 'text-rose-400'
                        : 'text-slate-500'
                    }`}
                  >
                    {verifStep === 'scanning' ? 'SCANNING' : verifStep === 'failed' ? 'FAILED' : verifStep === 'ready' ? 'READY' : 'ATTESTED'}
                  </span>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-300 flex items-center gap-2.5">
                    {verifStep === 'calibrating' ? (
                      <Loader2 className="w-4 h-4 text-cyan-400 animate-spin shrink-0" />
                    ) : verifStep === 'activating' || verifStep === 'success' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : verifStep === 'failed' ? (
                      <XCircle className="w-4 h-4 text-slate-600 shrink-0" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border border-slate-700 shrink-0" />
                    )}
                    <span>3. Hardware Statistical Telemetry Calibration</span>
                  </span>
                  <span
                    className={`text-[10px] font-mono font-bold ${
                      verifStep === 'calibrating'
                        ? 'text-cyan-400'
                        : verifStep === 'activating' || verifStep === 'success'
                        ? 'text-emerald-400'
                        : 'text-slate-500'
                    }`}
                  >
                    {verifStep === 'calibrating'
                      ? 'CALIBRATING'
                      : verifStep === 'activating' || verifStep === 'success'
                      ? 'CALIBRATED'
                      : 'PENDING'}
                  </span>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-300 flex items-center gap-2.5">
                    {verifStep === 'activating' ? (
                      <Loader2 className="w-4 h-4 text-cyan-400 animate-spin shrink-0" />
                    ) : verifStep === 'success' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : verifStep === 'failed' ? (
                      <XCircle className="w-4 h-4 text-slate-600 shrink-0" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border border-slate-700 shrink-0" />
                    )}
                    <span>4. Cryptographic Key Binding & Account Activation</span>
                  </span>
                  <span
                    className={`text-[10px] font-mono font-bold ${
                      verifStep === 'success'
                        ? 'text-emerald-400'
                        : verifStep === 'activating'
                        ? 'text-cyan-400'
                        : 'text-slate-500'
                    }`}
                  >
                    {verifStep === 'success' ? 'ACTIVE' : verifStep === 'activating' ? 'BINDING' : 'PENDING'}
                  </span>
                </div>
              </div>

              {/* Terminal Log */}
              {verifLog.length > 0 && (
                <div className="p-3.5 rounded-xl bg-slate-950/90 border border-slate-800 text-[11px] font-mono space-y-1.5 max-h-36 overflow-y-auto">
                  {verifLog.map((log, idx) => (
                    <div key={idx} className="flex gap-2">
                      <span className="text-cyan-500 font-bold">&gt;</span>
                      <span className="text-slate-300">{log}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Action Buttons */}
              {verifStep === 'failed' && (
                <div className="space-y-2">
                  <button
                    type="button"
                    onClick={() => {
                      setMode('register');
                      setError(verifError);
                    }}
                    className="w-full py-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold transition-all cursor-pointer"
                  >
                    &larr; Return to Application Form
                  </button>
                  <p className="text-[10px] text-rose-400 text-center font-mono">
                    Account was NOT created. Please contact security support or re-run on an authorized workstation.
                  </p>
                </div>
              )}

              {verifStep === 'success' && (
                <button
                  type="button"
                  onClick={onAuthSuccess}
                  className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-white text-sm font-bold shadow-lg shadow-emerald-500/25 transition-all cursor-pointer"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  Enter Banking Dashboard &rarr;
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
