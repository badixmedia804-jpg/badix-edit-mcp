#!/usr/bin/env python3
"""Voice cloning bridge (XTTS v2 via coqui-tts). Runs in .venv-ai.
Usage: voice_clone.py <text> <reference_wav> <output_wav> <language>
Prints one JSON line. XTTS v2 license: CPML (non-commercial use).
Languages: en es fr de it pt pl tr ru nl cs ar zh-cn ja hu ko hi
(Urdu is NOT supported by XTTS v2 — Arabic/Hindi are the closest.)"""
import json
import os
import sys
import time

os.environ.setdefault("COQUI_TOS_AGREED", "1")


def main():
    text, ref, out, lang = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    t0 = time.time()
    from TTS.api import TTS
    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
    tts.tts_to_file(text=text, speaker_wav=ref, language=lang, file_path=out)
    print(json.dumps({"ok": True, "output": out, "language": lang,
                      "runtime_s": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # report, never fake
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
