#!/usr/bin/env python3
"""Lip-sync bridge (Wav2Lip). Runs in .venv-ai.
Usage: wav2lip.py <video> <audio> <output> <checkpoint.pth>
Uses the official Wav2Lip model code in ai/wav2lip-src (cloned from
github.com/Rudrabha/Wav2Lip) with OpenCV Haar face detection instead of
the bundled S3FD detector. Prints one JSON line."""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "wav2lip-src"))

import cv2
import numpy as np
import torch

import librosa
import librosa.filters

_orig_mel = librosa.filters.mel


def _mel_compat(sr=None, n_fft=None, **kwargs):
    # Wav2Lip's audio.py calls mel(sr, n_fft, ...) positionally; modern
    # librosa made these keyword-only. Translate.
    return _orig_mel(sr=sr, n_fft=n_fft, **kwargs)


librosa.filters.mel = _mel_compat

import audio as wav2lip_audio
from models import Wav2Lip

IMG_SIZE = 96
MEL_STEP = 16


def load_model(path):
    model = Wav2Lip()
    checkpoint = torch.load(path, map_location=lambda s, loc: s,
                            weights_only=False)
    state = {k.replace("module.", ""): v
             for k, v in checkpoint["state_dict"].items()}
    model.load_state_dict(state)
    return model.eval()


def detect_faces(frames):
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    boxes, last = [], None
    for frame in frames:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(40, 40))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            pad_y = int(h * 0.25)
            last = (max(0, y - pad_y), min(frame.shape[0], y + h + pad_y // 2),
                    max(0, x - int(w * 0.1)), min(frame.shape[1], x + w + int(w * 0.1)))
        if last is None:
            raise ValueError("no face detected in video")
        boxes.append(last)
    # smooth boxes over time (moving average, T=5)
    arr = np.array(boxes, dtype=float)
    smooth = arr.copy()
    for i in range(len(arr)):
        smooth[i] = arr[max(0, i - 2):i + 3].mean(axis=0)
    return [tuple(int(v) for v in b) for b in smooth]


def main():
    video_path, audio_path, output_path, ckpt = sys.argv[1:5]
    t0 = time.time()
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    if not frames:
        raise ValueError("no frames read from video")
    # audio -> 16k mono float via ffmpeg, mel via official code
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", audio_path, "-ac", "1", "-ar",
         "16000", "-f", "f32le", "-"], capture_output=True, timeout=300)
    wav = np.frombuffer(p.stdout, dtype=np.float32)
    mel = wav2lip_audio.melspectrogram(wav)
    if np.isnan(mel).any():
        raise ValueError("mel contains NaN")
    mel_chunks = []
    mel_idx_multiplier = 80.0 / fps
    i = 0
    while True:
        start = int(i * mel_idx_multiplier)
        if start + MEL_STEP > mel.shape[1]:
            mel_chunks.append(mel[:, mel.shape[1] - MEL_STEP:])
            break
        mel_chunks.append(mel[:, start:start + MEL_STEP])
        i += 1
    boxes = detect_faces(frames)
    model = load_model(ckpt)
    out_frames = []
    batch = 16
    for bstart in range(0, len(mel_chunks), batch):
        chunk_mels = mel_chunks[bstart:bstart + batch]
        img_batch, coords_batch, frame_batch = [], [], []
        for j, m in enumerate(chunk_mels):
            idx = (bstart + j) % len(frames)
            frame = frames[idx].copy()
            y1, y2, x1, x2 = boxes[idx]
            face = cv2.resize(frame[y1:y2, x1:x2], (IMG_SIZE, IMG_SIZE))
            img_batch.append(face)
            coords_batch.append((y1, y2, x1, x2))
            frame_batch.append(frame)
        img_batch = np.asarray(img_batch)
        img_masked = img_batch.copy()
        img_masked[:, IMG_SIZE // 2:] = 0
        img_in = np.concatenate((img_masked, img_batch), axis=3) / 255.0
        mel_in = np.reshape(np.asarray(chunk_mels),
                            (len(chunk_mels), mel.shape[0], MEL_STEP, 1))
        with torch.no_grad():
            pred = model(torch.FloatTensor(np.transpose(mel_in, (0, 3, 1, 2))),
                         torch.FloatTensor(np.transpose(img_in, (0, 3, 1, 2))))
        pred = (pred.cpu().numpy().transpose(0, 2, 3, 1) * 255).astype(np.uint8)
        for p_img, frame, (y1, y2, x1, x2) in zip(pred, frame_batch,
                                                  coords_batch):
            frame[y1:y2, x1:x2] = cv2.resize(p_img, (x2 - x1, y2 - y1))
            out_frames.append(frame)
    h, w = out_frames[0].shape[:2]
    tmp = output_path + ".tmp.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
         "-crf", "18", "-an", tmp],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for f in out_frames:
        enc.stdin.write(f.tobytes())
    enc.stdin.close(); enc.wait()
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", audio_path,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "48000",
         "-shortest", output_path], check=True, timeout=300)
    os.unlink(tmp)
    print(json.dumps({"ok": True, "output": output_path,
                      "frames": len(out_frames), "fps": fps,
                      "runtime_s": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
