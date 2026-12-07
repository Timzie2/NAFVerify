"""=== OCR (photo -> text) === read_text.py

read_text(image_path) -> all text found in the photo, as one string.

Uses RapidOCR (PaddleOCR models running on ONNX, no big install). If a pack
photo is sideways, the image is tried in all four rotations and the one that
reads the most text wins.
"""
from PIL import Image, ImageOps
import numpy as np

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _engine = RapidOCR()
    return _engine


def _read(img):
    result, _ = _get_engine()(np.array(img))
    if not result:
        return ""
    # result rows: [box, text, confidence]; order top-to-bottom, left-to-right
    rows = sorted(result, key=lambda r: (round(r[0][0][1] / 25), r[0][0][0]))
    return "\n".join(r[1] for r in rows)


def read_text(image_path, try_rotations=True):
    img = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
    if not try_rotations:
        return _read(img)
    best = ""
    for angle in (0, 90, 180, 270):
        text = _read(img.rotate(angle, expand=True))
        if len(text) > len(best):
            best = text
    return best


if __name__ == "__main__":
    import sys
    print(read_text(sys.argv[1]))
