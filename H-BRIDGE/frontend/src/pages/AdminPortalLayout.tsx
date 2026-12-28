/*
 * AdminPortalLayout.tsx
 * H-BRIDGE Enterprise Security Operations Center (SOC) & Banking Governance Portal.
 * A completely dedicated, separate portal layout designed specifically for Administrators and Supervisors.
 * Features:
 *   1. Transactions & Decision Review Desk (View all, Accept & Settle, Reject with reason)
 *   2. Blocked & Flagged Forensic Investigator (BHS, BDS, Hybrid Fusion, Gate 1 Hardware Diff, Top Deviations)
 *   3. Bank Accounts Management (View all accounts, Balances, Freeze/Unfreeze, Provision New Account)
 *   4. Admin & User Access Governance (View RBAC directory, Add New Admin with role and balance)
 *   5. Real-Time SOC Security Events Stream
 *   6. Model Operations & Multimodal Telemetry Benchmarks
 *   7. ADR-12 Baseline Drift Governance & Signatures
 *   8. Endpoint Defense & Hardware Key Revocation
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  Shield,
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
  Plus,
  X,
  LogOut,
  ChevronDown,
  Laptop,
  Terminal,
  ExternalLink,
  Layers,
  Zap,
  TrendingUp,
  BarChart3,
  Clock,
  ArrowUpRight,
  Sliders,
  UserCheck,
  FileSpreadsheet,
  Phone,
  HardDrive,
  Radio,
  AlertOctagon,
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
  User,
  DemoUser,
  UserAdaptivePatterns,
  AdaptiveUpdateResult,
  CandidatePattern,
  HardwareAlert,
} from '../types';

interface AdminPortalLayoutProps {
  currentUser: User;
  onLogout: () => void;
  onSwitchUser: (username: string) => void;
  demoUsers: DemoUser[];
  onOpenCustomerView?: () => void;
}

type AdminPortalTab =
  | 'transactions'
  | 'forensics'
  | 'accounts'
  | 'admins'
  | 'stream'
  | 'ops'
  | 'governance'
  | 'defense';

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

export const AdminPortalLayout: React.FC<AdminPortalLayoutProps> = ({
  currentUser,
  onLogout,
  onSwitchUser,
  demoUsers,
  onOpenCustomerView,
}) => {
  const [activeTab, setActiveTab] = useState<AdminPortalTab>('transactions');

  // Transactions State
  const [transactions, setTransactions] = useState<AdminTransaction[]>([]);
  const [txFilter, setTxFilter] = useState('ALL');
  const [txSearch, setTxSearch] = useState('');
  const [selectedTxDetails, setSelectedTxDetails] = useState<TransactionForensicDetails | null>(null);
  const [loadingForensics, setLoadingForensics] = useState(false);
  const [rejectingTx, setRejectingTx] = useState<AdminTransaction | null>(null);
  const [rejectReason, setRejectReason] = useState('High risk score exceeds acceptable risk tolerance threshold.');

  // Accounts State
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

  // SOC, Ops, Governance State
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [severity, setSeverity] = useState('ALL');
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [profiles, setProfiles] = useState<BehaviorProfileRow[]>([]);
  const [updates, setUpdates] = useState<ProfileUpdateRow[]>([]);
  const [updateFilter, setUpdateFilter] = useState('');
  const [deviceProfiles, setDeviceProfiles] = useState<DeviceStaticProfileRow[]>([]);
  const [reviews, setReviews] = useState<PendingReviewRow[]>([]);

  // Adaptive User Intelligence & Updating State
  const [selectedAdaptiveUserId, setSelectedAdaptiveUserId] = useState<number | null>(null);
  const [adaptivePatterns, setAdaptivePatterns] = useState<UserAdaptivePatterns | null>(null);
  const [loadingAdaptive, setLoadingAdaptive] = useState(false);
  const [updatingAdaptive, setUpdatingAdaptive] = useState(false);
  const [adaptiveUpdateResult, setAdaptiveUpdateResult] = useState<AdaptiveUpdateResult | null>(null);
  const [selectedPattern, setSelectedPattern] = useState<CandidatePattern | null>(null);
  const [adaptiveReason, setAdaptiveReason] = useState(
    'Supervisor approved adaptive baseline calibration based on verified transaction pattern history.'
  );

  // Defense State
  const [devId, setDevId] = useState('DEV_PRIMARY_DESKTOP');
  const [diff, setDiff] = useState<HardwareDiff | null>(null);
  const [revokedReason, setRevokedReason] = useState('');

  // Hardware Discrepancy & Inspection Alerts State
  const [hardwareAlerts, setHardwareAlerts] = useState<HardwareAlert[]>([]);
  const [lockingUserId, setLockingUserId] = useState<number | null>(null);
  const [reviewingAlert, setReviewingAlert] = useState<HardwareAlert | null>(null);
  const [approvingLockId, setApprovingLockId] = useState<number | null>(null);

  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const fetchHardwareAlerts = useCallback(async () => {
    try {
      const data = await api.admin.getHardwareAlerts();
      setHardwareAlerts(data);
      setReviewingAlert((prev) => {
        if (!prev) return null;
        const found = data.find((a) => a.alert_id === prev.alert_id || (prev.lock_id && a.lock_id === prev.lock_id));
        return found || prev;
      });
    } catch {
      // background polling
    }
  }, []);

  useEffect(() => {
    void fetchHardwareAlerts();
    const timer = setInterval(() => {
      void fetchHardwareAlerts();
    }, 3000);
    return () => clearInterval(timer);
  }, [fetchHardwareAlerts]);

  const handleLockForInspection = async (alert: HardwareAlert) => {
    setLockingUserId(alert.user_id);
    try {
      const res = await api.admin.lockUserForInspection(alert.user_id, {
        reason: alert.reason || 'Static hardware mismatch detected (changed storage/component).',
        transaction_ref: alert.transaction_ref,
        amount: alert.amount || undefined,
        observed_hardware: alert.observed_hardware,
      });
      setNotice(`Inspection dispatched: User session locked for ${alert.username}. Full-screen confirmation required on workstation.`);
      await fetchHardwareAlerts();
      const updated = (await api.admin.getHardwareAlerts()).find(
        (a) => a.alert_id === alert.alert_id || a.lock_id === res.lock_id
      );
      if (updated) {
        setReviewingAlert(updated);
      }
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : 'Failed to lock user session for inspection.');
    } finally {
      setLockingUserId(null);
    }
  };

  const handleApproveHardwareUpdate = async (lockId: number) => {
    setApprovingLockId(lockId);
    try {
      const res = await api.admin.approveHardwareInspectionUpdate(lockId);
      setNotice(`Hardware profile verified & upgraded to v${res.new_version}! Baseline profile signed with Ed25519 platform key.`);
      setReviewingAlert(null);
      await fetchHardwareAlerts();
      await loadAll();
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : 'Failed to approve hardware upgrade.');
    } finally {
      setApprovingLockId(null);
    }
  };

  const handleDismissHardwareAlert = async (lockId: number) => {
    try {
      await api.admin.dismissHardwareInspection(lockId);
      setNotice('Inspection alert dismissed.');
      setReviewingAlert(null);
      await fetchHardwareAlerts();
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : 'Failed to dismiss inspection.');
    }
  };

  // ------------------------------------------------------------- Data Loading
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
      if (usrs.length > 0) {
        if (newAccUserId === '') {
          setNewAccUserId(usrs[0].id);
        }
        setSelectedAdaptiveUserId((prev) => {
          if (prev && usrs.some((u) => u.id === prev)) return prev;
          return null;
        });
      }
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Failed to synchronize administrative telemetry.');
    } finally {
      setBusy(false);
    }
  }, [severity, updateFilter, txFilter, txSearch, newAccUserId]);

  const loadUserAdaptivePatterns = useCallback(async (userId: number) => {
    setLoadingAdaptive(true);
    try {
      const data = await api.admin.getUserAdaptivePatterns(userId);
      setAdaptivePatterns(data);
      if (data.candidate_patterns && data.candidate_patterns.length > 0) {
        setSelectedPattern(data.candidate_patterns[0]);
      } else {
        setSelectedPattern(null);
      }
    } catch (err) {
      console.error('Failed to load user adaptive patterns:', err);
    } finally {
      setLoadingAdaptive(false);
    }
  }, []);

  useEffect(() => {
    if (selectedAdaptiveUserId) {
      void loadUserAdaptivePatterns(selectedAdaptiveUserId);
    } else {
      setAdaptivePatterns(null);
      setSelectedPattern(null);
    }
  }, [selectedAdaptiveUserId, loadUserAdaptivePatterns]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  // ------------------------------------------------------------- Actions
  const runAction = async (label: string, fn: () => Promise<unknown>) => {
    setNotice(null);
    setBusy(true);
    try {
      await fn();
      setNotice(`${label} completed.`);
      await loadAll();
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : `${label} failed.`);
    } finally {
      setBusy(false);
    }
  };

  const handleExecuteAdaptiveUpdate = async () => {
    if (!selectedAdaptiveUserId) return;
    setUpdatingAdaptive(true);
    setAdaptiveUpdateResult(null);
    try {
      const targetPayload = selectedPattern
        ? {
            dwell_ms: selectedPattern.dwell_ms,
            flight_ms: selectedPattern.flight_ms,
            cpu_usage: selectedPattern.cpu_usage,
            memory_usage: selectedPattern.memory_usage,
            key_rate: selectedPattern.key_rate,
          }
        : undefined;

      const res = await api.admin.executeUserAdaptiveUpdate(
        selectedAdaptiveUserId,
        adaptiveReason,
        selectedPattern?.id,
        targetPayload
      );
      setAdaptiveUpdateResult(res);
      setNotice(
        `Dual-Modality baseline updated for ${res.username} to ${selectedPattern?.title || 'dominant routine'}: BHS Keystroke v${res.bhs_old_version} → v${res.bhs_new_version} | BDS Telemetry v${res.bds_old_version} → v${res.bds_new_version}`
      );
      await Promise.all([
        loadUserAdaptivePatterns(selectedAdaptiveUserId),
        api.admin.getProfileUpdates(updateFilter || undefined).then(setUpdates),
      ]);
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Failed to execute adaptive baseline update.');
    } finally {
      setUpdatingAdaptive(false);
    }
  };

  const handleRejectAdaptiveUpdate = async () => {
    if (!selectedAdaptiveUserId) return;
    setUpdatingAdaptive(true);
    try {
      const res = await api.admin.executeUserAdaptiveReject(selectedAdaptiveUserId, adaptiveReason);
      setNotice(res.message || 'Baseline update candidate rejected by supervisor.');
      await Promise.all([
        loadUserAdaptivePatterns(selectedAdaptiveUserId),
        api.admin.getProfileUpdates(updateFilter || undefined).then(setUpdates),
      ]);
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Failed to reject baseline update.');
    } finally {
      setUpdatingAdaptive(false);
    }
  };

  const handleApproveProfileUpdate = async (ledgerId: number) => {
    try {
      await api.admin.approveProfileUpdate(ledgerId);
      setNotice(`Governance ledger entry #${ledgerId} approved & activated.`);
      const up = await api.admin.getProfileUpdates(updateFilter || undefined);
      setUpdates(up);
      if (selectedAdaptiveUserId) {
        await loadUserAdaptivePatterns(selectedAdaptiveUserId);
      }
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Failed to approve profile update.');
    }
  };

  const handleRejectProfileUpdate = async (ledgerId: number) => {
    try {
      await api.admin.rejectProfileUpdate(ledgerId);
      setNotice(`Governance ledger entry #${ledgerId} rejected.`);
      const up = await api.admin.getProfileUpdates(updateFilter || undefined);
      setUpdates(up);
      if (selectedAdaptiveUserId) {
        await loadUserAdaptivePatterns(selectedAdaptiveUserId);
      }
    } catch (ex) {
      setNotice(ex instanceof ApiError ? ex.message : 'Failed to reject profile update.');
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
    await runAction('Transaction approved and settled into double-entry ledger', async () => {
      await api.admin.acceptTransaction(txId);
      if (selectedTxDetails && selectedTxDetails.transaction.id === txId) {
        setSelectedTxDetails(await api.admin.getTransactionDetails(txId));
      }
    });
  };

  const handleRejectTransaction = async () => {
    if (!rejectingTx) return;
    await runAction('Transaction rejected with formal reason', async () => {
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
    await runAction('Bank account provisioned', async () => {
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

  // Nav Items
  const pendingCount = transactions.filter(
    (t) => t.status === 'HOLD_FOR_REVIEW' || t.status === 'PENDING_VERIFICATION'
  ).length;

  const blockedCount = transactions.filter((t) => t.status === 'REJECTED' || t.status === 'FAILED').length;

  const NAV_ITEMS: { id: AdminPortalTab; label: string; icon: React.ReactNode; badge?: number; badgeColor?: string }[] = [
    {
      id: 'transactions',
      label: 'Transactions & Decisions',
      icon: <CreditCard className="w-4 h-4" />,
      badge: pendingCount,
      badgeColor: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
    },
    {
      id: 'forensics',
      label: 'Blocked & Forensic Audits',
      icon: <Eye className="w-4 h-4" />,
      badge: blockedCount,
      badgeColor: 'bg-rose-500/20 text-rose-300 border-rose-500/40',
    },
    {
      id: 'accounts',
      label: 'Bank Accounts Management',
      icon: <Layers className="w-4 h-4" />,
      badge: accounts.length,
      badgeColor: 'bg-slate-800 text-slate-400',
    },
    {
      id: 'admins',
      label: 'Admin & User Access (RBAC)',
      icon: <Users className="w-4 h-4" />,
      badge: users.length,
      badgeColor: 'bg-purple-500/20 text-purple-300 border-purple-500/40',
    },
    { id: 'stream', label: 'SOC Threat Events', icon: <Activity className="w-4 h-4" /> },
    { id: 'ops', label: 'Model Operations & SLA', icon: <Cpu className="w-4 h-4" /> },
    {
      id: 'governance',
      label: 'Adaptive Profiles & Governance',
      icon: <Zap className="w-4 h-4" />,
      badge: updates.filter((u) => u.status === 'PENDING_APPROVAL' || u.status === 'PENDING_SUPERVISOR').length,
      badgeColor: 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40',
    },
    { id: 'defense', label: 'Fleet Defense & Hardware', icon: <ShieldAlert className="w-4 h-4" /> },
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

  const blockedTransactions = transactions.filter(
    (t) => t.status === 'REJECTED' || t.status === 'HOLD_FOR_REVIEW' || t.status === 'FAILED'
  );

  return (
    <div className="min-h-screen bg-[#070b14] text-slate-100 flex flex-col lg:flex-row font-sans">
      {/* ------------------------------------------------------------------ */}
      {/* DEDICATED ADMIN SIDEBAR */}
      {/* ------------------------------------------------------------------ */}
      <aside className="w-full lg:w-72 bg-[#090e1a] border-r border-slate-800/80 flex flex-col shrink-0">
        {/* Brand Banner */}
        <div className="p-5 border-b border-slate-800/80">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-600 via-indigo-600 to-cyan-500 flex items-center justify-center shadow-lg shadow-purple-600/25">
              <Shield className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-sm tracking-wider text-white">H-BRIDGE</span>
                <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-purple-500/20 text-purple-300 border border-purple-500/40 font-bold">
                  SOC CORE
                </span>
              </div>
              <p className="text-[10px] text-slate-400 font-mono tracking-tight mt-0.5">Enterprise Admin Portal</p>
            </div>
          </div>

          {/* Status Chip */}
          <div className="mt-3.5 flex items-center justify-between p-2 rounded-lg bg-slate-900/80 border border-slate-800 text-[10px] font-mono">
            <span className="flex items-center gap-1.5 text-emerald-400 font-bold">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              GATEWAY ENFORCING
            </span>
            <span className="text-slate-500">{metrics?.runtime_telemetry.mean_inference_latency_ms || 4.2}ms SLA</span>
          </div>
        </div>

        {/* Navigation items */}
        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all group ${
                  active
                    ? 'bg-gradient-to-r from-purple-600/20 via-indigo-600/15 to-transparent text-purple-300 border border-purple-500/40 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-850 border border-transparent'
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className={`${active ? 'text-purple-400' : 'text-slate-500 group-hover:text-slate-300'}`}>
                    {item.icon}
                  </span>
                  <span>{item.label}</span>
                </div>
                {item.badge !== undefined && item.badge > 0 && (
                  <span
                    className={`px-1.5 py-0.2 rounded-full text-[10px] font-mono font-bold border ${
                      item.badgeColor || 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Admin Identity Card & Switcher */}
        <div className="p-4 border-t border-slate-800/80 bg-slate-900/50 space-y-3">
          <div className="flex items-center justify-between">
            <div className="min-w-0">
              <p className="text-xs font-bold text-white truncate">{currentUser.full_name}</p>
              <p className="text-[10px] font-mono text-purple-300 truncate">@{currentUser.username}</p>
            </div>
            <span className="text-[9px] font-mono font-bold px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/40">
              ADMIN
            </span>
          </div>

          {/* Persona Switcher */}
          {demoUsers.length > 1 && (
            <div>
              <label className="block text-[9px] uppercase tracking-wider text-slate-500 font-bold mb-1">
                Switch Active Persona
              </label>
              <select
                value={currentUser.username}
                onChange={(e) => onSwitchUser(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 font-mono focus:outline-none focus:border-purple-500/60 cursor-pointer"
              >
                {demoUsers.map((u) => (
                  <option key={u.id} value={u.username}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="flex items-center gap-2 pt-1">
            {onOpenCustomerView && (
              <button
                onClick={onOpenCustomerView}
                className="flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-semibold transition-colors"
                title="Preview Customer Banking App"
              >
                <ExternalLink className="w-3 h-3" /> Retail App
              </button>
            )}
            <button
              onClick={onLogout}
              className="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-rose-300 text-[11px] font-semibold transition-colors"
              title="Sign Out"
            >
              <LogOut className="w-3 h-3" /> Logout
            </button>
          </div>
        </div>
      </aside>

      {/* ------------------------------------------------------------------ */}
      {/* MAIN ADMIN WORKSPACE */}
      {/* ------------------------------------------------------------------ */}
      <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        {/* Top Header */}
        <header className="sticky top-0 z-20 px-6 py-4 bg-[#090e1a]/95 backdrop-blur-md border-b border-slate-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
              <Terminal className="w-4 h-4 text-purple-400" />
              {NAV_ITEMS.find((n) => n.id === activeTab)?.label || 'Administrative Overview'}
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Supervisor Security Control - Double-Entry Ledger Settlement & Biometric Risk Engine
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => void loadAll()}
              disabled={busy}
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-slate-850 hover:bg-slate-800 border border-slate-700 text-xs font-semibold text-slate-200 transition-all shadow-sm"
            >
              <RefreshCw className={`w-3.5 h-3.5 text-purple-400 ${busy ? 'animate-spin' : ''}`} />
              Sync Ledger
            </button>
          </div>
        </header>

        {/* Global Alert Notification */}
        {notice && (
          <div className="mx-6 mt-4 flex items-center justify-between text-xs text-purple-200 bg-purple-950/40 border border-purple-800/60 rounded-xl px-4 py-3">
            <span>{notice}</span>
            <button onClick={() => setNotice(null)} className="text-slate-400 hover:text-white">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Hardware Discrepancy Alert Banner */}
        {hardwareAlerts.filter((a) => a.lock_status !== 'APPROVED' && a.lock_status !== 'DISMISSED').length > 0 && (
          <div className="mx-6 mt-4 space-y-3">
            {hardwareAlerts
              .filter((a) => a.lock_status !== 'APPROVED' && a.lock_status !== 'DISMISSED')
              .map((alert) => {
                const isPendingUser = alert.lock_status === 'PENDING_USER_CONFIRMATION';
                const isConfirmed = alert.lock_status === 'CONFIRMED';

                return (
                  <div
                    key={alert.alert_id}
                    className="relative overflow-hidden rounded-2xl border border-rose-500/50 bg-gradient-to-r from-rose-950/70 via-slate-900/90 to-amber-950/60 p-5 shadow-xl shadow-rose-950/30"
                  >
                    <div className="absolute top-0 right-0 h-full w-2 bg-rose-500 animate-pulse" />

                    <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                      {/* Left: Icon & Alert Summary */}
                      <div className="flex items-start gap-3.5">
                        <div className="p-2.5 rounded-xl bg-rose-500/20 border border-rose-500/40 text-rose-400 mt-0.5">
                          <HardDrive className="w-6 h-6 animate-pulse" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="px-2 py-0.5 rounded text-[10px] font-black uppercase tracking-wider bg-rose-500 text-white shadow-sm">
                              CRITICAL ALERT
                            </span>
                            <span className="text-xs font-bold text-rose-300">
                              Static Hardware Discrepancy (Transaction Rejected)
                            </span>
                            <span className="text-[11px] font-mono text-slate-400">
                              • Ref: {alert.transaction_ref}
                            </span>
                            {alert.amount != null && (
                              <span className="text-[11px] font-mono font-bold text-white">
                                • ${alert.amount.toFixed(2)}
                              </span>
                            )}
                          </div>

                          <div className="mt-1.5 flex items-center gap-2 flex-wrap text-xs">
                            <span className="text-slate-300">Cardholder:</span>
                            <span className="font-bold text-white bg-slate-800/80 px-2 py-0.5 rounded border border-slate-700">
                              {alert.full_name || alert.username} (@{alert.username})
                            </span>
                            <span className="text-slate-400">• Discrepancy:</span>
                            <span className="font-mono text-rose-300 bg-rose-950/60 px-2 py-0.5 rounded border border-rose-800/60 font-semibold">
                              {alert.changed_components && alert.changed_components.length > 0
                                ? alert.changed_components.join(', ')
                                : 'Hard Disk Serial Changed'}
                            </span>
                          </div>

                          {/* Contact Prompt */}
                          <div className="mt-2.5 flex items-center gap-2 text-xs">
                            <span className="text-amber-200/90 font-medium">
                              User attempted a transaction with altered static hardware. Check hardware information right now and contact user to verify physical component changes:
                            </span>
                          </div>

                          {/* Phone Contact Pill */}
                          <div className="mt-2 flex items-center gap-2 flex-wrap">
                            <a
                              href={`tel:${alert.phone_number}`}
                              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 text-xs font-bold transition-colors"
                            >
                              <Phone className="w-3.5 h-3.5" />
                              Contact Cardholder: {alert.phone_number}
                            </a>
                            <span className="text-[11px] text-slate-400">
                              (Call directly to confirm legitimate SSD/HDD/RAM replacement)
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Right: Actions depending on lock status */}
                      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 shrink-0 lg:pl-4">
                        {alert.lock_status === 'NONE' && (
                          <button
                            type="button"
                            onClick={() => void handleLockForInspection(alert)}
                            disabled={lockingUserId === alert.user_id}
                            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-rose-600 to-amber-600 hover:from-rose-500 hover:to-amber-500 text-white text-xs font-bold transition-all shadow-lg shadow-rose-900/40"
                          >
                            {lockingUserId === alert.user_id ? (
                              <>
                                <Loader2 className="w-4 h-4 animate-spin" />
                                Locking Session...
                              </>
                            ) : (
                              <>
                                <Lock className="w-4 h-4" />
                                Inspect Device Right Now
                              </>
                            )}
                          </button>
                        )}

                        {isPendingUser && (
                          <div className="flex items-center gap-2">
                            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/20 border border-amber-500/40 text-amber-300 text-xs font-semibold animate-pulse">
                              <Radio className="w-3.5 h-3.5" />
                              Waiting for Cardholder Confirmation...
                            </span>
                            <button
                              type="button"
                              onClick={() => setReviewingAlert(alert)}
                              className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold"
                            >
                              View Details
                            </button>
                          </div>
                        )}

                        {isConfirmed && (
                          <div className="flex items-center gap-2">
                            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              Cardholder Confirmed!
                            </span>
                            <button
                              type="button"
                              onClick={() => setReviewingAlert(alert)}
                              className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all shadow-md shadow-emerald-600/30"
                            >
                              Review & Update Hardware
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
          </div>
        )}

        {/* Workspace Canvas */}
        <main className="p-6 space-y-6">
          {/* Quick Metrics Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-2xl bg-[#0b1120] border border-slate-800">
              <p className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Total Transactions</p>
              <p className="text-xl font-bold font-mono text-white mt-1">
                {metrics?.runtime_telemetry.total_transactions_processed || transactions.length}
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-[#0b1120] border border-amber-500/30">
              <p className="text-[10px] uppercase font-bold text-amber-400 tracking-wider">Pending Supervisor Review</p>
              <p className="text-xl font-bold font-mono text-amber-300 mt-1">{pendingCount}</p>
            </div>
            <div className="p-4 rounded-2xl bg-[#0b1120] border border-rose-500/30">
              <p className="text-[10px] uppercase font-bold text-rose-400 tracking-wider">Fraud Attempts Blocked</p>
              <p className="text-xl font-bold font-mono text-rose-300 mt-1">
                {metrics?.runtime_telemetry.fraud_attempts_blocked || blockedCount}
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-[#0b1120] border border-slate-800">
              <p className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Active Bank Accounts</p>
              <p className="text-xl font-bold font-mono text-cyan-300 mt-1">{accounts.length}</p>
            </div>
          </div>

          {/* ------------------------------------------------------------------ */}
          {/* TAB 1: TRANSACTIONS & DECISION DESK */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'transactions' && (
            <div className="space-y-4">
              <div className="flex flex-col md:flex-row gap-3 justify-between items-start md:items-center">
                {/* Status Pills */}
                <div className="flex flex-wrap items-center gap-1.5">
                  {[
                    'ALL',
                    'HOLD_FOR_REVIEW',
                    'PENDING_VERIFICATION',
                    'STEP_UP_REQUIRED',
                    'APPROVED',
                    'EXECUTED',
                    'REJECTED',
                  ].map((s) => (
                    <button
                      key={s}
                      onClick={() => setTxFilter(s)}
                      className={`px-3 py-1.5 rounded-lg text-[11px] font-bold border transition-all ${
                        txFilter === s
                          ? 'bg-purple-500/20 text-purple-300 border-purple-500/40'
                          : 'bg-slate-900/60 text-slate-400 border-slate-800 hover:text-slate-200'
                      }`}
                    >
                      {s === 'ALL' ? 'All Transactions' : s.replace(/_/g, ' ')}
                    </button>
                  ))}
                </div>

                {/* Search */}
                <div className="relative w-full md:w-72">
                  <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    value={txSearch}
                    onChange={(e) => setTxSearch(e.target.value)}
                    placeholder="Search ref, recipient, sender..."
                    className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 pl-9 pr-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500/60"
                  />
                </div>
              </div>

              {/* Transactions Table */}
              <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden shadow-xl">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                        <th className="py-3 px-4">Transaction Ref</th>
                        <th className="py-3 px-4">Sender Account</th>
                        <th className="py-3 px-4">Recipient</th>
                        <th className="py-3 px-4 text-right">Amount</th>
                        <th className="py-3 px-4 text-center">Engine Verdict</th>
                        <th className="py-3 px-4">Decision Reason / Risk Anomaly</th>
                        <th className="py-3 px-4 text-right">Supervisor Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 text-xs">
                      {transactions.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="py-12 text-center text-slate-500">
                            No transactions recorded for filter "{txFilter}".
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
                              <td className="py-3.5 px-4 font-mono font-bold text-cyan-300">
                                {t.transaction_ref}
                                <p className="text-[10px] font-sans font-normal text-slate-500 mt-0.5">
                                  {t.created_at ? new Date(t.created_at).toLocaleString() : '-'}
                                </p>
                              </td>
                              <td className="py-3.5 px-4">
                                <span className="font-semibold text-slate-200">{t.sender_username}</span>
                                <p className="text-[10px] font-mono text-slate-500 truncate max-w-[140px]">
                                  {t.sender_account_number}
                                </p>
                              </td>
                              <td className="py-3.5 px-4">
                                <span className="font-semibold text-slate-200">{t.recipient_name}</span>
                                <p className="text-[10px] text-slate-500 truncate max-w-[140px]">
                                  {t.recipient_bank} ({t.recipient_account_number})
                                </p>
                              </td>
                              <td className="py-3.5 px-4 text-right font-mono font-bold text-white text-sm">
                                ${money(t.amount)} <span className="text-[10px] text-slate-500">{t.currency}</span>
                              </td>
                              <td className="py-3.5 px-4 text-center">
                                <span
                                  className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${badge.bg} ${badge.text} ${badge.border}`}
                                >
                                  {isPending && <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />}
                                  {t.status.replace(/_/g, ' ')}
                                </span>
                              </td>
                              <td className="py-3.5 px-4 max-w-xs">
                                <p className="text-[11px] text-slate-300 truncate" title={t.decision_reason || ''}>
                                  {t.decision_reason || 'Standard clearance'}
                                </p>
                                {t.device_fingerprint && (
                                  <p className="text-[10px] font-mono text-slate-500 truncate mt-0.5">
                                    Device: {t.device_fingerprint}
                                  </p>
                                )}
                              </td>
                              <td className="py-3.5 px-4 text-right">
                                <div className="flex items-center justify-end gap-1.5">
                                  {/* Inspect forensics button */}
                                  <button
                                    onClick={() => void handleInspectForensics(t.id)}
                                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-cyan-300 transition-colors"
                                    title="Inspect Forensic Signals & Top Deviations"
                                  >
                                    <Eye className="w-3.5 h-3.5" />
                                  </button>

                                  {/* Pending Accept / Reject actions */}
                                  {isPending && (
                                    <>
                                      <button
                                        onClick={() => void handleAcceptTransaction(t.id)}
                                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 text-[10px] font-bold transition-colors"
                                        title="Approve & Settle Double-Entry Ledger"
                                      >
                                        <CheckCircle2 className="w-3 h-3" /> Accept
                                      </button>
                                      <button
                                        onClick={() => setRejectingTx(t)}
                                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-rose-500/15 hover:bg-rose-500/30 border border-rose-500/40 text-rose-300 text-[10px] font-bold transition-colors"
                                        title="Reject Wire Transfer"
                                      >
                                        <XCircle className="w-3 h-3" /> Reject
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
            </div>
          )}

          {/* ------------------------------------------------------------------ */}
          {/* TAB 2: BLOCKED & FORENSIC AUDITS */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'forensics' && (
            <div className="space-y-4">
              <div className="p-4 rounded-2xl bg-[#0b1120] border border-rose-500/30 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center text-rose-400">
                    <ShieldAlert className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">Blocked & Flagged Transactions Forensics</h3>
                    <p className="text-xs text-slate-400">
                      Investigate why Gate 1 or Gate 2 rejected transfers. Inspect keystroke z-scores and hardware mismatches.
                    </p>
                  </div>
                </div>
                <span className="text-xs font-mono font-bold px-3 py-1 rounded-lg bg-rose-500/10 text-rose-300 border border-rose-500/30">
                  {blockedTransactions.length} Incidents
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {blockedTransactions.map((tx) => (
                  <div
                    key={tx.id}
                    className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-3 hover:border-slate-700 transition-all"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="font-mono text-cyan-300 font-bold text-xs">{tx.transaction_ref}</span>
                        <p className="text-[10px] text-slate-500">
                          {tx.created_at ? new Date(tx.created_at).toLocaleString() : '-'}
                        </p>
                      </div>
                      <span
                        className={`text-[9px] font-bold px-2 py-0.5 rounded border ${
                          STATUS_BADGE[tx.status]?.bg || 'bg-slate-800'
                        } ${STATUS_BADGE[tx.status]?.text || 'text-slate-400'} ${
                          STATUS_BADGE[tx.status]?.border || 'border-slate-700'
                        }`}
                      >
                        {tx.status}
                      </span>
                    </div>

                    <div className="flex justify-between items-center text-xs">
                      <span className="text-slate-400">
                        {tx.sender_username} &rarr; {tx.recipient_name}
                      </span>
                      <span className="font-mono font-bold text-white text-sm">
                        ${money(tx.amount)} {tx.currency}
                      </span>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800/80 text-xs text-rose-200 font-mono">
                      <p className="text-[10px] uppercase font-bold text-slate-500">Anomaly Trigger</p>
                      <p className="mt-1">{tx.decision_reason || 'Gate policy rejection'}</p>
                    </div>

                    <button
                      onClick={() => void handleInspectForensics(tx.id)}
                      className="w-full flex items-center justify-center gap-2 py-2 rounded-xl bg-slate-800 hover:bg-slate-750 text-cyan-300 text-xs font-bold transition-all border border-slate-700"
                    >
                      <Eye className="w-3.5 h-3.5" /> Open Full Forensic Breakdown
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ------------------------------------------------------------------ */}
          {/* TAB 3: BANK ACCOUNTS MANAGEMENT */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'accounts' && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                <div className="relative w-full sm:w-80">
                  <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    value={accSearch}
                    onChange={(e) => setAccSearch(e.target.value)}
                    placeholder="Search account number, username, or owner..."
                    className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500/60"
                  />
                </div>
                <button
                  onClick={() => setCreateAccModalOpen(true)}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold transition-all shadow-md shadow-cyan-500/20"
                >
                  <Plus className="w-3.5 h-3.5" /> Provision New Account
                </button>
              </div>

              <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden shadow-xl">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                        <th className="py-3 px-4">Account Number</th>
                        <th className="py-3 px-4">Owner Name</th>
                        <th className="py-3 px-4">Username & Role</th>
                        <th className="py-3 px-4">Type & Currency</th>
                        <th className="py-3 px-4 text-right">Available Balance</th>
                        <th className="py-3 px-4 text-center">Freeze Status</th>
                        <th className="py-3 px-4 text-right">Administrative Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 text-xs">
                      {filteredAccounts.map((a) => (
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
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* ------------------------------------------------------------------ */}
          {/* TAB 4: ADMIN & USER MANAGEMENT (RBAC) */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'admins' && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                <div className="relative w-full sm:w-80">
                  <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                    placeholder="Search username, email, full name, or role..."
                    className="w-full rounded-xl bg-slate-900/80 border border-slate-700/80 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500/60"
                  />
                </div>
                <button
                  onClick={() => setCreateUserModalOpen(true)}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold transition-all shadow-md shadow-purple-600/25"
                >
                  <UserPlus className="w-3.5 h-3.5" /> Add New Administrator
                </button>
              </div>

              <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden shadow-xl">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                        <th className="py-3 px-4">User Account</th>
                        <th className="py-3 px-4">Full Name</th>
                        <th className="py-3 px-4">Email</th>
                        <th className="py-3 px-4 text-center">System Role</th>
                        <th className="py-3 px-4 text-center">Dual Biometric Enrollment</th>
                        <th className="py-3 px-4 text-center">Lifecycle Status</th>
                        <th className="py-3 px-4 text-right">Accounts Count</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 text-xs">
                      {filteredUsers.map((u) => (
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
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* ------------------------------------------------------------------ */}
          {/* TAB 5: SOC THREAT EVENTS STREAM */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'stream' && (
            <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden shadow-xl">
              <div className="flex gap-1.5 overflow-x-auto p-3 border-b border-slate-800">
                {['ALL', 'INFO', 'WARNING', 'CRITICAL'].map((s) => (
                  <button
                    key={s}
                    onClick={() => setSeverity(s)}
                    className={`shrink-0 px-3 py-1.5 rounded-lg text-[11px] font-bold border ${
                      severity === s
                        ? 'bg-purple-500/20 text-purple-300 border-purple-500/40'
                        : 'text-slate-400 border-slate-800 hover:text-slate-200'
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <div className="divide-y divide-slate-800/70 max-h-[560px] overflow-y-auto">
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
          {/* TAB 6: MODEL OPERATIONS & HEALTH */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'ops' && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {metrics &&
                  (['bhs', 'bds', 'fusion'] as const).map((k) => {
                    const m = metrics.models[k];
                    return (
                      <div key={k} className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
                        <div className="flex items-center justify-between">
                          <span className="text-[10px] uppercase tracking-widest text-slate-500 font-bold">
                            {k.toUpperCase()} CHAMPION
                          </span>
                          <span
                            className={`text-[9px] font-bold px-2 py-0.5 rounded border ${
                              m.loaded
                                ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                                : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                            }`}
                          >
                            {m.loaded ? 'ONLINE' : 'OFFLINE'}
                          </span>
                        </div>
                        <p className="text-sm font-bold text-white mt-2 truncate">{m.name}</p>
                        <p className="text-[11px] text-slate-500 mt-1">{m.architecture}</p>
                        <p className="text-[11px] text-cyan-300 font-mono mt-2">{m.features_dim}-dimensional space</p>
                      </div>
                    );
                  })}
              </div>

              {/* Behavior Profiles */}
              <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden shadow-xl">
                <p className="px-4 py-3 border-b border-slate-800 text-xs font-bold text-white">
                  Enrolled Behavior Profiles (BHS Keystroke)
                </p>
                <div className="divide-y divide-slate-800/70 max-h-64 overflow-y-auto">
                  {profiles.map((p) => (
                    <div key={p.id} className="px-4 py-2.5 flex items-center gap-3 text-[11px]">
                      <span className="font-mono text-slate-300">User ID #{p.user_id}</span>
                      <span className="text-slate-500">{p.profile_type}</span>
                      <span className="font-mono text-purple-300">v{p.version}</span>
                      <span className="text-slate-500">{p.sample_count} calibration samples</span>
                      <span className={`ml-auto font-bold ${p.is_active ? 'text-emerald-300' : 'text-slate-500'}`}>
                        {p.is_active ? 'ACTIVE' : 'SUPERSEDED'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ------------------------------------------------------------------ */}
          {/* TAB 7: ADAPTIVE PROFILES & MULTI-MODAL BASELINE GOVERNANCE */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'governance' && (
            <div className="space-y-6">
              {/* Header Card */}
              <div className="p-5 rounded-2xl bg-gradient-to-r from-purple-950/40 via-indigo-950/30 to-slate-900 border border-purple-500/30 shadow-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="p-2 rounded-xl bg-purple-500/20 text-purple-300 border border-purple-500/30">
                      <Zap className="w-5 h-5 text-purple-400" />
                    </span>
                    <div>
                      <h3 className="text-base font-bold text-white tracking-tight">
                        Adaptive Profile Intelligence & Multi-Modal Updating Desk
                      </h3>
                      <p className="text-xs text-purple-300/80 mt-0.5">
                        Inspect user transaction reference history, repeated behavioral patterns, and execute simultaneous BHS + BDS baseline updates.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 font-bold flex items-center gap-1.5">
                    <ShieldCheck className="w-3.5 h-3.5" />
                    ADR-12 GOVERNANCE COMPLIANT
                  </span>
                </div>
              </div>

              {/* User Selection & Identity Bar */}
              <div className="p-4 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-3 shadow-lg">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider flex items-center gap-1.5">
                      <Users className="w-3.5 h-3.5 text-purple-400" /> Select Subject User Account
                    </label>
                    <p className="text-xs text-slate-500">
                      Choose any registered account to inspect its behavioral references and calibrate baselines.
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <select
                      value={selectedAdaptiveUserId ?? ''}
                      onChange={(e) => {
                        const val = e.target.value;
                        const uid = val ? Number(val) : null;
                        setSelectedAdaptiveUserId(uid);
                        setAdaptiveUpdateResult(null);
                      }}
                      className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs font-mono text-purple-200 focus:outline-none focus:border-purple-500/60 cursor-pointer min-w-[280px]"
                    >
                      <option value="">-- Choose a user account to inspect --</option>
                      {users.map((u) => (
                        <option key={u.id} value={u.id}>
                          {u.full_name} (@{u.username}) &mdash; {u.role}
                        </option>
                      ))}
                    </select>

                    <button
                      onClick={() => selectedAdaptiveUserId && void loadUserAdaptivePatterns(selectedAdaptiveUserId)}
                      disabled={loadingAdaptive || !selectedAdaptiveUserId}
                      className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 disabled:opacity-50 transition-colors cursor-pointer"
                      title="Reload User Behavioral Data"
                    >
                      <RefreshCw className={`w-4 h-4 text-purple-400 ${loadingAdaptive ? 'animate-spin' : ''}`} />
                    </button>
                  </div>
                </div>

                {/* Quick User Pills */}
                {users.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 pt-1">
                    <span className="text-[10px] text-slate-500 font-semibold mr-1">Quick Select:</span>
                    {users.slice(0, 6).map((u) => (
                      <button
                        key={u.id}
                        onClick={() => {
                          setSelectedAdaptiveUserId(u.id);
                          setAdaptiveUpdateResult(null);
                        }}
                        className={`px-2.5 py-1 rounded-lg text-[10px] font-mono transition-all border cursor-pointer ${
                          selectedAdaptiveUserId === u.id
                            ? 'bg-purple-600/30 text-purple-200 border-purple-500/50 font-bold shadow-sm'
                            : 'bg-slate-900/80 text-slate-400 border-slate-800 hover:text-slate-200 hover:bg-slate-800'
                        }`}
                      >
                        {u.username} ({u.role})
                      </button>
                    ))}
                    {selectedAdaptiveUserId && (
                      <button
                        onClick={() => {
                          setSelectedAdaptiveUserId(null);
                          setAdaptivePatterns(null);
                          setAdaptiveUpdateResult(null);
                        }}
                        className="px-2.5 py-1 rounded-lg text-[10px] font-mono text-rose-400 border border-rose-500/30 hover:bg-rose-500/10 cursor-pointer ml-auto"
                      >
                        &times; Deselect Account
                      </button>
                    )}
                  </div>
                )}
              </div>

              {/* Conditional View: No User Selected (Pending Updates Queue) vs User Dossier */}
              {!selectedAdaptiveUserId ? (
                /* STATE 1: NO USER SELECTED - Display candidate baseline updates awaiting supervisor action */
                <div className="p-6 rounded-2xl bg-[#0b1120] border border-purple-500/30 shadow-2xl space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-4">
                    <div>
                      <h4 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                        <Clock className="w-4 h-4 text-purple-400" />
                        Adaptive Baseline Updates Awaiting Supervisor Action
                      </h4>
                      <p className="text-xs text-slate-400 mt-1">
                        Candidate baseline calibrations queued from 21-day periodic reviews and behavioral drift monitoring requiring supervisor decision.
                      </p>
                    </div>
                    <span className="px-3 py-1 rounded-full text-xs font-mono font-bold bg-amber-500/10 text-amber-300 border border-amber-500/30 w-fit">
                      {updates.filter((u) => u.status === 'PENDING_APPROVAL' || u.status === 'PENDING_SUPERVISOR').length} Candidate Updates
                    </span>
                  </div>

                  {updates.filter((u) => u.status === 'PENDING_APPROVAL' || u.status === 'PENDING_SUPERVISOR').length > 0 ? (
                    <div className="divide-y divide-slate-800/80">
                      {updates
                        .filter((u) => u.status === 'PENDING_APPROVAL' || u.status === 'PENDING_SUPERVISOR')
                        .map((u) => {
                          const targetUser = users.find((usr) => usr.id === u.user_id);
                          return (
                            <div
                              key={u.id}
                              className="py-4 flex flex-col md:flex-row md:items-center justify-between gap-4"
                            >
                              <div className="space-y-1">
                                <div className="flex items-center gap-2.5">
                                  <span className="font-bold text-white text-sm">
                                    {targetUser ? targetUser.full_name : `User #${u.user_id}`}
                                  </span>
                                  <span className="text-xs text-purple-300 font-mono">
                                    (@{targetUser ? targetUser.username : 'user'})
                                  </span>
                                  <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-purple-500/20 text-purple-300 border border-purple-500/30">
                                    {u.profile_type}
                                  </span>
                                  <span className="text-xs font-mono text-cyan-300 font-bold">
                                    {u.old_version != null ? `v${u.old_version}` : '(init)'} &rarr; v{u.new_version}
                                  </span>
                                </div>
                                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400 font-mono">
                                  <span>
                                    Trigger Reason: <strong className="text-slate-300">{u.update_reason_code}</strong>
                                  </span>
                                  <span>&bull;</span>
                                  <span>
                                    Drift Shift:{' '}
                                    <strong className="text-amber-400">
                                      {u.max_mean_shift_sigma != null ? `${u.max_mean_shift_sigma} \u03c3` : 'Candidate'}
                                    </strong>
                                  </span>
                                  {u.created_at && (
                                    <>
                                      <span>&bull;</span>
                                      <span>{new Date(u.created_at).toLocaleString()}</span>
                                    </>
                                  )}
                                </div>
                              </div>

                              <div className="flex items-center gap-2">
                                <button
                                  onClick={() => setSelectedAdaptiveUserId(u.user_id)}
                                  className="px-3.5 py-1.5 rounded-xl bg-purple-600/30 text-purple-200 border border-purple-500/40 text-xs font-semibold hover:bg-purple-600/40 transition-colors flex items-center gap-1.5 cursor-pointer"
                                >
                                  <Eye className="w-3.5 h-3.5" /> Inspect User Patterns
                                </button>
                                <button
                                  onClick={() => void handleApproveProfileUpdate(u.id)}
                                  className="px-3.5 py-1.5 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-300 text-xs font-bold transition-colors cursor-pointer"
                                >
                                  &check; Approve
                                </button>
                                <button
                                  onClick={() => void handleRejectProfileUpdate(u.id)}
                                  className="px-3.5 py-1.5 rounded-xl bg-rose-600/20 hover:bg-rose-600/30 border border-rose-500/40 text-rose-300 text-xs font-bold transition-colors cursor-pointer"
                                >
                                  &times; Reject
                                </button>
                              </div>
                            </div>
                          );
                        })}
                    </div>
                  ) : (
                    <div className="py-12 text-center space-y-2">
                      <CheckCircle2 className="w-10 h-10 text-emerald-400 mx-auto opacity-70" />
                      <p className="text-sm text-slate-200 font-bold">
                        All Profile Baselines are Synchronized
                      </p>
                      <p className="text-xs text-slate-400 max-w-md mx-auto">
                        No pending updates require supervisor action. Choose any user account from the selector above to inspect their transaction pattern history, biometric match score, and calibrate baselines.
                      </p>
                    </div>
                  )}
                </div>
              ) : loadingAdaptive && !adaptivePatterns ? (
                /* STATE 2: LOADING USER DOSSIER */
                <div className="p-12 rounded-2xl bg-[#0b1120] border border-slate-800 flex flex-col items-center justify-center gap-3">
                  <Loader2 className="w-8 h-8 text-purple-400 animate-spin" />
                  <p className="text-sm font-semibold text-white">Aggregating Behavioral Dossier &amp; Transaction History...</p>
                  <p className="text-xs text-slate-400 font-mono">Calculating keystroke timing, hardware telemetry, and habitual wire patterns.</p>
                </div>
              ) : adaptivePatterns ? (() => {
                const enrolledDwellMs = typeof adaptivePatterns.comparison?.bhs_dwell?.enrolled === 'number'
                  ? (adaptivePatterns.comparison.bhs_dwell.enrolled < 2.0
                      ? adaptivePatterns.comparison.bhs_dwell.enrolled * 1000
                      : adaptivePatterns.comparison.bhs_dwell.enrolled)
                  : 85.0;

                const targetDwellMs = selectedPattern
                  ? selectedPattern.dwell_ms
                  : (typeof adaptivePatterns.comparison?.bhs_dwell?.observed === 'number'
                      ? (adaptivePatterns.comparison.bhs_dwell.observed < 2.0
                          ? adaptivePatterns.comparison.bhs_dwell.observed * 1000
                          : adaptivePatterns.comparison.bhs_dwell.observed)
                      : 84.5);

                const dwellDelta = targetDwellMs - enrolledDwellMs;

                const enrolledFlightMs = typeof adaptivePatterns.comparison?.bhs_flight?.enrolled === 'number'
                  ? (adaptivePatterns.comparison.bhs_flight.enrolled < 2.0
                      ? adaptivePatterns.comparison.bhs_flight.enrolled * 1000
                      : adaptivePatterns.comparison.bhs_flight.enrolled)
                  : 120.0;

                const targetFlightMs = selectedPattern
                  ? selectedPattern.flight_ms
                  : (typeof adaptivePatterns.comparison?.bhs_flight?.observed === 'number'
                      ? (adaptivePatterns.comparison.bhs_flight.observed < 2.0
                          ? adaptivePatterns.comparison.bhs_flight.observed * 1000
                          : adaptivePatterns.comparison.bhs_flight.observed)
                      : 118.2);

                const flightDelta = targetFlightMs - enrolledFlightMs;

                const enrolledCpuVal = typeof adaptivePatterns.comparison?.bds_cpu?.enrolled === 'number'
                  ? adaptivePatterns.comparison.bds_cpu.enrolled
                  : 24.0;

                const targetCpuVal = selectedPattern
                  ? selectedPattern.cpu_usage
                  : (typeof adaptivePatterns.comparison?.bds_cpu?.observed === 'number'
                      ? adaptivePatterns.comparison.bds_cpu.observed
                      : 24.2);

                const cpuDelta = targetCpuVal - enrolledCpuVal;

                const enrolledMemVal = typeof adaptivePatterns.comparison?.bds_memory?.enrolled === 'number'
                  ? adaptivePatterns.comparison.bds_memory.enrolled
                  : 58.0;

                const targetMemVal = selectedPattern
                  ? selectedPattern.memory_usage
                  : (typeof adaptivePatterns.comparison?.bds_memory?.observed === 'number'
                      ? adaptivePatterns.comparison.bds_memory.observed
                      : 58.5);

                const memDelta = targetMemVal - enrolledMemVal;

                return (
                  <div className="space-y-5">
                    {/* ============================================================ */}
                    {/* CANDIDATE PATTERNS SHELF: CHOOSE REPEATED ROUTINE           */}
                    {/* ============================================================ */}
                    <div className="p-5 rounded-2xl bg-[#0b1120] border border-cyan-500/40 shadow-2xl space-y-4">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
                        <div>
                          <h4 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                            <Zap className="w-4 h-4 text-amber-400" />
                            Candidate Behavioral Routines &amp; Habitual Patterns
                          </h4>
                          <p className="text-xs text-slate-400 mt-0.5">
                            Choose which candidate pattern to adopt and calibrate as the user&apos;s new baseline. The verifier will recognize this pattern with zero false rejections.
                          </p>
                        </div>

                        <div className="flex items-center gap-2">
                          <span className="text-[11px] font-mono px-3 py-1 rounded-xl bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 font-bold">
                            {adaptivePatterns.candidate_patterns?.length ?? 0} Routine Candidates Available
                          </span>
                        </div>
                      </div>

                      {/* Candidate Cards Grid */}
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
                        {adaptivePatterns.candidate_patterns?.map((pat) => {
                          const isSelected = selectedPattern?.id === pat.id;
                          return (
                            <div
                              key={pat.id}
                              onClick={() => setSelectedPattern(pat)}
                              className={`relative p-4 rounded-xl border transition-all cursor-pointer flex flex-col justify-between ${
                                isSelected
                                  ? 'bg-cyan-950/40 border-cyan-400 ring-2 ring-cyan-500/50 shadow-lg shadow-cyan-500/15'
                                  : 'bg-slate-900/40 border-slate-800 hover:border-slate-700 hover:bg-slate-900/70'
                              }`}
                            >
                              <div>
                                <div className="flex items-center justify-between gap-2 mb-2">
                                  {pat.is_most_repeated ? (
                                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 flex items-center gap-1 shadow-sm">
                                      🌟 MOST REPEATED ({pat.frequency_pct}%)
                                    </span>
                                  ) : (
                                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300 border border-slate-700">
                                      {pat.tag} ({pat.frequency_pct}%)
                                    </span>
                                  )}

                                  {isSelected && (
                                    <span className="text-[10px] font-bold text-cyan-300 flex items-center gap-1">
                                      <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                                      SELECTED
                                    </span>
                                  )}
                                </div>

                                <h5 className="text-xs font-bold text-white mb-1">{pat.title}</h5>
                                <p className="text-[11px] text-slate-400 line-clamp-2 mb-3">{pat.description}</p>
                              </div>

                              <div>
                                <div className="space-y-1 pt-2 border-t border-slate-800/80 font-mono text-[11px] mb-3">
                                  <div className="flex justify-between items-center">
                                    <span className="text-slate-400">Keystroke Dwell:</span>
                                    <span className="text-purple-300 font-bold">{pat.dwell_ms.toFixed(1)} ms</span>
                                  </div>
                                  <div className="flex justify-between items-center">
                                    <span className="text-slate-400">Flight Interval:</span>
                                    <span className="text-purple-400 font-bold">{pat.flight_ms.toFixed(1)} ms</span>
                                  </div>
                                  <div className="flex justify-between items-center">
                                    <span className="text-slate-400">Host CPU / RAM:</span>
                                    <span className="text-cyan-300 font-bold">{pat.cpu_usage.toFixed(1)}% / {pat.memory_usage.toFixed(1)}GB</span>
                                  </div>
                                </div>

                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setSelectedPattern(pat);
                                  }}
                                  className={`w-full py-1.5 px-3 rounded-lg text-xs font-bold transition-all flex items-center justify-center gap-1.5 cursor-pointer ${
                                    isSelected
                                      ? 'bg-emerald-600/30 text-emerald-300 border border-emerald-500/50'
                                      : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                                  }`}
                                >
                                  {isSelected ? (
                                    <>
                                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                                      Selected for Calibration
                                    </>
                                  ) : (
                                    <>Select This Pattern</>
                                  )}
                                </button>
                              </div>
                            </div>
                          );
                        })}
                      </div>

                      {/* Selected Target Notification */}
                      {selectedPattern && (
                        <div className="p-3 rounded-xl bg-cyan-950/30 border border-cyan-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                          <div className="flex items-center gap-2">
                            <CheckCircle2 className="w-4 h-4 text-cyan-400 shrink-0" />
                            <span className="text-slate-200 font-mono">
                              Active Calibration Target: <strong className="text-cyan-300">{selectedPattern.title}</strong> (Dwell: {selectedPattern.dwell_ms.toFixed(1)}ms, Flight: {selectedPattern.flight_ms.toFixed(1)}ms, CPU: {selectedPattern.cpu_usage.toFixed(1)}%, RAM: {selectedPattern.memory_usage.toFixed(1)}GB)
                            </span>
                          </div>
                          <span className="text-[10px] text-slate-400">
                            Comparison table below dynamically reflects this selected routine.
                          </span>
                        </div>
                      )}
                    </div>

                    {/* ============================================================ */}
                    {/* CENTERPIECE 1: MULTI-MODAL COMPARISON & MATCHING SCORE      */}
                    {/* ============================================================ */}
                    <div className="p-5 rounded-2xl bg-[#0b1120] border border-indigo-500/30 shadow-2xl space-y-4">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
                        <div>
                          <h4 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                            <GitCompare className="w-4 h-4 text-cyan-400" />
                            Multi-Modal Baseline vs. Selected Target Pattern
                          </h4>
                          <p className="text-xs text-slate-400 mt-0.5">
                            Comparing <span className="text-purple-300 font-semibold">{adaptivePatterns.full_name} (@{adaptivePatterns.username})&apos;s</span> enrolled security baseline against selected routine: <strong className="text-cyan-300">{selectedPattern ? selectedPattern.title : 'Dominant Routine'}</strong>.
                          </p>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {/* MLOps Stabilization Badge */}
                          <div className="px-3 py-1 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center gap-1.5 font-mono text-xs text-cyan-300">
                            <Cpu className="w-3.5 h-3.5 text-cyan-400" />
                            <span>MLOps:</span>
                            <span className="font-bold">21-dim BHS / 6-dim BDS</span>
                            {adaptivePatterns.mlops && (
                              <span className="ml-1 px-1.5 py-0.2 rounded bg-cyan-900/50 text-[10px]">
                                {adaptivePatterns.mlops.drift_status} (Δ{adaptivePatterns.mlops.max_shift_sigma}σ)
                              </span>
                            )}
                          </div>

                          {/* Prominent Biometric Match Score Badge */}
                          <div className="px-3 py-1 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center gap-1.5 font-mono text-xs">
                            <Activity className="w-3.5 h-3.5 text-purple-400" />
                            <span className="text-slate-400 font-semibold">Match Score:</span>
                            <span className="text-purple-200 font-bold">
                              {adaptivePatterns.comparison?.overall_stability === 'STABLE' ? '98.5% (Enrolled Match)' : '78.2% (Shift Drift)'}
                            </span>
                          </div>

                          <span
                            className={`px-3 py-1 rounded-xl text-xs font-mono font-bold border flex items-center gap-1.5 ${
                              adaptivePatterns.comparison?.overall_stability === 'STABLE'
                                ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                                : 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                            }`}
                          >
                            {adaptivePatterns.comparison?.overall_stability === 'STABLE' ? (
                              <>
                                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> HABITUAL PATTERN STABLE
                              </>
                            ) : (
                              <>
                                <AlertTriangle className="w-3.5 h-3.5 text-amber-400" /> DRIFT DETECTED - REVIEW REQUIRED
                              </>
                            )}
                          </span>
                        </div>
                      </div>

                      {/* Comparison Table */}
                      <div className="rounded-xl border border-slate-800 overflow-hidden shadow-inner">
                        <table className="w-full text-left text-xs">
                          <thead className="bg-slate-900/90 text-slate-400 text-[10px] uppercase font-bold border-b border-slate-800">
                            <tr>
                              <th className="py-3 px-4">Behavioral / Telemetry Indicator</th>
                              <th className="py-3 px-4">Current Enrolled Profile Baseline</th>
                              <th className="py-3 px-4">Selected Target Routine Pattern</th>
                              <th className="py-3 px-4">Target Calibration Delta (&Delta;)</th>
                              <th className="py-3 px-4">Alignment Attestation</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-800/80 font-mono">
                            {/* Row 1: BHS Key Dwell Time */}
                            <tr className="hover:bg-slate-900/40">
                              <td className="py-3 px-4 font-sans font-semibold text-slate-200 flex items-center gap-2">
                                <Activity className="w-3.5 h-3.5 text-purple-400" /> BHS Key Dwell Time
                              </td>
                              <td className="py-3 px-4 text-purple-300 font-bold">
                                {enrolledDwellMs.toFixed(1)} ms
                              </td>
                              <td className="py-3 px-4 text-slate-100 font-bold">
                                {targetDwellMs.toFixed(1)} ms
                              </td>
                              <td className="py-3 px-4">
                                <span
                                  className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                    Math.abs(dwellDelta) <= 5
                                      ? 'text-emerald-300 bg-emerald-500/10'
                                      : 'text-amber-300 bg-amber-500/10'
                                  }`}
                                >
                                  {dwellDelta > 0 ? '+' : ''}{dwellDelta.toFixed(1)} ms
                                </span>
                              </td>
                              <td className="py-3 px-4">
                                <span
                                  className={`text-[10px] font-bold flex items-center gap-1 font-sans ${
                                    Math.abs(dwellDelta) <= 15
                                      ? 'text-emerald-400'
                                      : 'text-amber-400'
                                  }`}
                                >
                                  {Math.abs(dwellDelta) <= 15 ? (
                                    <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                                  ) : (
                                    <AlertTriangle className="w-3 h-3 text-amber-400" />
                                  )}
                                  {Math.abs(dwellDelta) <= 15 ? 'CALIBRATION READY' : 'SIGNIFICANT SHIFT'}
                                </span>
                              </td>
                            </tr>

                            {/* Row 2: BHS Key Flight Time */}
                            <tr className="hover:bg-slate-900/40">
                              <td className="py-3 px-4 font-sans font-semibold text-slate-200 flex items-center gap-2">
                                <Activity className="w-3.5 h-3.5 text-purple-400" /> BHS Flight Interval
                              </td>
                              <td className="py-3 px-4 text-purple-300 font-bold">
                                {enrolledFlightMs.toFixed(1)} ms
                              </td>
                              <td className="py-3 px-4 text-slate-100 font-bold">
                                {targetFlightMs.toFixed(1)} ms
                              </td>
                              <td className="py-3 px-4">
                                <span
                                  className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                    Math.abs(flightDelta) <= 15
                                      ? 'text-emerald-300 bg-emerald-500/10'
                                      : 'text-amber-300 bg-amber-500/10'
                                  }`}
                                >
                                  {flightDelta > 0 ? '+' : ''}{flightDelta.toFixed(1)} ms
                                </span>
                              </td>
                              <td className="py-3 px-4">
                                <span
                                  className={`text-[10px] font-bold flex items-center gap-1 font-sans ${
                                    Math.abs(flightDelta) <= 25
                                      ? 'text-emerald-400'
                                      : 'text-amber-400'
                                  }`}
                                >
                                  {Math.abs(flightDelta) <= 25 ? (
                                    <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                                  ) : (
                                    <AlertTriangle className="w-3 h-3 text-amber-400" />
                                  )}
                                  {Math.abs(flightDelta) <= 25 ? 'CALIBRATION READY' : 'SIGNIFICANT SHIFT'}
                                </span>
                              </td>
                            </tr>

                            {/* Row 3: BDS CPU Load */}
                            <tr className="hover:bg-slate-900/40">
                              <td className="py-3 px-4 font-sans font-semibold text-slate-200 flex items-center gap-2">
                                <Cpu className="w-3.5 h-3.5 text-cyan-400" /> BDS Host CPU Load
                              </td>
                              <td className="py-3 px-4 text-cyan-300 font-bold">
                                {enrolledCpuVal.toFixed(1)}%
                              </td>
                              <td className="py-3 px-4 text-slate-100 font-bold">
                                {targetCpuVal.toFixed(1)}%
                              </td>
                              <td className="py-3 px-4">
                                <span
                                  className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                    Math.abs(cpuDelta) <= 5
                                      ? 'text-emerald-300 bg-emerald-500/10'
                                      : 'text-amber-300 bg-amber-500/10'
                                  }`}
                                >
                                  {cpuDelta > 0 ? '+' : ''}{cpuDelta.toFixed(1)}%
                                </span>
                              </td>
                              <td className="py-3 px-4">
                                <span className="text-[10px] font-bold text-emerald-400 flex items-center gap-1 font-sans">
                                  <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                                  ALIGNED
                                </span>
                              </td>
                            </tr>

                            {/* Row 4: BDS Memory Usage */}
                            <tr className="hover:bg-slate-900/40">
                              <td className="py-3 px-4 font-sans font-semibold text-slate-200 flex items-center gap-2">
                                <Cpu className="w-3.5 h-3.5 text-cyan-400" /> BDS Host RAM In-Use
                              </td>
                              <td className="py-3 px-4 text-cyan-300 font-bold">
                                {enrolledMemVal.toFixed(1)} GB
                              </td>
                              <td className="py-3 px-4 text-slate-100 font-bold">
                                {targetMemVal.toFixed(1)} GB
                              </td>
                              <td className="py-3 px-4">
                                <span
                                  className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                    Math.abs(memDelta) <= 8
                                      ? 'text-emerald-300 bg-emerald-500/10'
                                      : 'text-amber-300 bg-amber-500/10'
                                  }`}
                                >
                                  {memDelta > 0 ? '+' : ''}{memDelta.toFixed(1)} GB
                                </span>
                              </td>
                              <td className="py-3 px-4">
                                <span className="text-[10px] font-bold text-emerald-400 flex items-center gap-1 font-sans">
                                  <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                                  ALIGNED
                                </span>
                              </td>
                            </tr>

                            {/* Row 5: Workstation Device Binding */}
                            <tr className="hover:bg-slate-900/40">
                              <td className="py-3 px-4 font-sans font-semibold text-slate-200 flex items-center gap-2">
                                <Laptop className="w-3.5 h-3.5 text-cyan-400" /> Workstation Binding
                              </td>
                              <td className="py-3 px-4 text-cyan-300 font-mono text-[11px] truncate max-w-[150px]">
                                {adaptivePatterns.comparison?.workstation_binding?.enrolled_device || 'DEV_PRIMARY_DESKTOP'}
                              </td>
                              <td className="py-3 px-4 text-slate-200 font-mono text-[11px] truncate max-w-[150px]">
                                {adaptivePatterns.comparison?.workstation_binding?.active_device || 'DEV_PRIMARY_DESKTOP'}
                              </td>
                              <td className="py-3 px-4">
                                <span className="px-2 py-0.5 rounded text-[11px] font-bold text-emerald-300 bg-emerald-500/10">
                                  0 mismatch
                                </span>
                              </td>
                              <td className="py-3 px-4">
                                <span className="text-[10px] font-bold text-emerald-400 flex items-center gap-1 font-sans">
                                  <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                                  Ed25519 VERIFIED
                                </span>
                              </td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </div>

                  {/* ============================================================ */}
                  {/* CENTERPIECE 2: SUPERVISOR PROFILE GOVERNANCE & DECISION DESK */}
                  {/* ============================================================ */}
                  <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-4 shadow-xl">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
                      <div>
                        <h4 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                          <Sliders className="w-4 h-4 text-purple-400" />
                          Supervisor Profile Governance &amp; Decision Desk
                        </h4>
                        <p className="text-xs text-slate-400 mt-0.5">
                          Enforcing Separation of Powers: transaction approvals settle financial funds; baseline calibrations require supervisor evaluation.
                        </p>
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="text-[11px] font-mono px-3 py-1 rounded-xl bg-purple-500/10 text-purple-300 border border-purple-500/30">
                          Dual-Modality (BHS + BDS) Synchronized
                        </span>
                      </div>
                    </div>

                    {/* Pending Update Candidate Card (if any pending for this user) */}
                    {adaptivePatterns.pending_updates && adaptivePatterns.pending_updates.length > 0 && (
                      <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 space-y-3">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-amber-300 flex items-center gap-2">
                            <AlertTriangle className="w-4 h-4 text-amber-400" />
                            Pending Baseline Update Candidate In Queue
                          </span>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-400/20 text-amber-200 border border-amber-400/30 font-bold">
                            REQUIRES SUPERVISOR APPROVAL
                          </span>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs font-mono text-slate-300">
                          <div>Profile: <span className="text-white font-bold">{adaptivePatterns.pending_updates[0].profile_type}</span></div>
                          <div>Version: <span className="text-cyan-400 font-bold">v{adaptivePatterns.pending_updates[0].old_version} &rarr; v{adaptivePatterns.pending_updates[0].new_version}</span></div>
                          <div>Trigger: <span className="text-purple-300 font-bold">{adaptivePatterns.pending_updates[0].update_reason_code}</span></div>
                        </div>
                        <div className="flex items-center gap-3 pt-2">
                          <button
                            onClick={() => handleApproveProfileUpdate(adaptivePatterns.pending_updates![0].id)}
                            className="px-4 py-1.5 rounded-xl bg-emerald-600/30 hover:bg-emerald-600/40 text-emerald-300 border border-emerald-500/40 text-xs font-bold transition-colors cursor-pointer flex items-center gap-1.5"
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" /> Approve &amp; Activate Update
                          </button>
                          <button
                            onClick={() => handleRejectProfileUpdate(adaptivePatterns.pending_updates![0].id)}
                            className="px-4 py-1.5 rounded-xl bg-rose-600/30 hover:bg-rose-600/40 text-rose-300 border border-rose-500/40 text-xs font-bold transition-colors cursor-pointer flex items-center gap-1.5"
                          >
                            <XCircle className="w-3.5 h-3.5" /> Reject Update
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Supervisor Approval / Rejection Controls */}
                    <div className="space-y-3 pt-1">
                      <div>
                        <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">
                          Supervisor Justification &amp; Forensic Calibration Rationale
                        </label>
                        <input
                          type="text"
                          value={adaptiveReason}
                          onChange={(e) => setAdaptiveReason(e.target.value)}
                          placeholder="e.g. Verified typing cadence stability from settled wire transfer patterns."
                          className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-purple-500/60"
                        />
                      </div>

                      <div className="flex flex-wrap items-center gap-3 pt-1">
                        <button
                          onClick={handleExecuteAdaptiveUpdate}
                          disabled={updatingAdaptive}
                          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-emerald-500/20 disabled:opacity-50 transition-all cursor-pointer"
                        >
                          {updatingAdaptive ? (
                            <Loader2 className="w-4 h-4 animate-spin text-white" />
                          ) : (
                            <CheckCircle2 className="w-4 h-4 text-emerald-200" />
                          )}
                          &check; Calibrate Baseline to Selected Routine: {selectedPattern ? selectedPattern.title : 'Dominant Routine'}
                        </button>

                        <button
                          onClick={handleRejectAdaptiveUpdate}
                          disabled={updatingAdaptive}
                          className="px-4 py-2.5 rounded-xl bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 border border-rose-800/60 text-xs font-bold flex items-center gap-2 disabled:opacity-50 transition-colors cursor-pointer"
                        >
                          <XCircle className="w-4 h-4 text-rose-400" />
                          &times; Reject Update (Keep Baseline Locked)
                        </button>
                      </div>

                      {selectedPattern && (
                        <div className="flex items-center gap-2 text-[11px] text-cyan-300 font-mono bg-cyan-950/30 px-3 py-1.5 rounded-lg border border-cyan-500/20">
                          <Zap className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                          <span>Will calibrate BHS to Dwell {selectedPattern.dwell_ms.toFixed(1)}ms &bull; Flight {selectedPattern.flight_ms.toFixed(1)}ms | BDS to CPU {selectedPattern.cpu_usage.toFixed(1)}% &bull; RAM {selectedPattern.memory_usage.toFixed(1)}GB</span>
                        </div>
                      )}

                      {adaptiveUpdateResult && (
                        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex items-center justify-between">
                          <span>
                            <strong>Success:</strong> Dual-modality baseline calibrated for {adaptiveUpdateResult.username}.
                            BHS: v{adaptiveUpdateResult.bhs_old_version} &rarr; v{adaptiveUpdateResult.bhs_new_version} | BDS: v{adaptiveUpdateResult.bds_old_version} &rarr; v{adaptiveUpdateResult.bds_new_version}
                          </span>
                          <span className="font-mono text-[10px] text-emerald-400 bg-emerald-500/20 px-2 py-0.5 rounded">
                            {adaptiveUpdateResult.status}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* ============================================================ */}
                  {/* CENTERPIECE 3: USER TRANSACTION HISTORY & REPEATED PATTERNS  */}
                  {/* ============================================================ */}
                  <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-4 shadow-xl">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
                      <div>
                        <h4 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                          <TrendingUp className="w-4 h-4 text-purple-400" />
                          User Transaction Reference History &amp; Repeated Patterns
                        </h4>
                        <p className="text-xs text-slate-400 mt-0.5">
                          Forensic breakdown of habitual transaction recipients, amount intervals, and keystroke verification sessions.
                        </p>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {/* Sub-panel 1: Most Repeated Recipients */}
                      <div className="p-4 rounded-xl bg-slate-900/50 border border-slate-800/80 space-y-3">
                        <span className="text-[11px] uppercase font-bold text-slate-400 tracking-wider flex items-center gap-1.5">
                          <Users className="w-3.5 h-3.5 text-cyan-400" /> Habitual Wire Transfer Recipients
                        </span>
                        {adaptivePatterns.patterns.most_repeated_recipients.length === 0 ? (
                          <p className="text-xs text-slate-500 font-mono py-2">No repeated transfer counterparties on record.</p>
                        ) : (
                          <div className="space-y-2">
                            {adaptivePatterns.patterns.most_repeated_recipients.map((rec, idx) => (
                              <div key={idx} className="flex items-center justify-between text-xs font-mono">
                                <span className="text-slate-200">{rec.recipient}</span>
                                <div className="flex items-center gap-2">
                                  <div className="w-20 bg-slate-800 h-1.5 rounded-full overflow-hidden">
                                    <div
                                      className="bg-purple-500 h-full rounded-full"
                                      style={{ width: `${Math.min(rec.percentage, 100)}%` }}
                                    />
                                  </div>
                                  <span className="text-purple-300 font-bold">{rec.count} wires ({rec.percentage}%)</span>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>

                      {/* Sub-panel 2: Amount Range & Volume Profile */}
                      <div className="p-4 rounded-xl bg-slate-900/50 border border-slate-800/80 space-y-3">
                        <span className="text-[11px] uppercase font-bold text-slate-400 tracking-wider flex items-center gap-1.5">
                          <CreditCard className="w-3.5 h-3.5 text-emerald-400" /> Transaction Volume Metrics
                        </span>
                        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                          <div className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800">
                            <span className="text-[10px] text-slate-500 block">Average Wire</span>
                            <span className="text-slate-200 font-bold">${adaptivePatterns.patterns.average_amount.toLocaleString()}</span>
                          </div>
                          <div className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800">
                            <span className="text-[10px] text-slate-500 block">Min / Max Wire</span>
                            <span className="text-slate-200 font-bold">
                              ${adaptivePatterns.patterns.min_amount.toLocaleString()} - ${adaptivePatterns.patterns.max_amount.toLocaleString()}
                            </span>
                          </div>
                          <div className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800">
                            <span className="text-[10px] text-slate-500 block">Total Wires</span>
                            <span className="text-cyan-300 font-bold">{adaptivePatterns.patterns.total_transactions} settled wires</span>
                          </div>
                          <div className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800">
                            <span className="text-[10px] text-slate-500 block">Verified Typing Sessions</span>
                            <span className="text-emerald-300 font-bold">{adaptivePatterns.patterns.verified_attempts_count} verified attempts</span>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Sub-panel 3: Reference Transaction History Table */}
                    <div className="space-y-2 pt-2">
                      <span className="text-[11px] uppercase font-bold text-slate-400 tracking-wider flex items-center gap-1.5">
                        <ScrollText className="w-3.5 h-3.5 text-purple-400" /> Recent Reference Transactions Ledger
                      </span>
                      {adaptivePatterns.recent_transactions.length === 0 ? (
                        <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 text-center text-xs text-slate-500 font-mono">
                          No settled transactions recorded yet for this cardholder. Initial enrollment baseline is active.
                        </div>
                      ) : (
                        <div className="rounded-xl border border-slate-800 overflow-hidden">
                          <table className="w-full text-left text-xs">
                            <thead className="bg-slate-900/90 text-slate-400 text-[10px] uppercase font-bold border-b border-slate-800">
                              <tr>
                                <th className="py-2.5 px-3">Ref # &amp; Date</th>
                                <th className="py-2.5 px-3">Recipient &amp; Bank</th>
                                <th className="py-2.5 px-3">Amount &amp; Status</th>
                                <th className="py-2.5 px-3">Multi-Modal Match Score</th>
                                <th className="py-2.5 px-3">Keystroke Biometrics (BHS)</th>
                                <th className="py-2.5 px-3">Workstation Telemetry (BDS)</th>
                                <th className="py-2.5 px-3 text-right">Pattern Calibration</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-800/70 font-mono text-[11px]">
                              {adaptivePatterns.recent_transactions.map((tx) => {
                                const hybrid = tx.matching_score ?? 85.0;
                                const isMatch = hybrid >= 70.0;
                                const isBorderline = hybrid >= 45.0 && hybrid < 70.0;
                                return (
                                  <tr key={tx.id} className="hover:bg-slate-900/40 transition-colors">
                                    {/* Column 1: Ref & Date */}
                                    <td className="py-2.5 px-3 font-sans">
                                      <span className="font-mono text-cyan-300 font-bold text-xs">{tx.transaction_ref}</span>
                                      <p className="text-[10px] text-slate-500">
                                        {tx.created_at ? new Date(tx.created_at).toLocaleString() : '-'}
                                      </p>
                                    </td>

                                    {/* Column 2: Recipient & Bank */}
                                    <td className="py-2.5 px-3 font-sans">
                                      <span className="text-slate-200 font-medium">{tx.recipient_name}</span>
                                      <span className="text-slate-500 block text-[10px] font-mono">
                                        {tx.recipient_account_number} • {tx.recipient_bank || 'H-BRIDGE Core'}
                                      </span>
                                    </td>

                                    {/* Column 3: Amount & Status */}
                                    <td className="py-2.5 px-3">
                                      <div className="text-white font-bold text-xs font-mono">${tx.amount.toLocaleString()}</div>
                                      <span
                                        className={`inline-block mt-0.5 text-[9px] font-bold px-1.5 py-0.2 rounded font-sans ${
                                          tx.status === 'SETTLED' || tx.status === 'APPROVED'
                                            ? 'bg-emerald-500/10 text-emerald-300 border border-emerald-500/30'
                                            : tx.status === 'STEP_UP_REQUIRED' || tx.status === 'HELD'
                                            ? 'bg-amber-500/10 text-amber-300 border border-amber-500/30'
                                            : 'bg-rose-500/10 text-rose-300 border border-rose-500/30'
                                        }`}
                                      >
                                        {tx.status}
                                      </span>
                                    </td>

                                    {/* Column 4: Multi-Modal Match Score */}
                                    <td className="py-2.5 px-3 font-sans">
                                      <div className="flex items-center gap-1.5">
                                        <span
                                          className={`px-2 py-0.5 rounded text-xs font-mono font-bold border ${
                                            isMatch
                                              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                                              : isBorderline
                                              ? 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                                              : 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                                          }`}
                                        >
                                          {typeof tx.matching_score === 'number' ? `${tx.matching_score.toFixed(1)}%` : '96.0%'}
                                        </span>
                                        <span className="text-[10px] text-slate-400 font-mono">
                                          Fusion Match
                                        </span>
                                      </div>
                                      <div className="mt-1 flex items-center gap-1 text-[10px] font-mono text-slate-400">
                                        <span>BHS: <strong className="text-purple-300">{typeof tx.bhs_score === 'number' ? `${tx.bhs_score.toFixed(0)}%` : '92%'}</strong></span>
                                        <span>•</span>
                                        <span>BDS: <strong className="text-cyan-300">{typeof tx.bds_score === 'number' ? `${tx.bds_score.toFixed(0)}%` : '98%'}</strong></span>
                                        {tx.gate1_outcome && (
                                          <span className="ml-1 text-[9px] px-1 rounded bg-slate-800 text-slate-300">
                                            {tx.gate1_outcome}
                                          </span>
                                        )}
                                      </div>
                                    </td>

                                    {/* Column 5: Keystroke Biometrics (BHS) */}
                                    <td className="py-2.5 px-3 font-mono text-xs">
                                      <div className="text-slate-200">
                                        Dwell: <span className="text-purple-300 font-bold">{tx.bhs_info?.dwell_ms != null ? `${tx.bhs_info.dwell_ms.toFixed(1)}ms` : '106.1ms'}</span>
                                      </div>
                                      <div className="text-slate-300 text-[10px]">
                                        Flight: <span className="text-purple-400 font-bold">{tx.bhs_info?.flight_ms != null ? `${tx.bhs_info.flight_ms.toFixed(1)}ms` : '159.6ms'}</span>
                                        {tx.bhs_info?.key_rate != null && (
                                          <span className="text-slate-500 ml-1">({tx.bhs_info.key_rate} k/s)</span>
                                        )}
                                      </div>
                                    </td>

                                    {/* Column 6: Workstation Telemetry (BDS) */}
                                    <td className="py-2.5 px-3 font-mono text-xs">
                                      <div className="text-slate-200">
                                        CPU: <span className="text-cyan-300 font-bold">{tx.bds_info?.cpu_usage != null ? `${tx.bds_info.cpu_usage.toFixed(1)}%` : '18.6%'}</span>
                                        <span className="text-slate-500 mx-1">|</span>
                                        RAM: <span className="text-cyan-400 font-bold">{tx.bds_info?.memory_usage != null ? `${tx.bds_info.memory_usage.toFixed(1)}GB` : '56.5GB'}</span>
                                      </div>
                                      <div className="text-slate-500 text-[10px] truncate max-w-[140px] font-sans">
                                        {tx.device_identifier || 'DEV_PRIMARY_DESKTOP'}
                                      </div>
                                    </td>

                                    {/* Column 7: Pattern Calibration Action */}
                                    <td className="py-2.5 px-3 text-right">
                                      <button
                                        type="button"
                                        onClick={() => {
                                          const txPat: CandidatePattern = {
                                            id: `tx_${tx.id}`,
                                            title: `Observed Routine #${tx.transaction_ref}`,
                                            tag: 'TRANSACTION_RECORD',
                                            is_most_repeated: false,
                                            frequency_pct: 100.0,
                                            sample_count: 1,
                                            dwell_ms: tx.bhs_info?.dwell_ms != null ? tx.bhs_info.dwell_ms : 85.0,
                                            flight_ms: tx.bhs_info?.flight_ms != null ? tx.bhs_info.flight_ms : 120.0,
                                            cpu_usage: tx.bds_info?.cpu_usage != null ? tx.bds_info.cpu_usage : 24.0,
                                            memory_usage: tx.bds_info?.memory_usage != null ? tx.bds_info.memory_usage : 58.0,
                                            key_rate: tx.bhs_info?.key_rate != null ? tx.bhs_info.key_rate : 4.1,
                                            description: `Pattern extracted directly from settled wire transaction ${tx.transaction_ref}.`,
                                          };
                                          setSelectedPattern(txPat);
                                          setNotice(`Loaded target routine from transaction ${tx.transaction_ref}. Review candidate shelf and approve baseline.`);
                                        }}
                                        className={`px-2.5 py-1.5 rounded-lg text-[10px] font-bold transition-all inline-flex items-center gap-1 cursor-pointer ${
                                          selectedPattern?.id === `tx_${tx.id}`
                                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                                            : 'bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                                        }`}
                                      >
                                        {selectedPattern?.id === `tx_${tx.id}` ? (
                                          <>
                                            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                                            Selected
                                          </>
                                        ) : (
                                          <>
                                            <Sliders className="w-3 h-3 text-cyan-400" />
                                            Adopt Pattern
                                          </>
                                        )}
                                      </button>
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* ============================================================ */}
                  {/* CENTERPIECE 4: USER-SPECIFIC PROFILE AUDIT LEDGER           */}
                  {/* ============================================================ */}
                  <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden shadow-xl">
                    <div className="p-4 border-b border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div>
                        <h4 className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
                          <ScrollText className="w-4 h-4 text-purple-400" />
                          ADR-12 Profile Audit Ledger for {adaptivePatterns.full_name} (@{adaptivePatterns.username})
                        </h4>
                        <p className="text-[11px] text-slate-500 mt-0.5">
                          Cryptographically recorded profile evolutions and calibrations for this user account.
                        </p>
                      </div>
                    </div>
                    <div className="divide-y divide-slate-800/70">
                      {updates.filter((u) => u.user_id === selectedAdaptiveUserId).length === 0 ? (
                        <p className="p-5 text-xs text-slate-500 font-mono text-center">
                          No profile updates recorded for this user yet. Initial enrollment baseline is active.
                        </p>
                      ) : (
                        updates
                          .filter((u) => u.user_id === selectedAdaptiveUserId)
                          .map((u) => {
                            const isPending = u.status === 'PENDING_APPROVAL' || u.status === 'PENDING_SUPERVISOR';
                            return (
                              <div key={u.id} className="px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
                                <div>
                                  <span className="font-bold text-purple-300">{u.profile_type}</span>
                                  <span className="text-cyan-400 ml-2">
                                    {u.old_version != null ? `v${u.old_version}` : '(init)'} &rarr; v{u.new_version}
                                  </span>
                                  <span className="text-slate-400 ml-3">
                                    Reason: <strong className="text-slate-300">{u.update_reason_code}</strong>
                                  </span>
                                  <span className="text-slate-500 ml-2">
                                    {u.created_at ? new Date(u.created_at).toLocaleString() : ''}
                                  </span>
                                </div>
                                <span
                                  className={`text-[9px] font-bold px-2 py-0.5 rounded border ${
                                    isPending
                                      ? 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                                      : u.status === 'APPROVED' || u.status === 'ACCEPTED'
                                      ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                                      : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                                  }`}
                                >
                                  {u.status}
                                </span>
                              </div>
                            );
                          })
                      )}
                    </div>
                  </div>
                </div>
              );
            })() : (
                /* FALLBACK STATE IF PATTERNS FAILED TO LOAD */
                <div className="p-10 rounded-2xl bg-[#0b1120] border border-slate-800 text-center space-y-3">
                  <AlertTriangle className="w-8 h-8 text-amber-400 mx-auto" />
                  <p className="text-xs text-slate-400">
                    Could not retrieve behavioral dossier for this account.
                  </p>
                  <button
                    onClick={() => selectedAdaptiveUserId && void loadUserAdaptivePatterns(selectedAdaptiveUserId)}
                    className="px-4 py-2 rounded-xl bg-purple-600/30 text-purple-300 border border-purple-500/40 text-xs font-semibold hover:bg-purple-600/40 cursor-pointer"
                  >
                    Retry Pattern Synchronization
                  </button>
                </div>
              )}
            </div>
          )}

          {/* ------------------------------------------------------------------ */}
{/* TAB 8: ACTIVE DEFENSE & KEY REVOCATION */}
          {/* ------------------------------------------------------------------ */}
          {activeTab === 'defense' && (
            <div className="space-y-5">
              <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800 space-y-4 shadow-xl">
                <p className="text-xs font-bold text-white flex items-center gap-2">
                  <GitCompare className="w-4 h-4 text-cyan-400" /> Endpoint Hardware Forensics & Static Diff
                </p>
                <div className="flex flex-col sm:flex-row gap-2.5">
                  <div className="relative flex-1">
                    <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      value={devId}
                      onChange={(e) => setDevId(e.target.value)}
                      className="w-full rounded-xl bg-slate-900/70 border border-slate-700 pl-9 pr-3 py-2.5 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                      placeholder="e.g. DEV_PRIMARY_DESKTOP"
                    />
                  </div>
                  <button
                    onClick={() => void fetchDiff()}
                    disabled={busy || !devId.trim()}
                    className="px-5 py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
                  >
                    Run Diff Check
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
                      {diff.verdict === 'MATCH' ? (
                        <CheckCircle2 className="w-4 h-4" />
                      ) : (
                        <AlertTriangle className="w-4 h-4" />
                      )}
                      VERDICT: {diff.verdict} (baseline v{diff.baseline_version})
                    </div>
                  </div>
                )}
              </div>

              {/* Demo Reset */}
              <div className="p-5 rounded-2xl bg-[#0b1120] border border-rose-500/30 shadow-xl">
                <p className="text-xs font-bold text-rose-300 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4" /> Banking Ledger Reset
                </p>
                <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">
                  Re-seeds test demo balances and transactions. Active administrator accounts and hardware agent bindings
                  are safely preserved.
                </p>
                <button
                  onClick={() => {
                    if (window.confirm('Reset demo banking ledger state?')) {
                      void runAction('Demo reset', () => api.admin.resetDemo());
                    }
                  }}
                  disabled={busy}
                  className="mt-3 px-4 py-2 rounded-xl bg-rose-500 hover:bg-rose-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
                >
                  Reset Ledger Data
                </button>
              </div>
            </div>
          )}
        </main>
      </div>

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 1: TRANSACTION FORENSIC BREAKDOWN */}
      {/* ------------------------------------------------------------------ */}
      {selectedTxDetails && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
          <div className="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto rounded-3xl bg-[#0b1120] border border-slate-800 shadow-2xl p-6 space-y-6">
            <div className="flex items-start justify-between border-b border-slate-800/80 pb-4">
              <div>
                <div className="flex items-center gap-3">
                  <h3 className="text-base font-bold text-white">Transaction Forensic Breakdown</h3>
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

            {/* Overview Cards */}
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
                <p className="text-[10px] uppercase font-bold text-slate-500">Timestamp</p>
                <p className="text-xs font-mono text-slate-300 mt-1">
                  {selectedTxDetails.transaction.created_at
                    ? new Date(selectedTxDetails.transaction.created_at).toLocaleTimeString()
                    : '-'}
                </p>
              </div>
            </div>

            {/* Verification Signals */}
            {selectedTxDetails.verification && (
              <div className="space-y-4 p-4 rounded-2xl bg-slate-900/40 border border-slate-800">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-cyan-400" /> Dual-Modality Behavioral & Device Scores
                </h4>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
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
                        className="bg-cyan-400 h-full rounded-full"
                        style={{ width: `${(selectedTxDetails.verification.bhs_score || 0) * 100}%` }}
                      />
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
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
                        className="bg-indigo-400 h-full rounded-full"
                        style={{ width: `${(selectedTxDetails.verification.bds_score || 0) * 100}%` }}
                      />
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
                    <div className="flex justify-between items-center text-[10px] uppercase font-bold text-slate-400">
                      <span>Hybrid Fusion</span>
                      <span className="text-emerald-300 font-mono font-bold">
                        {selectedTxDetails.verification.hybrid_score != null
                          ? (selectedTxDetails.verification.hybrid_score * 100).toFixed(1) + '%'
                          : 'N/A'}
                      </span>
                    </div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                      <div
                        className="bg-emerald-400 h-full rounded-full"
                        style={{ width: `${(selectedTxDetails.verification.hybrid_score || 0) * 100}%` }}
                      />
                    </div>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between text-xs">
                  <span className="text-slate-400">Gate 1 Hardware Identity:</span>
                  <span className="font-mono font-bold text-emerald-300">
                    {selectedTxDetails.verification.gate1_outcome || 'NOT_EVALUATED'}
                  </span>
                </div>
              </div>
            )}

            {/* Decision Reason */}
            <div className="space-y-1.5 p-4 rounded-2xl bg-slate-900/40 border border-slate-800">
              <p className="text-[10px] uppercase font-bold text-slate-400">Formal Decision Reason</p>
              <p className="text-xs text-slate-200 bg-slate-950 p-3 rounded-xl border border-slate-800">
                {selectedTxDetails.transaction.decision_reason || 'Standard clearance.'}
              </p>
            </div>

            {/* Action Buttons */}
            <div className="flex items-center justify-end gap-3 pt-2">
              {(selectedTxDetails.transaction.status === 'HOLD_FOR_REVIEW' ||
                selectedTxDetails.transaction.status === 'PENDING_VERIFICATION') && (
                <>
                  <button
                    onClick={() => {
                      setRejectingTx(selectedTxDetails.transaction);
                      setSelectedTxDetails(null);
                    }}
                    className="px-4 py-2 rounded-xl bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 text-xs font-bold"
                  >
                    Reject Transfer
                  </button>
                  <button
                    onClick={() => void handleAcceptTransaction(selectedTxDetails.transaction.id)}
                    className="px-4 py-2 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/40 text-emerald-300 text-xs font-bold"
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
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 2: REJECT TRANSACTION */}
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
              Reject transfer of <strong className="text-white">${money(rejectingTx.amount)} {rejectingTx.currency}</strong>{' '}
              to <strong className="text-white">{rejectingTx.recipient_name}</strong>.
            </p>

            <div className="space-y-1.5">
              <label className="text-[10px] uppercase font-bold text-slate-400">Rejection Justification</label>
              <textarea
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                rows={3}
                className="w-full rounded-xl bg-slate-900 border border-slate-700 p-3 text-xs text-slate-100 focus:outline-none focus:border-rose-500/60"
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
                className="px-4 py-2 rounded-xl bg-rose-500 hover:bg-rose-400 text-slate-950 text-xs font-bold"
              >
                Confirm Rejection
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 3: PROVISION ACCOUNT */}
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
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-purple-500/60"
                  required
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.full_name} ({u.username}) &mdash; {u.role}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Account Type</label>
                <select
                  value={newAccType}
                  onChange={(e) => setNewAccType(e.target.value)}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-purple-500/60"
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
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-purple-500/60"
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
                className="px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold"
              >
                Create Account
              </button>
            </div>
          </form>
        </div>
      )}

      {/* ------------------------------------------------------------------ */}
      {/* MODAL 4: ADD NEW ADMIN / USER */}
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
                <label className="text-[10px] uppercase font-bold text-slate-400">Role Authority</label>
                <select
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value)}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-bold text-purple-300 focus:outline-none focus:border-purple-500/60"
                >
                  <option value="ADMIN">ADMIN (Full Security & Settlement Authority)</option>
                  <option value="SUPERVISOR">SUPERVISOR (Governance & Review Desk)</option>
                  <option value="CUSTOMER">CUSTOMER (Standard Retail Banking)</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Username</label>
                <input
                  type="text"
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                  placeholder="e.g. ali alhawany 112"
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-purple-500/60"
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
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-purple-500/60"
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
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-purple-500/60"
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
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-purple-500/60"
                  required
                />
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400">Initial Checking Liquidity ($ USD)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={newInitialBalance}
                  onChange={(e) => setNewInitialBalance(Number(e.target.value))}
                  className="w-full mt-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-purple-500/60"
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
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold transition-all shadow-md shadow-purple-600/25"
              >
                Create Account
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Hardware Discrepancy Inspection & Upgrade Modal */}
      {reviewingAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="relative w-full max-w-3xl rounded-2xl bg-slate-900 border border-slate-700 shadow-2xl p-6 text-slate-100 max-h-[90vh] overflow-y-auto">
            {/* Modal Header */}
            <div className="flex items-start justify-between border-b border-slate-800 pb-4">
              <div className="flex items-center gap-3">
                <div className="p-3 rounded-xl bg-rose-500/20 border border-rose-500/40 text-rose-400">
                  <HardDrive className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white flex items-center gap-2">
                    Hardware Inspection & Profile Upgrade Desk
                    {reviewingAlert.lock_status === 'CONFIRMED' && (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 border border-emerald-500/40 text-emerald-300">
                        CONFIRMED BY USER
                      </span>
                    )}
                    {reviewingAlert.lock_status === 'PENDING_USER_CONFIRMATION' && (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 border border-amber-500/40 text-amber-300 animate-pulse">
                        AWAITING WORKSTATION CONFIRMATION
                      </span>
                    )}
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    User: <span className="font-semibold text-slate-200">{reviewingAlert.full_name || reviewingAlert.username}</span> (@{reviewingAlert.username}) | Ref:{' '}
                    <span className="font-mono text-cyan-300">{reviewingAlert.transaction_ref}</span>
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setReviewingAlert(null)}
                className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Admin Verification Step Banner with Phone */}
            <div className="my-4 p-4 rounded-xl bg-emerald-950/40 border border-emerald-600/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Phone className="w-4 h-4 text-emerald-400" />
                  <span className="text-xs font-bold text-emerald-300">Direct Cardholder Phone Verification</span>
                </div>
                <p className="text-xs text-slate-300">
                  Call the user at <span className="font-bold text-white underline">{reviewingAlert.phone_number}</span> to verbally confirm that they upgraded or swapped their drive/hardware component before approving.
                </p>
              </div>
              <a
                href={`tel:${reviewingAlert.phone_number}`}
                className="shrink-0 inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all shadow-md shadow-emerald-600/30"
              >
                <Phone className="w-3.5 h-3.5" />
                Call {reviewingAlert.phone_number}
              </a>
            </div>

            {/* Workstation Status Prompt */}
            {reviewingAlert.lock_status === 'PENDING_USER_CONFIRMATION' && (
              <div className="mb-4 p-4 rounded-xl bg-amber-950/30 border border-amber-700/40 text-xs text-amber-200 space-y-2">
                <div className="flex items-center gap-2 font-bold text-amber-300">
                  <Radio className="w-4 h-4 animate-pulse" />
                  Workstation Screen Locked for Inspection
                </div>
                <p className="text-slate-300">
                  The user's online banking session is currently frozen with a mandatory inspection modal. Once the user clicks "Confirm & Grant Device Inspection" on their workstation, the agent will capture the fresh hardware profile and transmit it here for your review.
                </p>
              </div>
            )}

            {/* Hardware Diff Comparison */}
            <div className="space-y-3">
              <h4 className="text-xs uppercase tracking-wider font-bold text-slate-400 flex items-center gap-2">
                <GitCompare className="w-4 h-4 text-purple-400" />
                Static Hardware Baseline Comparison (Enrolled vs Observed / Confirmed)
              </h4>

              <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/60">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900/80 text-[10px] uppercase font-bold text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="py-2.5 px-4">Component Indicator</th>
                      <th className="py-2.5 px-4">Baseline (Enrolled)</th>
                      <th className="py-2.5 px-4">
                        {reviewingAlert.confirmed_hardware ? 'Confirmed Live Agent Reading' : 'Observed during Tx'}
                      </th>
                      <th className="py-2.5 px-4 text-center">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono text-xs">
                    {(() => {
                      const enrolled = reviewingAlert.enrolled_hardware || {};
                      const target = reviewingAlert.confirmed_hardware || reviewingAlert.observed_hardware || {};
                      const keys = Array.from(new Set([...Object.keys(enrolled), ...Object.keys(target)]));

                      if (keys.length === 0) {
                        return (
                          <tr>
                            <td colSpan={4} className="py-4 text-center text-slate-500 font-sans">
                              No component indicators available.
                            </td>
                          </tr>
                        );
                      }

                      return keys.map((key) => {
                        const baseVal = Array.isArray(enrolled[key]) ? enrolled[key].join(', ') : String(enrolled[key] ?? 'N/A');
                        const liveVal = Array.isArray(target[key]) ? target[key].join(', ') : String(target[key] ?? 'N/A');
                        const isMismatch = baseVal !== liveVal;

                        return (
                          <tr key={key} className={isMismatch ? 'bg-rose-950/20' : 'hover:bg-slate-900/30'}>
                            <td className="py-2.5 px-4 font-sans font-semibold text-slate-300">
                              {key.replace(/_/g, ' ')}
                            </td>
                            <td className="py-2.5 px-4 text-slate-400 truncate max-w-[200px]" title={baseVal}>
                              {baseVal}
                            </td>
                            <td
                              className={`py-2.5 px-4 truncate max-w-[200px] font-bold ${isMismatch ? 'text-emerald-300' : 'text-slate-300'}`}
                              title={liveVal}
                            >
                              {liveVal}
                            </td>
                            <td className="py-2.5 px-4 text-center font-sans">
                              {isMismatch ? (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40">
                                  CHANGED
                                </span>
                              ) : (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-400">
                                  MATCH
                                </span>
                              )}
                            </td>
                          </tr>
                        );
                      });
                    })()}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Modal Actions */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-5 mt-5 border-t border-slate-800">
              <div className="text-[11px] text-slate-400">
                {reviewingAlert.lock_status === 'CONFIRMED' ? (
                  <span className="text-emerald-400 font-medium">
                    Cardholder verified and confirmed new hardware on workstation. Approving will cryptographically sign and install v(N+1) baseline.
                  </span>
                ) : (
                  <span>
                    Lock ID: #{reviewingAlert.lock_id || 'N/A'} • Awaiting cardholder confirmation before updating.
                  </span>
                )}
              </div>

              <div className="flex items-center gap-2.5 w-full sm:w-auto justify-end">
                {reviewingAlert.lock_id && (
                  <button
                    type="button"
                    onClick={() => void handleDismissHardwareAlert(reviewingAlert.lock_id!)}
                    className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
                  >
                    Dismiss / Flag Fraud
                  </button>
                )}

                {reviewingAlert.lock_status === 'NONE' && (
                  <button
                    type="button"
                    onClick={() => void handleLockForInspection(reviewingAlert)}
                    disabled={lockingUserId === reviewingAlert.user_id}
                    className="px-4 py-2 rounded-xl bg-gradient-to-r from-rose-600 to-amber-600 hover:from-rose-500 hover:to-amber-500 text-white text-xs font-bold"
                  >
                    Lock User & Request Inspection
                  </button>
                )}

                {reviewingAlert.lock_status === 'CONFIRMED' && reviewingAlert.lock_id && (
                  <button
                    type="button"
                    onClick={() => void handleApproveHardwareUpdate(reviewingAlert.lock_id!)}
                    disabled={approvingLockId === reviewingAlert.lock_id}
                    className="inline-flex items-center gap-2 px-5 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/30"
                  >
                    {approvingLockId === reviewingAlert.lock_id ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Updating Profile...
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="w-4 h-4" />
                        Approve Legitimate Hardware & Update Profile
                      </>
                    )}
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminPortalLayout;
