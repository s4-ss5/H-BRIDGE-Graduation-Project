/*
 * AdminPage.tsx
 * H-BRIDGE Combined System - Complete SOC Threat, Governance & Banking Admin Console.
 * Tabs:
 *   TRANSACTIONS - Transaction decision desk, accept/reject pending, forensic detail modal
 *   ACCOUNTS     - Account management (freeze/unfreeze, create bank accounts)
 *   ADMINS       - User & Admin management (create admins/supervisors, RBAC)
 *   STREAM       - Live security event feed (severity filter)
 *   OPERATIONS   - Model registry, runtime telemetry, pending reviews, profiles
 *   GOVERNANCE   - ADR-12 profile-update ledger (approve/reject), device profiles
 *   DEFENSE      - Hardware diff forensics, key revocation, demo reset
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  Cpu,
  ScrollText,
  ShieldAlert,
  RefreshCw,
  Loader2,
  CheckCircle2,
  XCircle,
  Ban,
  GitCompare,
  AlertTriangle,
  Search,
  Users,
  CreditCard,
  Eye,
  UserPlus,
  ShieldCheck,
  Lock,
  ArrowUpRight,
  Plus,
  X,
  SlidersHorizontal,
  HardDrive,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import {
  SecurityEvent,
  ModelMetrics,
  BehaviorProfileRow,
  ProfileUpdateRow,
  DeviceStaticProfileRow,
  PendingReviewRow,
  HardwareDiff,
  AdminAccount,
  AdminUser,
  AdminTransaction,
  TransactionForensicDetails,
} from '../types';

type AdminTab = 'transactions' | 'accounts' | 'admins' | 'stream' | 'ops' | 'governance' | 'defense';

const SEVERITY_DOT: Record<string, string> = {
  INFO: 'bg-emerald-400',
  WARNING: 'bg-amber-400',
  CRITICAL: 'bg-rose-500',
};

const STATUS_BADGE: Record<string, { bg: string; text: string; border: string }> = {
  EXECUTED: { bg: 'bg-emerald-500/10', text: 'text-emerald-300', border: 'border-emerald-500/30' },
  APPROVED: { bg: 'bg-emerald-500/15', text: 'text-emerald-400', border: 'border-emerald-500/40' },
  HOLD_FOR_REVIEW: { bg: 'bg-amber-500/15', text: 'text-amber-300', border: 'border-amber-500/40' },
  PENDING_VERIFICATION: { bg: 'bg-blue-500/15', text: 'text-blue-300', border: 'border-blue-500/40' },
  STEP_UP_REQUIRED: { bg: 'bg-purple-500/15', text: 'text-purple-300', border: 'border-purple-500/40' },
  REJECTED: { bg: 'bg-rose-500/15', text: 'text-rose-300', border: 'border-rose-500/40' },
  FAILED: { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/30' },
  TECHNICAL_FAILURE: { bg: 'bg-rose-500/20', text: 'text-rose-200', border: 'border-rose-500/50' },
};

const money = (n: number) =>
  n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const AdminPage: React.FC = () => {
  const [tab, setTab] = useState<AdminTab>('transactions');

  // Transactions Desk State
  const [transactions, setTransactions] = useState<AdminTransaction[]>([]);
  const [txFilter, setTxFilter] = useState('ALL');
  const [txSearch, setTxSearch] = useState('');
  const [selectedTxDetails, setSelectedTxDetails] = useState<TransactionForensicDetails | null>(null);
  const [loadingForensics, setLoadingForensics] = useState(false);
  const [rejectingTx, setRejectingTx] = useState<AdminTransaction | null>(null);
  const [rejectReason, setRejectReason] = useState('High risk score exceeds acceptable risk tolerance threshold.');

  // Accounts Management State
  const [accounts, setAccounts] = useState<AdminAccount[]>([]);
  const [accSearch, setAccSearch] = useState('');
  const [createAccModalOpen, setCreateAccModalOpen] = useState(false);
  const [newAccUserId, setNewAccUserId] = useState<number | ''>('');
  const [newAccType, setNewAccType] = useState('CHECKING');
  const [newAccBalance, setNewAccBalance] = useState<number>(5000);

  // Admin & User Management State
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [userSearch, setUserSearch] = useState('');
  const [createUserModalOpen, setCreateUserModalOpen] = useState(false);
  const [newUsername, setNewUsername] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [newFullName, setNewFullName] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newRole, setNewRole] = useState('ADMIN');
  const [newInitialBalance, setNewInitialBalance] = useState<number>(10000);

  // SOC, Ops & Governance State
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [severity, setSeverity] = useState('ALL');
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [profiles, setProfiles] = useState<BehaviorProfileRow[]>([]);
  const [updates, setUpdates] = useState<ProfileUpdateRow[]>([]);
  const [updateFilter, setUpdateFilter] = useState('');
  const [deviceProfiles, setDeviceProfiles] = useState<DeviceStaticProfileRow[]>([]);
  const [reviews, setReviews] = useState<PendingReviewRow[]>([]);

  // Defense state
  const [devId, setDevId] = useState('DEV_PRIMARY_DESKTOP');
  
  // Governance Deep Inspectors State (Way 1 & Way 2)
  const [selectedUpdateDetails, setSelectedUpdateDetails] = useState<any | null>(null);
  const [loadingUpdateDetails, setLoadingUpdateDetails] = useState(false);
  const [selectedHwUserId, setSelectedHwUserId] = useState<number | ''>('');
  const [hardwareHistory, setHardwareHistory] = useState<any | null>(null);
  const [loadingHardwareHistory, setLoadingHardwareHistory] = useState(false);
  const [diff, setDiff] = useState<HardwareDiff | null>(null);
  const [revokedReason, setRevokedReason] = useState('');

  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  // ------------------------------------------------------------- Data Fetching
  const loadTransactions = useCallback(async () => {
    try {
      const data = await api.admin.getAllTransactions(txFilter, txSearch);
      setTransactions(data);
    } catch {
      /* ignore */
    }
  }, [txFilter, txSearch]);

  const loadAccountsAndUsers = useCallback(async () => {
    try {
      const [accs, usrs] = await Promise.all([
        api.admin.getAccounts(),
        api.admin.getUsers(),
      ]);
      setAccounts(accs);
      setUsers(usrs);
      if (usrs.length > 0 && newAccUserId === '') {
        setNewAccUserId(usrs[0].id);
      }
      if (usrs.length > 0 && selectedHwUserId === '') {
        setSelectedHwUserId(usrs[0].id);
      }
    } catch {
      /* ignore */
    }
  }, [newAccUserId, selectedHwUserId]);

  const loadHardwareHistory = useCallback(async (userId: number) => {
    setLoadingHardwareHistory(true);
    try {
      const data = await api.admin.getUserHardwareHistory(userId);
      setHardwareHistory(data);
    } catch {
      setHardwareHistory(null);
    } finally {
      setLoadingHardwareHistory(false);
    }
  }, []);

  const inspectUpdate = async (ledgerId: number) => {
    setLoadingUpdateDetails(true);
    try {
      const data = await api.admin.getProfileUpdateDetails(ledgerId);
      setSelectedUpdateDetails(data);
    } catch (e) {
      setNotice(e instanceof ApiError ? e.message : 'Could not load update details');
    } finally {
      setLoadingUpdateDetails(false);
    }
  };

  const loadAll = useCallback(async () => {
    setBusy(true);
    try {
      const [ev, mt, pr, up, dp, rv, txs, accs, usrs] = await Promise.all([
        api.admin.getSecurityEvents(severity, 100).catch(() => [] as SecurityEvent[]),
        api.admin.getMetrics().catch(() => null),
        api.admin.getProfiles().catch(() => [] as BehaviorProfileRow[]),
        api.admin.getProfileUpdates(updateFilter || undefined).catch(() => [] as ProfileUpdateRow[]),
        api.admin.getDeviceProfiles().catch(() => [] as DeviceStaticProfileRow[]),
        api.admin.getPendingReviews().catch(() => [] as PendingReviewRow[]),
        api.admin.getAllTransactions(txFilter, txSearch).catch(() => [] as AdminTransaction[]),
        api.admin.getAccounts().catch(() => [] as AdminAccount[]),
        api.admin.getUsers().catch(() => [] as AdminUser[]),
      ]);
      setEvents(ev);
      setMetrics(mt);
      setProfiles(pr);
      setUpdates(up);
      setDeviceProfiles(dp);
      setReviews(rv);
      setTransactions(txs);
      setAccounts(accs);
      setUsers(usrs);
      if (usrs.length > 0 && newAccUserId === '') {
        setNewAccUserId(usrs[0].id);
      }
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Failed to load administrative telemetry.');
    } finally {
      setBusy(false);
    }
  }, [severity, updateFilter, txFilter, txSearch, newAccUserId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (tab === 'governance' && selectedHwUserId !== '') {
      void loadHardwareHistory(Number(selectedHwUserId));
    }
  }, [tab, selectedHwUserId, loadHardwareHistory]);

  // ------------------------------------------------------------- Actions

  const runAction = async (label: string, fn: () => Promise<unknown>) => {
    setNotice(null);
    setBusy(true);
    try {
      await fn();
      setNotice(`${label} completed successfully.`);
      await loadAll();
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : `${label} failed.`);
    } finally {
      setBusy(false);
    }
  };

  const handleInspectForensics = async (txId: number) => {
    setLoadingForensics(true);
    try {
      const details = await api.admin.getTransactionDetails(txId);
      setSelectedTxDetails(details);
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Could not retrieve forensic details.');
    } finally {
      setLoadingForensics(false);
    }
  };

  const handleAcceptTransaction = async (txId: number) => {
    await runAction('Transaction approved and settled', async () => {
      await api.admin.acceptTransaction(txId);
      if (selectedTxDetails && selectedTxDetails.transaction.id === txId) {
        setSelectedTxDetails(await api.admin.getTransactionDetails(txId));
      }
    });
  };

  const handleRejectTransaction = async () => {
    if (!rejectingTx) return;
    await runAction('Transaction rejected', async () => {
      await api.admin.rejectTransaction(rejectingTx.id, rejectReason);
      if (selectedTxDetails && selectedTxDetails.transaction.id === rejectingTx.id) {
        setSelectedTxDetails(await api.admin.getTransactionDetails(rejectingTx.id));
      }
      setRejectingTx(null);
    });
  };

  const handleToggleAccountFreeze = async (acc: AdminAccount) => {
    const nextState = !acc.is_frozen;
    const actionLabel = nextState ? `Account ${acc.account_number} frozen` : `Account ${acc.account_number} unfrozen`;
    await runAction(actionLabel, () => api.admin.updateAccountStatus(acc.id, nextState));
  };

  const handleCreateAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newAccUserId) return;
    await runAction('Bank account created', async () => {
      await api.admin.createAccount({
        user_id: Number(newAccUserId),
        account_type: newAccType,
        currency: 'USD',
        initial_balance: Number(newAccBalance),
      });
      setCreateAccModalOpen(false);
    });
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUsername.trim() || !newPassword.trim() || !newFullName.trim() || !newEmail.trim()) {
      setNotice('Please provide username, password, full name, and email.');
      return;
    }
    await runAction(`New ${newRole} account created`, async () => {
      await api.admin.createAdminUser({
        username: newUsername.trim(),
        password: newPassword,
        full_name: newFullName.trim(),
        email: newEmail.trim(),
        role: newRole,
        initial_balance: Number(newInitialBalance),
      });
      setCreateUserModalOpen(false);
      setNewUsername('');
      setNewPassword('');
      setNewFullName('');
      setNewEmail('');
    });
  };

  const fetchDiff = async () => {
    setNotice(null);
    setDiff(null);
    setBusy(true);
    try {
      setDiff(await api.admin.getHardwareDiff(devId.trim()));
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Hardware diff inspection failed.');
    } finally {
      setBusy(false);
    }
  };

  // ------------------------------------------------------------- Tabs Definition
  const TABS: { id: AdminTab; label: string; icon: React.ReactNode; count?: number }[] = [
    {
      id: 'transactions',
      label: 'Transactions & Decision Desk',
      icon: <CreditCard className="w-4 h-4" />,
      count: transactions.filter((t) => t.status === 'HOLD_FOR_REVIEW' || t.status === 'PENDING_VERIFICATION').length,
    },
    { id: 'accounts', label: 'Account Management', icon: <CreditCard className="w-4 h-4" />, count: accounts.length },
    { id: 'admins', label: 'Admin & User Access', icon: <Users className="w-4 h-4" />, count: users.length },
    { id: 'stream', label: 'SOC Event Stream', icon: <Activity className="w-4 h-4" /> },
    { id: 'ops', label: 'Model Operations', icon: <Cpu className="w-4 h-4" /> },
    { id: 'governance', label: 'ADR-12 Governance', icon: <ScrollText className="w-4 h-4" /> },
    { id: 'defense', label: 'Active Defense', icon: <ShieldAlert className="w-4 h-4" /> },
  ];

  // Filters for Transactions
  const TX_STATUS_FILTERS = [
    'ALL',
    'HOLD_FOR_REVIEW',
    'PENDING_VERIFICATION',
    'STEP_UP_REQUIRED',
    'APPROVED',
    'EXECUTED',
    'REJECTED',
  ];

  const filteredAccounts = accounts.filter(
    (a) =>
      a.account_number.toLowerCase().includes(accSearch.toLowerCase()) ||
      a.owner_username.toLowerCase().includes(accSearch.toLowerCase()) ||
      a.owner_full_name.toLowerCase().includes(accSearch.toLowerCase())
  );

  const filteredUsers = users.filter(
    (u) =>
      u.username.toLowerCase().includes(userSearch.toLowerCase()) ||
      u.full_name.toLowerCase().includes(userSearch.toLowerCase()) ||
      u.email.toLowerCase().includes(userSearch.toLowerCase()) ||
      u.role.toLowerCase().includes(userSearch.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-5 rounded-2xl bg-gradient-to-r from-[#0b1120] to-[#0f172a] border border-slate-800">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
              <Lock className="w-4 h-4" />
            </div>
            <h1 className="text-lg font-bold text-white tracking-tight">H-BRIDGE Enterprise Security Console</h1>
            <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
              SUPERVISOR TIER
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time biometric threat monitoring, dual-modality inference governance, and account settlement oversight.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => void loadAll()}
            disabled={busy}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-800/80 hover:bg-slate-700/80 border border-slate-700 text-xs font-semibold text-slate-200 transition-all"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-cyan-400 ${busy ? 'animate-spin' : ''}`} />
            Sync Ledger
          </button>
        </div>
      </div>

      {notice && (
        <div className="flex items-center justify-between text-xs text-cyan-200 bg-cyan-950/40 border border-cyan-800/60 rounded-xl px-4 py-3">
          <span>{notice}</span>
          <button onClick={() => setNotice(null)} className="text-slate-400 hover:text-white">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Main Tab Navigation */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-800/80 pb-3">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold border transition-all ${
              tab === t.id
                ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40 shadow-sm shadow-cyan-500/10'
                : 'bg-slate-900/50 text-slate-400 border-slate-800/80 hover:text-slate-200 hover:bg-slate-850'
            }`}
          >
            {t.icon}
            <span>{t.label}</span>
            {t.count !== undefined && t.count > 0 && (
              <span
                className={`ml-1 px-1.5 py-0.2 rounded-full text-[10px] font-mono ${
                  t.id === 'transactions' && t.count > 0
                    ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                    : 'bg-slate-800 text-slate-300'
                }`}
              >
                {t.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* ------------------------------------------------------------------ */}
      {/* TAB 1: TRANSACTIONS & DECISION REVIEW DESK */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'transactions' && (
        <div className="space-y-4">
          {/* Controls Bar */}
          <div className="flex flex-col md:flex-row gap-3 justify-between items-start md:items-center">
            {/* Filter Pills */}
            <div className="flex flex-wrap items-center gap-1.5">
              {TX_STATUS_FILTERS.map((s) => (
                <button
                  key={s}
                  onClick={() => setTxFilter(s)}
                  className={`px-3 py-1.5 rounded-lg text-[11px] font-bold border transition-all ${
                    txFilter === s
                      ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                      : 'bg-slate-900/40 text-slate-400 border-slate-800 hover:text-slate-200'
                  }`}
                >
                  {s === 'ALL' ? 'All Transactions' : s.replace(/_/g, ' ')}
                </button>
              ))}
            </div>

            {/* Search Box */}
            <div className="relative w-full md:w-72">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={txSearch}
                onChange={(e) => setTxSearch(e.target.value)}
                placeholder="Search ref, recipient, account..."
                className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 pl-9 pr-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500/60"
              />
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Transactions Table */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                    <th className="py-3 px-4">Transaction Ref</th>
                    <th className="py-3 px-4">Sender</th>
                    <th className="py-3 px-4">Recipient</th>
                    <th className="py-3 px-4 text-right">Amount</th>
                    <th className="py-3 px-4 text-center">Status</th>
                    <th className="py-3 px-4">Trigger / Decision Reason</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-xs">
                  {transactions.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-12 text-center text-slate-500">
                        No transactions found for filter "{txFilter}".
                      </td>
                    </tr>
                  ) : (
                    transactions.map((t) => {
                      const badge = STATUS_BADGE[t.status] || {
                        bg: 'bg-slate-800',
                        text: 'text-slate-400',
                        border: 'border-slate-700',
                      };
                      const isPending =
                        t.status === 'HOLD_FOR_REVIEW' ||
                        t.status === 'PENDING_VERIFICATION' ||
                        t.status === 'STEP_UP_REQUIRED';

                      return (
                        <tr key={t.id} className="hover:bg-slate-900/40 transition-colors">
                          <td className="py-3 px-4">
                            <span className="font-mono text-cyan-300 font-bold">{t.transaction_ref}</span>
                            <p className="text-[10px] text-slate-500 mt-0.5">
                              {t.created_at ? new Date(t.created_at).toLocaleString() : '-'}
                            </p>
                          </td>
                          <td className="py-3 px-4">
                            <span className="font-medium text-slate-200">{t.sender_username}</span>
                            <p className="text-[10px] font-mono text-slate-500 truncate max-w-[130px]">
                              {t.sender_account_number}
                            </p>
                          </td>
                          <td className="py-3 px-4">
                            <span className="font-medium text-slate-200">{t.recipient_name}</span>
                            <p className="text-[10px] text-slate-500 truncate max-w-[140px]">
                              {t.recipient_bank} ({t.recipient_account_number})
                            </p>
                          </td>
                          <td className="py-3 px-4 text-right">
                            <span className="font-mono font-bold text-white">${money(t.amount)}</span>
                            <span className="text-[10px] text-slate-500 ml-1">{t.currency}</span>
                          </td>
                          <td className="py-3 px-4 text-center">
                            <span
                              className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${badge.bg} ${badge.text} ${badge.border}`}
                            >
                              {isPending && <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />}
                              {t.status.replace(/_/g, ' ')}
                            </span>
                          </td>
                          <td className="py-3 px-4 max-w-xs">
                            <p className="text-[11px] text-slate-300 truncate" title={t.decision_reason || ''}>
                              {t.decision_reason || 'Standard clearance'}
                            </p>
                            {t.device_fingerprint && (
                              <p className="text-[10px] font-mono text-slate-500 truncate mt-0.5">
                                Device: {t.device_fingerprint}
                              </p>
                            )}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <div className="flex items-center justify-end gap-1.5">
                              {/* Inspect details button */}
                              <button
                                onClick={() => void handleInspectForensics(t.id)}
                                className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-cyan-300 transition-colors"
                                title="Inspect Forensic Details"
                              >
                                <Eye className="w-3.5 h-3.5" />
                              </button>

                              {/* Pending Accept / Reject actions */}
                              {isPending && (
                                <>
                                  <button
                                    onClick={() => void handleAcceptTransaction(t.id)}
                                    className="p-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 transition-colors"
                                    title="Accept & Settle Transfer"
                                  >
                                    <CheckCircle2 className="w-3.5 h-3.5" />
                                  </button>
                                  <button
                                    onClick={() => setRejectingTx(t)}
                                    className="p-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/30 border border-rose-500/40 text-rose-300 transition-colors"
                                    title="Reject Wire Transfer"
                                  >
                                    <XCircle className="w-3.5 h-3.5" />
                                  </button>
                                </>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* TAB 2: ACCOUNT MANAGEMENT */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'accounts' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
            <div className="relative w-full sm:w-80">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={accSearch}
                onChange={(e) => setAccSearch(e.target.value)}
                placeholder="Search account number, username, or owner..."
                className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500/60"
              />
            </div>
            <button
              onClick={() => setCreateAccModalOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold transition-all shadow-md shadow-cyan-500/20"
            >
              <Plus className="w-3.5 h-3.5" /> Provision New Account
            </button>
          </div>

          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                    <th className="py-3 px-4">Account Number</th>
                    <th className="py-3 px-4">Owner Name</th>
                    <th className="py-3 px-4">Username & Role</th>
                    <th className="py-3 px-4">Type & Currency</th>
                    <th className="py-3 px-4 text-right">Available Balance</th>
                    <th className="py-3 px-4 text-center">Status</th>
                    <th className="py-3 px-4 text-right">Account Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-xs">
                  {filteredAccounts.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-10 text-center text-slate-500">
                        No accounts match your query.
                      </td>
                    </tr>
                  ) : (
                    filteredAccounts.map((a) => (
                      <tr key={a.id} className="hover:bg-slate-900/40 transition-colors">
                        <td className="py-3.5 px-4 font-mono font-bold text-cyan-300">
                          {a.account_number}
                          <p className="text-[10px] font-sans font-normal text-slate-500">ID #{a.id}</p>
                        </td>
                        <td className="py-3.5 px-4">
                          <span className="font-semibold text-slate-200">{a.owner_full_name}</span>
                          <p className="text-[10px] text-slate-500">{a.owner_email}</p>
                        </td>
                        <td className="py-3.5 px-4">
                          <span className="font-mono text-slate-300">{a.owner_username}</span>
                          <div>
                            <span
                              className={`inline-block mt-0.5 text-[9px] font-bold px-1.5 py-0.2 rounded border ${
                                a.owner_role === 'ADMIN'
                                  ? 'bg-purple-500/10 text-purple-300 border-purple-500/30'
                                  : 'bg-slate-800 text-slate-400 border-slate-700'
                              }`}
                            >
                              {a.owner_role}
                            </span>
                          </div>
                        </td>
                        <td className="py-3.5 px-4">
                          <span className="font-medium text-slate-300">{a.account_type}</span>
                          <p className="text-[10px] font-mono text-slate-500">{a.currency}</p>
                        </td>
                        <td className="py-3.5 px-4 text-right font-mono font-bold text-white text-sm">
                          ${money(a.balance)}
                        </td>
                        <td className="py-3.5 px-4 text-center">
                          <span
                            className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                              a.is_frozen
                                ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                                : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            }`}
                          >
                            {a.is_frozen ? <Ban className="w-2.5 h-2.5" /> : <CheckCircle2 className="w-2.5 h-2.5" />}
                            {a.is_frozen ? 'FROZEN' : 'ACTIVE'}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <button
                            onClick={() => void handleToggleAccountFreeze(a)}
                            className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                              a.is_frozen
                                ? 'bg-emerald-500/15 hover:bg-emerald-500/25 border-emerald-500/40 text-emerald-300'
                                : 'bg-rose-500/15 hover:bg-rose-500/25 border-rose-500/40 text-rose-300'
                            }`}
                          >
                            {a.is_frozen ? 'Unfreeze' : 'Freeze'}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* TAB 3: ADMIN & USER MANAGEMENT */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'admins' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
            <div className="relative w-full sm:w-80">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
                placeholder="Search username, email, full name, or role..."
                className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500/60"
              />
            </div>
            <button
              onClick={() => setCreateUserModalOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold transition-all shadow-md shadow-purple-600/20"
            >
              <UserPlus className="w-3.5 h-3.5" /> Add New Administrator
            </button>
          </div>

          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                    <th className="py-3 px-4">User Account</th>
                    <th className="py-3 px-4">Full Name</th>
                    <th className="py-3 px-4">Email</th>
                    <th className="py-3 px-4 text-center">System Role</th>
                    <th className="py-3 px-4 text-center">Biometric Enrollment</th>
                    <th className="py-3 px-4 text-center">Lifecycle Status</th>
                    <th className="py-3 px-4 text-right">Accounts</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-xs">
                  {filteredUsers.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-10 text-center text-slate-500">
                        No users match your query.
                      </td>
                    </tr>
                  ) : (
                    filteredUsers.map((u) => (
                      <tr key={u.id} className="hover:bg-slate-900/40 transition-colors">
                        <td className="py-3.5 px-4 font-mono font-bold text-cyan-300">
                          {u.username}
                          <p className="text-[10px] font-sans font-normal text-slate-500">User #{u.id}</p>
                        </td>
                        <td className="py-3.5 px-4 font-semibold text-slate-200">{u.full_name}</td>
                        <td className="py-3.5 px-4 font-mono text-slate-400">{u.email}</td>
                        <td className="py-3.5 px-4 text-center">
                          <span
                            className={`inline-block px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                              u.role === 'ADMIN'
                                ? 'bg-purple-500/15 text-purple-300 border-purple-500/30'
                                : u.role === 'SUPERVISOR'
                                ? 'bg-blue-500/15 text-blue-300 border-blue-500/30'
                                : 'bg-slate-800 text-slate-400 border-slate-700'
                            }`}
                          >
                            {u.role}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-center">
                          <div className="inline-flex items-center gap-1.5">
                            <span
                              className={`px-1.5 py-0.2 rounded text-[9px] font-bold ${
                                u.bhs_enrolled ? 'bg-emerald-500/15 text-emerald-300' : 'bg-slate-800 text-slate-500'
                              }`}
                            >
                              BHS
                            </span>
                            <span
                              className={`px-1.5 py-0.2 rounded text-[9px] font-bold ${
                                u.bds_enrolled ? 'bg-emerald-500/15 text-emerald-300' : 'bg-slate-800 text-slate-500'
                              }`}
                            >
                              BDS
                            </span>
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-center">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold ${
                              u.account_status === 'ACTIVE'
                                ? 'bg-emerald-500/10 text-emerald-300'
                                : 'bg-amber-500/10 text-amber-300'
                            }`}
                          >
                            {u.account_status}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-right font-mono font-bold text-white">
                          {u.accounts_count}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* TAB 4: SOC EVENT STREAM */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'stream' && (
        <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
          <div className="flex gap-1.5 overflow-x-auto p-3 border-b border-slate-800">
            {['ALL', 'INFO', 'WARNING', 'CRITICAL'].map((s) => (
              <button
                key={s}
                onClick={() => setSeverity(s)}
                className={`shrink-0 px-3 py-1.5 rounded-lg text-[11px] font-bold border ${
                  severity === s
                    ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                    : 'text-slate-400 border-slate-800 hover:text-slate-200'
                }`}
              >
                {s}
              </button>
            ))}
          </div>
          <div className="divide-y divide-slate-800/70 max-h-[560px] overflow-y-auto">
            {events.length === 0 && <p className="p-6 text-xs text-slate-500">No events recorded for this filter.</p>}
            {events.map((e) => (
              <div key={e.id} className="flex items-start gap-3 px-4 py-3">
                <span className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${SEVERITY_DOT[e.severity] ?? 'bg-slate-500'}`} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-bold text-slate-200 font-mono">{e.event_type}</span>
                    <span
                      className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${
                        e.severity === 'CRITICAL'
                          ? 'bg-rose-500/10 text-rose-300'
                          : e.severity === 'WARNING'
                          ? 'bg-amber-500/10 text-amber-300'
                          : 'bg-emerald-500/10 text-emerald-300'
                      }`}
                    >
                      {e.severity}
                    </span>
                    {e.device_identifier && (
                      <span className="text-[10px] text-slate-500 font-mono">{e.device_identifier}</span>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-400 mt-0.5 break-words">{e.description}</p>
                </div>
                <span className="text-[10px] text-slate-600 font-mono shrink-0">
                  {e.timestamp ? new Date(e.timestamp).toLocaleTimeString() : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* TAB 5: MODEL OPERATIONS */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'ops' && (
        <div className="space-y-5">
          {/* Model registry */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {metrics &&
              (['bhs', 'bds', 'fusion'] as const).map((k) => {
                const m = metrics.models[k];
                return (
                  <div key={k} className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] uppercase tracking-widest text-slate-500 font-bold">
                        {k.toUpperCase()} MODEL
                      </span>
                      <span
                        className={`text-[9px] font-bold px-2 py-0.5 rounded border ${
                          m.loaded
                            ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {m.loaded ? 'LOADED' : 'OFFLINE'}
                      </span>
                    </div>
                    <p className="text-sm font-bold text-white mt-2 truncate">{m.name}</p>
                    <p className="text-[11px] text-slate-500 mt-1">{m.architecture}</p>
                    <p className="text-[11px] text-slate-400 font-mono mt-2">{m.features_dim}-dim feature space</p>
                  </div>
                );
              })}
          </div>

          {/* Runtime telemetry */}
          {metrics && (
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
              {[
                { label: 'Tx Processed', v: metrics.runtime_telemetry.total_transactions_processed },
                { label: 'Executed', v: metrics.runtime_telemetry.transfers_executed },
                { label: 'Fraud Blocked', v: metrics.runtime_telemetry.fraud_attempts_blocked },
                { label: 'Step-Ups', v: metrics.runtime_telemetry.step_up_challenges_triggered },
                { label: 'Mean Latency', v: `${metrics.runtime_telemetry.mean_inference_latency_ms}ms` },
              ].map((s) => (
                <div key={s.label} className="p-4 rounded-2xl bg-[#0b1120] border border-slate-800">
                  <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold">{s.label}</p>
                  <p className="text-lg font-extrabold text-cyan-300 font-mono mt-1.5">{s.v}</p>
                </div>
              ))}
            </div>
          )}

          {/* Pending reviews */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <p className="px-4 py-3 border-b border-slate-800 text-xs font-bold text-white flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-purple-400" /> Transactions Held for Review ({reviews.length})
            </p>
            <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
              {reviews.length === 0 && <p className="p-5 text-xs text-slate-500">Nothing on hold - engine is confident.</p>}
              {reviews.map((r) => (
                <div key={r.id} className="px-4 py-3 grid grid-cols-2 md:grid-cols-6 gap-2 items-center">
                  <span className="text-[11px] font-mono text-cyan-300 md:col-span-2 truncate">{r.transaction_ref}</span>
                  <span className="text-xs text-slate-200 truncate">{r.recipient_name}</span>
                  <span className="text-xs font-mono text-white">${money(r.amount)}</span>
                  <span className="text-[10px] text-slate-500 font-mono truncate">{r.device_fingerprint ?? '-'}</span>
                  <span className="text-[10px] text-slate-500 truncate md:text-right">
                    {r.decision_reason?.slice(0, 40) ?? ''}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Behavior profiles */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <p className="px-4 py-3 border-b border-slate-800 text-xs font-bold text-white">Behavior Profiles (BHS)</p>
            <div className="divide-y divide-slate-800/70 max-h-64 overflow-y-auto">
              {profiles.map((p) => (
                <div key={p.id} className="px-4 py-2.5 flex items-center gap-3 text-[11px]">
                  <span className="font-mono text-slate-300">user #{p.user_id}</span>
                  <span className="text-slate-500">{p.profile_type}</span>
                  <span className="font-mono text-cyan-300">v{p.version}</span>
                  <span className="text-slate-500">{p.sample_count} samples</span>
                  <span className={`ml-auto font-bold ${p.is_active ? 'text-emerald-300' : 'text-slate-500'}`}>
                    {p.is_active ? 'ACTIVE' : 'superseded'}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* TAB 6: GOVERNANCE (ADR-12) */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'governance' && (
        <div className="space-y-5">
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <div className="flex items-center gap-1.5 p-3 border-b border-slate-800 overflow-x-auto">
              {['', 'PENDING_APPROVAL', 'APPROVED', 'REJECTED'].map((s) => (
                <button
                  key={s || 'ALL'}
                  onClick={() => setUpdateFilter(s)}
                  className={`shrink-0 px-3 py-1.5 rounded-lg text-[11px] font-bold border ${
                    updateFilter === s
                      ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                      : 'text-slate-400 border-slate-800 hover:text-slate-200'
                  }`}
                >
                  {s || 'ALL'}
                </button>
              ))}
            </div>
            <div className="divide-y divide-slate-800/70">
              {updates.length === 0 && <p className="p-5 text-xs text-slate-500">Ledger empty for this filter.</p>}
              {updates.map((u) => (
                <div key={u.id} className="px-4 py-3 flex flex-wrap items-center gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="text-[11px] text-slate-200 font-mono">
                      user #{u.user_id} - {u.profile_type} {u.old_version != null ? `v${u.old_version}` : '(new)'} &rarr; v{u.new_version}
                    </p>
                    <p className="text-[10px] text-slate-500 font-mono break-all">
                      {u.update_reason_code} - shift {u.max_mean_shift_sigma ?? '-'} sigma - bound {u.delta_bound_sigma ?? '-'} sigma
                      {u.tx_ref ? ` - ${u.tx_ref}` : ''}
                    </p>
                  </div>
                  <span
                    className={`text-[9px] font-bold px-2 py-1 rounded border ${
                      u.status === 'PENDING_APPROVAL'
                        ? 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                        : u.status === 'APPROVED'
                        ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                        : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                    }`}
                  >
                    {u.status}
                  </span>
                  <button
                    onClick={() => void inspectUpdate(u.id)}
                    disabled={loadingUpdateDetails}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-500/40 text-cyan-300 text-[10px] font-bold hover:bg-cyan-500/25"
                  >
                    <Eye className="w-3 h-3" /> INSPECT
                  </button>
                  {u.status === 'PENDING_APPROVAL' && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => void runAction('Profile update approved', () => api.admin.approveProfileUpdate(u.id))}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-[10px] font-bold hover:bg-emerald-500/25"
                      >
                        <CheckCircle2 className="w-3 h-3" /> APPROVE
                      </button>
                      <button
                        onClick={() => void runAction('Profile update rejected', () => api.admin.rejectProfileUpdate(u.id))}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-300 text-[10px] font-bold hover:bg-rose-500/25"
                      >
                        <XCircle className="w-3 h-3" /> REJECT
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
            <p className="px-4 py-3 border-b border-slate-800 text-xs font-bold text-white">Device Static Profiles (signed)</p>
            <div className="divide-y divide-slate-800/70">
              {deviceProfiles.map((d) => (
                <div key={d.id} className="px-4 py-3 grid grid-cols-2 md:grid-cols-6 gap-2 items-center text-[11px]">
                  <span className="font-mono text-cyan-300 truncate md:col-span-2">{d.device_identifier}</span>
                  <span className="text-slate-300 truncate">{d.device_name}</span>
                  <span className="font-mono text-slate-400">
                    v{d.version} - {d.enrolled_by}
                  </span>
                  <span className={`font-bold ${d.is_active ? 'text-emerald-300' : 'text-slate-500'}`}>
                    {d.is_active ? 'ACTIVE' : d.status}
                  </span>
                  <span
                    className={`text-[9px] font-bold px-1.5 py-0.5 rounded w-fit ${
                      d.signature_verified ? 'bg-emerald-500/10 text-emerald-300' : 'bg-rose-500/10 text-rose-300'
                    }`}
                  >
                    {d.signature_verified ? 'SIG OK' : 'SIG FAIL'}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* TAB 7: ACTIVE DEFENSE & DEMO CONTROL */}
      {/* ------------------------------------------------------------------ */}
      {tab === 'defense' && (
        <div className="space-y-5">
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-4">
            <p className="text-xs font-bold text-white flex items-center gap-2">
              <GitCompare className="w-4 h-4 text-cyan-400" /> Hardware Forensics - Static Diff
            </p>
            <div className="flex flex-col sm:flex-row gap-2.5">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  value={devId}
                  onChange={(e) => setDevId(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/70 border border-slate-700 pl-9 pr-3 py-2.5 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  placeholder="device identifier"
                />
              </div>
              <button
                onClick={() => void fetchDiff()}
                disabled={busy || !devId.trim()}
                className="px-5 py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
              >
                Run Diff
              </button>
            </div>

            {diff && (
              <div className="space-y-3">
                <div
                  className={`p-3.5 rounded-xl border text-xs font-bold flex items-center gap-2 ${
                    diff.verdict === 'MATCH'
                      ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-300'
                      : diff.verdict === 'AUTHORIZED_DIFF'
                      ? 'bg-amber-500/10 border-amber-500/40 text-amber-300'
                      : 'bg-rose-500/10 border-rose-500/40 text-rose-300'
                  }`}
                >
                  {diff.verdict === 'MATCH' ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
                  VERDICT: {diff.verdict} (baseline v{diff.baseline_version})
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {Object.keys(diff.baseline_indicators).length === 0 && (
                    <p className="text-[11px] text-slate-500">No baseline indicators recorded.</p>
                  )}
                  {Object.entries(diff.baseline_indicators).map(([k, base]) => {
                    const obs = (diff.observed_indicators as Record<string, unknown>)?.[k];
                    const mismatch = diff.mismatches?.some((m: any) => m?.indicator === k || m?.feature === k);
                    return (
                      <div
                        key={k}
                        className={`p-3 rounded-xl border ${
                          mismatch ? 'bg-rose-500/5 border-rose-500/30' : 'bg-slate-900/60 border-slate-800'
                        }`}
                      >
                        <p className="text-[10px] uppercase tracking-wider text-slate-500 font-bold">
                          {k}
                          {mismatch ? ' - MISMATCH' : ''}
                        </p>
                        <p className="text-[10px] font-mono text-slate-300 mt-1 break-all">
                          base: {Array.isArray(base) ? base.join(' | ') : String(base)}
                        </p>
                        <p className="text-[10px] font-mono text-slate-400 break-all">
                          observed: {obs == null ? '(not observed)' : Array.isArray(obs) ? obs.join(' | ') : String(obs)}
                        </p>
                      </div>
                    );
                  })}
                </div>
                <div className="flex flex-wrap gap-2.5 pt-1">
                  <button
                    onClick={() =>
                      void runAction('Hardware change authorized', () => api.admin.approveHardware(devId.trim()))
                    }
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold hover:bg-emerald-500/25"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Authorize hardware change
                  </button>
                  <div className="flex gap-2 flex-1 min-w-[260px]">
                    <input
                      value={revokedReason}
                      onChange={(e) => setRevokedReason(e.target.value)}
                      placeholder="Revocation reason (optional)"
                      className="flex-1 rounded-xl bg-slate-900/70 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-rose-500/60"
                    />
                    <button
                      onClick={() =>
                        void runAction('Device key revoked', () =>
                          api.admin.revokeKey(devId.trim(), revokedReason || undefined)
                        )
                      }
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-300 text-xs font-bold hover:bg-rose-500/25"
                    >
                      <Ban className="w-3.5 h-3.5" /> Revoke key
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Danger zone */}
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-rose-500/30">
            <p className="text-xs font-bold text-rose-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" /> Demo Reset
            </p>
            <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">
              Re-seeds demo data. Real agent enrollments on this machine are preserved (snapshot/restore) - only synthetic
              demo rows are rebuilt.
            </p>
            <button
              onClick={() => {
                if (window.confirm('Reset demo data? Real device enrollments are preserved.')) {
                  void runAction('Demo reset', () => api.admin.resetDemo());
                }
              }}
              disabled={busy}
              className="mt-3 px-4 py-2 rounded-xl bg-rose-500 hover:bg-rose-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
            >
              Reset Demo Data
            </button>
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 1: TRANSACTION FORENSIC DETAILS */}
      {/* ------------------------------------------------------------------ */}
      {selectedTxDetails && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto rounded-3xl bg-[#0b1120] border border-slate-800 shadow-2xl p-6 space-y-6">
            {/* Header */}
            <div className="flex items-start justify-between border-b border-slate-800/80 pb-4">
              <div>
                <div className="flex items-center gap-3">
                  <h3 className="text-base font-bold text-white">Forensic Security & Risk Audit</h3>
                  <span
                    className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full border ${
                      STATUS_BADGE[selectedTxDetails.transaction.status]?.bg || 'bg-slate-800'
                    } ${STATUS_BADGE[selectedTxDetails.transaction.status]?.text || 'text-slate-400'} ${
                      STATUS_BADGE[selectedTxDetails.transaction.status]?.border || 'border-slate-700'
                    }`}
                  >
                    {selectedTxDetails.transaction.status.replace(/_/g, ' ')}
                  </span>
                </div>
                <p className="text-xs font-mono text-cyan-300 mt-1">{selectedTxDetails.transaction.transaction_ref}</p>
              </div>
              <button
                onClick={() => setSelectedTxDetails(null)}
                className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Transaction Overview Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                <p className="text-[10px] uppercase font-bold text-slate-500">Amount</p>
                <p className="text-base font-bold font-mono text-white mt-1">
                  ${money(selectedTxDetails.transaction.amount)} {selectedTxDetails.transaction.currency}
                </p>
              </div>
              <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                <p className="text-[10px] uppercase font-bold text-slate-500">Sender</p>
                <p className="text-xs font-semibold text-slate-200 mt-1 truncate">
                  {selectedTxDetails.transaction.sender_username}
                </p>
                <p className="text-[9px] font-mono text-slate-500 truncate">
                  {selectedTxDetails.transaction.sender_account_number}
                </p>
              </div>
              <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                <p className="text-[10px] uppercase font-bold text-slate-500">Recipient</p>
                <p className="text-xs font-semibold text-slate-200 mt-1 truncate">
                  {selectedTxDetails.transaction.recipient_name}
                </p>
                <p className="text-[9px] text-slate-500 truncate">{selectedTxDetails.transaction.recipient_bank}</p>
              </div>
              <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                <p className="text-[10px] uppercase font-bold text-slate-500">Created At</p>
                <p className="text-xs font-mono text-slate-300 mt-1">
                  {selectedTxDetails.transaction.created_at
                    ? new Date(selectedTxDetails.transaction.created_at).toLocaleTimeString()
                    : '-'}
                </p>
              </div>
            </div>

            {/* Multimodal Verification Section */}
            {selectedTxDetails.verification ? (
              <div className="space-y-4 p-4 rounded-2xl bg-slate-900/40 border border-slate-800/80">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-white flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-cyan-400" /> Multimodal Biometric Verification Signals
                  </h4>
                  <span className="text-[10px] font-mono text-slate-500">
                    Latency: {selectedTxDetails.verification.latency_ms}ms
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {/* BHS Score */}
                  <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
                    <div className="flex justify-between items-center text-[10px] uppercase font-bold text-slate-400">
                      <span>BHS Keystroke</span>
                      <span className="text-cyan-300 font-mono">
                        {selectedTxDetails.verification.bhs_score != null
                          ? (selectedTxDetails.verification.bhs_score * 100).toFixed(1) + '%'
                          : 'N/A'}
                      </span>
                    </div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                      <div
                        className="bg-cyan-400 h-full rounded-full transition-all"
                        style={{ width: `${(selectedTxDetails.verification.bhs_score || 0) * 100}%` }}
                      />
                    </div>
                    <p className="text-[9px] font-mono text-slate-500 mt-2 truncate">
                      {selectedTxDetails.verification.bhs_model_version}
                    </p>
                  </div>

                  {/* BDS Score */}
                  <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
                    <div className="flex justify-between items-center text-[10px] uppercase font-bold text-slate-400">
                      <span>BDS Telemetry</span>
                      <span className="text-indigo-300 font-mono">
                        {selectedTxDetails.verification.bds_score != null
                          ? (selectedTxDetails.verification.bds_score * 100).toFixed(1) + '%'
                          : 'N/A'}
                      </span>
                    </div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                      <div
                        className="bg-indigo-400 h-full rounded-full transition-all"
                        style={{ width: `${(selectedTxDetails.verification.bds_score || 0) * 100}%` }}
                      />
                    </div>
                    <p className="text-[9px] font-mono text-slate-500 mt-2 truncate">
                      {selectedTxDetails.verification.bds_model_version}
                    </p>
                  </div>

                  {/* Unified Fusion Score */}
                  <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
                    <div className="flex justify-between items-center text-[10px] uppercase font-bold text-slate-400">
                      <span>Hybrid Fusion</span>
                      <span
                        className={`font-mono font-bold ${
                          (selectedTxDetails.verification.hybrid_score || 0) > 0.6
                            ? 'text-emerald-400'
                            : (selectedTxDetails.verification.hybrid_score || 0) > 0.4
                            ? 'text-amber-400'
                            : 'text-rose-400'
                        }`}
                      >
                        {selectedTxDetails.verification.hybrid_score != null
                          ? (selectedTxDetails.verification.hybrid_score * 100).toFixed(1) + '%'
                          : 'N/A'}
                      </span>
                    </div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all ${
                          (selectedTxDetails.verification.hybrid_score || 0) > 0.6
                            ? 'bg-emerald-400'
                            : (selectedTxDetails.verification.hybrid_score || 0) > 0.4
                            ? 'bg-amber-400'
                            : 'bg-rose-400'
                        }`}
                        style={{ width: `${(selectedTxDetails.verification.hybrid_score || 0) * 100}%` }}
                      />
                    </div>
                    <p className="text-[9px] font-mono text-slate-500 mt-2">
                      Risk Level:{' '}
                      <span
                        className={`font-bold ${
                          selectedTxDetails.verification.risk_level === 'LOW'
                            ? 'text-emerald-400'
                            : selectedTxDetails.verification.risk_level === 'MEDIUM'
                            ? 'text-amber-400'
                            : 'text-rose-400'
                        }`}
                      >
                        {selectedTxDetails.verification.risk_level}
                      </span>
                    </p>
                  </div>
                </div>

                {/* Gate 1 Static Hardware Outcome */}
                <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between text-xs">
                  <span className="text-slate-400">Gate 1 Hardware Identity Verdict:</span>
                  <span
                    className={`font-mono font-bold px-2 py-0.5 rounded text-[10px] ${
                      selectedTxDetails.verification.gate1_outcome === 'VERIFIED_MATCH'
                        ? 'bg-emerald-500/10 text-emerald-300 border border-emerald-500/30'
                        : selectedTxDetails.verification.gate1_outcome === 'AUTHORIZED_CHANGE'
                        ? 'bg-amber-500/10 text-amber-300 border border-amber-500/30'
                        : 'bg-rose-500/10 text-rose-300 border border-rose-500/30'
                    }`}
                  >
                    {selectedTxDetails.verification.gate1_outcome || 'NOT_EVALUATED'}
                  </span>
                </div>

                {/* Top Deviations / Anomaly Signals */}
                {Array.isArray(selectedTxDetails.verification.top_deviations) &&
                  selectedTxDetails.verification.top_deviations.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                        Feature Deviations & Anomaly Indicators
                      </p>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        {selectedTxDetails.verification.top_deviations.map((dev: any, i: number) => (
                          <div key={i} className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 text-xs">
                            <span className="font-mono text-cyan-300 font-semibold">{dev.feature || `Signal #${i + 1}`}</span>
                            <div className="flex justify-between text-[10px] text-slate-400 mt-1 font-mono">
                              <span>Sigma Shift: {dev.deviation_sigma ?? dev.z_score ?? '-'}</span>
                              <span>Observed: {dev.observed != null ? dev.observed.toFixed(3) : '-'}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
              </div>
            ) : (
              <div className="p-6 rounded-2xl bg-slate-900/40 border border-slate-800 text-center text-xs text-slate-500">
                No real-time biometric attempt was logged for this transaction (historical demo baseline or direct
                clearance).
              </div>
            )}

            {/* Decision Reason & Integrity Hash */}
            <div className="space-y-2 p-4 rounded-2xl bg-slate-900/40 border border-slate-800">
              <p className="text-[10px] uppercase font-bold text-slate-400">Formal Decision Reason</p>
              <p className="text-xs text-slate-200 bg-slate-950/70 p-3 rounded-xl border border-slate-800">
                {selectedTxDetails.transaction.decision_reason || 'Transaction cleared by baseline heuristics.'}
              </p>
              {selectedTxDetails.transaction.device_fingerprint && (
                <p className="text-[10px] font-mono text-slate-500 pt-1">
                  Device Fingerprint: {selectedTxDetails.transaction.device_fingerprint}
                </p>
              )}
            </div>

            {/* Modal Actions */}
            <div className="flex items-center justify-end gap-3 pt-2">
              {(selectedTxDetails.transaction.status === 'HOLD_FOR_REVIEW' ||
                selectedTxDetails.transaction.status === 'PENDING_VERIFICATION' ||
                selectedTxDetails.transaction.status === 'STEP_UP_REQUIRED') && (
                <>
                  <button
                    onClick={() => {
                      setRejectingTx(selectedTxDetails.transaction);
                      setSelectedTxDetails(null);
                    }}
                    className="px-4 py-2 rounded-xl bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 text-xs font-bold transition-all"
                  >
                    Reject Transfer
                  </button>
                  <button
                    onClick={() => void handleAcceptTransaction(selectedTxDetails.transaction.id)}
                    className="px-4 py-2 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/40 text-emerald-300 text-xs font-bold transition-all"
                  >
                    Approve & Settle
                  </button>
                </>
              )}
              <button
                onClick={() => setSelectedTxDetails(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Close
              </button>
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 2: REJECT TRANSACTION DIALOG */}
      {/* ------------------------------------------------------------------ */}
      {rejectingTx && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
          <div className="w-full max-w-md rounded-3xl bg-[#0b1120] border border-rose-500/40 shadow-2xl p-6 space-y-4">
            <div className="flex items-center gap-3 text-rose-400">
              <div className="w-10 h-10 rounded-2xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">Reject Wire Transfer</h3>
                <p className="text-[11px] font-mono text-slate-400">{rejectingTx.transaction_ref}</p>
              </div>
            </div>

            <p className="text-xs text-slate-300">
              You are rejecting a transfer of{' '}
              <strong className="text-white">${money(rejectingTx.amount)} {rejectingTx.currency}</strong> to{' '}
              <strong className="text-white">{rejectingTx.recipient_name}</strong>.
            </p>

            <div className="space-y-1.5">
              <label className="text-[10px] uppercase font-bold text-slate-400">Rejection Reason</label>
              <textarea
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                rows={3}
                className="w-full rounded-xl bg-slate-900 border border-slate-700 p-3 text-xs text-slate-100 focus:outline-none focus:border-rose-500/60"
                placeholder="State the compliance or fraud reason..."
              />
            </div>

            <div className="flex justify-end gap-2.5 pt-2">
              <button
                onClick={() => setRejectingTx(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={() => void handleRejectTransaction()}
                disabled={busy}
                className="px-4 py-2 rounded-xl bg-rose-500 hover:bg-rose-400 text-slate-950 text-xs font-bold transition-all"
              >
                Confirm Rejection
              </button>
            </div>
          </div>

          {/* ------------------------------------------------------------- */}
          {/* WAY 2: CARDHOLDER WORKSTATION STATIC HARDWARE AUDIT & MODE */}
          {/* ------------------------------------------------------------- */}
          <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-wide">
                    Workstation Static Hardware History & Dominant Component Inspector
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Analyzes hardware stability across all historical transactions under the active profile cycle
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Select Cardholder:</label>
                <select
                  value={selectedHwUserId}
                  onChange={(e) => setSelectedHwUserId(Number(e.target.value))}
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      #{u.id} {u.full_name || u.username} ({u.username})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedHwUserId !== '' && void loadHardwareHistory(Number(selectedHwUserId))}
                  disabled={loadingHardwareHistory}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
                  title="Refresh hardware history"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHardwareHistory ? 'animate-spin text-cyan-400' : ''}`} />
                </button>
              </div>
            </div>

            {loadingHardwareHistory && (
              <div className="py-8 flex items-center justify-center gap-2 text-xs text-slate-400">
                <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> Calculating hardware stability and dominant mode...
              </div>
            )}

            {!loadingHardwareHistory && hardwareHistory && (
              <div className="space-y-4">
                {/* Top Stability Score & Status Bar */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Consistency Score</p>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className="text-xl font-bold font-mono text-cyan-300">
                        {hardwareHistory.overall_hardware_consistency_pct}%
                      </span>
                      <span className="text-[10px] text-slate-500">stability index</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Hardware Verification Verdict</p>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold border ${
                          hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                        }`}
                      >
                        {hardwareHistory.hardware_verdict === 'VERIFIED_STABLE_WORKSTATION' ? (
                          <ShieldCheck className="w-3.5 h-3.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5" />
                        )}
                        {hardwareHistory.hardware_verdict}
                      </span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Current Profile Cycle</p>
                    <p className="text-lg font-bold font-mono text-slate-200 mt-1">
                      v{hardwareHistory.current_profile_version}.0 <span className="text-[10px] text-emerald-400 font-semibold">(ACTIVE)</span>
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800">
                    <p className="text-[10px] uppercase font-bold text-slate-400">Transactions Analyzed</p>
                    <p className="text-lg font-bold font-mono text-purple-300 mt-1">
                      {hardwareHistory.total_transactions_analyzed} <span className="text-[10px] text-slate-500 font-normal">in cycle</span>
                    </p>
                  </div>
                </div>

                {/* Component Swaps Warning Box if any */}
                {hardwareHistory.swaps_detected && hardwareHistory.swaps_detected.length > 0 && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                    <div className="flex items-center gap-2 text-rose-400 text-xs font-bold">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>CRITICAL ALERT: Hardware Component Swap / Replacement Detected!</span>
                    </div>
                    <p className="text-[11px] text-slate-300">
                      One or more past transactions exhibited a physical hardware signature that diverged from the cardholder's enrolled workstation:
                    </p>
                    <div className="space-y-1">
                      {hardwareHistory.swaps_detected.map((sw: any, idx: number) => (
                        <div key={idx} className="p-2 rounded-lg bg-black/40 text-[10px] font-mono text-slate-200 flex flex-wrap justify-between gap-2">
                          <span>{sw.tx_ref} ({sw.component})</span>
                          <span className="text-rose-300">Observed: {sw.observed}</span>
                          <span className="text-slate-500">Enrolled: {sw.enrolled}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dominant Hardware Mode Cards */}
                <div>
                  <p className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2">
                    Dominant (Most Repeated) Physical Hardware Profile:
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5">
                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Motherboard Serial</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.motherboard_serial.dominant_value}>
                        {hardwareHistory.dominant_profile.motherboard_serial.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.motherboard_serial.frequency_pct}% ({hardwareHistory.dominant_profile.motherboard_serial.occurrences}/{hardwareHistory.dominant_profile.motherboard_serial.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">SMBIOS Chassis UUID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.smbios_uuid.dominant_value}>
                        {hardwareHistory.dominant_profile.smbios_uuid.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.smbios_uuid.frequency_pct}% ({hardwareHistory.dominant_profile.smbios_uuid.occurrences}/{hardwareHistory.dominant_profile.smbios_uuid.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Primary GPU Adapter</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.gpu_names.dominant_value}>
                        {hardwareHistory.dominant_profile.gpu_names.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.gpu_names.frequency_pct}% ({hardwareHistory.dominant_profile.gpu_names.occurrences}/{hardwareHistory.dominant_profile.gpu_names.total})
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase font-semibold">Processor ID</p>
                      <p className="text-xs font-mono font-bold text-cyan-300 mt-0.5 truncate" title={hardwareHistory.dominant_profile.processor_id.dominant_value}>
                        {hardwareHistory.dominant_profile.processor_id.dominant_value}
                      </p>
                      <div className="flex justify-between items-center mt-2 text-[10px]">
                        <span className="text-slate-500">Frequency:</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {hardwareHistory.dominant_profile.processor_id.frequency_pct}% ({hardwareHistory.dominant_profile.processor_id.occurrences}/{hardwareHistory.dominant_profile.processor_id.total})
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Transaction History Evidence Log */}
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                    <span className="text-xs font-bold text-white">Historical Transaction Hardware Evidence</span>
                    <span className="text-[10px] font-mono text-slate-500">Cycle: v{hardwareHistory.current_profile_version}.0</span>
                  </div>

                  <div className="divide-y divide-slate-800/70 max-h-72 overflow-y-auto">
                    {hardwareHistory.history.length === 0 && (
                      <p className="p-4 text-xs text-slate-500">No transactions recorded under this profile cycle yet.</p>
                    )}
                    {hardwareHistory.history.map((h: any) => (
                      <div key={h.attempt_id} className="p-3 grid grid-cols-2 md:grid-cols-7 gap-2 items-center text-[11px] font-mono hover:bg-slate-900/40">
                        <span className="text-slate-200 font-bold truncate">{h.transaction_ref}</span>
                        <span className="text-slate-400">{h.amount != null ? `$${money(h.amount)}` : '-'}</span>
                        <span className={`font-bold ${h.decision === 'APPROVED' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {h.decision}
                        </span>
                        <span className="text-slate-300">
                          Gate 1: <strong className={h.gate1_outcome === 'VERIFIED_MATCH' ? 'text-emerald-300' : 'text-rose-300'}>{h.gate1_outcome}</strong>
                        </span>
                        <span className="text-cyan-300 truncate" title={h.observed_hardware.motherboard_serial}>
                          MB: {h.observed_hardware.motherboard_serial}
                        </span>
                        <span className="text-slate-400 truncate" title={h.observed_hardware.gpu_names}>
                          GPU: {h.observed_hardware.gpu_names}
                        </span>
                        <span className="text-right">
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${h.is_hardware_match ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}`}>
                            {h.is_hardware_match ? 'MATCH' : 'SWAPPED'}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 3: PROVISION ACCOUNT MODAL */}
      {/* ------------------------------------------------------------------ */}
      {createAccModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
          <form
            onSubmit={handleCreateAccount}
            className="w-full max-w-md rounded-3xl bg-[#0b1120] border border-slate-800 shadow-2xl p-6 space-y-4"
          >
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <CreditCard className="w-4 h-4 text-cyan-400" /> Provision Bank Account
              </h3>
              <button
                type="button"
                onClick={() => setCreateAccModalOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Account Owner</label>
                <select
                  value={newAccUserId}
                  onChange={(e) => setNewAccUserId(Number(e.target.value))}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.full_name} ({u.username}) - {u.role}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Account Type</label>
                <select
                  value={newAccType}
                  onChange={(e) => setNewAccType(e.target.value)}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                >
                  <option value="CHECKING">CHECKING</option>
                  <option value="SAVINGS">SAVINGS</option>
                  <option value="INVESTMENT">INVESTMENT</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Initial Balance (USD)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={newAccBalance}
                  onChange={(e) => setNewAccBalance(Number(e.target.value))}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                />
              </div>
            </div>

            <div className="flex justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setCreateAccModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={busy}
                className="px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold transition-all"
              >
                Create Account
              </button>
            </div>
          </form>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 4: ADD NEW ADMIN / USER MODAL */}
      {/* ------------------------------------------------------------------ */}
      {createUserModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
          <form
            onSubmit={handleCreateUser}
            className="w-full max-w-md rounded-3xl bg-[#0b1120] border border-purple-500/40 shadow-2xl p-6 space-y-4"
          >
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <UserPlus className="w-4 h-4 text-purple-400" /> Provision Admin or System User
              </h3>
              <button
                type="button"
                onClick={() => setCreateUserModalOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Role</label>
                <select
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value)}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-bold text-purple-300 focus:outline-none focus:border-purple-500/60"
                >
                  <option value="ADMIN">ADMIN (Full Security & Settlement Control)</option>
                  <option value="SUPERVISOR">SUPERVISOR (Governance & Review)</option>
                  <option value="CUSTOMER">CUSTOMER (Standard Banking)</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Username</label>
                <input
                  type="text"
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                  placeholder="e.g. ali alhawany 112"
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                />
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Password</label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                />
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Full Name</label>
                <input
                  type="text"
                  value={newFullName}
                  onChange={(e) => setNewFullName(e.target.value)}
                  placeholder="e.g. Ali Alhawany"
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                />
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Email Address</label>
                <input
                  type="email"
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  placeholder="e.g. ali.alhawany@apexbank.internal"
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                />
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">
                  Initial Checking Balance ($ USD)
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={newInitialBalance}
                  onChange={(e) => setNewInitialBalance(Number(e.target.value))}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  required
                />
              </div>
            </div>

            <div className="flex justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setCreateUserModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={busy}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold transition-all shadow-md shadow-purple-600/20"
              >
                Create Account
              </button>
            </div>
          </form>
        </div>
      )}

      {/* ------------------------------------------------------------- */}
      {/* WAY 1: UPDATE DETAILED FORENSIC INSPECTION MODAL */}
      {/* ------------------------------------------------------------- */}
      {selectedUpdateDetails && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-3xl rounded-2xl bg-[#0b1120] border border-slate-700 shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
            <div className="flex items-center justify-between p-4 border-b border-slate-800 bg-slate-900/60">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-purple-500/15 border border-purple-500/30 text-purple-300">
                  <SlidersHorizontal className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">
                    Profile Update Proposal #{selectedUpdateDetails.ledger_entry.id} Forensic Breakdown
                  </h3>
                  <p className="text-[11px] font-mono text-cyan-300">
                    User: {selectedUpdateDetails.ledger_entry.username} (#{selectedUpdateDetails.ledger_entry.user_id}) &bull; Transition: v{selectedUpdateDetails.ledger_entry.old_version ?? 1} &rarr; v{selectedUpdateDetails.ledger_entry.new_version ?? 2}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setSelectedUpdateDetails(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-4 overflow-y-auto text-xs">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5 text-[11px] font-mono">
                <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-slate-500 block text-[9px] uppercase">Profile Type</span>
                  <span className="text-slate-200 font-bold">{selectedUpdateDetails.ledger_entry.profile_type}</span>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-slate-500 block text-[9px] uppercase">Mean Shift</span>
                  <span className="text-cyan-300 font-bold">{selectedUpdateDetails.ledger_entry.max_mean_shift_sigma ?? '-'} &sigma;</span>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-slate-500 block text-[9px] uppercase">Delta Bound</span>
                  <span className="text-purple-300 font-bold">{selectedUpdateDetails.ledger_entry.delta_bound_sigma ?? '-'} &sigma;</span>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-slate-500 block text-[9px] uppercase">Status</span>
                  <span className={`font-bold ${selectedUpdateDetails.ledger_entry.status === 'PENDING_APPROVAL' ? 'text-amber-400' : 'text-emerald-400'}`}>
                    {selectedUpdateDetails.ledger_entry.status}
                  </span>
                </div>
              </div>

              {/* BHS Behavioral Feature Shift Matrix */}
              <div className="rounded-xl border border-slate-800 overflow-hidden">
                <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                  <span className="text-xs font-bold text-white flex items-center gap-1.5">
                    <Activity className="w-3.5 h-3.5 text-cyan-400" />
                    BHS Behavioral Dynamic Feature Shifts (Gate 2 Biometrics)
                  </span>
                  <span className="text-[10px] text-slate-500 font-mono">Baseline vs Candidate Pattern</span>
                </div>
                <div className="divide-y divide-slate-800/60 font-mono text-[11px]">
                  {selectedUpdateDetails.feature_shifts && selectedUpdateDetails.feature_shifts.length > 0 ? (
                    selectedUpdateDetails.feature_shifts.map((f: any) => (
                      <div key={f.key} className="px-3 py-2 grid grid-cols-4 gap-2 items-center">
                        <span className="text-slate-300">{f.label}</span>
                        <span className="text-slate-400">Baseline: {f.baseline_val != null ? `${f.baseline_val} ${f.unit}` : '-'}</span>
                        <span className="text-cyan-300">Observed: {f.observed_val != null ? `${f.observed_val} ${f.unit}` : '-'}</span>
                        <span className={`text-right font-bold ${f.shift_pct != null && Math.abs(f.shift_pct) > 20 ? 'text-amber-400' : 'text-emerald-400'}`}>
                          {f.shift_pct != null ? `${f.shift_pct > 0 ? '+' : ''}${f.shift_pct}%` : 'STABLE'}
                        </span>
                      </div>
                    ))
                  ) : (
                    <p className="p-3 text-slate-500">Standard behavioral parameters calibrated within expected sigma bounds.</p>
                  )}
                </div>
              </div>

              {/* BDS Hardware DNA Snapshot */}
              <div className="rounded-xl border border-slate-800 overflow-hidden">
                <div className="p-3 bg-slate-900/90 border-b border-slate-800 flex justify-between items-center">
                  <span className="text-xs font-bold text-white flex items-center gap-1.5">
                    <HardDrive className="w-3.5 h-3.5 text-purple-400" />
                    Static Hardware DNA & Telemetry (Gate 1 Validation)
                  </span>
                  <span className="text-[10px] text-slate-500 font-mono">Workstation Integrity</span>
                </div>
                <div className="p-3 grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px] font-mono">
                  <div className="space-y-1">
                    <span className="text-slate-500 block text-[10px]">Motherboard Serial:</span>
                    <span className="text-cyan-300 font-bold block truncate">
                      {selectedUpdateDetails.hardware_comparison?.observed?.motherboard_serial || selectedUpdateDetails.hardware_comparison?.enrolled?.motherboard_serial || 'NOT_EXTRACTED'}
                    </span>
                  </div>
                  <div className="space-y-1">
                    <span className="text-slate-500 block text-[10px]">SMBIOS UUID:</span>
                    <span className="text-cyan-300 font-bold block truncate">
                      {selectedUpdateDetails.hardware_comparison?.observed?.smbios_uuid || selectedUpdateDetails.hardware_comparison?.enrolled?.smbios_uuid || 'NOT_EXTRACTED'}
                    </span>
                  </div>
                  <div className="space-y-1">
                    <span className="text-slate-500 block text-[10px]">Primary GPU:</span>
                    <span className="text-slate-200 block truncate">
                      {selectedUpdateDetails.hardware_comparison?.observed?.gpu_names || selectedUpdateDetails.hardware_comparison?.enrolled?.gpu_names || 'Standard Display'}
                    </span>
                  </div>
                  <div className="space-y-1">
                    <span className="text-slate-500 block text-[10px]">RAM Usage / Telemetry:</span>
                    <span className="text-emerald-400 block">
                      Memory: {selectedUpdateDetails.hardware_comparison?.telemetry?.memory_usage ?? 58}% &bull; CPU Load: {selectedUpdateDetails.hardware_comparison?.telemetry?.cpu_load ?? 0.6}
                    </span>
                  </div>
                </div>
              </div>

              {/* Linked Transaction if any */}
              {selectedUpdateDetails.transaction && (
                <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 flex justify-between items-center text-xs font-mono">
                  <div>
                    <span className="text-slate-500 text-[10px] block">Triggering Transaction:</span>
                    <span className="text-slate-200 font-bold">{selectedUpdateDetails.transaction.transaction_ref} (${money(selectedUpdateDetails.transaction.amount)})</span>
                  </div>
                  <div className="text-right">
                    <span className="text-slate-500 text-[10px] block">Recipient:</span>
                    <span className="text-slate-300">{selectedUpdateDetails.transaction.recipient_name}</span>
                  </div>
                </div>
              )}
            </div>

            <div className="p-4 border-t border-slate-800 bg-slate-900/40 flex justify-end gap-2.5">
              <button
                onClick={() => setSelectedUpdateDetails(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Close
              </button>
              {selectedUpdateDetails.ledger_entry.status === 'PENDING_APPROVAL' && (
                <>
                  <button
                    onClick={async () => {
                      await runAction('Profile update rejected', () => api.admin.rejectProfileUpdate(selectedUpdateDetails.ledger_entry.id));
                      setSelectedUpdateDetails(null);
                    }}
                    className="px-4 py-2 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-300 text-xs font-bold hover:bg-rose-500/25 flex items-center gap-1.5"
                  >
                    <XCircle className="w-3.5 h-3.5" /> Reject Update
                  </button>
                  <button
                    onClick={async () => {
                      await runAction('Profile update approved', () => api.admin.approveProfileUpdate(selectedUpdateDetails.ledger_entry.id));
                      setSelectedUpdateDetails(null);
                    }}
                    className="px-4 py-2 rounded-xl bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 text-xs font-bold hover:bg-emerald-500/30 flex items-center gap-1.5"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Approve & Activate Version
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Busy Indicator */}
      {busy && (
        <p className="flex items-center justify-center gap-2 text-xs text-slate-500">
          <Loader2 className="w-3.5 h-3.5 animate-spin" /> Synchronizing banking & threat ledgers...
        </p>
      )}
    </div>
  );
};

export default AdminPage;
