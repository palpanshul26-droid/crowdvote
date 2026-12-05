import { initializeApp } from 'firebase/app';
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signInWithRedirect,
  getRedirectResult,
  signOut,
  onAuthStateChanged,
} from 'firebase/auth';
import {
  getFirestore,
  doc,
  getDoc,
  setDoc,
  updateDoc,
  addDoc,
  collection,
  query,
  where,
  orderBy,
  limit,
  getDocs,
  serverTimestamp,
  increment,
} from 'firebase/firestore';

const projectId = import.meta.env.VITE_FIREBASE_PROJECT_ID || 'aiclipper-27035';

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || 'AIzaSyBLgMOIF6-z7ovhROJXlMPrHv3K-9aJH9k',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || `${projectId}.firebaseapp.com`,
  projectId,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || `${projectId}.firebasestorage.app`,
  appId: import.meta.env.VITE_FIREBASE_APP_ID || '1:301952085147:android:9dd90d41058695c51a2a3e',
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);

// Google Sign-In ONLY
const googleProvider = new GoogleAuthProvider();
googleProvider.setCustomParameters({ prompt: 'select_account' });

export function getTodayDateString() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export async function signInWithGoogleOnly() {
  try {
    const result = await signInWithPopup(auth, googleProvider);
    return result.user;
  } catch (err) {
    // WebViews or mobile browsers with popup blockers fallback to redirect
    if (
      err?.code === 'auth/popup-blocked' ||
      err?.code === 'auth/operation-not-supported-in-this-environment'
    ) {
      await signInWithRedirect(auth, googleProvider);
      return null;
    }
    throw err;
  }
}

export async function resolveGoogleRedirect() {
  try {
    const res = await getRedirectResult(auth);
    return res?.user || null;
  } catch {
    return null;
  }
}

export async function signOutUser() {
  await signOut(auth);
}

export function subscribeAuth(callback) {
  return onAuthStateChanged(auth, callback);
}

/**
 * Ensures users/{uid} exists on first login and auto-resets dailyClipsUsed
 * whenever lastResetDate differs from today (YYYY-MM-DD).
 */
export async function syncUserProfile(firebaseUser) {
  const userRef = doc(db, 'users', firebaseUser.uid);
  const today = getTodayDateString();
  const snap = await getDoc(userRef);

  if (!snap.exists()) {
    const initialProfile = {
      email: firebaseUser.email || '',
      displayName: firebaseUser.displayName || 'Creator',
      photoURL: firebaseUser.photoURL || '',
      plan: 'free',
      dailyClipsUsed: 0,
      dailyClipLimit: 5,
      lastResetDate: today,
      planExpiryDate: null,
    };
    await setDoc(userRef, initialProfile);
    return { uid: firebaseUser.uid, ...initialProfile };
  }

  const data = snap.data();
  const updates = {};

  if (data.lastResetDate !== today) {
    updates.dailyClipsUsed = 0;
    updates.lastResetDate = today;
  }
  if ((firebaseUser.displayName || '') !== (data.displayName || '')) {
    updates.displayName = firebaseUser.displayName || data.displayName || 'Creator';
  }
  if ((firebaseUser.photoURL || '') !== (data.photoURL || '')) {
    updates.photoURL = firebaseUser.photoURL || '';
  }

  if (Object.keys(updates).length > 0) {
    await updateDoc(userRef, updates);
  }

  return {
    uid: firebaseUser.uid,
    ...data,
    ...updates,
  };
}

export async function incrementDailyClipsUsed(uid) {
  const userRef = doc(db, 'users', uid);
  await updateDoc(userRef, {
    dailyClipsUsed: increment(1),
  });
}

export async function submitUpiPaymentRecord({ uid, plan, amount, utr, txnRef }) {
  const paymentsRef = collection(db, 'payments');
  const docRef = await addDoc(paymentsRef, {
    uid,
    plan,
    amount,
    utr,
    txnRef,
    status: 'pending',
    createdAt: serverTimestamp(),
  });
  return docRef.id;
}

export async function fetchRecentPayments(uid) {
  const q = query(
    collection(db, 'payments'),
    where('uid', '==', uid),
    orderBy('createdAt', 'desc'),
    limit(5)
  );
  const snap = await getDocs(q);
  return snap.docs.map((d) => ({ id: d.id, ...d.data() }));
}
