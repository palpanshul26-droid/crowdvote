import React from 'react';
import { Download, ScanFace, Volume2, Subtitles, Sparkles } from 'lucide-react';
import { CAPTION_STYLES } from '../constants/captionStyles';
import { resolveApiUrl } from '../services/api';

export default function VerticalPreviewPlayer({
  localPreviewUrl,
  renderedClip,
  selectedMoment,
  enableReframe,
  enableAudioEnhance,
  enableCaptions,
  captionStyleId,
  isFreePlan,
  rendering,
}) {
  const activeStyle =
    CAPTION_STYLES.find((s) => s.id === captionStyleId) || CAPTION_STYLES[0];
  const downloadHref = renderedClip ? resolveApiUrl(renderedClip.downloadUrl) : null;
  const videoSrc = downloadHref || localPreviewUrl;

  return (
    <div className="glass-card p-5 flex flex-col items-center">
      <div className="w-full flex items-center justify-between mb-3">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Live 9:16 Studio Preview</h3>
          <p className="text-xs text-slate-500">
            {renderedClip ? 'Final AI-exported MP4 ready' : 'Real-time configuration preview'}
          </p>
        </div>
        {renderedClip && (
          <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-bold text-emerald-700 border border-emerald-200">
            {renderedClip.width}×{renderedClip.height} · {renderedClip.fps}fps
          </span>
        )}
      </div>

      {/* Vertical 9:16 Frame */}
      <div className="relative w-full max-w-[290px] aspect-[9/16] overflow-hidden rounded-[28px] bg-slate-900 shadow-2xl shadow-indigo-950/20 ring-4 ring-white/80">
        {videoSrc ? (
          <video
            key={videoSrc}
            src={videoSrc}
            controls
            playsInline
            className={`h-full w-full ${
              renderedClip
                ? 'object-cover'
                : enableReframe
                  ? 'object-cover'
                  : 'object-contain bg-slate-950'
            }`}
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center bg-gradient-to-b from-slate-800 via-indigo-950 to-slate-900 p-6 text-center text-white/85">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10 backdrop-blur-md">
              <Sparkles className="h-6 w-6 text-sky-300" />
            </div>
            <p className="mt-3 text-xs font-semibold">Upload or paste a video link</p>
            <p className="mt-1 text-[11px] text-slate-400">
              Your 9:16 vertical short will appear here
            </p>
          </div>
        )}

        {/* Free-tier watermark preview when not yet rendered */}
        {!renderedClip && isFreePlan && (
          <div className="pointer-events-none absolute right-3 top-3 rounded-lg bg-black/30 px-2 py-0.5 text-[10px] font-semibold text-white/70 backdrop-blur-sm">
            VyralClipper Free
          </div>
        )}

        {/* Active AI pipeline badges */}
        {!renderedClip && (
          <div className="pointer-events-none absolute left-3 top-3 flex flex-col gap-1.5">
            {enableReframe && (
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-900/60 px-2 py-0.5 text-[10px] font-semibold text-sky-200 backdrop-blur-md">
                <ScanFace className="h-3 w-3" /> Face Track
              </span>
            )}
            {enableAudioEnhance && (
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-900/60 px-2 py-0.5 text-[10px] font-semibold text-emerald-200 backdrop-blur-md">
                <Volume2 className="h-3 w-3" /> -14 LUFS
              </span>
            )}
          </div>
        )}

        {/* Live Simulated Caption Overlay (shown before final render burns ASS) */}
        {!renderedClip && enableCaptions && (
          <div className="pointer-events-none absolute inset-x-4 bottom-16 flex flex-col items-center text-center">
            <span className={`text-base leading-tight ${activeStyle.previewClass}`}>
              {selectedMoment?.title
                ? selectedMoment.title.split(' ').slice(0, 3).join(' ')
                : 'VIRAL AI HOOKS'}
            </span>
          </div>
        )}

        {/* Rendering Overlay */}
        {rendering && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-slate-950/75 backdrop-blur-sm text-white p-5 text-center">
            <div className="h-10 w-10 animate-spin rounded-full border-4 border-sky-400 border-t-transparent" />
            <p className="mt-3 text-xs font-bold">Rendering 9:16 AI Clip...</p>
            <p className="mt-1 text-[11px] text-slate-300">
              Face tracking · Audio denoise · Word captions
            </p>
          </div>
        )}
      </div>

      {/* Caption & Download Footer */}
      <div className="mt-4 w-full space-y-2.5">
        <div className="flex items-center justify-between rounded-2xl bg-white/70 px-3.5 py-2 text-xs border border-white">
          <span className="flex items-center gap-1.5 font-semibold text-slate-600">
            <Subtitles className="h-3.5 w-3.5 text-indigo-500" />
            Caption Style
          </span>
          <span className="font-bold text-slate-900">
            {enableCaptions ? activeStyle.name : 'Off'}
          </span>
        </div>

        {downloadHref && (
          <a
            href={downloadHref}
            download={`vyralclip_${renderedClip.clipId}.mp4`}
            className="flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-emerald-500 to-teal-500 px-4 py-3 text-xs font-bold text-white shadow-lg shadow-emerald-500/20 transition hover:brightness-105"
          >
            <Download className="h-4 w-4" />
            Download {renderedClip.width === 2160 ? '4K' : '1080p'} MP4
          </a>
        )}
      </div>
    </div>
  );
}
