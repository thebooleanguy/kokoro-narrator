
import torch
import soundfile as sf
from kokoro import KPipeline

# CPU inference
print("PyTorch:", torch.__version__)

# Initialize Kokoro's English pipeline
pipeline = KPipeline(lang_code="a")

# Test narration
text = """
There's something strange about the way time passes.

When you're living through something, it rarely feels particularly significant.
Most days are just ordinary.

You wake up, go to work, talk to the same people,
visit the same places, and go home.

And you do it all over again.
"""

# Generate audio using Fable
audio_chunks = []

for _, _, audio in pipeline(
    text,
    voice="bm_fable",
    speed=0.8,
    split_pattern=r"\n+"
):
    audio_chunks.append(audio)

# Combine generated chunks
audio = torch.cat(audio_chunks)

# Save WAV
sf.write("fable_test.wav", audio.numpy(), 24000)

print("Saved fable_test.wav")
