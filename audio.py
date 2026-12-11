from pathlib import Path

import numpy as np
import soundfile as sf

from config import SAMPLE_RATE


def combine_clips(
    clip_paths: list[Path],
    output_path: Path,
    pause_ms: int,
) -> None:
    if not clip_paths:
        raise ValueError("There are no paragraph clips to combine")
    if pause_ms < 0:
        raise ValueError("Paragraph pause cannot be negative")

    clips = []
    channel_count = None
    for clip_path in clip_paths:
        audio, sample_rate = sf.read(clip_path, dtype="float32", always_2d=True)
        if sample_rate != SAMPLE_RATE:
            raise ValueError(
                f"{clip_path.name} uses {sample_rate} Hz; expected {SAMPLE_RATE} Hz"
            )
        if channel_count is None:
            channel_count = audio.shape[1]
        elif audio.shape[1] != channel_count:
            raise ValueError(f"{clip_path.name} has an incompatible channel count")
        clips.append(audio)

    pause_samples = round(SAMPLE_RATE * pause_ms / 1000)
    silence = np.zeros((pause_samples, channel_count), dtype=np.float32)
    parts = []
    for index, clip in enumerate(clips):
        if index:
            parts.append(silence)
        parts.append(clip)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(
        output_path,
        np.concatenate(parts, axis=0),
        SAMPLE_RATE,
        format="WAV",
        subtype="PCM_16",
    )