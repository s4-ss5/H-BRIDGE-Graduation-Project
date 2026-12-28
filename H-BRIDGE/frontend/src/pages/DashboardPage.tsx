/*
 * DashboardPage.tsx
 * H-BRIDGE Combined System - Financial overview with the security posture
 * card reflecting the real dual-modality enrollment state.
 */

import React, { useState } from 'react';
import {
  Wallet,
  Landmark,
  ShieldCheck,
  ShieldAlert,
  Clock,
  Ban,
  Plus,
  Users,
  ArrowUpRight,
  Fingerprint,
  Loader2,
} from 'lucide-react';
import { Account, Beneficiary, Transaction, User } from '../types';

interface DashboardPageProps {
  currentUser: User;
  accounts: Account[];
  beneficiaries: Beneficiary[];
  transactions: Transaction[];
  onNavigate: (tab: string) => void;
  onInspect: (tx: Transaction) => void;
  onAddBeneficiary: (payload: { name: string; account_number: string; bank_name: string; category?: string }) => Promise<void>;
}

const STATUS_CHIP: Record<string, string> = {
  EXECUTED: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  APPROVED: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  STEP_UP_REQUIRED: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
  PENDING_VERIFICATION: 'bg-blue-500/10 text-blue-300 border-blue-500/30',
  HOLD_FOR_REVIEW: 'bg-purple-500/10 text-purple-300 border-purple-500/30',
  REJECTED: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
  FAILED: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
  TECHNICAL_FAILURE: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
};

const money = (n: number) =>
  n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const DashboardPage: React.FC<DashboardPageProps> = ({
  currentUser,
  accounts,
  beneficiaries,
  transactions,
  onNavigate,
  onInspect,
  onAddBeneficiary,
}) => {
  const isAdmin = currentUser.role === 'ADMIN';
  const total = accounts.reduce((s, a) => s + a.balance, 0);
  const pending = transactions.filter((t) => t.status === 'PENDING_VERIFICATION').length;
  const stepUps = transactions.filter((t) => t.status === 'STEP_UP_REQUIRED').length;
  const blocked = transactions.filter((t) => t.status === 'REJECTED').length;
  const recent = transactions.slice(0, 5);

  const [showAdd, setShowAdd] = useState(false);
  const [ben, setBen] = useState({ name: '', account_number: '', bank_name: '', category: 'Personal' });
  const [adding, setAdding] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);

  const submitBeneficiary = async (e: React.FormEvent) => {
    e.preventDefault();
    setAddError(null);
    setAdding(true);
    try {
      await onAddBeneficiary(ben);
      setBen({ name: '', account_number: '', bank_name: '', category: 'Personal' });
      setShowAdd(false);
    } catch (ex) {
      setAddError(ex instanceof Error ? ex.message : 'Could not add beneficiary.');
    } finally {
      setAdding(false);
    }
  };

  const stats = [
    { label: 'Total Liquidity', value: `$${money(total)}`, icon: Wallet, cls: 'text-cyan-300' },
    { label: 'Pending Verification', value: String(pending), icon: Clock, cls: 'text-blue-300' },
    { label: 'Step-Up Awaited', value: String(stepUps), icon: ShieldAlert, cls: 'text-amber-300' },
    { label: 'Fraud Blocked', value: String(blocked), icon: Ban, cls: 'text-rose-300' },
  ];

  return (
    <div className="space-y-6">
      {/* Stats */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 lg:gap-4">
        {stats.map((s) => (
          <div key={s.label} className="p-4 lg:p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
            <div className="flex items-center gap-2 text-[10px] uppercase tracking-widest text-slate-500 font-bold">
              <s.icon className="w-3.5 h-3.5" /> {s.label}
            </div>
            <p className={`text-lg lg:text-2xl font-extrabold font-mono mt-2 ${s.cls}`}>{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Accounts */}
        <div className="xl:col-span-2 space-y-6">
          <div>
            <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
              <Landmark className="w-4 h-4 text-cyan-400" /> My Accounts
            </h3>
            {isAdmin ? (
              <p className="text-xs text-slate-500 p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
                Administrator session - customer accounts are not bound to the admin profile.
              </p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {accounts.map((a) => (
                  <div
                    key={a.id}
                    className="p-4 rounded-2xl bg-gradient-to-br from-[#0b1120] via-[#0e1628] to-[#0a1a2e] border border-slate-800 hover:border-cyan-500/30 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] uppercase tracking-widest text-slate-500 font-bold">{a.account_type}</span>
                      {a.is_frozen && (
                        <span className="text-[9px] font-bold px-2 py-0.5 rounded bg-rose-500/10 text-rose-300 border border-rose-500/30">
                          FROZEN
                        </span>
                      )}
                    </div>
                    <p className="text-xl font-extrabold text-white font-mono mt-2">
                      {a.currency === 'USD' ? '$' : `${a.currency} `}
                      {money(a.balance)}
                    </p>
                    <p className="text-[11px] text-slate-500 font-mono mt-1">{a.account_number}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent transactions */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <ArrowUpRight className="w-4 h-4 text-cyan-400" /> Recent Activity
              </h3>
              <button onClick={() => onNavigate('history')} className="text-[11px] text-cyan-400 hover:text-cyan-300 font-bold">
                View ledger
              </button>
            </div>
            <div className="rounded-2xl bg-[#0b1120] border border-slate-800 divide-y divide-slate-800/70">
              {recent.length === 0 && (
                <p className="text-xs text-slate-500 p-5">No transactions yet - send your first wire.</p>
              )}
              {recent.map((t) => (
                <button
                  key={t.id}
                  onClick={() => onInspect(t)}
                  className="w-full text-left p-4 hover:bg-slate-800/40 transition-colors flex items-center gap-3"
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-bold text-slate-200 truncate">{t.recipient_name}</p>
                    <p className="text-[10px] text-slate-500 font-mono truncate">{t.transaction_ref}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-xs font-bold text-white font-mono">${money(t.amount)}</p>
                    <p className="text-[10px] text-slate-500">{t.created_at ? new Date(t.created_at).toLocaleDateString() : ''}</p>
                  </div>
                  <span className={`shrink-0 hidden sm:inline-block text-[9px] font-bold px-2 py-1 rounded border ${STATUS_CHIP[t.status] || 'bg-slate-800 text-slate-400 border-slate-700'}`}>
                    {t.status}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right rail */}
        <div className="space-y-6">
          {/* Security posture */}
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
            <h3 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-cyan-400" /> Security Posture
            </h3>
            <div className="space-y-3">
              {[
                { label: 'BHS Keystroke Biometrics', ok: currentUser.bhs_enrolled, tab: 'enrollment' },
                { label: 'BDS Device Enrollment', ok: currentUser.bds_enrolled, tab: 'enrollment' },
              ].map((m) => (
                <button
                  key={m.label}
                  onClick={() => onNavigate(m.tab)}
                  className="w-full flex items-center justify-between p-3 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-cyan-500/40 transition-colors"
                >
                  <span className="text-xs text-slate-300">{m.label}</span>
                  {m.ok ? (
                    <span className="text-[10px] font-bold text-emerald-300 flex items-center gap-1">
                      <ShieldCheck className="w-3.5 h-3.5" /> ENROLLED
                    </span>
                  ) : (
                    <span className="text-[10px] font-bold text-amber-300 flex items-center gap-1">
                      <Fingerprint className="w-3.5 h-3.5" /> ENROLL NOW
                    </span>
                  )}
                </button>
              ))}
              <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between">
                <span className="text-xs text-slate-300">Account Lifecycle</span>
                <span
                  className={`text-[10px] font-bold px-2 py-1 rounded ${
                    currentUser.account_status === 'ACTIVE'
                      ? 'bg-emerald-500/10 text-emerald-300'
                      : 'bg-amber-500/10 text-amber-300'
                  }`}
                >
                  {currentUser.account_status.replace('_', ' ')}
                </span>
              </div>
            </div>
          </div>

          {/* Beneficiaries */}
          <div className="p-5 rounded-2xl bg-[#0b1120] border border-slate-800">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Users className="w-4 h-4 text-cyan-400" /> Beneficiaries
              </h3>
              <button
                onClick={() => setShowAdd((v) => !v)}
                className="p-1.5 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/20"
                title="Add beneficiary"
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </div>

            {showAdd && (
              <form onSubmit={submitBeneficiary} className="mb-4 space-y-2.5">
                <input
                  value={ben.name}
                  onChange={(e) => setBen({ ...ben, name: e.target.value })}
                  placeholder="Recipient name"
                  className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                />
                <input
                  value={ben.account_number}
                  onChange={(e) => setBen({ ...ben, account_number: e.target.value })}
                  placeholder="Account number"
                  className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-500/60"
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    value={ben.bank_name}
                    onChange={(e) => setBen({ ...ben, bank_name: e.target.value })}
                    placeholder="Bank name"
                    className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-500/60"
                  />
                  <select
                    value={ben.category}
                    onChange={(e) => setBen({ ...ben, category: e.target.value })}
                    className="rounded-lg bg-slate-900 border border-slate-700 px-2 py-2 text-xs text-slate-200 focus:outline-none focus:border-cyan-500/60"
                  >
                    {['Personal', 'Family', 'Business', 'Payroll'].map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </div>
                {addError && <p className="text-[10px] text-rose-300">{addError}</p>}
                <button
                  type="submit"
                  disabled={adding || !ben.name || !ben.account_number || !ben.bank_name}
                  className="w-full flex items-center justify-center gap-2 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 text-xs font-bold"
                >
                  {adding ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plus className="w-3.5 h-3.5" />}
                  Save Beneficiary
                </button>
              </form>
            )}

            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {beneficiaries.length === 0 && (
                <p className="text-xs text-slate-500">No beneficiaries saved yet.</p>
              )}
              {beneficiaries.map((b) => (
                <div key={b.id} className="flex items-center gap-3 p-2.5 rounded-xl bg-slate-900/50 border border-slate-800">
                  <div
                    className="w-8 h-8 rounded-full flex items-center justify-center text-[10px] font-bold text-white shrink-0"
                    style={{ backgroundColor: b.avatar_color || '#3b82f6' }}
                  >
                    {b.name.split(' ').map((p) => p[0]).slice(0, 2).join('')}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-bold text-slate-200 truncate">{b.name}</p>
                    <p className="text-[10px] text-slate-500 font-mono truncate">{b.account_number}</p>
                  </div>
                  <span className="text-[9px] text-slate-500 uppercase font-bold shrink-0">{b.category}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
