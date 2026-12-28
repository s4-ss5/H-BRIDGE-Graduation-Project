/*
 * ReceiptModal.tsx
 * H-BRIDGE - Transaction receipt / verification detail modal.
 * Fresh combined-system build: full state machine + decision reason + audit meta.
 */

import React from 'react';
import { X, ShieldCheck, ShieldAlert, Clock, Cpu, Fingerprint, Hash, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { Transaction } from '../types';

interface ReceiptModalProps {
  transaction: Transaction | null;
  onClose: () => void;
}

const statusMeta: Record<string, { label: string; cls: string; icon: React.ReactNode }> = {
  EXECUTED: {
    label: 'EXECUTED & SETTLED',
    cls: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
    icon: <ShieldCheck className="w-4 h-4" />,
  },
  APPROVED: {
    label: 'APPROVED',
    cls: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
    icon: <ShieldCheck className="w-4 h-4" />,
  },
  STEP_UP_REQUIRED: {
    label: 'STEP-UP REQUIRED',
    cls: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
    icon: <Clock className="w-4 h-4" />,
  },
  PENDING_VERIFICATION: {
    label: 'PENDING VERIFICATION',
    cls: 'bg-blue-500/15 text-blue-300 border-blue-500/40',
    icon: <Clock className="w-4 h-4" />,
  },
  HOLD_FOR_REVIEW: {
    label: 'HELD FOR REVIEW',
    cls: 'bg-purple-500/15 text-purple-300 border-purple-500/40',
    icon: <AlertTriangle className="w-4 h-4" />,
  },
  REJECTED: {
    label: 'REJECTED',
    cls: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    icon: <ShieldAlert className="w-4 h-4" />,
  },
  FAILED: {
    label: 'FAILED',
    cls: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    icon: <ShieldAlert className="w-4 h-4" />,
  },
  TECHNICAL_FAILURE: {
    label: 'TECHNICAL FAILURE',
    cls: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    icon: <ShieldAlert className="w-4 h-4" />,
  },
};

export const ReceiptModal: React.FC<ReceiptModalProps> = ({ transaction, onClose }) => {
  if (!transaction) return null;
  const tx = transaction;
  const meta = statusMeta[tx.status] || statusMeta.PENDING_VERIFICATION;

  const Row: React.FC<{ label: string; children: React.ReactNode; mono?: boolean }> = ({ label, children, mono }) => (
    <div className="flex items-start justify-between gap-4 py-2 border-b border-slate-800/70 last:border-0">
      <span className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold pt-0.5">{label}</span>
      <span className={`text-xs text-slate-200 text-right break-all ${mono ? 'font-mono' : 'font-medium'}`}>{children}</span>
    </div>
  );

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg max-h-[90vh] overflow-y-auto rounded-2xl bg-[#0b1120] border border-slate-700 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 sticky top-0 bg-[#0b1120] z-10">
          <div className="flex items-center gap-3">
            <div className={`w-9 h-9 rounded-xl flex items-center justify-center border ${meta.cls}`}>
              {meta.icon}
            </div>
            <div>
              <p className="text-sm font-bold text-white">Transaction Receipt</p>
              <p className="text-[11px] text-slate-400 font-mono">{tx.transaction_ref}</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 space-y-5">
          {/* Amount hero */}
          <div className="p-4 rounded-xl bg-gradient-to-br from-slate-900 via-[#0f172a] to-blue-950/40 border border-slate-800 text-center">
            <p className="text-[11px] uppercase tracking-widest text-slate-500 font-semibold">Transfer Amount</p>
            <p className="text-3xl font-extrabold text-white font-mono mt-1">
              {tx.currency === 'USD' ? '$' : `${tx.currency} `}
              {tx.amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </p>
            <span className={`inline-flex items-center gap-1.5 mt-3 px-3 py-1 rounded-full text-[10px] font-bold tracking-wider border ${meta.cls}`}>
              {meta.icon}
              {meta.label}
            </span>
          </div>

          <div>
            <Row label="Recipient">{tx.recipient_name}</Row>
            <Row label="Account" mono>{tx.recipient_account_number}</Row>
            <Row label="Bank">{tx.recipient_bank}</Row>
            <Row label="Created" mono>{tx.created_at ? new Date(tx.created_at).toLocaleString() : '-'}</Row>
            {tx.executed_at && <Row label="Settled" mono>{new Date(tx.executed_at).toLocaleString()}</Row>}
            {tx.device_fingerprint && <Row label="Device" mono>{tx.device_fingerprint}</Row>}
            {tx.description && <Row label="Description">{tx.description}</Row>}
            {tx.material_hash && (
              <Row label="Canonical Digest" mono>
                <span className="inline-flex items-center gap-1"><Hash className="w-3 h-3 text-slate-500" />{tx.material_hash.slice(0, 26)}...</span>
              </Row>
            )}
          </div>

          {tx.decision_reason && (
            <div className={`p-3.5 rounded-xl border text-xs leading-relaxed ${
              tx.status === 'REJECTED' || tx.status === 'FAILED'
                ? 'bg-rose-950/20 border-rose-500/30 text-rose-200'
                : tx.status === 'EXECUTED' || tx.status === 'APPROVED'
                ? 'bg-emerald-950/20 border-emerald-500/30 text-emerald-200'
                : 'bg-slate-900/60 border-slate-700 text-slate-300'
            }`}>
              <p className="font-bold uppercase tracking-wider text-[10px] mb-1 flex items-center gap-1.5">
                {tx.status === 'REJECTED' ? <Cpu className="w-3 h-3" /> : <Fingerprint className="w-3 h-3" />}
                Verification Verdict
              </p>
              {tx.decision_reason}
            </div>
          )}

          <div className="flex items-center gap-2 text-[10px] text-slate-500 justify-center pt-1">
            <CheckCircle2 className="w-3 h-3 text-emerald-500" />
            Double-entry ledger enforced - Sum(Debits) == Sum(Credits)
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReceiptModal;
