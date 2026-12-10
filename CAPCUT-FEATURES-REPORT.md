# REPORT — CapCut Features → Hamare Tool (badix-edit-mcp) Implementation Plan

**Date:** 2026-12-10 · **Updated:** 2026-12-10 (user order: "jo features na banein, coding se khud create kro")
**Research base:** CapCut Desktop ke tamam features ki deep research (9 areas, official + secondary sources)
**Tool:** `badix-edit-mcp` — ffmpeg-based MCP editing server (Claude Code + Claude chat ke liye)

## Nishan (legend)
- ✅ **Ho jayega** — ffmpeg/local tools se mukammal equivalent
- 🟡 **Coding se banega** — tayyar function nahi milta; open-source models/libraries jod kar
  ya khud code likh kar banayenge. Natija CapCut ki cloud quality se kam ho sakta hai
  aur is machine (CPU) par slow ho sakta hai — lekin feature **banega**
- ❌ **Coding se bhi nahi** — wajah code nahi: ya **hardware** (GPU/mic nahi) ya **doosri
  company ki licensed property** — har aik ke saath asal wajah likhi hai

## Khulasa (updated summary count)
CapCut ke research kiye gaye **~120 features** mein se:
- ✅ **~78** mukammal ban jayenge
- 🟡 **~36** coding/open-source models se banenge (pehle in mein se kai ❌ the)
- ❌ **~6** sirf woh jo coding se hal hi nahi hote (GPU-bound AI video generation,
  CapCut ki licensed libraries, is machine par mic ka na hona)

**Imandari wali baat:** CapCut ki **licensed library** (us ki music/stickers/templates)
copy karna coding ka nahi, property ka masla hai — us ki jagah **apni library** banegi.
Aur **AI video generation** ke liye GPU chahiye jo is machine par nahi — ye hardware
ki hadd hai. In ke ilawa **har feature banega** — ya ffmpeg se, ya khud coding se.

---

## 1. Core Editing
| CapCut feature | Status | Hamare tool mein |
|---|---|---|
| Split / Split All / Delete Left-Right | ✅ | `split_clip`, project model |
| Trim, Slip | ✅ | `trim_clip` |
| Ripple (Main Track Magnet) | ✅ | Project model mein ripple mode |
| Linkage (linked clips) | ✅ | Clip linking project model mein |
| Auto Snapping, Markers | ✅ | Timeline model (editing API level par) |
| Multi-track (video/overlay/text/audio/effect) | ✅ | Multi-track project format |
| Compound Clips / Group | ✅ | `compound_clip` (nested project) |
| Freeze Frame | ✅ | `freeze_frame` (frame hold, set duration) |
| Reverse | ✅ | `reverse_clip` (video+audio) |
| Speed — Normal (0.1×–100×) | ✅ | `set_speed` |
| Speed Curve presets (Bullet, Montage, Jump Cut, Hero Time, Flash In/Out + Custom) | ✅ | `speed_curve` — wohi 6 named presets + custom points |
| Optical-flow smooth slow-mo | 🟡 | `minterpolate` — hai, lekin is machine par slow hoga |
| Rotate / Flip / Crop / aspect ratios | ✅ | `transform` |
| Stabilize | ✅ | vidstab (2-pass) |
| Masks (Linear, Mirror, Circle, Rectangle, Heart, Star, Filmstrip + Feather/Invert) | ✅ | `apply_mask` — shape masks alpha channel se |
| Draw/Pen custom mask | 🟡 | PNG mask image se custom shape |
| Chroma Key (picker + Intensity + Shadow) | ✅ | `chroma_key` (chromakey/colorkey) |
| Blend modes (Normal, Multiply, Screen, Overlay, Soft/Hard Light, Difference, Exclusion waghera 10+) | ✅ | `blend_mode` — ffmpeg blend saare modes deta hai |
| Opacity (keyframable) | ✅ | Keyframe engine (section 2) |

## 2. Keyframes & Animation
| Feature | Status | Note |
|---|---|---|
| Keyframes: Position X/Y, Scale, Rotation, Opacity, Anchor, Volume, effect intensity, mask transform | ✅ | `add_keyframe` engine — har property, har time par |
| Easing: Ease In/Out/In-Out + Bezier/custom curve (graph editor) | ✅ | Graph editor ki jagah keyframe API + easing curves (bezier math) |
| Clip Animations In/Out/Combo (Fade, Zoom, Pan, Slide, Shake, Pulse, Spin waghera) | ✅ | Preset library keyframe engine par — named presets banayenge |
| AI Movement (Pro) | 🟡 | Camera-move presets (pan/zoom/shake) keyframes se |
| Motion Tracking (Face/Body/Hand/object) | 🟡 | **Coding se:** OpenCV tracker (CSRT/optical flow) — element subject ke peeche chalega |
| Camera Tracking (Pro) | 🟡 | **Coding se (updated):** OpenCV feature-matching + homography se 2D scene tracking — overlay scene par chipka rahega. CapCut ka full 3D camera-solve nahi hoga, 2D tracking ban jayegi |

## 3. Text
| Feature | Status | Note |
|---|---|---|
| Text add, fonts (custom .ttf/.otf import bhi) | ✅ | Koi bhi font — Nastaliq/Amiri samet |
| Stroke, Glow, Shadow, Background box, Hollow, Gradient, Curve, Spacing | ✅ | `make_text` (ASS + PNG rendering dono raaste) |
| Style presets | ✅ | Apni preset library (CapCut ke presets copy nahi, apne banenge) |
| Text Animations In/Out/Loop (Fade, Typewriter, Pop/Spring/Bounce, Slide, Wave, Jiggle, Pulse, Shake, Glitch) | ✅ | `animate_text` presets |
| Text Templates (Trending/Vlog/News waghera) | 🟡 | Apni template library banegi — CapCut ki library copy ❌ (unki property) |
| Auto Captions (speech-to-text) | ✅ | **Local Whisper** — Urdu samet; CapCut par ye cloud hai, hamare paas local hoga |
| Karaoke word-by-word highlight | ✅ | Whisper ke word timestamps + ASS highlight |
| Bilingual captions / auto-translate | 🟡 | Translation ke liye model/API chahiye — phase 2 |
| SRT/TXT import-export | ✅ | `import_captions` / `export_captions` |
| Text-to-Speech (200+ voices) | 🟡 | Local TTS (Piper) — Urdu voices mehdood; CapCut ki 200+ cloud voices copy ❌ |
| Voice Cloning (Pro) | 🟡 | **Coding se (updated):** open-source cloning models (XTTS/OpenVoice class) local install — chhota sample de kar awaaz clone hogi; CPU par slow, quality CapCut cloud se kam |

## 4. Audio & Voice
| Feature | Status | Note |
|---|---|---|
| Classic Voice Effects: Deep, Chipmunk, Helium, Hamster, Giant, Child, Male/Female, Robot, Echo, Monster, Horror, Radio, Tremble, Synth, Energetic, Sweet, Big House | ✅/🟡 | `voice_effect` — pitch/EQ/echo/tremolo chains se saare named presets; Robot/Monster qareebi (🟡), baqi ✅ |
| AI Voice Filters (100+, CapCut cloud) | 🟡 | CapCut ke filters copy ❌ — **apni** filter library DSP + voice-conversion (RVC class model) coding se banegi |
| Noise Reduction | ✅ | `denoise` (afftdn) |
| Enhance Voice | 🟡 | EQ + compressor + de-esser chain |
| Vocal Isolation (Pro) | 🟡 | Demucs (local AI model) — chalega, CPU par slow |
| Loudness Normalization | ✅ | `loudness` (loudnorm, LUFS target) |
| Volume, Fades, Volume Keyframes | ✅ | Keyframe engine |
| Auto Ducking | ✅ | `duck_audio` (sidechain compression — asal auto-ducking) |
| Beat Markers / Beat Sync | ✅ | librosa beat tracking → markers |
| Extract Audio | ✅ | `extract_audio` |
| Record Voiceover | ❌ | **Hardware:** is machine par mic nahi — coding se mic nahi banta. Phone par record karke file dein, tool laga dega |
| Sound Effects Library | 🟡 | CapCut ki licensed library ❌ — **apni library**: mojooda 14 SFX + khud banaye/public-domain effects, categories ke saath barhti jayegi |
| Music Library | ❌ | **Property:** CapCut ki licensed music copy nahi ho sakti — apni music files istemal hongi (jaise ab Maula Ali track); AI music generation ke liye dekho section 6 |

## 5. Video Effects, Filters, Transitions
| Feature | Status | Note |
|---|---|---|
| Filters 11 categories (Portrait, Life, Mono, Movies, Retro, Night Scene, Scenery, Food, Style waghera) + intensity | ✅ | Apni LUT/preset library — har category ke presets, intensity slider |
| Video Effects categories (~25: Glitch, Retro, Lens, Light, Distortion, Spark, Vlog, TV, Cartoon, Split, Texture waghera) | 🟡 | Zyada tar banenge (glitch/RGB split, VHS, grain, blur, light leaks overlay se) — har aik CapCut ke naam wala effect nahi, categories cover hongi |
| Body Effects (Clone, slimming, face reshape, beauty) | 🟡 | **Coding se (updated):** MediaPipe face/body landmarks + warping se basic slimming/reshape/smoothing — CapCut AI jaisi safai nahi, basic version banega |
| Transitions 12 categories, 100+ (Dissolve, Wipe, Zoom, Slide, Flip, Fold, Blur, RGB Split, Glitch, Flash, Light Leak, Mask wipes waghera) | ✅/🟡 | xfade (~50 tayyar) + custom presets; Cube/3D 🟡 qareebi; kul mila kar categories saari cover |
| Stickers / Emoji / CTA overlays | 🟡 | Apne PNG/GIF overlays — CapCut ki sticker library ❌ |
| AI-generated stickers | 🟡 | **Coding se (updated):** prompt se sticker banana image-generation par munhasir hai — is CPU par bohat slow; pehle apni sticker library, generation baad mein |
| Background blur/colour/image fill (Canvas) | ✅ | `canvas_fill` (9:16 conversion ke liye lazmi tool) |
| Overlays (light leaks, dust, rain, grain textures) | ✅ | Overlay assets + blend modes |

## 6. AI Features
| Feature | Status | Note |
|---|---|---|
| Auto Captions | ✅ | Local Whisper (section 3) |
| AI Cutout / Background Removal | 🟡 | rembg (local U2Net model) — photo par acha, video par frame-by-frame slow; chhote clips ke liye theek |
| Chroma Key | ✅ | Section 1 (ye AI nahi) |
| AI Video Generation (Seedance/Dreamina) | ❌ | **Hardware:** open-source video models (Wan/CogVideo class) coding se lag sakte hain lekin **GPU lazmi** hai — is machine (CPU, 6GB RAM) par nahi chalenge. GPU wali machine mile to ye bhi ban jayega |
| Script-to-Video | 🟡 | Workflow: script → voice + apni media + captions assembly (AI stock scenes ❌) |
| AI Avatars (lip-sync presenter) | 🟡 | **Coding se (updated):** open-source lip-sync (Wav2Lip class) local — photo/awaaz se bolti hui video; chhote clips, CPU par slow |
| Video Upscaler to 4K | 🟡 | Lanczos upscale ✅ (jo hum karte aaye hain); AI upscale (Real-ESRGAN) is CPU par bohat slow — practical nahi |
| Image Upscaler | 🟡 | Waisa hi — chhoti images par mumkin |
| AI Relight | 🟡 | **Coding se (updated):** face detection + directional gradient lighting se basic relight — CapCut AI jaisa nahi, basic version banega |
| AI Portrait/Retouch (skin, teeth, reshape) | 🟡 | **Coding se (updated):** MediaPipe face mesh — skin smoothing, aankh/dant safai, halki reshape (section 5 Body Effects ke saath) |
| Auto Reframe (Pro) | 🟡 | Fixed-ratio crop + focus point; subject-tracking ke liye face detection add ho sakta hai |
| AI Music Generation | 🟡 | **Coding se (updated):** open-source MusicGen (Meta) local — chhote music loops prompt se; CPU par slow, lekin banega |
| AI Sound Effects Generation | 🟡 | **Coding se (updated):** AudioGen class model — text se chhote sound effects; slow |
| Auto-Edit / Long-to-Shorts | 🟡 | Scene detection + loudness/highlight heuristics se basic version |
| Voice Cloning | 🟡 | Section 3 |

## 7. Color & Image
| Feature | Status | Note |
|---|---|---|
| Basic sliders: Brightness, Contrast, Saturation, Exposure, Temperature, Tint, Highlights, Shadows, Vibrance, Sharpen, Fade, Vignette, Grain, Hue | ✅ | `adjust_color` — saare sliders |
| Colour Wheels (Shadows/Midtones/Highlights) | ✅ | colorbalance 3-way |
| HSL (8 ranges × Hue/Sat/Luma) | 🟡 | huesaturation ranges — zyada tar cover, 100% CapCut jaisa panel nahi |
| Curves (Luma + R/G/B) | ✅ | curves filter |
| LUT import .cube/.3dl + intensity + Adjustment Layer | ✅ | `apply_lut` (lut3d) — desktop CapCut ki tarah |
| Scopes (histogram/waveform) | ✅ | CapCut mein confirm hi nahi — hum preview frames par de sakte hain (bonus) |
| Image pan/zoom (Ken Burns) + image animations | ✅ | zoompan + keyframes |
| Image background removal | 🟡 | rembg (section 6) |

## 8. Export
| Feature | Status | Note |
|---|---|---|
| MP4/MOV, H.264/H.265 | ✅ | |
| 480p–4K, 24–60fps (4K60 samet) | ✅ | Is se zyada bhi mumkin |
| Bitrate: Recommended/Custom, CBR/VBR | ✅ | |
| Audio-only export MP3/WAV/FLAC | ✅ | |
| GIF export | ✅ | palette-based GIF |
| Frame export (image) | ✅ | |
| Direct TikTok/YouTube share | 🟡 | Tool se nahi — hamari mojooda upload duty alag se karti hai |

## 9. Pro vs Free — hamare liye matlab
CapCut mein jo cheezein **Pro (paid)** hain un mein se hamare tool mein ye **muft** hongi:
Vocal Isolation (🟡 Demucs), Auto Reframe (🟡), Camera Tracking (🟡 2D version),
Voice Cloning (🟡 local model), LUT import ✅, 4K export ✅,
premium-style transitions/effects presets ✅ (apni library), Loudness Normalization ✅.

## 10. Build phases (approval ke baad)
| Phase | Kaam |
|---|---|
| 1 | Core engine: project model, uniform encode, split/trim/join, keyframe engine, render + frame/motion verification |
| 2 | Text system (styles, animations, captions/Whisper, karaoke) + Audio system (voice effects presets, ducking, loudness, denoise, beat markers) |
| 3 | Effects/Transitions/Filters libraries (presets + LUTs) + Color system (sliders, wheels, HSL, curves) + Masks/Chroma/Blend |
| 4 | AI tools batch 1: rembg cutout, Demucs vocal isolation, auto-reframe basic, long-to-shorts basic, OpenCV motion/camera tracking |
| 5 | AI tools batch 2 (coding wale): voice cloning, lip-sync avatar, MusicGen/AudioGen, portrait/retouch + body effects, relight basic |
| 6 | Codespace deploy + Claude.ai connector (GitHub MCP ke saath) |
| Har phase ke aakhir mein | Test edit + frame verification report |

**Note:** Phase 4–5 ke AI models bade hain (GBs mein downloads) aur is CPU par slow
chalenge — ye pehle se wazeh hai. Har model install se pehle security scan (SkillSpector)
aur chhota test hoga.

## 11. Aakhri baat
Ye report research par mabni hai; CapCut apne features lagatar badalta rehta hai.
User ke order ke baad updated usool: **jo tayyar na mile, coding se banega** —
sirf hardware (GPU/mic) aur doosron ki licensed property coding se hal nahi hoti,
aur un ki jagah apna mutabadil (apni libraries, apni media) banega.
