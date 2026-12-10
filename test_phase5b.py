#!/usr/bin/env python3
"""Phase 5 rerun of fixed/remaining pieces: portrait (mask fix),
clone_voice (six installed), lip_sync. MusicGen/relight already PASS
in test_phase5.log; AudioGen attempted separately."""
import json
import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S

T = os.path.expanduser("~/workspace/video-edit-mcp/test")
SEG = os.path.expanduser("~/workspace/transcripts/package/segment-audio.mp3")
FULL = os.path.expanduser("~/workspace/transcripts/matched/full-segment.mp4")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def ff(args):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True)


def rms_db(path):
    import numpy as np
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                        "-ar", "22050", "-f", "f32le", "-"],
                       capture_output=True)
    x = np.frombuffer(p.stdout, dtype=np.float32)
    return round(20 * math.log10(float(np.sqrt(np.mean(x ** 2))) + 1e-9), 2) \
        if len(x) else -99.0


print("== portrait blur-bg (mask fix verify) ==", flush=True)
try:
    r = json.loads(S.portrait_effect(f"{T}/p5-speaker.mp4",
                                     f"{T}/p5-portrait.mp4",
                                     "blur-bg", 25.0, "veryfast"))
    corner = S._pixel_rgb(f"{T}/p5-portrait.mp4", 1.0, 30, 30)
    face = S._pixel_rgb(f"{T}/p5-portrait.mp4", 1.0, 400, 130)
    print(f"    corner={corner} face={face} runtime={r['runtime_s']}s")
    # corner background is green: after blur it must stay green-dominant
    check("portrait corner stays green (bg), face kept",
          corner[1] > corner[0] and corner[1] > corner[2]
          and face[0] > 150,
          f"corner={corner} face={face} frame={r['evidence_frame']}")
except Exception as e:
    check("portrait corner stays green (bg), face kept", False, f"ERROR: {e}")

print("== clone_voice XTTS ==", flush=True)
t0 = time.time()
try:
    r = json.loads(S.clone_voice(
        "Assalamu alaikum. This is a voice cloning test from BadiX Media.",
        f"{T}/p5-ref10.wav", f"{T}/p5-clone.wav", "en"))
    dur, level = r["probe"]["duration_s"], rms_db(f"{T}/p5-clone.wav")
    print(f"    runtime {r['runtime_s']}s wall {time.time()-t0:.0f}s "
          f"dur={dur} rms={level}dB")
    check("voice clone audible speech", 1.5 < dur < 12 and level > -40,
          f"dur={dur} rms={level}dB")
except Exception as e:
    check("voice clone audible speech", False, f"ERROR: {e}")

print("== lip_sync Wav2Lip ==", flush=True)
ff(["-ss", "200", "-i", FULL, "-t", "3", "-vf", "scale=640:360",
    "-r", "25", "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-preset", "veryfast", "-c:a", "aac", f"{T}/p5-face3.mp4"])
ff(["-ss", "500", "-i", SEG, "-t", "3", "-c:a", "pcm_s16le",
    f"{T}/p5-audio3.wav"])
t0 = time.time()
try:
    r = json.loads(S.lip_sync(f"{T}/p5-face3.mp4", f"{T}/p5-audio3.wav",
                              f"{T}/p5-lipsync.mp4"))
    import numpy as np

    def mouth(path, t):
        p = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
             "-frames:v", "1", "-vf", "crop=160:90:300:190,format=gray",
             "-f", "rawvideo", "-"], capture_output=True)
        return np.frombuffer(p.stdout, dtype=np.uint8).astype(float)
    diffs = [float(np.mean(np.abs(mouth(f"{T}/p5-face3.mp4", t)
                                  - mouth(f"{T}/p5-lipsync.mp4", t))))
             for t in (0.5, 1.5, 2.5)]
    S.frame_grab(f"{T}/p5-lipsync.mp4", 1.5, f"{T}/p5-lipsync-frame.jpg")
    print(f"    runtime {r['runtime_s']}s wall {time.time()-t0:.0f}s "
          f"frames={r['frames']} mouth diffs={[round(d,2) for d in diffs]}")
    check("wav2lip output + mouth changed",
          r["probe"]["duration_s"] > 2.5 and max(diffs) > 1.0,
          f"diffs={[round(d,2) for d in diffs]}")
except Exception as e:
    check("wav2lip output + mouth changed", False, f"ERROR: {e}")

print("\n== SUMMARY ==")
passed = sum(1 for _, ok, _ in RESULTS if ok)
for name, ok, detail in RESULTS:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
print(f"PHASE5B: {passed}/{len(RESULTS)} PASS")
sys.exit(0 if passed == len(RESULTS) else 1)
