import React, { useMemo, useRef, useState } from 'react';
import {
  UploadCloud,
  Link2,
  Sparkles,
  ScanFace,
  Volume2,
  Subtitles,
  Wand2,
  Clock,
  Flame,
  Lock,
  AlertCircle,
} from 'lucide-react';
import { PLANS } from '../constants/plans';
import { analyzeUploadedFile, analyzeVideoUrl, renderViralClip } from '../services/api';
import { incrementDailyClipsUsed } from '../firebase';
import CaptionStylePicker from './CaptionStylePicker';
import VerticalPreviewPlayer from './VerticalPreviewPlayer';

function ToggleSwitch({ label, description, icon: Icon, checked, onChange }) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      className="flex w-full items-center justify-between gap-3 rounded-2xl bg-white/65 p-3.5 text-left border border-white/90 transition hover:bg-white/85"
    >
      <div className="flex items-start gap-3">
        <div
          className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl transition ${
            checked ? 'bg-indigo-600 text-white shadow-sm' : 'bg-slate-100 text-slate-500'
          }`}
        >
          <Icon className="h-4.5 w-4.5" />
        </div>
        <div>
          <p className="text-xs font-bold text-slate-900">{label}</p>
          <p className="mt-0.5 text-[11px] text-slate-500">{description}</p>
        </div>
      </div>

      <span
        className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors ${
          checked ? 'bg-indigo-600' : 'bg-slate-300'
        }`}
      >
        <span
          className={`inline-block h-4.5 w-4.5 transform rounded-full bg-white shadow transition-transform ${
            checked ? 'translate-x-5' : 'translate-x-1'
          }`}
        />
      </span>
    </button>
  );
}

function formatSec(sec) {
  const s = Math.max(0, Math.round(sec));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m}:${String(rem).padStart(2, '0')}`;
}

export default function StudioWorkspace({
  userProfile,
  recentPayments,
  onQuotaIncremented,
  onOpenPricing,
}) {
  const plan = PLANS[userProfile?.plan] || PLANS.free;
  const fileInputRef = useRef(null);

  const [videoUrlInput, setVideoUrlInput] = useState('');
  const [localPreviewUrl, setLocalPreviewUrl] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [selectedMomentId, setSelectedMomentId] = useState('');
  const [customStart, setCustomStart] = useState(0);
  const [customEnd, setCustomEnd] = useState(30);

  // Studio Toggles
  const [enableReframe, setEnableReframe] = useState(true);
  const [enableAudioEnhance, setEnableAudioEnhance] = useState(true);
  const [enableCaptions, setEnableCaptions] = useState(true);
  const [captionStyleId, setCaptionStyleId] = useState('classic_clean');
  const [quality, setQuality] = useState('1080p');

  const [rendering, setRendering] = useState(false);
  const [renderedClip, setRenderedClip] = useState(null);
  const [error, setError] = useState('');

  const used = userProfile?.dailyClipsUsed ?? 0;
  const limit = userProfile?.dailyClipLimit ?? plan.dailyClipLimit;
  const quotaReached = used >= limit;

  const selectedMoment = useMemo(() => {
    if (!analysis?.moments?.length) return null;
    return analysis.moments.find((m) => m.id === selectedMomentId) || analysis.moments[0];
  }, [analysis, selectedMomentId]);

  const applyAnalysisResult = (data) => {
    setAnalysis(data);
    setRenderedClip(null);
    if (data.moments?.length) {
      setSelectedMomentId(data.moments[0].id);
      setCustomStart(data.moments[0].startTime);
      setCustomEnd(data.moments[0].endTime);
    } else {
      setCustomStart(0);
      setCustomEnd(Math.min(45, data.duration));
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;
    setError('');
    setAnalyzing(true);
    setRenderedClip(null);
    if (localPreviewUrl) URL.revokeObjectURL(localPreviewUrl);
    setLocalPreviewUrl(URL.createObjectURL(file));

    try {
      const data = await analyzeUploadedFile(file);
      applyAnalysisResult(data);
    } catch (err) {
      setError(err.message || 'Video analysis failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleUrlAnalyze = async (e) => {
    e.preventDefault();
    if (!videoUrlInput.trim()) return;
    setError('');
    setAnalyzing(true);
    setLocalPreviewUrl('');
    setRenderedClip(null);

    try {
      const data = await analyzeVideoUrl(videoUrlInput.trim(), userProfile.uid);
      applyAnalysisResult(data);
    } catch (err) {
      setError(err.message || 'URL analysis failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSelectMoment = (moment) => {
    setSelectedMomentId(moment.id);
    setCustomStart(moment.startTime);
    setCustomEnd(moment.endTime);
    setRenderedClip(null);
  };

  const handleRenderClip = async () => {
    if (!analysis?.sourceId) return;
    if (quotaReached) {
      onOpenPricing('pro_299');
      return;
    }
    setError('');
    setRendering(true);
    try {
      const result = await renderViralClip({
        sourceId: analysis.sourceId,
        startTime: Number(customStart),
        endTime: Number(customEnd),
        enableReframe,
        enableAudioEnhance,
        enableCaptions,
        captionStyle: captionStyleId,
        plan: plan.id,
        quality,
        uid: userProfile.uid,
      });
      setRenderedClip(result);
      await incrementDailyClipsUsed(userProfile.uid);
      onQuotaIncremented?.();
    } catch (err) {
      setError(err.message || 'Clip export failed.');
    } finally {
      setRendering(false);
    }
  };

  const pendingPayment = recentPayments?.find((p) => p.status === 'pending');

  return (
    <main className="mx-auto mt-5 max-w-7xl px-4">
      {pendingPayment && (
        <div className="mb-4 glass-card flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-amber-200/80 bg-amber-50/70">
          <div className="flex items-center gap-2 text-xs text-amber-900">
            <Clock className="h-4 w-4 text-amber-600" />
            <span>
              Pending UPI verification for <strong>{PLANS[pendingPayment.plan]?.name || pendingPayment.plan}</strong> (UTR:{' '}
              <span className="font-mono font-bold">{pendingPayment.utr}</span>). Admin approval activates your upgrade.
            </span>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left & Center Studio Controls (8 cols) */}
        <div className="space-y-6 lg:col-span-8">
          {/* Upload / URL Ingestion Card */}
          <div className="glass-card-lg p-6">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h2 className="text-lg font-extrabold text-slate-900">1. Add Long-Form Video</h2>
                <p className="text-xs text-slate-500">
                  Upload MP4/MOV/WebM or paste a YouTube / direct video link for Gemini Viral Analysis.
                </p>
              </div>
              {analysis && (
                <span className="rounded-full bg-indigo-50 px-3 py-1 text-[11px] font-bold text-indigo-700 border border-indigo-100">
                  {analysis.width}×{analysis.height} · {formatSec(analysis.duration)} · {analysis.analyzerSource}
                </span>
              )}
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              {/* Dropzone */}
              <div
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const dropped = e.dataTransfer.files?.[0];
                  if (dropped) handleFileUpload(dropped);
                }}
                className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-indigo-200/90 bg-white/55 p-5 text-center transition hover:border-indigo-400 hover:bg-white/80"
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="video/mp4,video/quicktime,video/webm,video/x-matroska"
                  className="hidden"
                  onChange={(e) => handleFileUpload(e.target.files?.[0])}
                />
                <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
                  <UploadCloud className="h-5 w-5" />
                </div>
                <p className="mt-2 text-xs font-bold text-slate-900">
                  {analyzing ? 'Analyzing with AI...' : 'Drop video or click to upload'}
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">MP4, MOV, WebM up to 500MB</p>
              </div>

              {/* Paste Link */}
              <form
                onSubmit={handleUrlAnalyze}
                className="flex flex-col justify-between rounded-2xl bg-white/55 p-5 border border-white/90"
              >
                <div>
                  <label className="flex items-center gap-1.5 text-xs font-bold text-slate-900">
                    <Link2 className="h-3.5 w-3.5 text-sky-500" />
                    Or paste a video URL
                  </label>
                  <input
                    type="url"
                    value={videoUrlInput}
                    onChange={(e) => setVideoUrlInput(e.target.value)}
                    placeholder="https://youtube.com/watch?v=..."
                    className="mt-2.5 w-full rounded-xl bg-white/90 px-3.5 py-2 text-xs text-slate-900 border border-slate-200 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
                  />
                </div>
                <button
                  type="submit"
                  disabled={analyzing || !videoUrlInput.trim()}
                  className="mt-3 inline-flex items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white transition hover:bg-slate-800 disabled:opacity-50"
                >
                  <Sparkles className="h-3.5 w-3.5 text-sky-300" />
                  {analyzing ? 'Finding Viral Clips...' : 'Analyze Link'}
                </button>
              </form>
            </div>

            {error && (
              <div className="mt-4 flex items-center gap-2 rounded-2xl bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700 border border-rose-200">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </div>

          {/* Viral Moments List */}
          {analysis?.moments?.length > 0 && (
            <div className="glass-card p-6">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
                  <Flame className="h-4.5 w-4.5 text-orange-500" />
                  2. AI Viral Moments Detected
                </h2>
                <span className="text-xs text-slate-500">Pick a segment or adjust timestamps</span>
              </div>

              <div className="space-y-2.5">
                {analysis.moments.map((moment) => {
                  const active = selectedMoment?.id === moment.id;
                  return (
                    <button
                      key={moment.id}
                      type="button"
                      onClick={() => handleSelectMoment(moment)}
                      className={`w-full rounded-2xl p-4 text-left transition ${
                        active
                          ? 'bg-white/95 ring-2 ring-indigo-500 shadow-md shadow-indigo-500/10'
                          : 'bg-white/55 hover:bg-white/85 border border-white/90'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-sm font-bold text-slate-900">{moment.title}</span>
                        <div className="flex items-center gap-2">
                          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                            {formatSec(moment.startTime)} – {formatSec(moment.endTime)}
                          </span>
                          <span className="rounded-full bg-gradient-to-r from-indigo-600 to-sky-500 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                            {moment.viralityScore}/100 Viral
                          </span>
                        </div>
                      </div>
                      <p className="mt-1.5 text-xs text-slate-600">{moment.hookReason}</p>
                    </button>
                  );
                })}
              </div>

              {/* Fine-tune clip timestamps */}
              <div className="mt-4 grid grid-cols-2 gap-3 rounded-2xl bg-white/60 p-3.5 border border-white">
                <div>
                  <label className="text-[11px] font-bold text-slate-600">Start Time (sec)</label>
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    max={Math.max(0, analysis.duration - 1)}
                    value={customStart}
                    onChange={(e) => setCustomStart(Number(e.target.value))}
                    className="mt-1 w-full rounded-xl bg-white px-3 py-1.5 text-xs font-semibold text-slate-900 border border-slate-200"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-bold text-slate-600">End Time (sec)</label>
                  <input
                    type="number"
                    step="0.5"
                    min={Number(customStart) + 1}
                    max={analysis.duration}
                    value={customEnd}
                    onChange={(e) => setCustomEnd(Number(e.target.value))}
                    className="mt-1 w-full rounded-xl bg-white px-3 py-1.5 text-xs font-semibold text-slate-900 border border-slate-200"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Studio Switches & Caption Styles */}
          <div className="glass-card p-6 space-y-5">
            <h2 className="text-base font-extrabold text-slate-900">
              3. AI Reframe, Audio Enhance &amp; Caption Style
            </h2>

            <div className="grid gap-3 sm:grid-cols-3">
              <ToggleSwitch
                label="AI Reframe"
                description="9:16 BlazeFace smooth crop"
                icon={ScanFace}
                checked={enableReframe}
                onChange={setEnableReframe}
              />
              <ToggleSwitch
                label="AI Audio Enhance"
                description="Noise removal + -14 LUFS"
                icon={Volume2}
                checked={enableAudioEnhance}
                onChange={setEnableAudioEnhance}
              />
              <ToggleSwitch
                label="AI Captions"
                description="Word-level Whisper sync"
                icon={Subtitles}
                checked={enableCaptions}
                onChange={setEnableCaptions}
              />
            </div>

            {/* Export Quality Selector */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-white/60 p-3.5 border border-white">
              <span className="text-xs font-bold text-slate-800">Export Resolution</span>
              <div className="flex flex-wrap gap-2">
                {[
                  { id: '1080p', label: '1080p', reqPlan: 'free' },
                  { id: '4k', label: '4K Ultra', reqPlan: 'pro_299' },
                  { id: '4k60', label: '4K 60fps', reqPlan: 'studio_1200' },
                ].map((q) => {
                  const unlocked = plan.availableQualities.includes(q.id);
                  const active = quality === q.id;
                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => {
                        if (unlocked) setQuality(q.id);
                        else onOpenPricing(q.reqPlan);
                      }}
                      className={`inline-flex items-center gap-1 rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                        active
                          ? 'bg-indigo-600 text-white shadow-sm'
                          : 'bg-white/85 text-slate-700 border border-slate-200 hover:bg-white'
                      }`}
                    >
                      {!unlocked && <Lock className="h-3 w-3 text-slate-400" />}
                      {q.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* 14 Caption Styles */}
            <div>
              <div className="mb-2.5 flex items-center justify-between">
                <span className="text-xs font-bold text-slate-800">
                  AI Caption Animation Library (14 Styles)
                </span>
                <span className="text-[11px] text-slate-500">
                  {plan.id === 'free'
                    ? '4 Free unlocked · Pro/Studio locked'
                    : plan.id === 'pro_299'
                      ? '9 Unlocked · Studio locked'
                      : 'All 14 Styles Unlocked'}
                </span>
              </div>
              <CaptionStylePicker
                selectedStyleId={captionStyleId}
                userPlanId={plan.id}
                disabled={!enableCaptions}
                onSelectStyle={setCaptionStyleId}
                onUpgradeNeeded={(targetPlan) => onOpenPricing(targetPlan)}
              />
            </div>

            {/* Generate Clip Action */}
            <button
              type="button"
              disabled={!analysis?.sourceId || rendering}
              onClick={handleRenderClip}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-600 via-sky-500 to-violet-500 py-4 text-sm font-extrabold text-white shadow-xl shadow-indigo-500/25 transition hover:brightness-105 active:scale-[0.99] disabled:opacity-50"
            >
              <Wand2 className="h-4.5 w-4.5" />
              {quotaReached
                ? `Daily Limit Reached (${used}/${limit}) — Upgrade via UPI`
                : rendering
                  ? 'Processing 9:16 AI Short...'
                  : 'Generate & Export Viral Short'}
            </button>
          </div>
        </div>

        {/* Right Sticky 9:16 Preview Player (4 cols) */}
        <div className="lg:col-span-4">
          <div className="lg:sticky lg:top-24">
            <VerticalPreviewPlayer
              localPreviewUrl={localPreviewUrl}
              renderedClip={renderedClip}
              selectedMoment={selectedMoment}
              enableReframe={enableReframe}
              enableAudioEnhance={enableAudioEnhance}
              enableCaptions={enableCaptions}
              captionStyleId={captionStyleId}
              isFreePlan={plan.watermark}
              rendering={rendering}
            />
          </div>
        </div>
      </div>
    </main>
  );
}
