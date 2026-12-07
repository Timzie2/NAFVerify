
from checker.read_text import read_text
from checker.extract import extract_nrn
from checker.greenbook import lookup
from checker.verdict import verdict

from storage.history import save_scan


def run_pipeline(image_path=None, manual_nrn=None, source=None):

    # Extract text only when an image is provided
    if image_path is not None:
        ocr_text = read_text(image_path)
        extracted_nrn = extract_nrn(ocr_text)
    else:
        ocr_text = ""
        extracted_nrn = None

    # Prefer manually entered number
    registration_number = (
        manual_nrn.strip()
        if manual_nrn and manual_nrn.strip()
        else extracted_nrn
    )

    # Perform Greenbook lookup
    record = lookup(registration_number)

    # Generate actual Group B verdict
    result = verdict(record, ocr_text)

    # Determine submission source
    scan_source = source or (
        "image" if image_path is not None else "manual"
    )

    # Save scan history
    save_scan(
        source=scan_source,
        nrn=registration_number,
        record=record,
        result=result
    )

    # Return complete result to MediVerify
    return {
        "ocr_text": ocr_text,
        "extracted_nrn": extracted_nrn,
        "registration_number": registration_number,
        "record": record,
        "verdict": result.get("verdict", "Unverifiable"),
        "reason": result.get(
            "reason",
            "Verification could not be completed."
        ),
        "compared": result.get("compared", False),
        "name_score": result.get("name_score"),
        "maker_score": result.get("maker_score")
    }
