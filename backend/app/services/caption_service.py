"""Faster-Whisper word-level transcription and 14-style ASS subtitle generator."""

from __future__ import annotations

import gc
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from app.config import CAPTION_STYLES, settings


@dataclass
class WordTiming:
    word: str
    start: float
    end: float


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str
    words: list[WordTiming]


def _hex_to_ass(hex_color: str, alpha: int = 0) -> str:
    """Convert #RRGGBB and alpha (0=opaque..255=transparent) to ASS &HAABBGGRR&."""
    clean = hex_color.lstrip("#")
    r = clean[0:2]
    g = clean[2:4]
    b = clean[4:6]
    return f"&H{alpha:02X}{b.upper()}{g.upper()}{r.upper()}&"


def _format_ass_time(seconds: float) -> str:
    """Format seconds as H:MM:SS.cs for ASS dialogue lines."""
    total_cs = max(0, int(round(seconds * 100)))
    cs = total_cs % 100
    total_s = total_cs // 100
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").strip()


@lru_cache(maxsize=1)
def _get_whisper_model():
    """Load Faster-Whisper CPU int8 model lazily to stay well under 1GB RAM."""
    from faster_whisper import WhisperModel

    return WhisperModel(
        settings.WHISPER_MODEL,
        device="cpu",
        compute_type=settings.WHISPER_COMPUTE_TYPE,
        cpu_threads=2,
    )


def extract_16k_mono_wav(input_media: Path, wav_out: Path, start: float | None = None, end: float | None = None) -> Path:
    """Extract lightweight 16kHz mono PCM WAV for Faster-Whisper transcription."""
    cmd = ["ffmpeg", "-y"]
    if start is not None and start > 0:
        cmd.extend(["-ss", f"{start:.3f}"])
    if end is not None and start is not None and end > start:
        cmd.extend(["-t", f"{end - start:.3f}"])
    cmd.extend([
        "-i", str(input_media),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(wav_out),
    ])
    subprocess.run(cmd, capture_output=True, check=True)
    return wav_out


def transcribe_with_word_timestamps(
    media_path: Path,
    work_dir: Path,
    start: float | None = None,
    end: float | None = None,
) -> list[TranscriptSegment]:
    """Transcribe speech with Faster-Whisper and return word-level timestamps."""
    wav_path = work_dir / f"whisper_{media_path.stem}.wav"
    try:
        extract_16k_mono_wav(media_path, wav_path, start=start, end=end)
        model = _get_whisper_model()
        segments_iter, _ = model.transcribe(
            str(wav_path),
            beam_size=1,
            word_timestamps=True,
            vad_filter=True,
        )
        results: list[TranscriptSegment] = []
        for seg in segments_iter:
            words: list[WordTiming] = []
            if seg.words:
                for w in seg.words:
                    token = (w.word or "").strip()
                    if token:
                        words.append(
                            WordTiming(
                                word=token,
                                start=max(0.0, float(w.start)),
                                end=max(float(w.start) + 0.05, float(w.end)),
                            )
                        )
            elif seg.text.strip():
                # Proportional fallback if segment lacks per-word timestamps
                tokens = seg.text.strip().split()
                span = max(0.2, float(seg.end) - float(seg.start))
                step = span / max(1, len(tokens))
                for idx, tok in enumerate(tokens):
                    ws = float(seg.start) + idx * step
                    words.append(WordTiming(word=tok, start=ws, end=ws + step))

            if words:
                results.append(
                    TranscriptSegment(
                        start=float(seg.start),
                        end=float(seg.end),
                        text=seg.text.strip(),
                        words=words,
                    )
                )
        return results
    finally:
        if wav_path.exists():
            wav_path.unlink(missing_ok=True)
        gc.collect()


def flatten_words(segments: Iterable[TranscriptSegment]) -> list[WordTiming]:
    words: list[WordTiming] = []
    for seg in segments:
        words.extend(seg.words)
    return words


def group_words_into_cues(words: list[WordTiming], max_words: int = 3) -> list[list[WordTiming]]:
    """Group word timings into crisp short-form mobile cues (1–3 words per line)."""
    if not words:
        return []
    cues: list[list[WordTiming]] = []
    current: list[WordTiming] = []
    for word in words:
        if current:
            gap = word.start - current[-1].end
            ends_sentence = current[-1].word.endswith((".", "!", "?"))
            if len(current) >= max_words or gap > 0.45 or ends_sentence:
                cues.append(current)
                current = []
        current.append(word)
    if current:
        cues.append(current)
    return cues


def _style_definition(style_id: str) -> str:
    """Return the [V4+ Styles] Format + Style line for any of the 14 caption styles."""
    white = _hex_to_ass("#FFFFFF")
    black = _hex_to_ass("#0F172A")
    gold = _hex_to_ass("#FACC15")
    cyan = _hex_to_ass("#22D3EE")
    coral = _hex_to_ass("#FB7185")
    glass_bg = _hex_to_ass("#0F172A", alpha=110)

    # Defaults: Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour,
    # Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
    presets = {
        "classic_clean": ("DejaVu Sans", 64, white, gold, black, _hex_to_ass("#000000", 140), -1, 1, 4, 2),
        "pop_in_bold": ("DejaVu Sans", 74, white, gold, black, _hex_to_ass("#000000", 120), -1, 1, 6, 3),
        "minimalist_glass": ("DejaVu Sans", 60, white, cyan, glass_bg, glass_bg, -1, 3, 12, 0),
        "karaoke_highlight": ("DejaVu Sans", 68, gold, white, black, _hex_to_ass("#000000", 130), -1, 1, 5, 2),
        "hormozi_bounce": ("DejaVu Sans", 80, gold, white, black, _hex_to_ass("#000000", 100), -1, 1, 7, 4),
        "neon_glow": ("DejaVu Sans", 72, white, cyan, cyan, _hex_to_ass("#06B6D4", 160), -1, 1, 5, 0),
        "kinetic_slide": ("DejaVu Sans", 70, white, coral, black, _hex_to_ass("#000000", 120), -1, 1, 5, 3),
        "typewriter_pulse": ("DejaVu Sans Mono", 62, white, cyan, black, _hex_to_ass("#000000", 120), -1, 1, 4, 2),
        "word_zoom": ("DejaVu Sans", 88, white, gold, black, _hex_to_ass("#000000", 110), -1, 1, 7, 4),
        "floating_3d_shadow": ("DejaVu Sans", 76, white, gold, black, _hex_to_ass("#020617", 40), -1, 1, 4, 9),
        "glitch_cyber": ("DejaVu Sans", 74, white, cyan, _hex_to_ass("#EC4899"), _hex_to_ass("#06B6D4", 80), -1, 1, 5, 4),
        "split_color_viral": ("DejaVu Sans", 76, coral, white, black, _hex_to_ass("#000000", 110), -1, 1, 6, 3),
        "elastic_wave": ("DejaVu Sans", 76, white, gold, black, _hex_to_ass("#000000", 110), -1, 1, 6, 3),
        "custom_font_clean": ("DejaVu Serif", 68, _hex_to_ass("#FEFCE8"), gold, black, _hex_to_ass("#000000", 140), -1, 1, 4, 3),
    }

    font, size, pri, sec, outl, back, bold, bstyle, outline, shadow = presets.get(
        style_id, presets["classic_clean"]
    )
    return (
        f"Style: Default,{font},{size},{pri},{sec},{outl},{back},"
        f"{bold},0,0,0,100,100,1,0,{bstyle},{outline},{shadow},2,60,60,310,1"
    )


def build_ass_subtitles(
    words: list[WordTiming],
    style_id: str,
    play_res_x: int = 1080,
    play_res_y: int = 1920,
) -> str:
    """Build a complete ASS subtitle document for the selected style."""
    if style_id not in CAPTION_STYLES:
        style_id = "classic_clean"

    header = "\n".join([
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {play_res_x}",
        f"PlayResY: {play_res_y}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        _style_definition(style_id),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    events: list[str] = []
    center_x = play_res_x // 2
    base_y = int(play_res_y * 0.78)

    if style_id == "word_zoom":
        cues = [[w] for w in words]
    elif style_id in ("hormozi_bounce", "glitch_cyber", "elastic_wave", "split_color_viral"):
        cues = group_words_into_cues(words, max_words=2)
    else:
        cues = group_words_into_cues(words, max_words=3)

    lime = _hex_to_ass("#4ADE80")
    gold = _hex_to_ass("#FACC15")
    white = _hex_to_ass("#FFFFFF")
    coral = _hex_to_ass("#FB7185")
    mint = _hex_to_ass("#34D399")
    magenta = _hex_to_ass("#F472B6")
    cyan = _hex_to_ass("#22D3EE")

    for cue_idx, cue in enumerate(cues):
        cue_start = cue[0].start
        cue_end = max(cue_start + 0.15, cue[-1].end)
        start_str = _format_ass_time(cue_start)
        end_str = _format_ass_time(cue_end)

        if style_id == "classic_clean":
            line_text = " ".join(_escape_ass_text(w.word) for w in cue)
            styled = f"{{\\fad(60,60)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "pop_in_bold":
            line_text = " ".join(_escape_ass_text(w.word).upper() for w in cue)
            styled = f"{{\\fscx122\\fscy122\\t(0,110,\\fscx100\\fscy100)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "minimalist_glass":
            line_text = " ".join(_escape_ass_text(w.word) for w in cue)
            styled = f"{{\\fad(90,90)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "karaoke_highlight":
            parts = []
            for w in cue:
                dur_cs = max(10, int(round((w.end - w.start) * 100)))
                parts.append(f"{{\\kf{dur_cs}}}{_escape_ass_text(w.word)}")
            styled = " ".join(parts)
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "hormozi_bounce":
            # Active word spotlight: emit sub-events per word with alternating yellow/green emphasis
            for w_idx, active in enumerate(cue):
                ws = _format_ass_time(active.start)
                we = _format_ass_time(cue[w_idx + 1].start if w_idx + 1 < len(cue) else cue_end)
                rendered_words = []
                for j, w in enumerate(cue):
                    token = _escape_ass_text(w.word).upper()
                    if j == w_idx:
                        accent = lime if (cue_idx + j) % 2 else gold
                        rendered_words.append(f"{{\\c{accent}\\fscx114\\fscy114}}{token}{{\\c{white}\\fscx100\\fscy100}}")
                    else:
                        rendered_words.append(f"{{\\c{white}}}{token}")
                anim = "{\\fscx90\\fscy90\\t(0,80,\\fscx108\\fscy108)\\t(80,150,\\fscx100\\fscy100)}"
                events.append(f"Dialogue: 0,{ws},{we},Default,,0,0,0,,{anim}{' '.join(rendered_words)}")

        elif style_id == "neon_glow":
            line_text = " ".join(_escape_ass_text(w.word).upper() for w in cue)
            styled = f"{{\\be4\\fad(80,80)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "kinetic_slide":
            line_text = " ".join(_escape_ass_text(w.word) for w in cue)
            styled = f"{{\\move({center_x},{base_y + 50},{center_x},{base_y},0,150)\\fad(90,70)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "typewriter_pulse":
            for w_idx, active in enumerate(cue):
                ws = _format_ass_time(active.start)
                we = _format_ass_time(cue[w_idx + 1].start if w_idx + 1 < len(cue) else cue_end)
                prefix = " ".join(_escape_ass_text(w.word) for w in cue[: w_idx + 1])
                events.append(f"Dialogue: 0,{ws},{we},Default,,0,0,0,,{prefix}{{\\c{cyan}}}_{{\\c{white}}}")

        elif style_id == "word_zoom":
            token = _escape_ass_text(cue[0].word).upper()
            styled = f"{{\\fscx75\\fscy75\\t(0,95,\\fscx112\\fscy112)\\t(95,180,\\fscx100\\fscy100)}}{token}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "floating_3d_shadow":
            line_text = " ".join(_escape_ass_text(w.word) for w in cue)
            styled = f"{{\\move({center_x},{base_y + 20},{center_x},{base_y},0,220)\\fad(80,80)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "glitch_cyber":
            line_text = " ".join(_escape_ass_text(w.word).upper() for w in cue)
            styled = (
                f"{{\\c{magenta}\\t(0,55,\\c{cyan})\\t(55,110,\\c{white})"
                f"\\fscx115\\fscy95\\t(0,110,\\fscx100\\fscy100)}}{line_text}"
            )
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "split_color_viral":
            parts = []
            for j, w in enumerate(cue):
                col = coral if (cue_idx + j) % 2 == 0 else mint
                parts.append(f"{{\\c{col}}}{_escape_ass_text(w.word).upper()}")
            styled = f"{{\\fscx108\\fscy108\\t(0,120,\\fscx100\\fscy100)}}{' '.join(parts)}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        elif style_id == "elastic_wave":
            line_text = " ".join(_escape_ass_text(w.word) for w in cue)
            styled = (
                f"{{\\frz-3\\fscx85\\fscy85\\t(0,100,\\frz2\\fscx110\\fscy110)"
                f"\\t(100,190,\\frz0\\fscx100\\fscy100)}}{line_text}"
            )
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

        else:  # custom_font_clean
            line_text = " ".join(_escape_ass_text(w.word) for w in cue)
            styled = f"{{\\fad(100,100)}}{line_text}"
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{styled}")

    return header + "\n" + "\n".join(events) + "\n"
