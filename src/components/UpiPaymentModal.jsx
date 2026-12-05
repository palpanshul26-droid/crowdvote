import React, { useEffect, useMemo, useState } from 'react';
import QRCode from 'qrcode';
import { X, QrCode, Smartphone, CheckCircle2, Copy, Check, ShieldCheck } from 'lucide-react';
import { PLANS, UPI_CONFIG } from '../constants/plans';
import { submitUpiPaymentRecord } from '../firebase';

function generateTxnRef() {
  const rand = Math.random().toString(36).substring(2, 8).toUpperCase();
  return `VYR${Date.now().toString().slice(-7)}${rand}`;
}

export default function UpiPaymentModal({ planId, userProfile, onClose, onPaymentSubmitted }) {
  const plan = PLANS[planId] || PLANS.pro_299;
  const [txnRef] = useState(() => generateTxnRef());
  const [qrDataUrl, setQrDataUrl] = useState('');
  const [utr, setUtr] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submittedId, setSubmittedId] = useState(null);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);

  const upiUri = useMemo(() => {
    const uidPart = (userProfile?.uid || 'USER').slice(0, 10);
    const note = `${plan.shortName}_${uidPart}`;
    const params = new URLSearchParams({
      pa: UPI_CONFIG.upiId,
      pn: UPI_CONFIG.payeeName,
      am: plan.amountFormatted,
      cu: 'INR',
      tn: note,
      tr: txnRef,
    });
    return `upi://pay?${params.toString()}`;
  }, [plan, userProfile?.uid, txnRef]);

  const gpayIntentUri = useMemo(() => {
    const query = upiUri.replace('upi://pay?', '');
    return `intent://pay?${query}#Intent;scheme=upi;package=com.google.android.apps.nbu.paisa.user;end`;
  }, [upiUri]);

  const paytmIntentUri = useMemo(() => {
    const query = upiUri.replace('upi://pay?', '');
    return `intent://pay?${query}#Intent;scheme=upi;package=net.one97.paytm;end`;
  }, [upiUri]);

  useEffect(() => {
    let cancelled = false;
    QRCode.toDataURL(upiUri, {
      width: 240,
      margin: 2,
      color: { dark: '#0F172A', light: '#FFFFFF' },
    })
      .then((url) => {
        if (!cancelled) setQrDataUrl(url);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [upiUri]);

  const launchUpiWithFallback = (intentUrl) => {
    const isAndroid = /Android/i.test(navigator.userAgent);
    if (isAndroid && intentUrl) {
      window.location.href = intentUrl;
      setTimeout(() => {
        // Fallback to generic upi:// chooser if target package is absent
        if (document.visibilityState === 'visible') {
          window.location.href = upiUri;
        }
      }, 1100);
    } else {
      window.location.href = upiUri;
    }
  };

  const handleCopyUpi = async () => {
    try {
      await navigator.clipboard.writeText(UPI_CONFIG.upiId);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Ignore clipboard permission errors
    }
  };

  const handleSubmitUtr = async (e) => {
    e.preventDefault();
    setError('');
    const cleanedUtr = utr.trim().toUpperCase();
    if (!/^[A-Z0-9]{12,22}$/.test(cleanedUtr)) {
      setError('Enter a valid 12-digit UTR / UPI Transaction Reference Number.');
      return;
    }
    setSubmitting(true);
    try {
      const paymentId = await submitUpiPaymentRecord({
        uid: userProfile.uid,
        plan: plan.id,
        amount: plan.priceInr,
        utr: cleanedUtr,
        txnRef,
      });
      setSubmittedId(paymentId);
      onPaymentSubmitted?.();
    } catch (err) {
      setError(err?.message || 'Failed to save payment verification. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-md">
      <div className="glass-card-lg relative w-full max-w-lg max-h-[92vh] overflow-y-auto p-6 sm:p-7">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close payment modal"
          className="absolute right-4 top-4 rounded-full bg-white/80 p-2 text-slate-500 transition hover:bg-white hover:text-slate-900"
        >
          <X className="h-4 w-4" />
        </button>

        {/* Header */}
        <div className="pr-8">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-[11px] font-bold text-emerald-700 border border-emerald-200">
            <ShieldCheck className="h-3.5 w-3.5" />
            0% Fee Direct UPI · Instant Ref Tracking
          </span>
          <h3 className="mt-2.5 text-xl font-extrabold text-slate-900">
            Upgrade to {plan.name} — ₹{plan.priceInr.toLocaleString('en-IN')}
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            Scan the QR or tap Google Pay / Paytm below. Amount (₹{plan.amountFormatted}) and payee are pre-filled automatically.
          </p>
        </div>

        {submittedId ? (
          <div className="mt-6 rounded-2xl bg-emerald-50/90 p-5 text-center border border-emerald-200">
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
            <h4 className="mt-3 text-base font-extrabold text-emerald-950">
              UTR Submitted for Verification
            </h4>
            <p className="mt-1.5 text-xs leading-relaxed text-emerald-800">
              Your payment reference <span className="font-mono font-bold">{utr.trim()}</span> (Txn:{' '}
              <span className="font-mono">{txnRef}</span>) is saved with status{' '}
              <span className="font-bold">pending</span>. Your {plan.name} quota activates immediately upon admin approval.
            </p>
            <button
              type="button"
              onClick={onClose}
              className="mt-5 w-full rounded-2xl bg-emerald-600 py-2.5 text-xs font-bold text-white hover:bg-emerald-700"
            >
              Back to Studio
            </button>
          </div>
        ) : (
          <>
            {/* Dynamic QR Code Box */}
            <div className="mt-5 flex flex-col items-center rounded-2xl bg-white/80 p-4 border border-white shadow-sm">
              {qrDataUrl ? (
                <img
                  src={qrDataUrl}
                  alt={`UPI QR for ${plan.name}`}
                  className="h-44 w-44 rounded-xl border border-slate-100 bg-white p-1.5"
                />
              ) : (
                <div className="flex h-44 w-44 items-center justify-center rounded-xl bg-slate-100 text-slate-400">
                  <QrCode className="h-10 w-10 animate-pulse" />
                </div>
              )}

              <div className="mt-3 flex flex-wrap items-center justify-center gap-2 text-xs">
                <span className="font-semibold text-slate-600">
                  UPI ID: <span className="font-mono font-bold text-slate-900">{UPI_CONFIG.upiId}</span>
                </span>
                <button
                  type="button"
                  onClick={handleCopyUpi}
                  className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-200"
                >
                  {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
                  {copied ? 'Copied' : 'Copy'}
                </button>
              </div>
              <p className="mt-1 text-[11px] text-slate-400 font-mono">Ref: {txnRef}</p>
            </div>

            {/* One-Tap UPI App Buttons */}
            <div className="mt-4">
              <p className="mb-2 flex items-center gap-1.5 text-xs font-bold text-slate-700">
                <Smartphone className="h-3.5 w-3.5 text-indigo-500" />
                One-Tap UPI Apps (Auto-Filled ₹{plan.amountFormatted})
              </p>
              <div className="grid grid-cols-3 gap-2.5">
                <button
                  type="button"
                  onClick={() => launchUpiWithFallback(gpayIntentUri)}
                  className="rounded-2xl bg-white/90 px-3 py-2.5 text-xs font-bold text-slate-800 border border-slate-200 shadow-sm transition hover:bg-indigo-50 hover:border-indigo-200"
                >
                  Google Pay
                </button>
                <button
                  type="button"
                  onClick={() => launchUpiWithFallback(paytmIntentUri)}
                  className="rounded-2xl bg-white/90 px-3 py-2.5 text-xs font-bold text-sky-700 border border-slate-200 shadow-sm transition hover:bg-sky-50 hover:border-sky-200"
                >
                  Paytm
                </button>
                <a
                  href={upiUri}
                  className="flex items-center justify-center rounded-2xl bg-slate-900 px-3 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-slate-800"
                >
                  Other UPI
                </a>
              </div>
            </div>

            {/* 12-Digit UTR Verification Form */}
            <form onSubmit={handleSubmitUtr} className="mt-5 space-y-3 border-t border-slate-200/70 pt-4">
              <label className="block text-xs font-bold text-slate-800">
                After paying, enter your 12-digit UTR / Ref Number
              </label>
              <input
                type="text"
                value={utr}
                onChange={(e) => setUtr(e.target.value)}
                placeholder="e.g. 432910582914"
                maxLength={22}
                required
                className="w-full rounded-2xl bg-white/90 px-4 py-2.5 text-sm font-mono text-slate-900 border border-slate-200 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
              />
              {error && (
                <p className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700 border border-rose-200">
                  {error}
                </p>
              )}
              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-2xl bg-gradient-to-r from-indigo-600 to-sky-500 py-3 text-xs font-bold text-white shadow-lg shadow-indigo-500/20 transition hover:brightness-105 disabled:opacity-60"
              >
                {submitting ? 'Submitting UTR...' : 'Verify Payment & Submit UTR'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
