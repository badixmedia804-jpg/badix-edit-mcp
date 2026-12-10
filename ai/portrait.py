#!/usr/bin/env python3
"""Portrait effect bridge (MediaPipe selfie segmentation). Runs in .venv-ai.
Reads rawvideo rgb24 frames from stdin, writes processed frames to stdout.
Usage: portrait.py <width> <height> <effect> <blur_sigma>
effect: blur-bg (background blurred, person sharp),
        replace-bg (background solid magenta — for keying checks),
        beauty (person region smoothed, background untouched)"""
import sys

import cv2
import numpy as np


def get_segmenter():
    try:
        import mediapipe as mp
        return ("solutions",
                mp.solutions.selfie_segmentation.SelfieSegmentation(
                    model_selection=1))
    except Exception:
        pass
    # Newer mediapipe: Tasks API with downloaded model
    import os
    import urllib.request
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
    model_path = os.path.expanduser("~/.cache/badix/selfie_segmenter.tflite")
    if not os.path.exists(model_path):
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        urllib.request.urlretrieve(
            "https://storage.googleapis.com/mediapipe-models/"
            "image_segmenter/selfie_segmenter/float16/latest/"
            "selfie_segmenter.tflite", model_path)
    options = vision.ImageSegmenterOptions(
        base_options=mp_python.BaseOptions(model_asset_path=model_path),
        output_category_mask=True)
    return ("tasks", vision.ImageSegmenter.create_from_options(options))


def main():
    w, h = int(sys.argv[1]), int(sys.argv[2])
    effect, blur = sys.argv[3], float(sys.argv[4])
    kind, seg = get_segmenter()
    frame_bytes = w * h * 3
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    while True:
        raw = stdin.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        img = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3).copy()
        if kind == "solutions":
            mask = seg.process(img).segmentation_mask
        else:
            import mediapipe as mp
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img)
            result = seg.segment(mp_image)
            cat = result.category_mask.numpy_view()
            # Verified on a real frame: values are 0/255 with 0 = person,
            # 255 = background. Person mask = (cat == 0).
            mask = (cat[:, :, 0] == 0).astype(np.float32)
        m = cv2.GaussianBlur(mask, (0, 0), 2)[:, :, None]
        if effect == "blur-bg":
            bg = cv2.GaussianBlur(img, (0, 0), blur)
            out = (img * m + bg * (1 - m)).astype(np.uint8)
        elif effect == "replace-bg":
            bg = np.zeros_like(img)
            bg[:] = (255, 0, 255)
            out = (img * m + bg * (1 - m)).astype(np.uint8)
        elif effect == "beauty":
            smooth = cv2.bilateralFilter(img, 9, 60, 60)
            out = (smooth * m + img * (1 - m)).astype(np.uint8)
        else:
            out = img
        stdout.write(out.tobytes())
        stdout.flush()


if __name__ == "__main__":
    main()
