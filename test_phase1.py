#!/usr/bin/env python3
"""Phase 1 acceptance test for badix-edit-mcp (PLAN.md section 7)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S

T = os.path.expanduser("~/workspace/video-edit-mcp/test")
os.makedirs(T, exist_ok=True)
SRC = os.path.expanduser("~/workspace/transcripts/matched/full-segment.mp4")
BROKEN = os.path.expanduser(
    "~/workspace/muslims-of-allah/majlis86-claude-code-edit/output/final.mp4")

print("== 1. probe source ==")
print(S.probe_video(SRC))

print("== 2. extract two 30s segments ==")
a = json.loads(S.extract_segment(SRC, 0, 30, f"{T}/part-a.mp4", "veryfast"))
b = json.loads(S.extract_segment(SRC, 60, 90, f"{T}/part-b.mp4", "veryfast"))
print("A:", a["duration_s"], a["video"])
print("B:", b["duration_s"], b["video"])

print("== 3. join (uniform re-encode) ==")
j = json.loads(S.join_videos([f"{T}/part-a.mp4", f"{T}/part-b.mp4"],
                             f"{T}/joined.mp4", 0, 0, 0, "veryfast"))
print("JOINED:", j["duration_s"], j["video"], j["audio"])

print("== 4. contact sheet ==")
print(S.contact_sheet(f"{T}/joined.mp4", [5, 20, 35, 50], f"{T}/sheet.jpg"))

print("== 5. motion gate on joined (expect PASS) ==")
print(S.verify_motion(f"{T}/joined.mp4", [5, 20, 35, 50]))

print("== 6. motion gate on OLD BROKEN final.mp4 (expect FAIL) ==")
print(S.verify_motion(BROKEN, [200, 600, 1200]))

print("== 7. render_final on the two parts (expect verified=true) ==")
r = json.loads(S.render_final([f"{T}/part-a.mp4", f"{T}/part-b.mp4"],
                              f"{T}/rendered.mp4", 0, 0, 0, "veryfast"))
print("RENDERED:", r["probe"]["duration_s"], r["probe"]["video"],
      "verified:", r["verified"], "sheet:", r["contact_sheet"])
print("ALL TESTS DONE")
