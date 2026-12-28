/*
 * Sidebar.tsx
 * H-BRIDGE Combined System - Responsive navigation shell.
 * Desktop: persistent rail. Mobile: slide-in drawer with overlay.
 * Includes the DUAL-MODALITY enrollment badge (BHS biometrics / BDS device DNA)
 * driven by the real account lifecycle state.
 */

import React from 'react';
import {
  Shield,
  LayoutDashboard,
  Send,
  Fingerprint,
  History,
  Lock,
  LogOut,
  CheckCircle2,
  XCircle,
  Wallet,
  ChevronDown,
  X,
} from 'lucide-react';
import { User, Account, DemoUser } from '../types';

interface SidebarProps {
  currentTab: string;
  onSelectTab: (tab: string) => void;
  currentUser: User | null;
  accounts: Account[];
  demoUsers: DemoUser[];
  onSwitchUser: (username: string) => void;
  onLogout: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Financial Overview', icon: LayoutDashboard },
  { id: 'transfers', label: 'Wire Transfer', icon: Send },
  { id: 'history', label: 'Transaction Ledger', icon: History },
  { id: 'admin', label: 'SOC Threat Console', icon: Lock, adminOnly: true },
];

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onSelectTab,
  currentUser,
  accounts,
  demoUsers,
  onSwitchUser,
  onLogout,
  mobileOpen,
  onCloseMobile,
}) => {
  const primaryAccount = accounts.find((a) => a.account_type === 'CHECKING') || accounts[0];
  const isAdmin = currentUser?.role === 'ADMIN';

  const enrollmentPending =
    !!currentUser && !isAdmin && currentUser.account_status === 'PENDING_ENROLLMENT';

  const select = (tab: string) => {
    onSelectTab(tab);
    onCloseMobile();
  };

  const ModalityChip: React.FC<{ label: string; ok: boolean }> = ({ label, ok }) => (
    <span
      className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9px] font-bold tracking-wider ${
        ok ? 'bg-emerald-500/10 text-emerald-400' : 'bg-slate-700/40 text-slate-500'
      }`}
    >
      {ok ? <CheckCircle2 className="w-2.5 h-2.5" /> : <XCircle className="w-2.5 h-2.5" />}
      {label}
    </span>
  );

  return (
    <>
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed z-50 top-0 left-0 h-full w-72 bg-[#0b1120] border-r border-slate-800/80 flex flex-col transition-transform duration-300 ease-out lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand */}
        <div className="flex items-center justify-between px-5 py-5 border-b border-slate-800/70">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-700 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <Shield className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="text-base font-extrabold text-white tracking-tight leading-none">H-BRIDGE</p>
              <p className="text-[10px] text-slate-500 tracking-widest mt-1">APEXBANK SECURITY CORE</p>
            </div>
          </div>
          <button
            onClick={onCloseMobile}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Balance snapshot (customers) */}
        {primaryAccount && !isAdmin && (
          <div className="mx-4 mt-4 p-3.5 rounded-xl bg-gradient-to-br from-slate-900 via-[#0f172a] to-blue-950/40 border border-slate-800">
            <div className="flex items-center gap-2 text-[10px] uppercase tracking-widest text-slate-500 font-bold">
              <Wallet className="w-3 h-3 text-cyan-400" />
              Primary Checking
            </div>
            <p className="mt-1.5 text-xl font-extrabold text-white font-mono">
              ${primaryAccount.balance.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </p>
            <p className="text-[10px] text-slate-500 font-mono mt-0.5">
              {primaryAccount.account_number}
              {primaryAccount.is_frozen && (
                <span className="ml-2 text-rose-400 font-bold">FROZEN</span>
              )}
            </p>
          </div>
        )}

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.filter((i) => !i.adminOnly || isAdmin).map((item) => {
            const Icon = item.icon;
            const active = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => select(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-semibold transition-all duration-200 group ${
                  active
                    ? 'bg-gradient-to-r from-cyan-500/15 to-blue-500/5 text-cyan-300 border border-cyan-500/30'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent'
                }`}
              >
                <Icon className={`w-4.5 h-4.5 w-[18px] h-[18px] ${active ? 'text-cyan-400' : 'text-slate-500 group-hover:text-slate-300'}`} />
                <span className="flex-1 text-left">{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Demo persona switcher */}
        {demoUsers.length > 1 && (
          <div className="px-4 pb-3">
            <p className="text-[10px] uppercase tracking-widest text-slate-600 font-bold mb-1.5 flex items-center gap-1.5">
              <ChevronDown className="w-3 h-3" /> Demo Persona
            </p>
            <select
              value={currentUser?.username ?? ''}
              onChange={(e) => onSwitchUser(e.target.value)}
              className="w-full bg-slate-900/80 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 font-mono focus:outline-none focus:border-cyan-500/60 cursor-pointer"
            >
              {demoUsers.map((u) => (
                <option key={u.id} value={u.username}>
                  {u.username} ({u.role === 'ADMIN' ? 'admin' : `${u.accounts_count} acct`})
                </option>
              ))}
            </select>
          </div>
        )}

        {/* User footer */}
        <div className="border-t border-slate-800/70 p-4 flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-slate-700 to-slate-800 border border-slate-600 flex items-center justify-center text-xs font-bold text-cyan-300 shrink-0">
            {currentUser?.full_name?.split(' ').map((p) => p[0]).slice(0, 2).join('') ?? '?'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs font-bold text-white truncate">{currentUser?.full_name}</p>
            <p className="text-[10px] text-slate-500 font-mono truncate">
              {isAdmin ? 'ADMINISTRATOR' : currentUser?.account_status}
            </p>
          </div>
          <button
            onClick={onLogout}
            title="Sign out"
            className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
