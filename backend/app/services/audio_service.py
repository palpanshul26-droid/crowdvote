"""AI Audio Enhancement: 48kHz extraction, DeepFilterNet / RNNoise / FFmpeg denoise, and -14 LUFS loudnorm."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def _find_rnnoise_model() -> Path | None:
    env_path = os.getenv("RNNOISE_MODEL_PATH", "")
    candidates = [
        Path(env_path) if env_path else None,
        Path("/app/models/sh.rnnn"),
        Path("/usr/share/rnnoise/sh.rnnn"),
    ]
    for path in candidates:
        if path and path.is_file():
            return path
    return None


def enhance_audio_track(
    input_video: Path,
    enhanced_wav_out: Path,
    work_dir: Path,
    mode: str = "studio",
) -> Path:
    """Extract 48kHz WAV, denoise with DeepFilterNet or FFmpeg RNNoise/afftdn, and normalize to -14 LUFS."""
    raw_wav = work_dir / f"raw48k_{input_video.stem}.wav"
    denoised_wav = work_dir / f"denoised48k_{input_video.stem}.wav"

    try:
        # 1. Extract 48kHz stereo/mono WAV
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(input_video),
                "-vn",
                "-acodec",
                "pcm_s16le",
                "-ar",
                "48000",
                "-ac",
                "1",
                str(raw_wav),
            ],
            capture_output=True,
            check=True,
        )

        # 2. Run DeepFilterNet if installed, else FFmpeg RNNoise (arnndn) / afftdn
        deep_filter_bin = shutil.which("deep-filter")
        rnnoise_model = _find_rnnoise_model()

        if deep_filter_bin and mode == "studio":
            df_out_dir = work_dir / f"df_{input_video.stem}"
            df_out_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [deep_filter_bin, str(raw_wav), "-o", str(df_out_dir)],
                capture_output=True,
                check=True,
            )
            candidates = list(df_out_dir.glob("*.wav"))
            source_for_master = candidates[0] if candidates else raw_wav
        elif rnnoise_model:
            model_escaped = str(rnnoise_model).replace("\\", "/").replace(":", "\\:")
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(raw_wav),
                    "-af",
                    f"highpass=f=80,arnndn=m='{model_escaped}'",
                    str(denoised_wav),
                ],
                capture_output=True,
                check=True,
            )
            source_for_master = denoised_wav
        else:
            # Pure FFmpeg zero-dependency speech denoise chain
            denoise_filter = (
                "highpass=f=85,afftdn=nf=-25:tn=1"
                if mode == "basic"
                else "highpass=f=80,afftdn=nf=-28:tn=1,deesser=i=0.35:m=0.5"
            )
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(raw_wav),
                    "-af",
                    denoise_filter,
                    str(denoised_wav),
                ],
                capture_output=True,
                check=True,
            )
            source_for_master = denoised_wav

        # 3. Studio vocal presence + broadcast -14 LUFS loudness normalization
        if mode == "studio":
            master_filter = (
                "equalizer=f=220:t=q:w=1.1:g=2.0,"
                "equalizer=f=3200:t=q:w=1.2:g=3.2,"
                "acompressor=threshold=-20dB:ratio=3:attack=5:release=60:makeup=2,"
                "loudnorm=I=-14:TP=-1.5:LRA=11"
            )
        else:
            master_filter = "loudnorm=I=-14:TP=-1.5:LRA=11"

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(source_for_master),
                "-af",
                master_filter,
                "-ar",
                "48000",
                "-ac",
                "2",
                str(enhanced_wav_out),
            ],
            capture_output=True,
            check=True,
        )
        return enhanced_wav_out
    finally:
        raw_wav.unlink(missing_ok=True)
        denoised_wav.unlink(missing_ok=True)
        df_dir = work_dir / f"df_{input_video.stem}"
        if df_dir.exists():
            shutil.rmtree(df_dir, ignore_errors=True)
