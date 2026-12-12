import pytest

from pipeline import run_pipeline

from checker.comparison import (
    MATCHED,
    NOT_DETECTED,
    NOT_COMPARABLE
)


# =========================================
# TEST DATA
# =========================================

SAMPLE_OCR_TEXT = """
CHEMAL
Artemether and Lumefantrine Tablets
80 mg / 480 mg
NAFDAC Reg. No: A4-100811
Batch No: 413621
MFG: JUL-2024
EXP: JUN-2027
"""

SAMPLE_RECORD = {
    "nrn": "A4-100811",
    "found": True,
    "name": "Chemal Artemether and Lumefantrine Tablets 80 mg/480 mg",
    "applicant": "Mikchema Pharmaceuticals & Resources Ltd",
    "status": "Active",
    "expiry": "2029-05-01",
    "category": "Drugs",
    "ingredients": "Artemether; Lumefantrine",
    "strength": "80 mg; 480 mg",
    "dosage_form": "Tablet",
    "composition": "Artemether 80 mg, Lumefantrine 480 mg",
    "pack_size": "1 x 6",
    "route": "Oral",
    "description": "Uncoated tablets",
    "approval_date": "2024-04-30",
    "manufacturer_id": "57",
    "smpc_url": None
}


# =========================================
# TEST FIXTURE
# =========================================

@pytest.fixture
def mock_services(monkeypatch):

    saved_scans = []

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda image_path: mock_ocr_details(
            SAMPLE_OCR_TEXT
        )
    )

    monkeypatch.setattr(
        "pipeline.lookup",
        lambda nrn: {
            **SAMPLE_RECORD,
            "nrn": nrn
        }
    )

    monkeypatch.setattr(
        "pipeline.save_scan",
        lambda **kwargs: saved_scans.append(kwargs)
    )

    return saved_scans


# =========================================
# TEST 1: IMAGE VERIFICATION
# =========================================

def test_image_verification(mock_services):

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    assert result["ocr_text"] == SAMPLE_OCR_TEXT
    assert result["extracted_nrn"] == "A4-100811"
    assert result["registration_number"] == "A4-100811"
    assert result["record"]["found"] is True
    assert result["verdict"] == "Verified"
    assert result["reason"]


# =========================================
# TEST 2: MANUAL VERIFICATION
# =========================================

def test_manual_verification(mock_services):

    result = run_pipeline(
        manual_nrn="A4-100811"
    )

    assert result["registration_number"] == "A4-100811"
    assert result["extracted_nrn"] is None
    assert result["ocr_text"] == ""
    assert result["verdict"] == "Unverifiable"
    assert result["compared"] is False


# =========================================
# TEST 3: PRODUCT NOT FOUND
# =========================================

def test_product_not_found(mock_services, monkeypatch):

    monkeypatch.setattr(
        "pipeline.lookup",
        lambda nrn: {
            "nrn": nrn,
            "found": False
        }
    )

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    assert result["verdict"] == "Not found"
    assert result["reason"]


# =========================================
# TEST 4: GREENBOOK CONNECTION FAILURE
# =========================================

def test_greenbook_failure(mock_services, monkeypatch):

    monkeypatch.setattr(
        "pipeline.lookup",
        lambda nrn: {
            "nrn": nrn,
            "error": "Connection failed"
        }
    )

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    assert result["verdict"] == "Unverifiable"
    assert result["reason"]


# =========================================
# TEST 5: MISSING REGISTRATION NUMBER
# =========================================

def test_missing_registration_number(
    mock_services,
    monkeypatch
):

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda image_path: mock_ocr_details(
            "Medicine packaging"
        )
    )

    monkeypatch.setattr(
        "pipeline.lookup",
        lambda nrn: {"nrn": None}
    )

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    assert result["extracted_nrn"] is None
    assert result["registration_number"] is None
    assert result["verdict"] == "Unverifiable"


# =========================================
# TEST 6: SCAN HISTORY
# =========================================

def test_scan_history(mock_services):

    run_pipeline(
        image_path="sample_medicine.jpg"
    )

    assert len(mock_services) == 1

    scan = mock_services[0]

    assert scan["source"] == "image"
    assert scan["nrn"] == "A4-100811"
    assert scan["result"]["verdict"] == "Verified"


# =========================================
# TEST 7: ENHANCED GREENBOOK FIELDS
# =========================================

def test_enhanced_greenbook_fields(mock_services):

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    record = result["record"]

    assert record["category"] == "Drugs"
    assert record["ingredients"] == "Artemether; Lumefantrine"
    assert record["strength"] == "80 mg; 480 mg"
    assert record["dosage_form"] == "Tablet"
    assert record["route"] == "Oral"

# =========================================
# MULTIPLE-IMAGE TEST FIXTURE
# =========================================

@pytest.fixture
def multi_image_services(mock_services, monkeypatch):

    images = {
        "front.jpg": (
            "CHEMAL\n"
            "Artemether and Lumefantrine Tablets\n"
            "80 mg / 480 mg"
        ),

        "back.jpg": (
            "NAFDAC Reg No: A4-100811\n"
            "Batch No: 413621\n"
            "MFG: JUL-2024\n"
            "EXP: JUN-2027"
        )
    }

    lookup_calls = []
    ocr_calls = []

    def mock_read_text(path):

        ocr_calls.append(path)

        return mock_ocr_details(
            images[path]
        )

    def mock_lookup(nrn):

        lookup_calls.append(nrn)

        return {
            **SAMPLE_RECORD,
            "nrn": nrn
        }

    monkeypatch.setattr(
        "pipeline.read_text_details",
        mock_read_text
    )

    monkeypatch.setattr(
        "pipeline.lookup",
        mock_lookup
    )

    return {
        "images": images,
        "lookup_calls": lookup_calls,
        "ocr_calls": ocr_calls,
        "saved_scans": mock_services
    }


# =========================================
# TEST 8: TWO-IMAGE VERIFICATION
# =========================================

def test_two_image_verification(multi_image_services):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["image_count"] == 2
    assert result["registration_number"] == "A4-100811"
    assert result["verdict"] == "Verified"
    assert result["conflicts"] == []

    assert multi_image_services["ocr_calls"] == [
        "front.jpg",
        "back.jpg"
    ]


# =========================================
# TEST 9: COMBINED PRODUCT DETAILS
# =========================================

def test_combined_product_details(multi_image_services):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    details = result["product_details"]

    assert details["registration_number"] == "A4-100811"
    assert details["batch_number"] == "413621"
    assert details["manufacturing_date"] == "JUL-2024"
    assert details["expiry_date"] == "JUN-2027"

    assert details["strengths"] == [
        "80 mg",
        "480 mg"
    ]

    assert details["brand_evidence"]["brand_detected"] is True

    assert details["ingredient_evidence"]["all_detected"] is True


# =========================================
# TEST 10: INDEPENDENT IMAGE EVIDENCE
# =========================================

def test_independent_image_evidence(multi_image_services):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    evidence = result["image_evidence"]

    assert len(evidence) == 2

    assert evidence[0]["image_number"] == 1
    assert evidence[0]["registration_number"] is None

    assert evidence[1]["image_number"] == 2
    assert evidence[1]["registration_number"] == "A4-100811"

    assert evidence[0]["product_details"]["strengths"] == [
        "80 mg",
        "480 mg"
    ]

    assert (
        evidence[1]["product_details"]["batch_number"]
        == "413621"
    )


# =========================================
# TEST 11: SINGLE LOOKUP AND HISTORY ENTRY
# =========================================

def test_multi_image_single_lookup(multi_image_services):

    run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert multi_image_services["lookup_calls"] == [
        "A4-100811"
    ]

    scans = multi_image_services["saved_scans"]

    assert len(scans) == 1
    assert scans[0]["source"] == "multi_image"
    assert scans[0]["nrn"] == "A4-100811"


# =========================================
# TEST 12: MATCHING REGISTRATION NUMBERS
# =========================================

def test_matching_registration_numbers(
    multi_image_services
):

    multi_image_services["images"]["front.jpg"] += (
        "\nNAFDAC Reg No: A4-100811"
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["extracted_numbers"] == [
        "A4-100811"
    ]

    assert result["conflicts"] == []
    assert result["registration_number"] == "A4-100811"


# =========================================
# TEST 13: CONFLICTING IMAGE NUMBERS
# =========================================

def test_conflicting_image_numbers(
    multi_image_services
):

    multi_image_services["images"]["front.jpg"] += (
        "\nNAFDAC Reg No: A11-100901"
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["verdict"] == "Unverifiable"
    assert result["registration_number"] is None
    assert len(result["conflicts"]) == 1

    assert set(result["extracted_numbers"]) == {
        "A11-100901",
        "A4-100811"
    }

    assert multi_image_services["lookup_calls"] == []


# =========================================
# TEST 14: MANUAL NUMBER CONFLICT
# =========================================

def test_manual_number_conflict(
    multi_image_services
):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"],
        manual_nrn="A11-100901"
    )

    assert result["verdict"] == "Unverifiable"
    assert result["registration_number"] is None
    assert len(result["conflicts"]) == 1

    assert multi_image_services["lookup_calls"] == []


# =========================================
# TEST 15: MATCHING MANUAL NUMBER
# =========================================

def test_matching_manual_number(
    multi_image_services
):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"],
        manual_nrn="A4-100811"
    )

    assert result["registration_number"] == "A4-100811"
    assert result["conflicts"] == []
    assert result["verdict"] == "Verified"


# =========================================
# TEST 16: MAXIMUM IMAGE LIMIT
# =========================================

def test_maximum_image_limit(multi_image_services):

    with pytest.raises(
        ValueError,
        match="maximum of two"
    ):

        run_pipeline(
            image_paths=[
                "front.jpg",
                "back.jpg",
                "side.jpg"
            ]
        )

    assert multi_image_services["ocr_calls"] == []
    assert multi_image_services["lookup_calls"] == []
    assert multi_image_services["saved_scans"] == []

# =========================================
# PACKAGING EVIDENCE CONFLICT TESTS
# =========================================

def test_pipeline_batch_conflict(
    multi_image_services,
    monkeypatch
):

    texts = {
        "front.jpg": (
            "CHEMAL\n"
            "Artemether and Lumefantrine Tablets\n"
            "80 mg / 480 mg\n"
            "Batch No: 413621"
        ),
        "back.jpg": (
            "NAFDAC Reg No: A4-100811\n"
            "Batch No: 413622"
        )
    }

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda path: mock_ocr_details(texts[path])
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["verdict"] == "Unverifiable"
    assert result["record"]["found"] is True

    assert result["product_details"][
        "batch_number"
    ] is None

    assert any(
        conflict["field"] == "batch_number"
        for conflict in result["conflicts"]
    )


def test_pipeline_manufacturing_date_conflict(
    multi_image_services,
    monkeypatch
):

    texts = {
        "front.jpg": (
            "CHEMAL\n"
            "Artemether and Lumefantrine Tablets\n"
            "80 mg / 480 mg\n"
            "MFG Date: JUL-2024"
        ),
        "back.jpg": (
            "NAFDAC Reg No: A4-100811\n"
            "MFG Date: AUG-2024"
        )
    }

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda path: mock_ocr_details(texts[path])
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["verdict"] == "Unverifiable"

    assert result["product_details"][
        "manufacturing_date"
    ] is None

    assert any(
        conflict["field"] == "manufacturing_date"
        for conflict in result["conflicts"]
    )


def test_pipeline_expiry_date_conflict(
    multi_image_services,
    monkeypatch
):

    texts = {
        "front.jpg": (
            "CHEMAL\n"
            "Artemether and Lumefantrine Tablets\n"
            "80 mg / 480 mg\n"
            "EXP Date: JUN-2027"
        ),
        "back.jpg": (
            "NAFDAC Reg No: A4-100811\n"
            "EXP Date: JUN-2028"
        )
    }

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda path: mock_ocr_details(texts[path])
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["verdict"] == "Unverifiable"

    assert result["product_details"][
        "expiry_date"
    ] is None

    assert any(
        conflict["field"] == "expiry_date"
        for conflict in result["conflicts"]
    )


def test_pipeline_field_observations(
    multi_image_services,
    monkeypatch
):

    texts = {
        "front.jpg": (
            "CHEMAL\n"
            "Artemether 80 mg"
        ),
        "back.jpg": (
            "NAFDAC Reg No: A4-100811\n"
            "Lumefantrine 480 mg"
        )
    }

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda path: mock_ocr_details(texts[path])
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["field_observations"][
        "strengths"
    ] == [
        {
            "image_number": 1,
            "value": ["80 mg"]
        },
        {
            "image_number": 2,
            "value": ["480 mg"]
        }
    ]


def test_pipeline_matching_packaging_evidence(
    multi_image_services,
    monkeypatch
):

    texts = {
        "front.jpg": (
            "CHEMAL\n"
            "Artemether and Lumefantrine Tablets\n"
            "80 mg / 480 mg\n"
            "Batch No: 413621\n"
            "EXP Date: JUN-2027"
        ),
        "back.jpg": (
            "NAFDAC Reg No: A4-100811\n"
            "Batch No: 413621\n"
            "EXP Date: JUN-2027"
        )
    }

    monkeypatch.setattr(
        "pipeline.read_text_details",
        lambda path: mock_ocr_details(texts[path])
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    assert result["verdict"] == "Verified"
    assert result["conflicts"] == []

    assert result["product_details"][
        "batch_number"
    ] == "413621"

    assert result["product_details"][
        "expiry_date"
    ] == "JUN-2027"

# =========================================
# COMPARISON ENGINE INTEGRATION TESTS
# =========================================

def test_pipeline_comparison_structure(mock_services):

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    comparison = result["comparison"]

    assert comparison["record_found"] is True

    assert len(comparison["primary_comparisons"]) == 5

    assert len(comparison["supporting_comparisons"]) == 3

    assert len(comparison["informational_fields"]) == 10

    assert len(comparison["all_fields"]) == 18

    assert len(comparison["fields"]) == 18


def test_pipeline_primary_comparisons(mock_services):

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    fields = result["comparison"]["fields"]

    for field in [
        "registration_number",
        "product_identity",
        "active_ingredients",
        "strength",
        "dosage_form"
    ]:

        assert fields[field]["status"] == MATCHED


def test_pipeline_multi_image_comparison(
    multi_image_services
):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    fields = result["comparison"]["fields"]

    assert fields["registration_number"]["status"] == MATCHED

    assert fields["product_identity"]["status"] == MATCHED

    assert fields["active_ingredients"]["status"] == MATCHED

    assert fields["strength"]["status"] == MATCHED

    assert fields["dosage_form"]["status"] == MATCHED


def test_pipeline_comparison_summary(mock_services):

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    summary = result["comparison"]["summary"]

    assert summary["overall"]["total"] == 8

    assert summary["primary"]["total"] == 5

    assert summary["supporting"]["total"] == 3

    assert summary["primary"]["matched"] == 5

    assert summary["primary"]["coverage"] == 100.0


def test_pipeline_manual_comparison(mock_services):

    result = run_pipeline(
        manual_nrn="A4-100811"
    )

    comparison = result["comparison"]

    assert comparison["record_found"] is True

    assert (
        comparison["fields"]["registration_number"]["status"]
        == NOT_DETECTED
    )

    assert comparison["summary"]["overall"]["matched"] == 0

    assert result["verdict"] == "Unverifiable"


def test_pipeline_comparison_without_record(
    mock_services,
    monkeypatch
):

    monkeypatch.setattr(
        "pipeline.lookup",
        lambda nrn: {
            "nrn": nrn,
            "found": False
        }
    )

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    comparison = result["comparison"]

    assert comparison["record_found"] is False

    assert comparison["summary"]["overall"]["not_comparable"] == 8

    assert comparison["summary"]["overall"]["coverage"] is None

    assert result["verdict"] == "Not found"


def test_pipeline_comparison_connection_failure(
    mock_services,
    monkeypatch
):

    monkeypatch.setattr(
        "pipeline.lookup",
        lambda nrn: {
            "nrn": nrn,
            "error": "Connection failed"
        }
    )

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    comparison = result["comparison"]

    assert comparison["record_found"] is False

    assert comparison["summary"]["overall"]["matched"] == 0

    assert comparison["summary"]["overall"]["coverage"] is None

    assert result["verdict"] == "Unverifiable"


def test_pipeline_comparison_registration_conflict(
    multi_image_services
):

    multi_image_services["images"]["front.jpg"] += (
        "\nNAFDAC Reg No: A11-100901"
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    comparison = result["comparison"]

    assert comparison["record_found"] is False

    assert result["verdict"] == "Unverifiable"

    assert result["conflicts"]

    assert (
        comparison["fields"]["registration_number"]["status"]
        == NOT_COMPARABLE
    )

    assert multi_image_services["lookup_calls"] == []


def test_pipeline_comparison_manual_number_conflict(
    multi_image_services
):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"],
        manual_nrn="A11-100901"
    )

    assert result["verdict"] == "Unverifiable"

    assert result["comparison"]["record_found"] is False

    assert result["comparison"]["summary"]["overall"]["matched"] == 0

    assert result["conflicts"]


def test_pipeline_comparison_packaging_conflict(
    multi_image_services
):

    multi_image_services["images"]["front.jpg"] += (
        "\nBatch No: 413622"
    )

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    comparison = result["comparison"]

    assert comparison["record_found"] is True

    assert result["verdict"] == "Unverifiable"

    assert comparison["fields"]["batch_number"]["detected"] is None

    assert any(
        conflict["field"] == "batch_number"
        for conflict in result["conflicts"]
    )


def test_pipeline_comparison_informational_fields(
    mock_services
):

    result = run_pipeline(
        image_path="sample_medicine.jpg"
    )

    fields = result["comparison"]["fields"]

    assert fields["batch_number"]["detected"] == "413621"

    assert fields["manufacturing_date"]["detected"] == "JUL-2024"

    assert fields["expiry_date"]["detected"] == "JUN-2027"

    assert fields["registration_expiry"]["official"] == "2029-05-01"

    assert fields["registration_status"]["official"] == "Active"


def test_pipeline_comparison_preserves_history(
    multi_image_services
):

    result = run_pipeline(
        image_paths=["front.jpg", "back.jpg"]
    )

    scans = multi_image_services["saved_scans"]

    assert len(scans) == 1

    assert scans[0]["source"] == "multi_image"

    assert scans[0]["result"]["verdict"] == result["verdict"]

    assert multi_image_services["lookup_calls"] == [
        "A4-100811"
    ]

# =========================================
# STRUCTURED OCR TEST ADAPTER
# =========================================

def mock_ocr_details(text, regions=None):

    return {
        "text": text or "",
        "regions": regions or [],
        "image_width": 960,
        "image_height": 1280,
        "rotation": 0
    }