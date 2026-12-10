#!/usr/bin/env python3
"""AI music bridge (MusicGen-small via transformers). Runs in .venv-ai.
Usage: musicgen.py <prompt> <output_wav> <duration_s>
Prints one JSON line. Model facebook/musicgen-small (300M, CC-BY-NC)."""
import json
import sys
import time
import wave

import numpy as np


def main():
    prompt, out, duration = sys.argv[1], sys.argv[2], float(sys.argv[3])
    t0 = time.time()
    from transformers import AutoProcessor, MusicgenForConditionalGeneration
    processor = AutoProcessor.from_pretrained("facebook/musicgen-small")
    model = MusicgenForConditionalGeneration.from_pretrained(
        "facebook/musicgen-small")
    inputs = processor(text=[prompt], padding=True, return_tensors="pt")
    tokens = max(50, int(duration * 50))  # 50 tokens = 1s for musicgen
    audio = model.generate(**inputs, max_new_tokens=tokens)
    sr = model.config.audio_encoder.sampling_rate
    samples = audio[0, 0].cpu().numpy()
    samples = np.clip(samples, -1, 1)
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((samples * 32767).astype(np.int16).tobytes())
    print(json.dumps({"ok": True, "output": out, "sample_rate": sr,
                      "samples": int(len(samples)),
                      "runtime_s": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
