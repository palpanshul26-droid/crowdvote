import React from 'react';
import { Sparkles, Scissors, Mic, Subtitles, ScanFace, ShieldCheck } from 'lucide-react';

export default function AuthScreen({ onGoogleSignIn, loading, error }) {
  const highlights = [
    {
      icon: Sparkles,
      title: 'Gemini Viral Detector',
      desc: 'Finds high-retention 30–60s hooks with virality scores.',
    },
    {
      icon: ScanFace,
      title: '9:16 AI Face Reframe',
      desc: 'BlazeFace + EMA smoothing keeps speakers centered.',
    },
    {
      icon: Mic,
      title: 'Studio Voice Enhance',
      desc: 'Denoises background hum & masters to -14 LUFS.',
    },
    {
      icon: Subtitles,
      title: '14 Caption Animations',
      desc: 'Word-level Whisper timestamps burned cleanly into MP4.',
    },
  ];

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-4xl">
        <div className="glass-card-lg p-8 md:p-12">
          <div className="grid gap-10 md:grid-cols-2 md:items-center">
            {/* Left Intro */}
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50/90 px-3.5 py-1 text-xs font-bold text-indigo-600 border border-indigo-100">
                <Sparkles className="h-3.5 w-3.5" />
                100% Zero-Cost AI Clipping Studio
              </span>
              <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
                Turn long videos into{' '}
                <span className="bg-gradient-to-r from-indigo-600 to-sky-500 bg-clip-text text-transparent">
                  viral 9:16 shorts
                </span>
              </h1>
              <p className="mt-3 text-sm leading-relaxed text-slate-600">
                Paste a link or upload a video. Our AI finds viral moments, reframes speakers vertically, cleans studio audio, and burns animated word-by-word captions.
              </p>

              {/* Google-Only Sign-In */}
              <div className="mt-7">
                <button
                  type="button"
                  disabled={loading}
                  onClick={onGoogleSignIn}
                  className="flex w-full items-center justify-center gap-3 rounded-2xl bg-slate-900 px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-slate-900/15 transition hover:bg-slate-800 active:scale-[0.99] disabled:opacity-60"
                >
                  <svg className="h-5 w-5" viewBox="0 0 24 24" aria-hidden="true">
                    <path
                      fill="#EA4335"
                      d="M12 10.2v3.9h5.4c-.2 1.3-1.5 3.9-5.4 3.9-3.2 0-5.9-2.7-5.9-6s2.7-6 5.9-6c1.8 0 3.1.8 3.8 1.5l2.6-2.5C16.7 3.4 14.6 2.5 12 2.5 6.8 2.5 2.5 6.8 2.5 12s4.3 9.5 9.5 9.5c5.5 0 9.1-3.9 9.1-9.3 0-.6-.1-1.1-.2-1.6H12z"
                    />
                  </svg>
                  {loading ? 'Connecting with Google...' : 'Continue with Google'}
                </button>

                <div className="mt-3 flex items-center justify-center gap-1.5 text-xs text-slate-500">
                  <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
                  <span>Google Sign-In only · Starts with 5 free clips/day</span>
                </div>

                {error && (
                  <p className="mt-3 rounded-xl bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700 border border-rose-200">
                    {error}
                  </p>
                )}
              </div>
            </div>

            {/* Right Feature Grid */}
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              {highlights.map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.title}
                    className="rounded-2xl bg-white/75 p-4 border border-white/90 shadow-sm"
                  >
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                      <Icon className="h-4.5 w-4.5" />
                    </div>
                    <h3 className="mt-2.5 text-sm font-bold text-slate-900">{item.title}</h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600">{item.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
