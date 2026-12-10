# badix-edit-mcp

BadiX Media ka apna video editing tool — aik MCP server jo Claude (Claude Code /
Claude chat) ko mehfooz, verified video-editing tools deta hai. Andar engine
ffmpeg hai, lekin har operation aik band, tested function hai.

## Design usool (Majlis 86 frozen-video failure se seekha gaya)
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

## Chalana
```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2"
# Claude Code mein register:
claude mcp add --scope user badix-edit -- $PWD/.venv/bin/python $PWD/server.py
```

## Aage ke phases
Plan: `PLAN.md` · CapCut features ki mukammal report: `CAPCUT-FEATURES-REPORT.md`
(Phase 2 text/audio, Phase 3 effects/color, Phase 4–5 AI tools, Phase 6 Codespace connector)

© BadiX Media — private repository.
