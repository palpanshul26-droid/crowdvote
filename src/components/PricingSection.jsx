import React from 'react';
import { Check, Crown, Sparkles } from 'lucide-react';
import { PLAN_LIST } from '../constants/plans';

export default function PricingSection({ currentPlanId, onSelectPlanForUpi }) {
  return (
    <section id="pricing" className="mx-auto mt-10 max-w-7xl px-4 pb-16">
      <div className="text-center mb-8">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-white/75 px-3.5 py-1 text-xs font-bold text-indigo-600 border border-white">
          <Sparkles className="h-3.5 w-3.5" />
          0% Payment Gateway Fee · Direct UPI
        </span>
        <h2 className="mt-3 text-2xl font-extrabold text-slate-900 sm:text-3xl">
          Upgrade your daily viral output
        </h2>
        <p className="mt-1.5 text-sm text-slate-600">
          Start free with 5 daily clips, or unlock 4K watermark-free exports and Pro/Studio caption animations.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {PLAN_LIST.map((plan) => {
          const isCurrent = currentPlanId === plan.id;
          return (
            <div
              key={plan.id}
              className={`glass-card-lg relative flex flex-col justify-between p-6 ${
                plan.popular ? 'ring-2 ring-indigo-500/80' : ''
              }`}
            >
              {plan.popular && (
                <span className="absolute -top-3 right-6 rounded-full bg-gradient-to-r from-indigo-600 to-sky-500 px-3 py-1 text-[11px] font-bold text-white shadow-md">
                  Most Popular
                </span>
              )}

              <div>
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-extrabold text-slate-900">{plan.name}</h3>
                  {plan.id !== 'free' && <Crown className="h-5 w-5 text-amber-500" />}
                </div>
                <div className="mt-3 flex items-baseline gap-1">
                  <span className="text-3xl font-extrabold text-slate-900">
                    ₹{plan.priceInr.toLocaleString('en-IN')}
                  </span>
                  {plan.priceInr > 0 && (
                    <span className="text-xs font-medium text-slate-500">/ pack</span>
                  )}
                </div>
                <p className="mt-1 text-xs font-semibold text-indigo-600">
                  {plan.dailyClipLimit} clips / day · {plan.qualityLabel}
                </p>

                <ul className="mt-5 space-y-2.5">
                  {plan.features.map((feat) => (
                    <li key={feat} className="flex items-start gap-2 text-xs text-slate-700">
                      <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="mt-6">
                {isCurrent ? (
                  <div className="w-full rounded-2xl bg-slate-100 py-3 text-center text-xs font-bold text-slate-500">
                    Current Plan
                  </div>
                ) : plan.id === 'free' ? (
                  <div className="w-full rounded-2xl bg-white/60 py-3 text-center text-xs font-semibold text-slate-500 border border-white">
                    Included on Sign-In
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => onSelectPlanForUpi(plan.id)}
                    className={`w-full rounded-2xl py-3 text-xs font-bold text-white shadow-lg transition hover:scale-[1.01] ${
                      plan.popular
                        ? 'bg-gradient-to-r from-indigo-600 to-sky-500 shadow-indigo-500/25'
                        : 'bg-slate-900 shadow-slate-900/15 hover:bg-slate-800'
                    }`}
                  >
                    Upgrade via UPI (₹{plan.priceInr.toLocaleString('en-IN')})
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
