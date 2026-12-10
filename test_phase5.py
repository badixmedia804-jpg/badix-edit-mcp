#!/usr/bin/env python3
"""Phase 5 acceptance test: relight, MediaPipe portrait, XTTS voice
cloning, MusicGen, AudioGen, Wav2Lip lip-sync. Models download on first
use; CPU runtimes measured and printed. Failures reported honestly."""
import json
import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S

T = os.path.expanduser("~/workspace/video-edit-mcp/test")
os.makedirs(T, exist_ok=True)
KF = os.path.expanduser("~/workspace/transcripts/package/keyframe-200.jpg")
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
    if len(x) == 0:
        return -99.0
    return round(20 * math.log10(float(np.sqrt(np.mean(x ** 2))) + 1e-9), 2)


print("== setup ==", flush=True)
ff(["-loop", "1", "-i", KF, "-f", "lavfi", "-i",
    "sine=frequency=440:duration=2",
    "-vf", "scale=640:360", "-r", "10", "-t", "2",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p5-speaker.mp4"])
ff(["-ss", "300", "-i", SEG, "-t", "10", "-ac", "1", "-ar", "22050",
    "-c:a", "pcm_s16le", f"{T}/p5-ref10.wav"])
print("setup done", flush=True)

print("== 1. relight (dark clip) ==", flush=True)
ff(["-i", f"{T}/p5-speaker.mp4", "-vf", "eq=brightness=-0.35,format=yuv420p",
    "-c:v", "libx264", "-preset", "veryfast", "-c:a", "copy",
    f"{T}/p5-dark.mp4"])
r = json.loads(S.relight_video(f"{T}/p5-dark.mp4", f"{T}/p5-relit.mp4",
                               1.0, "veryfast"))
check("relight raises mean luma",
      r["mean_luma_after"] > r["mean_luma_before"] + 8,
      f"luma {r['mean_luma_before']} -> {r['mean_luma_after']} "
      f"frame={r['evidence_frame']}")

print("== 2. portrait_effect blur-bg (MediaPipe) ==", flush=True)
t0 = time.time()
try:
    r = json.loads(S.portrait_effect(f"{T}/p5-speaker.mp4",
                                     f"{T}/p5-portrait.mp4",
                                     "blur-bg", 25.0, "veryfast"))
    corner_before = S._pixel_rgb(f"{T}/p5-speaker.mp4", 1.0, 30, 30)
    corner_after = S._pixel_rgb(f"{T}/p5-portrait.mp4", 1.0, 30, 30)
    face_after = S._pixel_rgb(f"{T}/p5-portrait.mp4", 1.0, 400, 130)
    print(f"    runtime {r['runtime_s']}s frames={r['frames_processed']} "
          f"corner {corner_before}->{corner_after} face={face_after}")
    check("portrait blur-bg runs + frame evidence",
          r["frames_processed"] >= 15 and r["evidence_frame"] is not None,
          f"frame={r['evidence_frame']}")
except Exception as e:
    check("portrait blur-bg runs + frame evidence", False, f"ERROR: {e}")

print("== 3. clone_voice (XTTS v2, English) ==", flush=True)
t0 = time.time()
try:
    r = json.loads(S.clone_voice(
        "Assalamu alaikum. This is a voice cloning test from BadiX Media.",
        f"{T}/p5-ref10.wav", f"{T}/p5-clone.wav", "en"))
    dur = r["probe"]["duration_s"]
    level = rms_db(f"{T}/p5-clone.wav")
    print(f"    runtime {r['runtime_s']}s (wall {time.time()-t0:.0f}s) "
          f"dur={dur}s rms={level}dB")
    check("voice clone produced audible speech",
          1.5 < dur < 12 and level > -40, f"dur={dur} rms={level}dB")
except Exception as e:
    check("voice clone produced audible speech", False, f"ERROR: {e}")

print("== 4. generate_music (MusicGen-small, 5s) ==", flush=True)
t0 = time.time()
try:
    r = json.loads(S.generate_music("calm solo piano melody, slow and peaceful",
                                    f"{T}/p5-music.wav", 5.0))
    dur = r["probe"]["duration_s"]
    level = rms_db(f"{T}/p5-music.wav")
    print(f"    runtime {r['runtime_s']}s (wall {time.time()-t0:.0f}s) "
          f"dur={dur}s rms={level}dB sr={r['sample_rate']}")
    check("musicgen produced audible music",
          4.0 < dur < 6.5 and level > -45, f"dur={dur} rms={level}dB")
except Exception as e:
    check("musicgen produced audible music", False, f"ERROR: {e}")

print("== 5. generate_sfx (AudioGen-medium, 5s) ==", flush=True)
t0 = time.time()
try:
    r = json.loads(S.generate_sfx("rain falling on a tin roof with distant thunder",
                                  f"{T}/p5-sfx.wav", 5.0))
    dur = r["probe"]["duration_s"]
    level = rms_db(r["output"])
    print(f"    runtime {r['runtime_s']}s (wall {time.time()-t0:.0f}s) "
          f"dur={dur}s rms={level}dB")
    check("audiogen produced audible sfx",
          4.0 < dur < 6.5 and level > -50, f"dur={dur} rms={level}dB")
except Exception as e:
    check("audiogen produced audible sfx", False, f"BLOCKED/ERROR: {e}")

print("== 6. lip_sync (Wav2Lip, real lecture segment) ==", flush=True)
ff(["-ss", "200", "-i", FULL, "-t", "3", "-vf", "scale=640:360",
    "-r", "25", "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-preset", "veryfast", "-c:a", "aac", f"{T}/p5-face3.mp4"])
ff(["-ss", "500", "-i", SEG, "-t", "3", "-c:a", "pcm_s16le",
    f"{T}/p5-audio3.wav"])
t0 = time.time()
try:
    r = json.loads(S.lip_sync(f"{T}/p5-face3.mp4", f"{T}/p5-audio3.wav",
                              f"{T}/p5-lipsync.mp4"))
    print(f"    runtime {r['runtime_s']}s frames={r['frames']} "
          f"dur={r['probe']['duration_s']}")
    # mouth region should differ from input at some frame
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
    print(f"    mouth-region mean abs diff vs input: "
          f"{[round(d,2) for d in diffs]}")
    S.frame_grab(f"{T}/p5-lipsync.mp4", 1.5, f"{T}/p5-lipsync-frame.jpg")
    check("wav2lip output + mouth region changed",
          r["probe"]["duration_s"] > 2.5 and max(diffs) > 1.0,
          f"diffs={[round(d,2) for d in diffs]}")
except Exception as e:
    check("wav2lip output + mouth region changed", False, f"ERROR: {e}")

print("\n== SUMMARY ==")
passed = sum(1 for _, ok, _ in RESULTS if ok)
for name, ok, detail in RESULTS:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
print(f"PHASE5: {passed}/{len(RESULTS)} PASS")
sys.exit(0 if passed == len(RESULTS) else 1)
