"""=== OCR (photo -> text) === read_text.py

Extracts text from product packaging using PaddleOCR
with PP-OCRv5 Mobile detection and recognition models.

Supports adaptive rotation, plain text extraction,
recognition confidence and spatial text information.
"""

from PIL import Image, ImageOps
import numpy as np

from checker.extract import extract_nrn


_engine = None


# =========================================
# INITIALIZE OCR ENGINE
# =========================================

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


# =========================================
# EXTRACT STRUCTURED OCR INFORMATION
# =========================================

def _read_structured(img):

    image = np.array(img)

    # Convert RGB to BGR for PaddleOCR.
    image = image[:, :, ::-1].copy()

    results = _get_engine().predict(image)

    extracted_lines = []
    text_regions = []

    for result in results:

        texts = result["rec_texts"]
        scores = result.get("rec_scores")
        polygons = result.get("rec_polys")

        for index, text in enumerate(texts):

            extracted_lines.append(text)

            confidence = None
            polygon = None
            bounds = None

            if scores is not None and index < len(scores):

                confidence = float(scores[index])

            if polygons is not None and index < len(polygons):

                points = np.asarray(
                    polygons[index],
                    dtype=float
                )

                if (
                    points.ndim == 2
                    and points.shape[1] == 2
                    and len(points) >= 3
                    and np.isfinite(points).all()
                ):

                    polygon = points.tolist()

                    x_min = float(points[:, 0].min())
                    y_min = float(points[:, 1].min())

                    x_max = float(points[:, 0].max())
                    y_max = float(points[:, 1].max())

                    bounds = {
                        "x_min": x_min,
                        "y_min": y_min,
                        "x_max": x_max,
                        "y_max": y_max,
                        "center_x": (x_min + x_max) / 2,
                        "center_y": (y_min + y_max) / 2,
                        "width": x_max - x_min,
                        "height": y_max - y_min
                    }

            text_regions.append({
                "text": text,
                "confidence": confidence,
                "polygon": polygon,
                "bounds": bounds
            })

    return {
        "text": "\n".join(extracted_lines),
        "regions": text_regions,
        "image_width": img.width,
        "image_height": img.height
    }


# =========================================
# PLAIN TEXT EXTRACTION
# =========================================

def _read(img):

    return _read_structured(img)["text"]


# =========================================
# STRUCTURED OCR WITH ADAPTIVE ROTATION
# =========================================

def read_text_details(
    image_path,
    try_rotations=True
):

    with Image.open(image_path) as source:

        img = ImageOps.exif_transpose(
            source
        ).convert("RGB")

    # Limit image dimensions.
    max_dimension = 1600

    if max(img.size) > max_dimension:

        img.thumbnail(
            (max_dimension, max_dimension),
            Image.Resampling.LANCZOS
        )

    # Process the original orientation.
    best = _read_structured(img)

    best["rotation"] = 0

    if not try_rotations:

        return best

    # Stop early when sufficient text is available.
    if (
        extract_nrn(best["text"])
        and len(best["text"].strip()) >= 100
    ):

        return best

    # Try alternative orientations.
    for angle in (90, 180, 270):

        rotated_image = img.rotate(
            angle,
            expand=True
        )

        candidate = _read_structured(
            rotated_image
        )

        candidate["rotation"] = angle

        text = candidate["text"]
        best_text = best["text"]

        if extract_nrn(text):

            if (
                not extract_nrn(best_text)
                or len(text) > len(best_text)
            ):

                best = candidate

        elif (
            not extract_nrn(best_text)
            and len(text) > len(best_text)
        ):

            best = candidate

        if (
            extract_nrn(best["text"])
            and len(best["text"].strip()) >= 100
        ):

            break

    return best


# =========================================
# BACKWARD-COMPATIBLE OCR INTERFACE
# =========================================

def read_text(image_path, try_rotations=True):

    result = read_text_details(
        image_path,
        try_rotations=try_rotations
    )

    return result["text"]


# =========================================
# INDEPENDENT OCR TESTING
# =========================================

if __name__ == "__main__":

    import sys

    print(read_text(sys.argv[1]))