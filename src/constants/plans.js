export const UPI_CONFIG = {
  upiId: import.meta.env.VITE_UPI_ID || '6386084198@fam',
  payeeName: import.meta.env.VITE_UPI_PAYEE_NAME || 'Vyral',
};

export const PLANS = {
  free: {
    id: 'free',
    name: 'Free',
    shortName: 'FREE',
    priceInr: 0,
    amountFormatted: '0.00',
    dailyClipLimit: 5,
    exportQuality: '1080p',
    qualityLabel: '1080p (Watermark)',
    watermark: true,
    allowedTiers: ['free'],
    availableQualities: ['1080p'],
    features: [
      '5 AI viral clips / day',
      '1080p export (VyralClipper watermark)',
      'AI 9:16 Face Reframe',
      'Basic AI Audio Enhance (-14 LUFS)',
      '4 Free Animated Caption Styles',
    ],
  },
  pro_299: {
    id: 'pro_299',
    name: 'Pro Pack',
    shortName: 'PRO_299',
    priceInr: 299,
    amountFormatted: '299.00',
    dailyClipLimit: 20,
    exportQuality: '4k',
    qualityLabel: 'Up to 4K (No Watermark)',
    watermark: false,
    allowedTiers: ['free', 'pro'],
    availableQualities: ['1080p', '4k'],
    popular: true,
    features: [
      '20 AI viral clips / day',
      'Up to 4K export · No Watermark',
      'Full AI Reframe + Studio Voice Enhance',
      'Pro Animations (Hormozi, Neon, Kinetic...)',
      'Priority zero-fee UPI unlock',
    ],
  },
  studio_1200: {
    id: 'studio_1200',
    name: 'Studio Membership',
    shortName: 'STUDIO_1200',
    priceInr: 1200,
    amountFormatted: '1200.00',
    dailyClipLimit: 100,
    exportQuality: '4k60',
    qualityLabel: '4K 60fps (No Watermark)',
    watermark: false,
    allowedTiers: ['free', 'pro', 'studio'],
    availableQualities: ['1080p', '4k', '4k60'],
    features: [
      '100 AI viral clips / day',
      '4K 60fps Ultra-Crisp · No Watermark',
      'All Pro + 5 Studio Premium Animations',
      'Priority Queue & Batch Export Ready',
      'Custom Editorial Font Preset',
    ],
  },
};

export const PLAN_LIST = [PLANS.free, PLANS.pro_299, PLANS.studio_1200];

export function canUseTier(userPlanId, requiredTier) {
  const plan = PLANS[userPlanId] || PLANS.free;
  return plan.allowedTiers.includes(requiredTier);
}
