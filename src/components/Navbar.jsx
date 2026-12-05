import React from 'react';
import { Sparkles, Crown, LogOut, Zap } from 'lucide-react';
import { PLANS } from '../constants/plans';

export default function Navbar({ userProfile, onOpenPricing, onSignOut }) {
  const plan = PLANS[userProfile?.plan] || PLANS.free;
  const used = userProfile?.dailyClipsUsed ?? 0;
  const limit = userProfile?.dailyClipLimit ?? plan.dailyClipLimit;
  const pct = Math.min(100, Math.round((used / Math.max(1, limit)) * 100));

  return (
    <header className="sticky top-3 z-30 mx-auto max-w-7xl px-4">
      <div className="glass-card flex flex-wrap items-center justify-between gap-3 px-5 py-3">
        {/* Brand */}
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 via-sky-500 to-violet-500 text-white shadow-md shadow-indigo-500/25">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-extrabold tracking-tight text-slate-900">
                VyralClipper
              </span>
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-indigo-600 border border-indigo-100">
                {plan.name}
              </span>
            </div>
            <p className="text-xs text-slate-500">Zero-Cost AI Viral Studio</p>
          </div>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-3">
          {/* Daily Quota Pill */}
          <div className="glass-pill hidden sm:flex items-center gap-3 rounded-2xl px-3.5 py-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
              <Zap className="h-3.5 w-3.5 text-indigo-500" />
              <span>
                {used} / {limit} clips today
              </span>
            </div>
            <div className="h-2 w-20 overflow-hidden rounded-full bg-slate-200/80">
              <div
                className={`h-full rounded-full transition-all ${
                  used >= limit
                    ? 'bg-rose-500'
                    : 'bg-gradient-to-r from-indigo-500 to-sky-400'
                }`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>

          {/* Upgrade CTA */}
          {plan.id !== 'studio_1200' && (
            <button
              type="button"
              onClick={() => onOpenPricing('pro_299')}
              className="inline-flex items-center gap-1.5 rounded-2xl bg-gradient-to-r from-indigo-600 to-sky-500 px-4 py-2 text-xs font-bold text-white shadow-md shadow-indigo-500/20 transition hover:scale-[1.02] active:scale-[0.98]"
            >
              <Crown className="h-3.5 w-3.5" />
              Upgrade
            </button>
          )}

          {/* User Profile & Sign Out */}
          <div className="flex items-center gap-2.5 rounded-2xl bg-white/60 pl-2 pr-3 py-1.5 border border-white/80">
            {userProfile?.photoURL ? (
              <img
                src={userProfile.photoURL}
                alt={userProfile.displayName}
                className="h-7 w-7 rounded-full object-cover ring-2 ring-white"
              />
            ) : (
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-indigo-100 text-xs font-bold text-indigo-700">
                {(userProfile?.displayName || 'U')[0]}
              </div>
            )}
            <span className="hidden md:inline text-xs font-semibold text-slate-700 max-w-[120px] truncate">
              {userProfile?.displayName}
            </span>
            <button
              type="button"
              onClick={onSignOut}
              title="Sign out"
              className="rounded-lg p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
