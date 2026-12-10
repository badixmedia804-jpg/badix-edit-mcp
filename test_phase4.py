#!/usr/bin/env python3
"""Phase 4 acceptance test: rembg cutout, Demucs vocal isolation,
auto-reframe (face), long-to-shorts, OpenCV tracking. Tiny clips;
runtimes measured and printed."""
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
MUS = os.path.expanduser("~/workspace/transcripts/package/music-maula-ali.mp3")
SEG = os.path.expanduser("~/workspace/transcripts/package/segment-audio.mp3")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def ff(args):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True)


def rms_db(path, start, dur):
    import numpy as np
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", path,
                        "-t", str(dur), "-ac", "1", "-ar", "22050",
                        "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(p.stdout, dtype=np.float32)
    if len(x) == 0:
        return -99.0
    return round(20 * math.log10(float(np.sqrt(np.mean(x ** 2))) + 1e-9), 2)


print("== setup ==", flush=True)
ff(["-loop", "1", "-i", KF, "-f", "lavfi", "-i",
    "sine=frequency=440:duration=2",
    "-vf", "scale=640:360", "-r", "10", "-t", "2",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p4-speaker.mp4"])
print("setup done", flush=True)

print("== 1. remove_background (rembg u2netp, magenta bg) ==", flush=True)
t0 = time.time()
r = json.loads(S.remove_background(f"{T}/p4-speaker.mp4", f"{T}/p4-cutout.mp4",
                                   "u2netp", "#FF00FF", "", "veryfast"))
corner = S._pixel_rgb(f"{T}/p4-cutout.mp4", 1.0, 15, 15)
face = S._pixel_rgb(f"{T}/p4-cutout.mp4", 1.0, 400, 130)
print(f"    {r['frames_processed']} frames, {r['seconds_per_frame']}s/frame, "
      f"total {time.time()-t0:.1f}s corner={corner} face={face}")
check("cutout: corner magenta, face kept",
      corner[0] > 180 and corner[2] > 180 and corner[1] < 90
      and not (face[0] > 180 and face[2] > 180 and face[1] < 90),
      f"corner={corner} face={face} frame={r['evidence_frame']}")

print("== 2. isolate_vocals (Demucs): music 5s then speech 5s ==", flush=True)
ff(["-i", MUS, "-t", "5", "-c:a", "pcm_s16le", f"{T}/p4-mus5.wav"])
ff(["-ss", "300", "-i", SEG, "-t", "5", "-c:a", "pcm_s16le", f"{T}/p4-sp5.wav"])
ff(["-i", f"{T}/p4-mus5.wav", "-i", f"{T}/p4-sp5.wav",
    "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1[a]", "-map", "[a]",
    "-c:a", "pcm_s16le", f"{T}/p4-mix10.wav"])
t0 = time.time()
r = json.loads(S.isolate_vocals(f"{T}/p4-mix10.wav", f"{T}/p4-vocals.wav",
                                f"{T}/p4-accomp.wav", "htdemucs"))
print(f"    demucs runtime {r['runtime_s']}s sources={r['sources']}")
voc_music = rms_db(f"{T}/p4-vocals.wav", 1.0, 3.0)
voc_speech = rms_db(f"{T}/p4-vocals.wav", 6.0, 3.0)
acc_music = rms_db(f"{T}/p4-accomp.wav", 1.0, 3.0)
acc_speech = rms_db(f"{T}/p4-accomp.wav", 6.0, 3.0)
print(f"    vocals RMS music-half={voc_music}dB speech-half={voc_speech}dB; "
      f"accomp music-half={acc_music}dB speech-half={acc_speech}dB")
check("vocals stem: speech half >> music half",
      voc_speech > voc_music + 6,
      f"voc {voc_music}->{voc_speech}dB")
check("accompaniment: music half > speech half",
      acc_music > acc_speech + 3,
      f"acc {acc_music} vs {acc_speech}dB")

print("== 3. auto_reframe face 16:9 -> 9:16 ==", flush=True)
r = json.loads(S.auto_reframe(f"{T}/p4-speaker.mp4", f"{T}/p4-vert.mp4",
                              360, 640, "face", "veryfast"))
v = r["probe"]["video"]
check("reframe dims 360x640 + face found",
      v["width"] == 360 and v["height"] == 640
      and not r["face_samples"].startswith("0/"),
      f"{v['width']}x{v['height']} face_samples={r['face_samples']} "
      f"method={r['method_used']} frame={r['evidence_frame']}")
r = json.loads(S.auto_reframe(f"{T}/p4-speaker.mp4", f"{T}/p4-vert-c.mp4",
                              360, 640, "center", "veryfast"))
check("reframe center dims", r["probe"]["video"]["width"] == 360, "")

print("== 4. long_to_shorts (energy peaks at 10-20s, 40-50s) ==", flush=True)
# 60s video; audio: quiet tone, loud speech bursts at 10s and 40s
ff(["-f", "lavfi", "-i", "testsrc2=s=640x360:r=25:d=60",
    "-f", "lavfi", "-i", "sine=frequency=220:duration=60,volume=0.02",
    "-ss", "300", "-i", SEG, "-ss", "400", "-i", SEG,
    "-filter_complex",
    "[2:a]atrim=0:10,adelay=10000|10000,volume=1.5[b1];"
    "[3:a]atrim=0:10,adelay=40000|40000,volume=1.5[b2];"
    "[1:a][b1][b2]amix=inputs=3:duration=first:normalize=0[a]",
    "-map", "0:v", "-map", "[a]",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-t", "60", f"{T}/p4-long60.mp4"])
r = json.loads(S.long_to_shorts(f"{T}/p4-long60.mp4", f"{T}/p4-shorts",
                                2, 10.0, True, 360, 640, "veryfast"))
starts = [c["start_s"] for c in r["clips"]]
print("    clips:", [(c["start_s"], c["end_s"], c["energy_score"])
                       for c in r["clips"]])
overlap = lambda s: (s < 20 and s + 10 > 10) or (s < 50 and s + 10 > 40)
check("shorts land on loud bursts + vertical",
      len(starts) == 2 and all(overlap(s) for s in starts)
      and r["clips"][0]["probe"]["video"]["width"] == 360,
      f"starts={starts}")

print("== 5. track_object CSRT (moving box) ==", flush=True)
ff(["-f", "lavfi", "-i", "color=c=black:s=640x360:r=25:d=4",
    "-f", "lavfi", "-i", "color=c=white:s=100x100:r=25:d=4",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
    "-filter_complex", "[0:v][1:v]overlay=x='t*130':y=130[v]",
    "-map", "[v]", "-map", "2:a",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p4-moving.mp4"])
r = json.loads(S.track_object(f"{T}/p4-moving.mp4", f"{T}/p4-tracked.mp4",
                              [0, 130, 100, 100], "csrt", True, "veryfast"))
final_cx = r["final_bbox"][0] + r["final_bbox"][2] // 2
print(f"    success_rate={r['success_rate']} final_bbox={r['final_bbox']} "
      f"points={r['track_points']}")
check("CSRT tracks box to the right",
      r["success_rate"] > 0.8 and final_cx > 400,
      f"success={r['success_rate']} final_cx={final_cx}")

print("\n== SUMMARY ==")
passed = sum(1 for _, ok, _ in RESULTS if ok)
for name, ok, detail in RESULTS:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
print(f"PHASE4: {passed}/{len(RESULTS)} PASS")
sys.exit(0 if passed == len(RESULTS) else 1)
