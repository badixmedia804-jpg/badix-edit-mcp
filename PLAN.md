# PLAN — Apna Video Editing Tool (MCP Server) for Claude

**Date:** 2026-12-10 · **Status:** Building — user ordered ALL phases completed
(2026-12-10). Progress ledger: `PHASES-PROGRESS.md`.
**Working name:** `badix-edit-mcp`

> **Phase definitions update (2026-12-10):** CapCut-features research ke baad
> phases dobara define hue (neeche wala purana plan tareekh ke liye hai):
> Phase 1 core engine ✅ · Phase 2 text + audio (styles/animations/Whisper
> captions/karaoke, voice effects/ducking/loudness/denoise/beats) ✅ ·
> Phase 3 effects/transitions/filters/color/masks/chroma/blend ✅ ·
> Phase 4 AI batch 1 (rembg cutout, Demucs, auto-reframe, long-to-shorts,
> OpenCV tracking) ✅ · Phase 5 AI batch 2 (voice cloning, lip-sync, MusicGen,
> AudioGen, MediaPipe portrait/body, relight) ✅ 5/6 (AudioGen generation
> is CPU par mukammal nahi hui — tafseel PHASES-PROGRESS.md) · Phase 6
> Codespace deploy + Claude.ai connector: local prep ✅ (HTTP transport +
> deploy script), browser steps baqi.

## 1. Maqsad (Goal)

CapCut ka koi official API nahi hai aur CapCut desktop Linux par nahi chalta.
Is liye hum **apna editing tool** banayenge jo Claude ko tayyar-shuda, mehfooz
editing tools de — taake Claude (Claude Code ya Claude chat) video edit kare
**baghair woh ghaltiyan kiye jo aaj hui** (galat concat se 20 minute frozen video).

Andar engine **ffmpeg** hi hoga, lekin har operation aik band, tested function
hoga — Claude ko free-form commands nahi chalane parenge.

## 2. Ye tool kya solve karega

| Aaj ka masla | Tool ka hal |
|---|---|
| Hisse alag settings par encode ho kar jude → frozen/corrupt video | Concat sirf **uniform encode** se hoga (libx264, yuv420p, aik hi resolution/fps) — stream-copy join mamnoo |
| Claude ne result dekhe baghair "complete" keh diya | Har render ke saath **frame sheet + motion check** lazmi — frames aik jaise hue to tool khud FAIL return karega |
| Report mein ghalat dawa (4K60 likha, file 1080p nikli) | Har output ke saath tool **khud ffprobe ki asal values** return karega — dawa nahi, saboot |
| Urdu cards/chips har dafa naye siray se, fonts ke masle | Tayyar **card/chip generators** (Noto Nastaliq Urdu + Amiri fonts fixed) |

## 3. Tools ki list (jo Claude ko milenge)

**Core (Phase 1):**
1. `probe_video` — duration, resolution, fps, codec (ffprobe)
2. `extract_segment` — kisi video se hissa kaatna (uniform encode)
3. `join_videos` — hisse jorna, hamesha aik hi settings par re-encode karke
4. `convert_format` — resolution/fps badalna (masalan 1080p → 3840×2160@60, lanczos)
5. `frame_grab` — kisi second par aik frame (jpg)
6. `contact_sheet` — kai points ke frames aik tasveer mein
7. `verify_motion` — diye gaye points ke frames ka muqabla; video jammi hui ho to FAIL
8. `render_final` — final aik-pass encode + probe + contact sheet + motion check aik saath

**Style (Phase 2) — hamare ANA/Muslims of Allah style ke liye:**
9. `make_text_card` — ayat/dua card (Amiri Arabic + Nastaliq Urdu tarjuma, dark background)
10. `make_title_card` — Urdu title, key word glowing YELLOW, English caps neeche
11. `make_reference_chip` — neeche-left kaala chip, safed text, RED number
12. `overlay_logo` — logo kisi fixed jagah par (watermark cover ke liye)
13. `bw_segment` — kisi hisse ko black & white karna (emphasis sequence)
14. `glow_keyword_card` — speaker ke peeche bara glowing Urdu keyword wala frame sequence
15. `mix_audio` — music bed voice ke neeche (~-20dB) fades ke saath; SFX kisi timestamp par
16. `loudness` — LUFS napna aur target par normalize karna (masalan -16.8 LUFS)
17. `black_segment` — title/gap ke liye saaf black hissa (durations ke saath)

**Remote (Phase 3):**
18. HTTP mode — tool Codespace mein chalega, Claude.ai mein **doosra custom connector**
    ban kar judega (GitHub MCP ke saath saath), taake Claude chat se bhi editing ho sake

## 4. Kahan chalega

- **Isi machine par** Claude Code ke saath (sab se pehle, sab se asan) — `claude mcp add` se register
- **Codespace mein** FreeLLMAPI ke saath doosre port par — Claude.ai connector ke liye
- Dono jagah wohi aik code; koi CapCut, koi Windows nahi chahiye

## 5. Phases aur waqt (andazah)

| Phase | Kaam | Andazan waqt |
|---|---|---|
| 1 | Server + 8 core tools + Claude Code registration + 60s clip par test | Aik build session |
| 2 | 9 style tools + ANA preset; Majlis 86 jaisi chhoti test edit | Aik session |
| 3 | Codespace deploy + Claude.ai connector + chat se test | Aik session |
| 4 | TikTok V7 waghera ke presets + documentation | Baad mein, zaroorat par |

## 6. Had (Limitations) — pehle se wazeh

- Ye **CapCut nahi** hoga: koi GUI, koi CapCut templates/effects library nahi
- Effects wohi honge jo ffmpeg se mumkin hain (hamare style ke liye kaafi hain)
- Bara render (4K60, 22 min) machine par waqt lega — tool isay rok nahi sakta,
  lekin ghalat render ko **pehchan** kar FAIL zaroor karega
- Auto-captions ke liye transcription tool alag phase mein add ho sakta hai (Whisper)

## 7. Pehla test (Phase 1 ke aakhir mein)

60 second ki clip par: segment extract → title card → chip → join → render →
verify_motion PASS + contact sheet. Ye test pass hue baghair Phase 2 shuru nahi hoga.

## 8. Mojooda kaam se talluq

- Claude Code ki Majlis 86 fix-build **saath chalti rahegi** — ye tool usay nahi rokega
- Tool tayyar hone ke baad aayenda ki edits isi se hongi
