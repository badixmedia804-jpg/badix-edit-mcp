#!/usr/bin/env python3
"""Phase 2 acceptance test: text styles/animations, Whisper captions,
karaoke, voice effects, ducking, loudness, denoise, beat markers.
Small clips only (640x360, seconds) — shared CPU. Evidence over claims."""
import json
import math
import os
import subprocess
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S

T = os.path.expanduser("~/workspace/video-edit-mcp/test")
os.makedirs(T, exist_ok=True)
SEG = os.path.expanduser("~/workspace/transcripts/package/segment-audio.mp3")
MUS = os.path.expanduser("~/workspace/transcripts/package/music-maula-ali.mp3")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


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


print("== setup: base clip + extracts ==")
ff(["-f", "lavfi", "-i", "color=c=0x14213d:s=640x360:r=25:d=8",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=8",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p2-base.mp4"])
ff(["-ss", "300", "-i", SEG, "-t", "15", "-c:a", "pcm_s16le", f"{T}/p2-speech15.wav"])
ff(["-ss", "300", "-i", SEG, "-t", "3", "-c:a", "pcm_s16le", f"{T}/p2-speech3.wav"])
ff(["-i", MUS, "-t", "30", "-c:a", "pcm_s16le", f"{T}/p2-music30.wav"])
print("setup done")

print("== 1. text overlay EN (title) + Urdu (caption) ==")
r = json.loads(S.add_text_overlay(f"{T}/p2-base.mp4", f"{T}/p2-title.mp4",
                                  "BADIX EDIT MCP", "title", 0, "white",
                                  True, "black@0.55", 0.5, 7.0, 0.3, "veryfast"))
check("overlay EN title", r["probe"]["duration_s"] > 7.5 and r["evidence_frame"],
      f"frame={r['evidence_frame']}")
r = json.loads(S.add_text_overlay(f"{T}/p2-base.mp4", f"{T}/p2-urdu.mp4",
                                  "اللہ کے نام سے شروع", "caption", 0, "white",
                                  True, "black@0.55", 0.5, 7.0, 0.3, "veryfast"))
check("overlay Urdu caption", r["evidence_frame"] is not None,
      f"font={r['font']} frame={r['evidence_frame']}")
r = json.loads(S.add_text_overlay(f"{T}/p2-base.mp4", f"{T}/p2-lower.mp4",
                                  "Engineer Muhammad Ali Mirza", "lower-third",
                                  0, "#FFD400", True, "black@0.7", 1.0, 6.0,
                                  0.3, "veryfast"))
check("overlay lower-third", r["evidence_frame"] is not None,
      f"frame={r['evidence_frame']}")

print("== 2. animated text: fade / slide-up / pop / typewriter ==")
for anim in ("fade", "slide-up", "pop"):
    r = json.loads(S.add_animated_text(f"{T}/p2-base.mp4", f"{T}/p2-anim-{anim}.mp4",
                                       "Phase 2 Animation", anim, 0.5, 7.0, 0,
                                       "#FFFFFF", "bottom", "veryfast"))
    check(f"animated {anim}", r["evidence_frame"] is not None,
          f"frame={r['evidence_frame']}")
r = json.loads(S.add_animated_text(f"{T}/p2-base.mp4", f"{T}/p2-anim-typewriter.mp4",
                                   "Typewriter effect test", "typewriter",
                                   0.5, 7.5, 0, "#7CFC00", "center", "veryfast"))
S.frame_grab(f"{T}/p2-anim-typewriter.mp4", 2.0, f"{T}/p2-type-early.jpg")
S.frame_grab(f"{T}/p2-anim-typewriter.mp4", 7.0, f"{T}/p2-type-late.jpg")
h1, _ = S._frame_md5(f"{T}/p2-anim-typewriter.mp4", 2.0)
h2, _ = S._frame_md5(f"{T}/p2-anim-typewriter.mp4", 7.0)
check("animated typewriter (frames differ early vs late)", h1 != h2,
      f"early={h1[:8]} late={h2[:8]}")

print("== 3. Whisper transcription (Urdu speech, base model) ==")
r = json.loads(S.transcribe_captions(f"{T}/p2-speech15.wav", f"{T}/p2-caps.srt",
                                     "ur", "base", 1))
print("   ", json.dumps(r, ensure_ascii=False))
segs = S._parse_srt(f"{T}/p2-caps.srt")
ordered = all(segs[i][0] <= segs[i + 1][0] for i in range(len(segs) - 1))
check("whisper SRT non-empty + ordered", len(segs) >= 1 and ordered,
      f"segments={len(segs)} lang={r['language']}")
for s in segs[:4]:
    print(f"    [{s[0]:.2f}-{s[1]:.2f}] {s[2]}")

print("== 4. burn captions styled + karaoke ==")
ff(["-f", "lavfi", "-i", "color=c=0x0b0e33:s=640x360:r=25:d=15",
    "-i", f"{T}/p2-speech15.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-preset", "veryfast", "-c:a", "aac", "-shortest", f"{T}/p2-capbase.mp4"])
r = json.loads(S.burn_captions(f"{T}/p2-capbase.mp4", f"{T}/p2-burned.mp4",
                               f"{T}/p2-caps.srt", False, "", 0, "#FFFFFF",
                               "#FFD400", True, "veryfast"))
check("burn styled captions", r["caption_lines"] >= 1 and r["evidence_frame"],
      f"lines={r['caption_lines']} frame={r['evidence_frame']}")
r = json.loads(S.burn_captions(f"{T}/p2-capbase.mp4", f"{T}/p2-karaoke.mp4",
                               f"{T}/p2-caps.srt", True, f"{T}/p2-caps-words.json",
                               0, "#FFFFFF", "#FFD400", True, "veryfast"))
check("burn karaoke captions", r["caption_lines"] >= 1 and r["evidence_frame"],
      f"lines={r['caption_lines']} frame={r['evidence_frame']}")

print("== 5. voice effects (all presets) ==")
for preset in ("deep", "high", "echo", "telephone", "robot", "studio"):
    r = json.loads(S.voice_effect(f"{T}/p2-speech3.wav",
                                  f"{T}/p2-fx-{preset}.wav", preset, "veryfast"))
    ok = r["probe"]["audio"]["codec"] is not None and 2.5 < r["probe"]["duration_s"] < 3.6
    check(f"voice_effect {preset}", ok,
          f"dur={r['probe']['duration_s']} codec={r['probe']['audio']['codec']}")

print("== 6. duck_music (sidechain) vs naive mix ==")
# voice = loud 300Hz bursts 1s on / 1s off; music = real music extract
ff(["-f", "lavfi", "-i",
    "sine=frequency=300:duration=10,volume='if(lt(mod(t,2),1),0.5,0)':eval=frame",
    "-c:a", "pcm_s16le", f"{T}/p2-voicebursts.wav"])
ff(["-i", MUS, "-t", "10", "-c:a", "pcm_s16le", f"{T}/p2-music10.wav"])
r = json.loads(S.duck_music(f"{T}/p2-voicebursts.wav", f"{T}/p2-music10.wav",
                            f"{T}/p2-ducked.wav", 0.0, 0.02, 8.0, 20.0, 400.0,
                            "veryfast"))
ff(["-i", f"{T}/p2-voicebursts.wav", "-i", f"{T}/p2-music10.wav",
    "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]",
    "-map", "[a]", "-c:a", "pcm_s16le", f"{T}/p2-naivemix.wav"])
# measure inside a voice burst (t=2.2..2.9) and inside a gap (t=3.2..3.9)
duck_burst = rms_db(f"{T}/p2-ducked.wav", 2.2, 0.7)
naive_burst = rms_db(f"{T}/p2-naivemix.wav", 2.2, 0.7)
duck_gap = rms_db(f"{T}/p2-ducked.wav", 3.4, 0.5)
check("ducking reduces level under voice vs naive mix",
      duck_burst < naive_burst - 1.0 and duck_gap > -45.0,
      f"burst ducked={duck_burst}dB naive={naive_burst}dB gap(ducked)={duck_gap}dB")

print("== 7. loudness measure + normalize ==")
ff(["-i", f"{T}/p2-speech15.wav", "-af", "volume=-20dB",
    "-c:a", "pcm_s16le", f"{T}/p2-quiet.wav"])
m = json.loads(S.measure_loudness(f"{T}/p2-quiet.wav"))
print("    quiet measured:", m)
r = json.loads(S.normalize_loudness(f"{T}/p2-quiet.wav", f"{T}/p2-norm.wav",
                                    -16.8, -1.5, "veryfast"))
print("    normalize:", json.dumps({k: r[k] for k in
      ("target_lufs", "mode", "before", "after")}))
check("normalize to -16.8 LUFS (±1.2)",
      abs(r["after"]["integrated_lufs"] - (-16.8)) <= 1.2,
      f"before={r['before']['integrated_lufs']} after={r['after']['integrated_lufs']}")

print("== 8. denoise ==")
ff(["-f", "lavfi", "-i", "anoisesrc=color=white:duration=3:amplitude=0.3",
    "-c:a", "pcm_s16le", f"{T}/p2-noise.wav"])
r = json.loads(S.denoise_audio(f"{T}/p2-noise.wav", f"{T}/p2-denoised.wav",
                               18.0, "veryfast"))
before = rms_db(f"{T}/p2-noise.wav", 0.5, 2.0)
after = rms_db(f"{T}/p2-denoised.wav", 0.5, 2.0)
check("denoise reduces noise RMS", after < before - 2.0,
      f"before={before}dB after={after}dB")

print("== 9. beat markers: synthetic 120 BPM clicks + real music ==")
import numpy as np
sr = 22050
x = np.zeros(sr * 10, dtype=np.float32)
for i in range(20):
    t0 = int(i * 0.5 * sr)
    burst = (np.sin(2 * np.pi * 2000 * np.arange(2205) / sr)
             * np.exp(-np.arange(2205) / 300)).astype(np.float32)
    x[t0:t0 + 2205] += burst
with wave.open(f"{T}/p2-clicks.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes((x * 30000).astype(np.int16).tobytes())
r = json.loads(S.beat_markers(f"{T}/p2-clicks.wav"))
print("    clicks:", r["beat_count"], "beats, bpm", r["bpm_estimate"],
      "first beats", r["beats_s"][:6])
check("beats on 120BPM clicks", r["beat_count"] >= 15
      and r["bpm_estimate"] and 110 <= r["bpm_estimate"] <= 132,
      f"count={r['beat_count']} bpm={r['bpm_estimate']}")
r = json.loads(S.beat_markers(f"{T}/p2-music30.wav"))
print("    music:", r["beat_count"], "beats, bpm", r["bpm_estimate"])
check("beats on real music", r["beat_count"] >= 10,
      f"count={r['beat_count']} bpm={r['bpm_estimate']}")

print("\n== SUMMARY ==")
passed = sum(1 for _, ok, _ in RESULTS if ok)
for name, ok, detail in RESULTS:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
print(f"PHASE2: {passed}/{len(RESULTS)} PASS")
sys.exit(0 if passed == len(RESULTS) else 1)
