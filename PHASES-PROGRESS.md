# PHASES-PROGRESS — badix-edit-mcp

Har phase ka record: tools, test evidence (asal numbers), commit, honest limits.

## Phase 1 — Core engine ✅ (2026-12-10)
- Tools (8): probe_video, extract_segment, join_videos, convert_format,
  frame_grab, contact_sheet, verify_motion, render_final
- Test: 7/7 PASS — motion gate achi video par PASS, purani frozen video par FAIL
- Commits: 87b58e7 (Phase 1), abde7aa (README setup guide)

## Phase 2 — Text + Audio ✅ (2026-12-10)
- Tools (10 naye, kul 18): add_text_overlay, add_animated_text,
  transcribe_captions, burn_captions, voice_effect, duck_music,
  measure_loudness, normalize_loudness, denoise_audio, beat_markers
- Install: faster-whisper 1.2.1 (+ ctranslate2, onnxruntime, av, numpy 2.5.5);
  Whisper `base` model ~145MB pehli dafa download hua
- Test: **21/21 PASS** (test_phase2.py / test-phase2.log), sab 640x360 chhoti clips
  - Urdu overlay: drawtext ne tofu boxes diye (frame se sabit) → Arabic-script
    text ASS/libass route par hai, Nastaliq sahi render hua (frame verified)
  - Whisper: 15s asal Urdu lecture → 4 segments, 50 words, lang=ur (p=1.0);
    sample: "کہ بھنوں مروان کے بندر میرے ممبر پر قوض رہے ہیں" (base model —
    Urdu ghaltiyan hain, bara model behtar hoga)
  - Karaoke: 8 lines, lafz-ba-lafz highlight frame se verified
  - Ducking: voice burst ke doran ducked −22.26dB vs naive mix −17.92dB
    (4.3dB kami); gap mein music −19.8dB (sunai deta hai)
  - Loudness: −35.33 LUFS → normalize (dynamic mode) → −15.77 LUFS
    (target −16.8, ±1.2 ke andar); true peak −4.51 dBTP
  - Denoise: white-noise RMS −18.9dB → −24.59dB (nr=18)
  - Beats: synthetic 120 BPM clicks → 19 beats, 120.2 BPM; asal music 30s →
    38 beats, 92.3 BPM
- Honest limits: robot preset chorus-based approximation hai; beat detection
  spectral-flux approximation (steady tempo par behtar); Whisper base Urdu
  accuracy darmiyani; dynamic loudnorm target se ~1 LU idhar-udhar ho sakta hai
- Phase 1 regression: dobara chalaya — steps 1–5, 7 PASS (join 60.017s,
  motion PASS, render verified=true). Step 6 (purani frozen file par FAIL)
  ab reproduce nahi hota: us path par frames ab black/empty hain (Majlis 86
  fix-build us folder mein kaam kar rahi hai) — ye tool ki regression nahi,
  test file badal gayi hai
- Commit: Phase 2 commit (hash git log mein)
