
"""=== OCR (photo -> text) === read_text.py

Extracts text from product packaging using official PaddleOCR
with PP-OCRv5 Mobile detection and recognition models.

Supports image rotation and returns extracted text as a string.
"""

from PIL import Image, ImageOps
import numpy as np

from checker.extract import extract_nrn

_engine = None


# Initialize PaddleOCR once and reuse the engine
def _get_engine():
    global _engine

    if _engine is None:
        from paddleocr import PaddleOCR

        _engine = PaddleOCR(
            device="cpu",
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_recognition_model_name="PP-OCRv5_mobile_rec",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )

    return _engine


# Extract text from a single image
def _read(img):

    image = np.array(img)

    # Convert RGB to BGR for PaddleOCR
    image = image[:, :, ::-1].copy()

    results = _get_engine().predict(image)

    extracted_lines = []

    for result in results:
        extracted_lines.extend(result["rec_texts"])

    return "\n".join(extracted_lines)



# Extract text with adaptive rotation handling
def read_text(image_path, try_rotations=True):

    with Image.open(image_path) as source:
        img = ImageOps.exif_transpose(source).convert("RGB")

    # Limit image dimensions to reduce OCR resource usage
    max_dimension = 1600

    if max(img.size) > max_dimension:
        img.thumbnail(
            (max_dimension, max_dimension),
            Image.Resampling.LANCZOS
        )

    # Process the optimized image first
    best = _read(img)

    if not try_rotations:
        return best

    # Return early if sufficient text and a registration
    # number have been detected
    if extract_nrn(best) and len(best.strip()) >= 100:
        return best

    # Try alternative rotations when necessary
    for angle in (90, 180, 270):

        rotated_image = img.rotate(angle, expand=True)

        text = _read(rotated_image)

        if extract_nrn(text):
            if not extract_nrn(best) or len(text) > len(best):
                best = text

        elif not extract_nrn(best) and len(text) > len(best):
            best = text

        # Stop when sufficient information is detected
        if extract_nrn(best) and len(best.strip()) >= 100:
            break

    return best



# Allow independent OCR testing
if __name__ == "__main__":
    import sys

    print(read_text(sys.argv[1]))
