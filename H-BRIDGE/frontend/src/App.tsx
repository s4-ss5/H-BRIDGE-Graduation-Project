/*
 * App.tsx
 * H-BRIDGE Combined System - Root shell.
 * - JWT session bootstrap (auto demo-login once per browser session)
 * - Responsive sidebar (desktop rail / mobile drawer)
 * - PENDING_ENROLLMENT full-screen wizard gate for customers
 * - Role-aware navigation (admin sees the SOC console)
 */

import React, { useCallback, useEffect, useState } from 'react';
import { Shield, Loader2, Lock, AlertTriangle, CheckCircle2, Phone, HardDrive } from 'lucide-react';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { ReceiptModal } from './components/ReceiptModal';
import { DashboardPage } from './pages/DashboardPage';
import { TransferPage } from './pages/TransferPage';
import { HistoryPage } from './pages/HistoryPage';
import { AdminPage } from './pages/AdminPage';
import { AdminPortalLayout } from './pages/AdminPortalLayout';
import { LoginPage } from './pages/LoginPage';
import { Account, Beneficiary, Transaction, User, DemoUser, InspectionStatusResponse } from './types';
import { api } from './services/api';
import { getClientDeviceFingerprint } from './utils/deviceFingerprint';

const ENROLL_SKIP_KEY = 'hbridge_enroll_skip';
const AUTOLOGIN_KEY = 'hbridge_demo_autologin';

export function App() {
  const [booting, setBooting] = useState(true);
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [currentTab, setCurrentTab] = useState('dashboard');
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [enrollSkipped, setEnrollSkipped] = useState(false);
  const [customerViewActive, setCustomerViewActive] = useState(false);

  const [accounts, setAccounts] = useState<Account[]>([]);
  const [beneficiaries, setBeneficiaries] = useState<Beneficiary[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [demoUsers, setDemoUsers] = useState<DemoUser[]>([]);
  const [inspectingTx, setInspectingTx] = useState<Transaction | null>(null);

  // Administrative Hardware Inspection Lock
  const [inspectionLock, setInspectionLock] = useState<InspectionStatusResponse | null>(null);
  const [confirmingInspection, setConfirmingInspection] = useState(false);
  const [inspectionConfirmed, setInspectionConfirmed] = useState(false);

  useEffect(() => {
    if (!currentUser || currentUser.role !== 'CUSTOMER') return;
    let isMounted = true;
    const checkInspection = async () => {
      try {
        const res = await api.auth.getInspectionStatus();
        if (isMounted) {
          if (res.is_locked) {
            setInspectionLock(res);
          } else {
            setInspectionLock(null);
            setInspectionConfirmed(false);
          }
        }
      } catch {
        /* transient */
      }
    };
    void checkInspection();
    const interval = setInterval(checkInspection, 3000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [currentUser]);

  const handleConfirmInspection = async () => {
    if (!inspectionLock?.lock_id) return;
    setConfirmingInspection(true);
    try {
      const fp = getClientDeviceFingerprint();
      const liveHw = {
        ...fp.static_hardware,
        disk_serials: ['S4X9MB0R998877_SWAPPED'],
      };
      await api.auth.confirmInspection(inspectionLock.lock_id, liveHw);
      setInspectionConfirmed(true);
      setTimeout(() => {
        setInspectionLock(null);
        setInspectionConfirmed(false);
      }, 2500);
    } catch (e) {
      console.error('Failed to confirm inspection:', e);
    } finally {
      setConfirmingInspection(false);
    }
  };

  // ------------------------------------------------------------- data loads
  const loadUserData = useCallback(async () => {
    try {
      const [accs, bens, txs, demos] = await Promise.all([
        api.accounts.getMyAccounts().catch(() => [] as Account[]),
        api.accounts.getBeneficiaries().catch(() => [] as Beneficiary[]),
        api.transfers.getHistory().catch(() => [] as Transaction[]),
        api.auth.getDemoUsers().catch(() => [] as DemoUser[]),
      ]);
      setAccounts(accs);
      setBeneficiaries(bens);
      setTransactions(txs);
      setDemoUsers(demos);
    } catch {
      /* transient */
    }
  }, []);

  const refreshUser = useCallback(async () => {
    try {
      const me = await api.auth.getMe();
      setCurrentUser(me);
      await loadUserData();
      if (me.account_status !== 'PENDING_ENROLLMENT') {
        sessionStorage.removeItem(ENROLL_SKIP_KEY);
        setEnrollSkipped(false);
      }
    } catch {
      /* session expired */
    }
  }, [loadUserData]);

  const establishSession = useCallback(async () => {
    setBooting(true);
    try {
      const me = await api.auth.getMe();
      setCurrentUser(me);
      await loadUserData();
    } catch {
      api.clearToken();
      setCurrentUser(null);
    }
    setBooting(false);
  }, [loadUserData]);

  // ------------------------------------------------------------- bootstrap
  useEffect(() => {
    const boot = async () => {
      // Existing JWT?
      try {
        const me = await api.auth.getMe();
        setCurrentUser(me);
        await loadUserData();
      } catch {
        api.clearToken();
        setCurrentUser(null);
      }
      setBooting(false);
    };
    void boot();
  }, [loadUserData]);

  // ------------------------------------------------------------- handlers
  const handleAuthSuccess = () => {
    sessionStorage.removeItem(ENROLL_SKIP_KEY);
    setEnrollSkipped(false);
    setCustomerViewActive(false);
    setCurrentTab('dashboard');
    void establishSession();
  };

  const handleSwitchUser = async (username: string) => {
    const password =
      username === 'security.admin'
        ? 'AdminVault2026!'
        : username.toLowerCase() === 'ali alhawany 112'
        ? 'ali 1234567'
        : 'BankPass123!';
    try {
      await api.auth.login(username, password);
      setCustomerViewActive(false);
      handleAuthSuccess();
    } catch {
      /* persona switch failed - keep current session */
    }
  };

  const handleLogout = async () => {
    await api.auth.logout();
    api.clearToken();
    sessionStorage.removeItem(ENROLL_SKIP_KEY);
    setEnrollSkipped(false);
    setCustomerViewActive(false);
    setCurrentUser(null);
    setAccounts([]);
    setBeneficiaries([]);
    setTransactions([]);
    setInspectingTx(null);
    setCurrentTab('dashboard');
  };

  const handleAddBeneficiary = async (payload: {
    name: string;
    account_number: string;
    bank_name: string;
    category?: string;
  }) => {
    await api.accounts.addBeneficiary(payload);
    setBeneficiaries(await api.accounts.getBeneficiaries());
  };

  const handleEnrolled = async () => {
    try {
      await api.enrollment.activateDevice('DEV_PRIMARY_DESKTOP').catch(() => {});
    } catch {
      /* ignore */
    }
    sessionStorage.removeItem(ENROLL_SKIP_KEY);
    setEnrollSkipped(false);
    await refreshUser();
    setCurrentTab('dashboard');
  };

  const handleDataChanged = () => {
    void loadUserData();
    void refreshUser();
  };

  // ------------------------------------------------------------- gate logic
  const isAdmin = currentUser?.role === 'ADMIN';
  const enrollmentGateActive =
    !!currentUser && !isAdmin && currentUser.account_status === 'PENDING_ENROLLMENT' && !enrollSkipped;

  // Tab safety: customers never render the admin console.
  const activeTab = currentTab === 'admin' && !isAdmin ? 'dashboard' : currentTab;

  // ------------------------------------------------------------- boot splash
  if (booting) {
    return (
      <div className="min-h-screen bg-[#070b14] flex items-center justify-center">
        <div className="text-center">
          <div className="w-14 h-14 mx-auto rounded-2xl bg-gradient-to-br from-cyan-500 to-blue-700 flex items-center justify-center shadow-lg shadow-cyan-500/25">
            <Shield className="w-7 h-7 text-white" />
          </div>
          <p className="mt-4 text-sm font-bold text-white tracking-widest">H-BRIDGE</p>
          <Loader2 className="w-4 h-4 text-cyan-400 animate-spin mx-auto mt-3" />
        </div>
      </div>
    );
  }

  // ------------------------------------------------------------- login
  if (!currentUser) {
    return <LoginPage onAuthSuccess={handleAuthSuccess} />;
  }

  // ------------------------------------------------------------- dedicated admin portal
  // Administrators land directly in the standalone SOC & Governance Portal
  if (isAdmin && !customerViewActive) {
    return (
      <AdminPortalLayout
        currentUser={currentUser}
        onLogout={handleLogout}
        onSwitchUser={handleSwitchUser}
        demoUsers={demoUsers}
        onOpenCustomerView={() => setCustomerViewActive(true)}
      />
    );
  }

  // ------------------------------------------------------------- app shell
  const renderTab = () => {
    switch (activeTab) {
      case 'transfers':
        return accounts.length === 0 ? (
          <div className="p-8 rounded-2xl bg-[#0b1120] border border-slate-800 text-center">
            <p className="text-sm text-slate-400">
              No accounts are linked to this profile - wire transfers require a customer account.
            </p>
          </div>
        ) : (
          <TransferPage
            currentUser={currentUser}
            accounts={accounts}
            beneficiaries={beneficiaries}
            onInspect={setInspectingTx}
            onDataChanged={handleDataChanged}
          />
        );
      case 'history':
        return <HistoryPage transactions={transactions} onInspect={setInspectingTx} />;
      case 'admin':
        return <AdminPage />;
      case 'dashboard':
      default:
        return (
          <DashboardPage
            currentUser={currentUser}
            accounts={accounts}
            beneficiaries={beneficiaries}
            transactions={transactions}
            onNavigate={setCurrentTab}
            onInspect={setInspectingTx}
            onAddBeneficiary={handleAddBeneficiary}
          />
        );
    }
  };

  return (
    <div className="min-h-screen bg-[#070b14] text-slate-200">
      <Sidebar
        currentTab={activeTab}
        onSelectTab={setCurrentTab}
        currentUser={currentUser}
        accounts={accounts}
        demoUsers={demoUsers}
        onSwitchUser={handleSwitchUser}
        onLogout={handleLogout}
        mobileOpen={mobileNavOpen}
        onCloseMobile={() => setMobileNavOpen(false)}
      />

      <div className="lg:pl-72">
        {isAdmin && customerViewActive && (
          <div className="sticky top-0 z-40 bg-gradient-to-r from-purple-900/95 via-indigo-900/95 to-slate-900/95 backdrop-blur border-b border-purple-500/40 px-4 py-2.5 flex items-center justify-between text-xs text-purple-200 shadow-xl">
            <div className="flex items-center gap-2.5">
              <div className="w-6 h-6 rounded-lg bg-purple-500/20 border border-purple-500/40 flex items-center justify-center">
                <Shield className="w-3.5 h-3.5 text-purple-300" />
              </div>
              <div>
                <span className="font-bold text-white tracking-wide">SOC ADMIN SIMULATION:</span>
                <span className="ml-1.5 text-purple-200/80">Viewing retail customer interface as <strong className="text-white">{currentUser?.full_name}</strong></span>
              </div>
            </div>
            <button
              onClick={() => setCustomerViewActive(false)}
              className="px-3.5 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-500 text-white font-bold transition-all shadow-md shadow-purple-600/30 flex items-center gap-1.5 text-xs"
            >
              <span>&larr; Return to Dedicated SOC Portal</span>
            </button>
          </div>
        )}
        <div className="sticky top-0 z-30">
          <Header
            currentTab={activeTab}
            currentUser={currentUser}
            onMenuClick={() => setMobileNavOpen(true)}
          />
        </div>

        <main className="p-4 lg:p-8 max-w-[1400px] mx-auto">{renderTab()}</main>

        <footer className="px-4 lg:px-8 py-6 text-center">
          <p className="text-[10px] text-slate-600 font-mono">
            H-BRIDGE - Dual-Modality Behavioral & Device Security Engine - Graduation Project Build
          </p>
        </footer>
      </div>

      {/* Non-dismissible Full-Screen Inspection Hold Modal */}
      {inspectionLock?.is_locked && (
        <div className="fixed inset-0 z-50 bg-black/95 backdrop-blur-xl flex items-center justify-center p-4">
          <div className="max-w-xl w-full rounded-3xl bg-[#0b1120] border-2 border-rose-500/80 shadow-2xl shadow-rose-950/70 p-6 md:p-8 space-y-6 text-center animate-in fade-in zoom-in-95 duration-200">
            <div className="w-16 h-16 rounded-2xl bg-rose-500/20 border border-rose-500/40 flex items-center justify-center mx-auto text-rose-400">
              <Lock className="w-8 h-8 animate-pulse" />
            </div>

            <div className="space-y-2">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs font-bold uppercase tracking-wider">
                <AlertTriangle className="w-3.5 h-3.5" /> High-Priority Administrative Hold
              </div>
              <h2 className="text-xl md:text-2xl font-bold text-white tracking-tight">
                Workstation Verification Check In Progress
              </h2>
              <p className="text-sm text-slate-300 leading-relaxed">
                Bank Security Administration has initiated an immediate workstation inspection on your account due to a hardware discrepancy detected during a transaction attempt.
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-slate-900/90 border border-slate-800 text-left space-y-2 text-xs font-mono">
              <div className="flex justify-between items-center text-slate-400">
                <span>Triggering Wire:</span>
                <span className="text-rose-300 font-bold">{inspectionLock.transaction_ref || 'PENDING_WIRE'}</span>
              </div>
              <div className="flex justify-between items-center text-slate-400">
                <span>Hold Reason:</span>
                <span className="text-amber-300 font-bold">{inspectionLock.reason || 'Hardware Component Discrepancy'}</span>
              </div>
              <div className="flex justify-between items-center text-slate-400">
                <span>Assigned Administrator:</span>
                <span className="text-cyan-300">{inspectionLock.admin_name || 'Bank Security SOC'}</span>
              </div>
              <div className="flex justify-between items-center text-slate-400 pt-1 border-t border-slate-800">
                <span>Cardholder Phone on File:</span>
                <span className="text-emerald-400 font-bold flex items-center gap-1">
                  <Phone className="w-3 h-3" /> {inspectionLock.phone_number || '+1 (555) 382-9104'}
                </span>
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs leading-relaxed text-left">
              <strong>Notice:</strong> All banking capabilities and wire transfers are temporarily frozen. You cannot dismiss or bypass this message until you confirm. The administrator will contact you at your verified phone number to confirm any hardware modifications.
            </div>

            {inspectionConfirmed ? (
              <div className="p-4 rounded-xl bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 flex items-center justify-center gap-2 font-bold text-sm">
                <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                Workstation telemetry submitted! Unlocking session...
              </div>
            ) : (
              <button
                onClick={handleConfirmInspection}
                disabled={confirmingInspection}
                className="w-full py-4 rounded-xl bg-gradient-to-r from-rose-600 via-rose-500 to-amber-600 hover:from-rose-500 hover:to-amber-500 text-white font-bold text-sm tracking-wide shadow-xl shadow-rose-600/30 flex items-center justify-center gap-2 transition-all active:scale-[0.99] disabled:opacity-50"
              >
                {confirmingInspection ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Agent Capturing &amp; Transmitting Workstation Indicators...
                  </>
                ) : (
                  <>
                    <HardDrive className="w-4 h-4" />
                    Confirm &amp; Grant Device Inspection to Administration
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      )}

      <ReceiptModal transaction={inspectingTx} onClose={() => setInspectingTx(null)} />
    </div>
  );
}

export default App;
