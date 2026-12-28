/*
 * Header.tsx
 * H-BRIDGE Combined System - Top bar: mobile hamburger, page title,
 * and the PERSISTENT enrollment banner (account lifecycle rule:
 * PENDING_ENROLLMENT customers must complete dual-modality enrollment).
 */

import React from 'react';
import { Menu, ShieldAlert, Fingerprint, ShieldCheck } from 'lucide-react';
import { User } from '../types';

interface HeaderProps {
  currentTab: string;
  currentUser: User | null;
  onMenuClick: () => void;
  onGoToEnrollment?: () => void;
}

const TITLES: Record<string, { title: string; subtitle: string }> = {
  dashboard: {
    title: 'Financial Overview',
    subtitle: 'Primary Account Liquidity & Wealth Management',
  },
  transfers: {
    title: 'Wire Transfer',
    subtitle: 'Agent-Verified Federal Wire Settlement via H-BRIDGE Gates',
  },
  history: {
    title: 'Transaction Ledger',
    subtitle: 'Audited Statement of Account Debits, Credits & Wire Transfers',
  },
  admin: {
    title: 'ApexBank SOC & Behavioral Biometrics Core',
    subtitle: 'Mendeley BHS Core Architecture, Model Operations & ADR-12 Governance Console',
  },
};

export const Header: React.FC<HeaderProps> = ({
  currentTab,
  currentUser,
  onMenuClick,
}) => {
  const current = TITLES[currentTab] || TITLES.dashboard;
  const isAdmin = currentUser?.role === 'ADMIN';

  return (
    <header className="bg-[#0b1120]/75 backdrop-blur-md border-b border-slate-800/80">
      <div className="h-16 lg:h-20 px-4 lg:px-8 flex items-center gap-3">
        {/* Mobile hamburger */}
        <button
          onClick={onMenuClick}
          className="lg:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 transition-colors"
          aria-label="Open menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex-1 min-w-0">
          <h1 className="text-base lg:text-xl font-bold text-white tracking-tight truncate">
            {current.title}
          </h1>
          <p className="hidden sm:block text-[11px] lg:text-xs text-slate-500 truncate">{current.subtitle}</p>
        </div>

        {/* Account status chip */}
        {currentUser && (
          <div
            className={`hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full border text-[10px] font-bold tracking-wider ${
              isAdmin
                ? 'bg-purple-500/10 text-purple-300 border-purple-500/40'
                : currentUser.account_status === 'ACTIVE'
                ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/40'
                : 'bg-amber-500/10 text-amber-300 border-amber-500/40'
            }`}
          >
            {isAdmin || currentUser.account_status === 'ACTIVE' ? (
              <ShieldCheck className="w-3.5 h-3.5" />
            ) : (
              <ShieldAlert className="w-3.5 h-3.5" />
            )}
            {isAdmin ? 'ADMIN SESSION' : currentUser.account_status.replace('_', ' ')}
          </div>
        )}
      </div>
    </header>
  );
};

export default Header;
