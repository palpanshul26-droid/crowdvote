import React, { useCallback, useEffect, useState } from 'react';
import {
  fetchRecentPayments,
  resolveGoogleRedirect,
  signInWithGoogleOnly,
  signOutUser,
  subscribeAuth,
  syncUserProfile,
} from './firebase';
import AuthScreen from './components/AuthScreen';
import Navbar from './components/Navbar';
import StudioWorkspace from './components/StudioWorkspace';
import PricingSection from './components/PricingSection';
import UpiPaymentModal from './components/UpiPaymentModal';

export default function App() {
  const [authReady, setAuthReady] = useState(false);
  const [userProfile, setUserProfile] = useState(null);
  const [recentPayments, setRecentPayments] = useState([]);
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');
  const [upiModalPlan, setUpiModalPlan] = useState(null);

  const loadProfileAndPayments = useCallback(async (firebaseUser) => {
    const profile = await syncUserProfile(firebaseUser);
    setUserProfile(profile);
    try {
      const payments = await fetchRecentPayments(firebaseUser.uid);
      setRecentPayments(payments);
    } catch {
      setRecentPayments([]);
    }
  }, []);

  useEffect(() => {
    resolveGoogleRedirect();
    const fallbackTimer = setTimeout(() => {
      setAuthReady(true);
    }, 3000);
    const unsub = subscribeAuth(async (firebaseUser) => {
      clearTimeout(fallbackTimer);
      if (firebaseUser) {
        try {
          await loadProfileAndPayments(firebaseUser);
        } catch (err) {
          setAuthError(err?.message || 'Unable to load Firestore profile.');
        }
      } else {
        setUserProfile(null);
        setRecentPayments([]);
      }
      setAuthReady(true);
    });
    return () => {
      clearTimeout(fallbackTimer);
      unsub();
    };
  }, [loadProfileAndPayments]);

  const handleGoogleSignIn = async () => {
    setAuthError('');
    setAuthLoading(true);
    try {
      await signInWithGoogleOnly();
    } catch (err) {
      setAuthError(err?.message || 'Google Sign-In failed. Check Firebase Authorized Domains.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleQuotaIncremented = () => {
    setUserProfile((prev) =>
      prev ? { ...prev, dailyClipsUsed: (prev.dailyClipsUsed || 0) + 1 } : prev
    );
  };

  if (!authReady) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="glass-card px-6 py-4 text-sm font-bold text-slate-700">
          Loading VyralClipper Studio...
        </div>
      </div>
    );
  }

  if (!userProfile) {
    return (
      <AuthScreen
        onGoogleSignIn={handleGoogleSignIn}
        loading={authLoading}
        error={authError}
      />
    );
  }

  return (
    <div className="min-h-screen pb-10">
      <Navbar
        userProfile={userProfile}
        onOpenPricing={(planId) => setUpiModalPlan(planId)}
        onSignOut={signOutUser}
      />

      <StudioWorkspace
        userProfile={userProfile}
        recentPayments={recentPayments}
        onQuotaIncremented={handleQuotaIncremented}
        onOpenPricing={(planId) => setUpiModalPlan(planId)}
      />

      <PricingSection
        currentPlanId={userProfile.plan}
        onSelectPlanForUpi={(planId) => setUpiModalPlan(planId)}
      />

      {upiModalPlan && (
        <UpiPaymentModal
          planId={upiModalPlan}
          userProfile={userProfile}
          onClose={() => setUpiModalPlan(null)}
          onPaymentSubmitted={async () => {
            try {
              const payments = await fetchRecentPayments(userProfile.uid);
              setRecentPayments(payments);
            } catch {
              // ignore refresh failure
            }
          }}
        />
      )}
    </div>
  );
}
