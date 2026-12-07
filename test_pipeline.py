
import os
from pipeline import run_pipeline


# =========================================
# TEST 1: NORMAL IMAGE VERIFICATION
# =========================================

print("\nTEST 1: Image Verification")

result = run_pipeline("sample_medicine.jpg")

print("OCR Text:", result["ocr_text"])
print("Extracted NAFDAC Number:", result["extracted_nrn"])
print("Registration Number:", result["registration_number"])
print("Verdict:", result["verdict"])
print("Reason:", result["reason"])

assert result["verdict"] == "Verified"
assert result["registration_number"] == "A4-9566"

print("TEST 1 PASSED")


# =========================================
# TEST 2: MANUAL NAFDAC NUMBER
# =========================================

print("\nTEST 2: Manual Registration Number")

result = run_pipeline(
    "sample_medicine.jpg",
    manual_nrn="B2-1234"
)

print("Manual Number:", result["registration_number"])

assert result["registration_number"] == "B2-1234"

print("TEST 2 PASSED")


# =========================================
# TEST 3: DIFFERENT VERIFICATION VERDICTS
# =========================================

print("\nTEST 3: Verification Verdicts")

for expected in ["Verified", "Mismatch", "Not found", "Unverifiable"]:

    os.environ["MEDIVERIFY_STUB_VERDICT"] = expected

    result = run_pipeline("sample_medicine.jpg")

    print("Expected:", expected)
    print("Received:", result["verdict"])

    assert result["verdict"] == expected

print("TEST 3 PASSED")

# Clean up environment variable
os.environ.pop("MEDIVERIFY_STUB_VERDICT", None)


print("\nALL PIPELINE TESTS PASSED!")
