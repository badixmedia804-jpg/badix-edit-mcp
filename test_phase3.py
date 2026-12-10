#!/usr/bin/env python3
"""Phase 3 acceptance test: transitions, filter presets, color grade,
chroma key, masks, blend modes, speed, reverse, Ken Burns, pad-blur,
stabilize. Pixel-level evidence, tiny clips."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S

T = os.path.expanduser("~/workspace/video-edit-mcp/test")
os.makedirs(T, exist_ok=True)
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def ff(args):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True)


def color_clip(path, color, dur=4, tone=440):
    ff(["-f", "lavfi", "-i", f"color=c={color}:s=640x360:r=25:d={dur}",
        "-f", "lavfi", "-i", f"sine=frequency={tone}:duration={dur}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
        "-c:a", "aac", "-shortest", path])


print("== setup ==")
color_clip(f"{T}/p3-red.mp4", "red", 4, 440)
color_clip(f"{T}/p3-blue.mp4", "blue", 4, 660)
ff(["-f", "lavfi", "-i", "testsrc2=s=640x360:r=25:d=3",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p3-test.mp4"])
print("setup done")

print("== 1. transitions ==")
r = json.loads(S.apply_transition(f"{T}/p3-red.mp4", f"{T}/p3-blue.mp4",
                                  f"{T}/p3-xfade.mp4", "fade", 1.0, "veryfast"))
px = S._pixel_rgb(f"{T}/p3-xfade.mp4", 3.5, 320, 180)
check("xfade fade duration ~7s + mid pixel purple",
      abs(r["probe"]["duration_s"] - 7.0) < 0.3 and px[0] > 70 and px[2] > 70,
      f"dur={r['probe']['duration_s']} mid_pixel={px}")
r = json.loads(S.apply_transition(f"{T}/p3-red.mp4", f"{T}/p3-blue.mp4",
                                  f"{T}/p3-wipe.mp4", "wipeleft", 1.0, "veryfast"))
left = S._pixel_rgb(f"{T}/p3-wipe.mp4", 3.5, 40, 180)
right = S._pixel_rgb(f"{T}/p3-wipe.mp4", 3.5, 600, 180)
check("xfade wipeleft (new clip wipes in from right: left=red right=blue)",
      left[0] > 150 and right[2] > 150, f"left={left} right={right}")

print("== 2. filter presets (all 16) ==")
for name in sorted(S.FILTER_PRESETS):
    r = json.loads(S.apply_filter_preset(f"{T}/p3-test.mp4",
                                         f"{T}/p3-fx-{name}.mp4", name,
                                         "veryfast"))
    check(f"filter {name}", r["probe"]["duration_s"] > 2.5
          and r["evidence_frame"] is not None, "")
px = S._pixel_rgb(f"{T}/p3-fx-bw.mp4", 1.5, 320, 180)
check("bw pixel is grey (R~G~B)", max(px) - min(px) < 14, f"pixel={px}")
r = json.loads(S.apply_filter_preset(f"{T}/p3-red.mp4", f"{T}/p3-inv.mp4",
                                     "invert", "veryfast"))
px = S._pixel_rgb(f"{T}/p3-inv.mp4", 2.0, 320, 180)
check("invert red -> cyan", px[0] < 80 and px[1] > 150 and px[2] > 150,
      f"pixel={px}")

print("== 3. color grade ==")
r = json.loads(S.color_grade(f"{T}/p3-test.mp4", f"{T}/p3-grade.mp4",
                             0.3, 1.0, 1.0, 1.0, 0.0, "veryfast"))
check("brightness +0.3 raises mean luma",
      r["mean_luma_after"] > r["mean_luma_before"] + 10,
      f"luma {r['mean_luma_before']} -> {r['mean_luma_after']}")

print("== 4. chroma key ==")
ff(["-f", "lavfi", "-i", "color=c=0x00FF00:s=640x360:r=25:d=3",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
    "-vf", "drawbox=x=220:y=80:w=200:h=200:color=white:t=fill",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p3-green.mp4"])
r = json.loads(S.chroma_key(f"{T}/p3-green.mp4", f"{T}/p3-keyed.mp4",
                            "0x00FF00", 0.2, 0.05, "", "blue", "veryfast"))
corner = S._pixel_rgb(f"{T}/p3-keyed.mp4", 1.5, 20, 20)
centre = S._pixel_rgb(f"{T}/p3-keyed.mp4", 1.5, 320, 180)
check("chroma: corner becomes blue, subject stays white",
      corner[2] > 150 and corner[1] < 100 and min(centre) > 200,
      f"corner={corner} centre={centre}")

print("== 5. masks ==")
color_clip(f"{T}/p3-white.mp4", "white", 3, 440)
r = json.loads(S.apply_mask(f"{T}/p3-white.mp4", f"{T}/p3-mask-circle.mp4",
                            "circle", 24.0, "black", "veryfast"))
corner = S._pixel_rgb(f"{T}/p3-mask-circle.mp4", 1.5, 10, 10)
centre = S._pixel_rgb(f"{T}/p3-mask-circle.mp4", 1.5, 320, 180)
check("circle mask: corner black, centre white",
      max(corner) < 40 and min(centre) > 200,
      f"corner={corner} centre={centre}")
r = json.loads(S.apply_mask(f"{T}/p3-test.mp4", f"{T}/p3-mask-lb.mp4",
                            "letterbox", 24.0, "black", "veryfast"))
top = S._pixel_rgb(f"{T}/p3-mask-lb.mp4", 1.5, 320, 5)
check("letterbox: top bar black", max(top) < 40, f"top={top}")

print("== 6. blend modes ==")
r = json.loads(S.blend_videos(f"{T}/p3-red.mp4", f"{T}/p3-blue.mp4",
                              f"{T}/p3-blend-screen.mp4", "screen", 1.0,
                              "veryfast"))
px = S._pixel_rgb(f"{T}/p3-blend-screen.mp4", 2.0, 320, 180)
check("blend screen red+blue=magenta", px[0] > 200 and px[2] > 200
      and px[1] < 70, f"pixel={px}")
r = json.loads(S.blend_videos(f"{T}/p3-red.mp4", f"{T}/p3-blue.mp4",
                              f"{T}/p3-blend-mult.mp4", "multiply", 1.0,
                              "veryfast"))
px = S._pixel_rgb(f"{T}/p3-blend-mult.mp4", 2.0, 320, 180)
check("blend multiply red*blue=black", max(px) < 50, f"pixel={px}")

print("== 7. speed + reverse ==")
r = json.loads(S.change_speed(f"{T}/p3-red.mp4", f"{T}/p3-fast.mp4", 2.0,
                              "veryfast"))
check("speed 2x: 4s -> ~2s", abs(r["probe"]["duration_s"] - 2.0) < 0.25,
      f"dur={r['probe']['duration_s']}")
r = json.loads(S.change_speed(f"{T}/p3-red.mp4", f"{T}/p3-slow.mp4", 0.5,
                              "veryfast"))
check("speed 0.5x: 4s -> ~8s", abs(r["probe"]["duration_s"] - 8.0) < 0.4,
      f"dur={r['probe']['duration_s']}")
ff(["-f", "lavfi", "-i", "color=c=black:s=640x360:r=25:d=4",
    "-f", "lavfi", "-i", "color=c=white:s=100x100:r=25:d=4",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
    "-filter_complex", "[0:v][1:v]overlay=x='t*130':y=130[v]",
    "-map", "[v]", "-map", "2:a",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p3-moving.mp4"])
r = json.loads(S.reverse_video(f"{T}/p3-moving.mp4", f"{T}/p3-reversed.mp4",
                               "veryfast"))
px = S._pixel_rgb(f"{T}/p3-reversed.mp4", 0.2, 560, 180)
check("reverse: box starts at right", min(px) > 180, f"pixel={px}")

print("== 8. Ken Burns zoom_pan ==")
S.frame_grab(f"{T}/p3-test.mp4", 1.0, f"{T}/p3-still.jpg")
r = json.loads(S.zoom_pan(f"{T}/p3-still.jpg", f"{T}/p3-kb.mp4", 3.0, 1.6,
                          "in", 640, 360, 25, "veryfast"))
h1, _ = S._frame_md5(f"{T}/p3-kb.mp4", 0.2)
h2, _ = S._frame_md5(f"{T}/p3-kb.mp4", 2.8)
check("zoom_pan 3s, frames change", abs(r["probe"]["duration_s"] - 3.0) < 0.3
      and h1 != h2, f"dur={r['probe']['duration_s']}")

print("== 9. pad blur background 9:16 ==")
r = json.loads(S.pad_blur_background(f"{T}/p3-test.mp4", f"{T}/p3-vert.mp4",
                                     360, 640, 40.0, "veryfast"))
v = r["probe"]["video"]
check("pad_blur output 360x640", v["width"] == 360 and v["height"] == 640,
      f"{v['width']}x{v['height']} frame={r['evidence_frame']}")

print("== 10. stabilize ==")
ff(["-f", "lavfi", "-i", "testsrc2=s=800x450:r=25:d=4",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
    "-vf", "crop=640:360:x='80+60*sin(t*6)':y='45+30*cos(t*7)'",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
    "-c:a", "aac", "-shortest", f"{T}/p3-shaky.mp4"])
r = json.loads(S.stabilize_video(f"{T}/p3-shaky.mp4", f"{T}/p3-stable.mp4",
                                 10, "veryfast"))
check("stabilize runs, duration kept",
      abs(r["probe"]["duration_s"] - 4.0) < 0.3,
      f"dur={r['probe']['duration_s']} frame={r['evidence_frame']}")

print("\n== SUMMARY ==")
passed = sum(1 for _, ok, _ in RESULTS if ok)
for name, ok, detail in RESULTS:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
print(f"PHASE3: {passed}/{len(RESULTS)} PASS")
sys.exit(0 if passed == len(RESULTS) else 1)
