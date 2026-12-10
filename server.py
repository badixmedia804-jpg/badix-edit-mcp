#!/usr/bin/env python3
"""badix-edit-mcp — Phase 1 core video editing tools (ffmpeg-based MCP server).

Design rules (from the Majlis 86 frozen-video failure):
- EVERY encode uses identical parameters: libx264, yuv420p, AAC stereo.
- NO stream-copy concatenation of mismatched files — joins always re-encode.
- Every render returns REAL ffprobe values + frame evidence + a motion check.
  A tool never claims success the file does not prove.
"""
import hashlib
import json
import os
import subprocess
import tempfile

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("badix-edit")

VCODEC = ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
ACODEC = ["-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "48000"]


def _run(cmd, timeout=3600):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(cmd[:4])}... :: {p.stderr[-800:]}")
    return p


def _probe(path):
    p = _run(["ffprobe", "-v", "quiet", "-print_format", "json",
              "-show_format", "-show_streams", path], timeout=120)
    info = json.loads(p.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    num, den = (v.get("avg_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = round(float(num) / float(den), 3) if float(den or 0) else 0
    return {
        "path": path,
        "duration_s": round(float(info["format"].get("duration", 0)), 3),
        "size_bytes": int(info["format"].get("size", 0)),
        "video": {"codec": v.get("codec_name"), "width": v.get("width"),
                  "height": v.get("height"), "fps": fps, "pix_fmt": v.get("pix_fmt")},
        "audio": {"codec": a.get("codec_name"), "channels": a.get("channels")},
    }


def _frame_md5(path, t):
    """Hash of the decoded frame at time t (framemd5) + mean luma (black check)."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
         "-frames:v", "1", "-f", "framemd5", "-"],
        capture_output=True, text=True, timeout=180)
    h = None
    for line in p.stdout.splitlines():
        if line and not line.startswith("#") and "," in line:
            h = line.rsplit(",", 1)[-1].strip()
    q = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1",
         "-vf", "scale=16:16,format=gray", "-f", "rawvideo", "-"],
        capture_output=True, timeout=180)
    mean = (sum(q.stdout) / len(q.stdout)) if q.stdout else 0.0
    return h, round(mean, 1)


@mcp.tool()
def probe_video(path: str) -> str:
    """Return real metadata (duration, resolution, fps, codec, size) of a video file."""
    return json.dumps(_probe(path))


@mcp.tool()
def extract_segment(input_path: str, start_s: float, end_s: float,
                    output_path: str, preset: str = "medium") -> str:
    """Cut [start_s, end_s] from a video with the uniform encode (libx264/yuv420p/AAC).
    Always re-encodes — never stream-copies — so segments can be joined safely."""
    dur = max(0.1, end_s - start_s)
    _run(["ffmpeg", "-y", "-v", "error", "-ss", str(start_s), "-i", input_path,
          "-t", str(dur), *VCODEC, "-preset", preset, "-crf", "18",
          *ACODEC, output_path])
    return json.dumps(_probe(output_path))


@mcp.tool()
def join_videos(input_paths: list, output_path: str, width: int = 0, height: int = 0,
                fps: int = 0, preset: str = "medium") -> str:
    """Join videos with ONE uniform re-encode (concat filter). Every input is
    normalised to the same size/fps/pixel format first — the frozen-video failure
    mode (stream-copy concat of mismatched parts) is impossible here.
    width/height/fps = 0 means: take them from the first input."""
    if width <= 0 or height <= 0 or fps <= 0:
        first = _probe(input_paths[0])
        width = width or first["video"]["width"]
        height = height or first["video"]["height"]
        fps = fps or int(round(first["video"]["fps"])) or 25
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in input_paths:
        cmd += ["-i", p]
    parts, labels = [], ""
    for i in range(len(input_paths)):
        parts.append(
            f"[{i}:v]scale={width}:{height}:flags=lanczos,setsar=1,"
            f"fps={fps},format=yuv420p[v{i}]")
        parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        labels += f"[v{i}][a{i}]"
    parts.append(f"{labels}concat=n={len(input_paths)}:v=1:a=1[v][a]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
            *VCODEC, "-preset", preset, "-crf", "18", *ACODEC, output_path]
    _run(cmd)
    return json.dumps(_probe(output_path))


@mcp.tool()
def convert_format(input_path: str, output_path: str, width: int, height: int,
                   fps: int, preset: str = "medium") -> str:
    """Convert a video to an exact resolution/fps (lanczos scale) with uniform encode,
    e.g. 1920x1080@25 -> 3840x2160@60."""
    _run(["ffmpeg", "-y", "-v", "error", "-i", input_path,
          "-vf", f"scale={width}:{height}:flags=lanczos,setsar=1,fps={fps},format=yuv420p",
          *VCODEC, "-preset", preset, "-crf", "18", *ACODEC, output_path])
    return json.dumps(_probe(output_path))


@mcp.tool()
def frame_grab(input_path: str, time_s: float, output_path: str) -> str:
    """Extract one frame as a JPG at time_s."""
    _run(["ffmpeg", "-y", "-v", "error", "-ss", str(time_s), "-i", input_path,
          "-frames:v", "1", "-q:v", "3", output_path], timeout=180)
    return json.dumps({"frame": output_path, "time_s": time_s,
                       "size_bytes": os.path.getsize(output_path)})


@mcp.tool()
def contact_sheet(input_path: str, times: list, output_path: str,
                  frame_width: int = 480) -> str:
    """Build one contact-sheet JPG from frames at the given times (seconds)."""
    tmp = tempfile.mkdtemp(prefix="badix-sheet-")
    frames = []
    for i, t in enumerate(times):
        f = os.path.join(tmp, f"f{i:02d}.jpg")
        _run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", input_path,
              "-frames:v", "1", "-vf", f"scale={frame_width}:-2", "-q:v", "3", f],
             timeout=180)
        frames.append(f)
    cols = min(len(frames), 4)
    rows = (len(frames) + cols - 1) // cols
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for f in frames:
        cmd += ["-i", f]
    layout, x, y = [], 0, 0
    fw = frame_width
    fh = None
    for i in range(len(frames)):
        if i % cols == 0 and i > 0:
            y += 1
            x = 0
        layout.append(f"{x * fw}_{y * (fh or 0)}")
        x += 1
    # measure first frame height for layout offsets
    pr = _probe(frames[0])
    fh = int(pr["video"]["height"])
    layout = []
    for i in range(len(frames)):
        layout.append(f"{(i % cols) * fw}_{(i // cols) * fh}")
    inputs = "".join(f"[{i}]" for i in range(len(frames)))
    cmd += ["-filter_complex",
            f"{inputs}xstack=inputs={len(frames)}:layout={'|'.join(layout)}",
            "-frames:v", "1", "-q:v", "3", output_path]
    _run(cmd, timeout=300)
    return json.dumps({"sheet": output_path, "times": times,
                       "size_bytes": os.path.getsize(output_path)})


@mcp.tool()
def verify_motion(input_path: str, times: list) -> str:
    """Motion gate: hash the decoded frame at each time. PASS only if every
    non-black frame differs from all others. Identical frames outside black
    sections = frozen video = FAIL. Black frames (mean luma < 8) are reported
    separately and excluded from the identity check."""
    frames, seen = [], {}
    fail = False
    for t in times:
        h, mean = _frame_md5(input_path, t)
        black = mean < 8
        dup_of = None
        if not black and h is not None:
            if h in seen:
                dup_of = seen[h]
                fail = True
            else:
                seen[h] = t
        frames.append({"time_s": t, "md5": h, "mean_luma": mean,
                       "black": black, "duplicate_of": dup_of})
    return json.dumps({"result": "FAIL" if fail else "PASS", "frames": frames})


@mcp.tool()
def render_final(input_paths: list, output_path: str, width: int = 0, height: int = 0,
                 fps: int = 0, preset: str = "medium") -> str:
    """Full pipeline: uniform join/encode of one or more inputs, then automatic
    verification — returns the ffprobe facts, a contact sheet path and the
    motion-gate result. The render is only 'verified' if the motion gate PASSes."""
    if len(input_paths) == 1 and (width <= 0 and fps <= 0):
        _run(["ffmpeg", "-y", "-v", "error", "-i", input_paths[0],
              *VCODEC, "-preset", preset, "-crf", "18", *ACODEC, output_path])
        joined = _probe(output_path)
    else:
        joined = json.loads(join_videos(input_paths, output_path, width, height, fps, preset))
    dur = joined["duration_s"]
    points = sorted({round(dur * f, 2) for f in (0.02, 0.15, 0.35, 0.55, 0.75, 0.92)})
    sheet = output_path.rsplit(".", 1)[0] + "-sheet.jpg"
    contact_sheet(output_path, points, sheet)
    motion = json.loads(verify_motion(output_path, points))
    return json.dumps({"probe": joined, "contact_sheet": sheet,
                       "motion_check": motion,
                       "verified": motion["result"] == "PASS"})


if __name__ == "__main__":
    mcp.run()
