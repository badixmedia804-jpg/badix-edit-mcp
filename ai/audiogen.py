#!/usr/bin/env python3
"""AI SFX bridge (AudioGen-medium via audiocraft). Runs in .venv-ai.
Usage: audiogen.py <prompt> <output_wav> <duration_s>
Prints one JSON line. If audiocraft is not installed / fails, the error
is reported as-is — no substitute output is ever produced."""
import json
import sys
import time


def main():
    prompt, out, duration = sys.argv[1], sys.argv[2], float(sys.argv[3])
    t0 = time.time()
    from audiocraft.data.audio import audio_write
    from audiocraft.models import AudioGen
    model = AudioGen.get_pretrained("facebook/audiogen-medium")
    model.set_generation_params(duration=duration)
    wav = model.generate([prompt])
    stem = out.rsplit(".", 1)[0]
    audio_write(stem, wav[0].cpu(), model.sample_rate, strategy="loudness")
    print(json.dumps({"ok": True, "output": stem + ".wav",
                      "sample_rate": model.sample_rate,
                      "runtime_s": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
