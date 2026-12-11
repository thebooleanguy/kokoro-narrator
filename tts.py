from pathlib import Path
from typing import Any

import soundfile as sf
import torch
from kokoro import KPipeline

from config import SAMPLE_RATE


def create_pipeline(language_code: str) -> KPipeline:
    """Initialize Kokoro once so its model can be reused for all paragraphs."""
    return KPipeline(lang_code=language_code)


def generate_paragraph(
    pipeline: KPipeline,
    text: str,
    output_path: Path,
    voice: str,
    speed: float,
) -> None:
    audio_chunks = []

    for _, _, audio in pipeline(
        text,
        voice=voice,
        speed=speed,
        split_pattern=r"\n+",
    ):
        audio_chunks.append(audio)

    if not audio_chunks:
        raise RuntimeError("Kokoro returned no audio chunks")

    # Kokoro yields one or more tensors for a paragraph; join them before saving.
    audio = torch.cat(audio_chunks).detach().cpu().numpy()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output_path, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")