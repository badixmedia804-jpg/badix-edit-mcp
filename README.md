# badix-edit-mcp

BadiX Media ka apna video editing tool — aik MCP server jo Claude (Claude Code /
Claude chat) ko mehfooz, verified video-editing tools deta hai. Andar engine
ffmpeg hai, lekin har operation aik band, tested function hai.

## Design usool (aik asal frozen-video failure se seekha gaya)
- Har encode **identical settings** par: libx264, yuv420p, AAC stereo
- Stream-copy concat **mamnoo** — joins hamesha uniform re-encode se
- Har render ke saath **asal ffprobe values + contact sheet + motion check** —
  tool wo dawa nahi karta jo file sabit na kare

## Phase 1 tools (complete, 2026-12-10)
| Tool | Kaam |
|---|---|
| `probe_video` | Duration, resolution, fps, codec, size |
| `extract_segment` | Hissa kaatna (uniform encode) |
| `join_videos` | Hisse jorna — aik hi re-encode, size/fps normalize |
| `convert_format` | Resolution/fps tabdeeli (lanczos), masalan 1080p25 → 4K60 |
| `frame_grab` | Kisi second par frame (JPG) |
| `contact_sheet` | Kai points ke frames aik tasveer mein |
| `verify_motion` | Motion gate — frozen video par FAIL |
| `render_final` | Poora pipeline + khudkaar verification |

Acceptance test: **7/7 PASS** — achi video par motion gate PASS, purani frozen
video par gate FAIL (identical frames pakde gaye).

## Phase 2 tools — Text + Audio (complete, 2026-12-10)
| Tool | Kaam |
|---|---|
| `add_text_overlay` | Styled text: title / lower-third / caption presets, fade in-out. Urdu text ASS/libass se (drawtext Urdu ko kharab karta hai — frame se sabit) |
| `add_animated_text` | Animated text: fade, slide-up, typewriter, pop (ASS rendering, Urdu-safe) |
| `transcribe_captions` | Whisper (faster-whisper, base model) se auto-captions: SRT + word timestamps JSON. Urdu supported |
| `burn_captions` | Captions video par burn karna — styled ya karaoke (lafz-ba-lafz highlight) |
| `voice_effect` | Voice presets: deep, high, echo, telephone, robot, studio |
| `duck_music` | Music voice ke neeche khud-ba-khud dabta hai (sidechain compression) |
| `measure_loudness` | LUFS / true-peak / loudness-range napna |
| `normalize_loudness` | Target LUFS par normalize (default −16.8) + output dobara nap kar saboot |
| `denoise_audio` | FFT denoise (afftdn) |
| `beat_markers` | Music ke beats + BPM estimate (numpy spectral-flux) |

Acceptance test: **21/21 PASS** (`test_phase2.py`, log `test-phase2.log`) —
Urdu overlay frame se verified, Whisper ne asal Urdu lecture transcribe kiya,
ducking naive mix se 4.3dB kam measured, loudness −35.33 → −15.77 LUFS
(target −16.8), denoise noise RMS −18.9 → −24.6dB, synthetic 120 BPM clicks
par 120.2 BPM detected.

**Setup note:** Phase 2 ke liye `pip install -r requirements.txt` (faster-whisper
+ numpy add hue). Whisper ka `base` model pehli dafa ~145MB download hota hai.

## Phase 3 tools — Effects / Transitions / Color / Masks (complete, 2026-12-10)
| Tool | Kaam |
|---|---|
| `apply_transition` | Do clips ke darmiyan xfade transition (fade, wipe, slide, circleopen, dissolve, pixelize, zoomin... 36 types) + audio crossfade |
| `apply_filter_preset` | 16 look presets: bw, sepia, vintage, cold, warm, vivid, fade-film, invert, blur, sharpen, vignette, film-grain, glitch, mirror, edge, pixelize |
| `color_grade` | Brightness/contrast/saturation/gamma/temperature + luma before/after measured |
| `chroma_key` | Green screen hatana, background video/image/rang par composite |
| `apply_mask` | Circle / soft-rect / letterbox mask |
| `blend_videos` | Blend modes: screen, multiply, overlay, difference, softlight... |
| `change_speed` | 0.25x–4x speed, pitch-corrected audio |
| `reverse_video` | Clip ulta chalana |
| `zoom_pan` | Ken Burns zoom/pan still image par |
| `pad_blur_background` | 9:16 fit blurred background ke saath |
| `stabilize_video` | Two-pass stabilization (vidstab) |

Acceptance test: **32/32 PASS** (`test_phase3.py`) — pixel-level saboot
(screen blend red+blue=magenta [255,0,255], chroma corner blue/subject white,
circle mask corner black/centre white, wipe direction, speed durations).
Is phase mein motion gate ka aik asal bug bhi pakda aur fix hua: framemd5
audio frames bhi hash karta tha, jis se gate ghalat FAIL de sakta tha.

## Phase 4 tools — AI Batch 1 (complete, 2026-12-10)
| Tool | Kaam |
|---|---|
| `remove_background` | AI background cutout (rembg/U2Net), rang ya tasveer background par composite |
| `isolate_vocals` | AI vocal isolation (Demucs) — vocals + accompaniment stems |
| `auto_reframe` | 9:16 reframe, face ko follow karta crop (OpenCV Haar) ya centre crop |
| `long_to_shorts` | Lambi video se sab se zyada energy walay hisse kaat kar vertical shorts |
| `track_object` | Object tracking (OpenCV CSRT/KCF), box draw + track points |

Acceptance test: **7/7 PASS** (`test_phase4.py`) — cutout corner magenta/face
mehfooz (0.585s/frame, u2netp), Demucs vocals stem music-half −80.75dB vs
speech-half −18.87dB (10s clip, 67.9s runtime model download samet), face
reframe 4/4 samples, shorts bilkul loud bursts par (10–20s, 40–50s), CSRT
tracking success_rate 1.0.
**Setup note:** torch/torchaudio CPU wheels alag index se (requirements.txt
mein command di hai); models pehli dafa download hote hain (u2netp 4.6MB,
htdemucs ~80MB). AI tools CPU par slow hain — har tool apna measured runtime
return karta hai.

---

# Doston ke liye asaan setup guide 🎬

Ye tool aap apne computer par **Claude Code** ke saath laga kar videos edit
karwa sakte hain. Poora setup taqreeban **10 minute** ka hai. Neeche har step
tartib se diya hai — bas follow karein.

## Step 0 — Pehle ye 3 cheezein install karein
1. **Python 3.10 ya us se naya** — https://www.python.org/downloads/
   (Windows par install karte waqt **"Add Python to PATH"** wala box lazmi tick karein)
2. **ffmpeg** — https://ffmpeg.org/download.html
   - Windows: `winget install ffmpeg` (PowerShell mein)
   - Mac: `brew install ffmpeg`
   - Linux (Ubuntu/Debian): `sudo apt install ffmpeg`
3. **Claude Code** — https://claude.com/code (apne Claude account se login karein)

Check karne ke liye terminal/PowerShell mein likhein:
```
python --version
ffmpeg -version
claude --version
```
Teenon ke version nazar aayein to aage barhein. (Linux/Mac par `python` ki
jagah `python3` likhna par sakta hai.)

## Step 1 — Tool download karein
Isi page par upar green **Code** button → **Download ZIP** → ZIP ko kisi
asaan jagah extract karein, masalan `Documents/badix-edit-mcp`.
(Jin ko git aata hai: `git clone https://github.com/badixmedia804-jpg/badix-edit-mcp.git`)

## Step 2 — Tool ki library install karein
Terminal/PowerShell kholein, tool wale folder mein jayein aur ye commands
aik aik karke chalayein:

**Windows (PowerShell):**
```powershell
cd $HOME\Documents\badix-edit-mcp
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

**Mac / Linux:**
```bash
cd ~/Documents/badix-edit-mcp
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Step 3 — Claude Code ke saath connect karein
Usi folder mein rehte hue ye aik command chalayein:

**Windows (PowerShell):**
```powershell
claude mcp add --scope user badix-edit -- "$PWD\.venv\Scripts\python.exe" "$PWD\server.py"
```

**Mac / Linux:**
```bash
claude mcp add --scope user badix-edit -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

## Step 4 — Tasdeeq karein ke connect ho gaya
```
claude mcp list
```
List mein **`badix-edit: ... - ✓ Connected`** nazar aana chahiye.

## Step 5 — Pehli video edit karwayein
Claude Code kholein aur aam alfaaz mein kahein, masalan:
- *"Is video ki maloomat batao: C:\Videos\meri-video.mp4"*
- *"Is video ke 10 second se 40 second tak ka hissa kaat kar clip.mp4 bana do"*
- *"In teen clips ko jor kar final.mp4 banao aur check bhi karo ke video frozen to nahi"*
- *"Is video ko 3840x2160 60fps mein convert karo"*

Har render ke baad tool khud video ki asal maloomat (duration, resolution,
fps) aur frames ki tasveer de kar tasdeeq karta hai — yani aap ko pata chal
jata hai ke output sahi bana hai ya nahi.

## Baad mein update kaise karein?
Jab naye tools (Phase 2, 3, ...) aayein:
- Git walon ke liye: folder mein `git pull`
- ZIP walon ke liye: naya ZIP download karke purane folder par extract kar dein
  (`.venv` folder rehne dein, dobara install ki zarurat nahi)

## Aam masail aur hal
| Masla | Hal |
|---|---|
| `ffmpeg is not recognized` | ffmpeg install karke terminal band karke dobara kholein; Windows par PATH check karein |
| `python is not recognized` | Python dobara install karein aur "Add Python to PATH" tick karein (ya `py` likh kar dekhein) |
| `claude mcp list` mein Connected nahi | Step 2 aur 3 dobara karein; folder ka path sahi likha hai ya nahi, check karein |
| Tool jawab nahi de raha | Claude Code band karke dobara kholein |

---

## Phase 5 — AI tools (total 40 tools)
Heavy AI tools alag `.venv-ai` mein chalte hain (bridge scripts `ai/`):
- `clone_voice` — XTTS v2 voice cloning (Urdu support nahi, English/Arabic/Hindi; non-commercial license)
- `generate_music` — MusicGen-small se AI music (non-commercial license)
- `generate_sfx` — AudioGen-medium (**is CPU par generation mukammal nahi hoti** — wrapper maujood, GPU par chalega)
- `lip_sync` — Wav2Lip lip-sync (checkpoint `ai/checkpoints/wav2lip_gan.pth` alag se rakhna hai)
- `portrait_effect` — MediaPipe background blur/replace, beauty
- `relight_video` — andheri video ki roshni behtar (measured luma report ke saath)

Setup: `requirements-ai.txt` ke oopar wali hidayat dekhein (install order ahem hai).

## Phase 6 — Codespace + Claude.ai connector
Server ab HTTP par bhi chalta hai: `python server.py --transport http --port 8000`
1. GitHub par is repo se Codespace banayein (ya maujooda Codespace resume karein)
2. Terminal mein: `bash deploy/codespace-setup.sh` (AI tools chahiye hon to `BADIX_AI=1 bash deploy/codespace-setup.sh`)
3. Codespace ke **Ports** tab mein port **8000** ko **Public** karein
4. Claude.ai → Settings → Connectors → Add custom connector →
   URL: `https://<codespace-name>-8000.app.github.dev/mcp`
5. Tools list mein badix-edit ke tools nazar aayein to setup mukammal hai
Note: Codespace so jata hai jab istemal na ho — dobara resume karke
setup script phir chalana hoga (venv mehfooz rehta hai, sirf server start hoga).

## Aage ke phases
Plan: `PLAN.md` · CapCut features ki mukammal report: `CAPCUT-FEATURES-REPORT.md`
(Phase 2 text/audio ✅, Phase 3 effects/color ✅, Phase 4 AI ✅, Phase 5 AI batch 2 ✅ 5/6, Phase 6 local prep ✅ — Codespace browser steps baqi)

© BadiX Media
