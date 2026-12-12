from pathlib import Path
from pprint import pprint
from unittest.mock import patch

from pipeline import run_pipeline


# =========================================
# FINAL PIPELINE VALIDATION
# =========================================

photos = sorted(Path("photos").glob("*.jpeg"))

successful = 0
failed = 0

for index, path in enumerate(photos, start=1):

    print("\n" + "=" * 70)
    print(f"IMAGE {index}/{len(photos)}")
    print("File:", path.name)
    print("=" * 70)

    try:

        with patch("pipeline.save_scan"):

            result = run_pipeline(
                image_path=str(path)
            )

        details = result["product_details"]

        print("\nRegistration:", result["registration_number"])
        print("Verdict:", result["verdict"])
        print("Reason:", result["reason"])

        print("\nPACKAGING INFORMATION")
        print("Batch:", details.get("batch_number"))
        print("Manufacturing:", details.get("manufacturing_date"))
        print("Expiry:", details.get("expiry_date"))
        print("Strengths:", details.get("strengths"))
        print("Dosage forms:", details.get("dosage_forms"))

        print("\nCOMPANIES")
        pprint(details.get("companies"))

        print("\nEXTRACTION METHODS")

        for evidence in result["image_evidence"]:

            pprint(
                evidence.get("field_extraction_methods")
            )

            print("Spatial fields:")
            pprint(evidence.get("spatial_fields"))

        print("\nWARNINGS")
        pprint(result.get("warnings"))

        print("\nCONFLICTS")
        pprint(result.get("conflicts"))

        successful += 1

    except Exception as error:

        failed += 1
        print("Processing failed:", error)


print("\n" + "=" * 70)
print("FINAL VALIDATION SUMMARY")
print("=" * 70)

print("Total images:", len(photos))
print("Successful:", successful)
print("Failed:", failed)