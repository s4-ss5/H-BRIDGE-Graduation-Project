/*
 * HistoryPage.tsx
 * H-BRIDGE Combined System - Audited transaction ledger with status filter,
 * search and receipt drill-down.
 */

import React, { useMemo, useState } from 'react';
import { History, Search, FileText, ShieldCheck, Clock, AlertTriangle, Ban } from 'lucide-react';
import { Transaction, TransactionStatus } from '../types';

interface HistoryPageProps {
  transactions: Transaction[];
  onInspect: (tx: Transaction) => void;
}

const FILTERS: { id: string; label: string; icon?: React.ReactNode }[] = [
  { id: 'ALL', label: 'All' },
  { id: 'EXECUTED', label: 'Settled', icon: <ShieldCheck className="w-3 h-3" /> },
  { id: 'PENDING_VERIFICATION', label: 'Pending', icon: <Clock className="w-3 h-3" /> },
  { id: 'STEP_UP_REQUIRED', label: 'Step-Up', icon: <Clock className="w-3 h-3" /> },
  { id: 'HOLD_FOR_REVIEW', label: 'On Hold', icon: <AlertTriangle className="w-3 h-3" /> },
  { id: 'REJECTED', label: 'Rejected', icon: <Ban className="w-3 h-3" /> },
];

const CHIP: Record<string, string> = {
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

export const HistoryPage: React.FC<HistoryPageProps> = ({ transactions, onInspect }) => {
  const [filter, setFilter] = useState('ALL');
  const [query, setQuery] = useState('');

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return transactions.filter((t) => {
      if (filter !== 'ALL' && t.status !== filter) return false;
      if (!q) return true;
      return (
        t.transaction_ref.toLowerCase().includes(q) ||
        t.recipient_name.toLowerCase().includes(q) ||
        String(t.amount).includes(q) ||
        (t.description || '').toLowerCase().includes(q)
      );
    });
  }, [transactions, filter, query]);

  return (
    <div className="space-y-4">
      {/* Controls */}
      <div className="flex flex-col md:flex-row md:items-center gap-3">
        <div className="flex gap-1.5 overflow-x-auto pb-1">
          {FILTERS.map((f) => (
            <button
              key={f.id}
              onClick={() => setFilter(f.id)}
              className={`shrink-0 inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-[11px] font-bold border transition-all ${
                filter === f.id
                  ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                  : 'bg-slate-900/60 text-slate-400 border-slate-800 hover:text-slate-200'
              }`}
            >
              {f.icon}
              {f.label}
            </button>
          ))}
        </div>
        <div className="relative md:ml-auto md:w-72">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search ref, recipient, amount..."
            className="w-full rounded-xl bg-slate-900/70 border border-slate-700 pl-9 pr-3 py-2.5 text-xs text-slate-100 font-mono placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/60"
          />
        </div>
      </div>

      {/* Ledger */}
      <div className="rounded-2xl bg-[#0b1120] border border-slate-800 overflow-hidden">
        {/* Header row (desktop) */}
        <div className="hidden md:grid grid-cols-12 gap-3 px-5 py-3 border-b border-slate-800 bg-slate-900/40 text-[10px] uppercase tracking-widest text-slate-500 font-bold">
          <span className="col-span-3">Reference</span>
          <span className="col-span-3">Recipient</span>
          <span className="col-span-2 text-right">Amount</span>
          <span className="col-span-2 text-center">Status</span>
          <span className="col-span-2 text-right">Date</span>
        </div>

        {rows.length === 0 && (
          <div className="p-10 text-center">
            <History className="w-6 h-6 text-slate-600 mx-auto mb-2" />
            <p className="text-xs text-slate-500">No transactions match the current filter.</p>
          </div>
        )}

        <div className="divide-y divide-slate-800/70">
          {rows.map((t) => (
            <button
              key={t.id}
              onClick={() => onInspect(t)}
              className="w-full text-left px-5 py-3.5 hover:bg-slate-800/40 transition-colors grid grid-cols-2 md:grid-cols-12 gap-2 md:gap-3 items-center"
            >
              <div className="col-span-1 md:col-span-3 min-w-0">
                <p className="text-[11px] font-mono text-cyan-300 truncate flex items-center gap-1.5">
                  <FileText className="w-3 h-3 text-slate-600 shrink-0" />
                  {t.transaction_ref}
                </p>
              </div>
              <div className="col-span-1 md:col-span-3 min-w-0">
                <p className="text-xs font-bold text-slate-200 truncate">{t.recipient_name}</p>
                <p className="text-[10px] text-slate-500 font-mono truncate md:hidden">{t.transaction_ref}</p>
              </div>
              <div className="md:col-span-2 md:text-right">
                <p className="text-xs font-bold text-white font-mono">${money(t.amount)}</p>
              </div>
              <div className="md:col-span-2 md:text-center">
                <span className={`inline-block text-[9px] font-bold px-2 py-1 rounded border ${CHIP[t.status as TransactionStatus] || 'bg-slate-800 text-slate-400 border-slate-700'}`}>
                  {t.status.replace(/_/g, ' ')}
                </span>
              </div>
              <div className="col-span-2 md:col-span-2 md:text-right">
                <p className="text-[10px] text-slate-500 font-mono">
                  {t.created_at ? new Date(t.created_at).toLocaleDateString() : '-'}
                  <span className="hidden md:inline">
                    {' '}
                    {t.created_at ? new Date(t.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
                  </span>
                </p>
              </div>
            </button>
          ))}
        </div>
      </div>

      <p className="text-[10px] text-slate-600 text-right font-mono">
        {rows.length} of {transactions.length} ledger entries - immutably audited
      </p>
    </div>
  );
};

export default HistoryPage;
