import React from 'react';
import { Lock, Check } from 'lucide-react';
import { CAPTION_STYLES } from '../constants/captionStyles';
import { canUseTier } from '../constants/plans';

export default function CaptionStylePicker({
  selectedStyleId,
  userPlanId,
  disabled,
  onSelectStyle,
  onUpgradeNeeded,
}) {
  const tierColors = {
    free: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    pro: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    studio: 'bg-violet-50 text-violet-700 border-violet-200',
  };

  return (
    <div className={disabled ? 'opacity-50 pointer-events-none' : ''}>
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        {CAPTION_STYLES.map((style) => {
          const unlocked = canUseTier(userPlanId, style.tier);
          const isSelected = selectedStyleId === style.id;
          const targetPlan = style.tier === 'studio' ? 'studio_1200' : 'pro_299';

          return (
            <button
              key={style.id}
              type="button"
              onClick={() => {
                if (unlocked) {
                  onSelectStyle(style.id);
                } else {
                  onUpgradeNeeded(targetPlan);
                }
              }}
              className={`group relative flex flex-col items-start rounded-2xl p-3 text-left transition ${
                isSelected
                  ? 'bg-white/95 ring-2 ring-indigo-500 shadow-md shadow-indigo-500/10'
                  : 'bg-white/55 hover:bg-white/85 border border-white/80'
              }`}
            >
              <div className="flex w-full items-center justify-between gap-2">
                <span className="text-xs font-bold text-slate-900">{style.name}</span>
                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-bold ${
                    tierColors[style.tier]
                  }`}
                >
                  {!unlocked && <Lock className="h-2.5 w-2.5" />}
                  {isSelected && unlocked && <Check className="h-2.5 w-2.5" />}
                  {style.badge}
                </span>
              </div>
              <p className="mt-1 text-[11px] leading-snug text-slate-500">{style.description}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
