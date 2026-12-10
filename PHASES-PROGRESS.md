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
- Commit: 953e49c (pushed)

## Phase 3 — Effects/Transitions/Filters/Color/Masks/Chroma/Blend ✅ (2026-12-10)
- Tools (11 naye, kul 29): apply_transition (36 xfade types), apply_filter_preset
  (16 looks), color_grade, chroma_key, apply_mask (circle/soft-rect/letterbox),
  blend_videos (15 modes), change_speed, reverse_video, zoom_pan (Ken Burns),
  pad_blur_background, stabilize_video (vidstab 2-pass)
- Test: **32/32 PASS** (test_phase3.py / test-phase3.log), pixel-level evidence:
  - xfade fade: 7.034s, mid pixel [121,0,131] purple; wipeleft direction verified
  - bw pixel [29,29,29] grey; invert red→cyan [2,255,255]
  - color_grade brightness+0.3: luma 127.3 → 172.7
  - chroma: corner [0,0,254] blue, centre [255,255,255] white
    (similarity 0.3 par subject neela padta tha — default 0.2/0.05 kiya)
  - circle mask corner [0,0,0], centre [255,255,255]; letterbox top black
  - blend screen [255,0,255] magenta; multiply ~black
  - speed 2x: 4s→2.08s; 0.5x: 4s→8.007s; reverse box position verified
  - pad_blur 640x360 → 360x640 exact; stabilize duration kept 4.017s
- **Bug fix (Phase 1 tool):** verify_motion ka framemd5 audio frames bhi hash
  karta tha; silent audio ka hash constant hone se gate ghalat FAIL deta tha
  (zoompan output par sabit hua). Fix: `-map 0:v:0 -an` + accurate seek
  (input-seek t-2 phir output-seek). Regression: joined.mp4 motion PASS,
  kb14 motion ab PASS
- Honest limits: geq masks 4K par slow; reverse poori clip memory mein load
  karta hai (chhoti clips ke liye); stabilize ka test sirf run+duration hai,
  quality subjective hai
- Commit: 318096a (pushed)

## Phase 4 — AI Batch 1 ✅ (2026-12-10)
- Tools (5 naye, kul 34): remove_background (rembg), isolate_vocals (Demucs),
  auto_reframe (OpenCV Haar face-track), long_to_shorts (energy windows),
  track_object (OpenCV CSRT/KCF)
- Install: torch 2.5.1+cpu + torchaudio 2.5.1+cpu (CPU index, pinned —
  unpinned torchaudio CPU index par mila hi nahi), demucs 4.1.0,
  rembg 2.0.91, opencv-contrib-python-headless 5.1.0 (+ scipy, scikit-image,
  pymatting, numba waghera). Models: u2netp 4.57MB, htdemucs ~80MB download
- Test: **7/7 PASS** (test_phase4.py / test-phase4.log)
  - Cutout: 20 frames 640x360, 0.585s/frame, corner [254,0,253] magenta,
    face [225,176,167] mehfooz; frame visually clean
  - Demucs: 10s clip runtime 67.9s (download samet); vocals RMS music-half
    −80.75dB vs speech-half −18.87dB; accompaniment −18.78 vs −60.83dB
  - Reframe face: 360x640, face_samples 4/4, crop chehre par centred (frame verified)
  - Shorts: bursts 10–20s/40–50s par bilkul sahi clips (starts 10, 40)
  - CSRT: success_rate 1.0, box cx 50 → 565 track hua
- Honest limits: CPU par AI slow hai (cutout ~0.6s/frame chhote model par,
  u2net full aur slow hoga; Demucs ~7x realtime se slow shared CPU par);
  Haar face detection profile/tilted chehron par miss kar sakta hai (fallback
  centre crop, tool bata deta hai); shorts energy-based hain, semantic nahi
- Commit: (push ke baad)

## Phase 5 — AI batch 2 (2026-12-10)
- Tools (6 naye, total 40): clone_voice (XTTS v2), generate_music
  (MusicGen-small), generate_sfx (AudioGen-medium), lip_sync (Wav2Lip),
  portrait_effect (MediaPipe selfie segmentation: blur-bg/replace-bg/beauty),
  relight_video (OpenCV CLAHE+gamma, measured luma before/after)
- Architecture: heavy deps isolated .venv-ai mein, bridge scripts ai/*.py;
  server _ai_bridge JSON parse karta hai, error par exact wajah deta hai,
  kabhi fake output nahi
- Installs (.venv-ai): torch/torchaudio 2.5.1+cpu, transformers 4.57.3
  (4.46 XTTS tor deta hai, 5.x ko torch>=2.6 chahiye), mediapipe 1.3.0,
  coqui-tts 0.28.0, audiocraft 1.3.0 (--no-deps; us ke pins av==11/torch==2.1
  is platform par install nahi hote), xformers 0.0.28.post3, spacy waghera.
  Models download: XTTS v2 1.8GB, MusicGen-small 1.7GB, AudioGen-medium
  2.8GB, Wav2Lip checkpoint 435.8MB (HF mirror camenduru/Wav2Lip),
  selfie_segmenter.tflite. Wav2Lip code: github.com/Rudrabha/Wav2Lip clone
- Test: test_phase5.py + test_phase5b.py — **5/6 PASS**
  - relight PASS (mean luma measurably barha, dark clip)
  - portrait blur-bg PASS: corner [2,47,7] green background blurred, face
    [229,180,171] mehfooz, 20 frames, runtime 6.1s (mask polarity bug
    pehle pakra: category mask 0=person/255=background, fix ke baad sahi)
  - clone_voice PASS: 5.612s English speech, RMS −17.14dB, runtime 138.1s
    (10s Urdu reference se; XTTS Urdu support nahi karta, CPML non-commercial)
  - generate_music PASS: 4.94s, RMS −25.0dB, runtime 809.5s download samet
    (CC-BY-NC)
  - lip_sync PASS: 72 frames, runtime 24.5s, mouth-region pixel diff
    [1.11, 1.19, 1.22] asal lecture frame se
  - generate_sfx **BLOCKED**: AudioGen model download + import OK, lekin
    generation is shared CPU par mukammal nahi hui — pehli koshish ~24 min
    (CPU time sirf 39s), dusri thread-limited koshish ~7 min restart par
    kati; koi output file nahi bani. Wrapper maujood hai, error exact
    deta hai; MusicGen output ko AudioGen keh kar pass nahi kiya gaya
- Honest limits: sab AI CPU par slow hai (MusicGen 5s ≈ 13.5 min pehli
  baar download samet); XTTS Urdu nahi; licenses non-commercial
  (XTTS CPML, MusicGen/AudioGen CC-BY-NC); Wav2Lip checkpoint git mein
  nahi (435MB, alag se rakhna hai); face detection Haar-based hai

## Phase 6 — Codespace deploy + Claude.ai connector (local prep, 2026-12-10)
- server.py mein HTTP/SSE transport: `--transport http|sse --host --port`
  (stdio default, Claude Code ke liye). Local test PASS: streamable-HTTP
  initialize handshake, serverInfo badix-edit 1.30.0, HTTP 200
- deploy/codespace-setup.sh: ffmpeg/fonts, .venv + requirements,
  BADIX_AI=1 par .venv-ai bhi; aakhir mein server port 8000 par start
- requirements-ai.txt: working version combination pin ki gayi
- Baqi (browser steps, parent agent): Codespace resume/create, repo pull,
  setup script chalana, port 8000 Public karna, Claude.ai mein custom
  connector add karna: https://<codespace-name>-8000.app.github.dev/mcp,
  tools list verify karna
