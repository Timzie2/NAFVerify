from checker.evidence import (
    merge_unique_values,
    merge_single_value_field,
    merge_product_evidence
)

from checker.product_details import extract_product_details


SAMPLE_RECORD = {
    "nrn": "A4-100811",
    "name": "Chemal Artemether and Lumefantrine Tablets",
    "ingredients": "Artemether; Lumefantrine",
    "strength": "80 mg; 480 mg",
    "dosage_form": "Tablet",
    "route": "Oral"
}


def make_evidence(image_number, text):

    return {
        "image_number": image_number,
        "ocr_text": text,
        "product_details": extract_product_details(
            text,
            record=SAMPLE_RECORD
        )
    }


# =========================================
# UNIQUE VALUE TESTS
# =========================================

def test_unique_values():

    result = merge_unique_values([
        "Tablet",
        "tablet",
        "Capsule",
        None,
        ""
    ])

    assert result == ["Tablet", "Capsule"]


# =========================================
# SINGLE-VALUE FIELD TESTS
# =========================================

def test_matching_batch_numbers():

    evidence = [
        make_evidence(1, "Batch No: 413621"),
        make_evidence(2, "Batch No: 413621")
    ]

    result = merge_single_value_field(
        evidence,
        "batch_number",
        "Batch number"
    )

    assert result["value"] == "413621"
    assert result["conflict"] is None
    assert len(result["observations"]) == 2


def test_missing_batch_number():

    evidence = [
        make_evidence(1, "CHEMAL"),
        make_evidence(2, "Batch No: 413621")
    ]

    result = merge_single_value_field(
        evidence,
        "batch_number",
        "Batch number"
    )

    assert result["value"] == "413621"
    assert result["conflict"] is None


def test_conflicting_batch_numbers():

    evidence = [
        make_evidence(1, "Batch No: 413621"),
        make_evidence(2, "Batch No: 413622")
    ]

    result = merge_single_value_field(
        evidence,
        "batch_number",
        "Batch number"
    )

    assert result["value"] is None
    assert result["conflict"] is not None

    assert result["conflict"]["values"] == [
        "413621",
        "413622"
    ]


# =========================================
# DATE CONFLICT TESTS
# =========================================

def test_conflicting_manufacturing_dates():

    evidence = [
        make_evidence(1, "MFG Date: JUL-2024"),
        make_evidence(2, "MFG Date: AUG-2024")
    ]

    result = merge_product_evidence(evidence)

    assert result["product_details"][
        "manufacturing_date"
    ] is None

    assert any(
        conflict["field"] == "manufacturing_date"
        for conflict in result["conflicts"]
    )


def test_conflicting_expiry_dates():

    evidence = [
        make_evidence(1, "EXP Date: JUN-2027"),
        make_evidence(2, "EXP Date: JUN-2028")
    ]

    result = merge_product_evidence(evidence)

    assert result["product_details"][
        "expiry_date"
    ] is None

    assert any(
        conflict["field"] == "expiry_date"
        for conflict in result["conflicts"]
    )


# =========================================
# COMPLEMENTARY EVIDENCE TESTS
# =========================================

def test_combined_strengths():

    evidence = [
        make_evidence(1, "Artemether 80 mg"),
        make_evidence(2, "Lumefantrine 480 mg")
    ]

    result = merge_product_evidence(evidence)

    assert result["product_details"]["strengths"] == [
        "80 mg",
        "480 mg"
    ]


def test_duplicate_strengths():

    evidence = [
        make_evidence(1, "Artemether 80 mg"),
        make_evidence(2, "Artemether 80 mg")
    ]

    result = merge_product_evidence(evidence)

    assert result["product_details"]["strengths"] == [
        "80 mg"
    ]


def test_combined_ingredients():

    evidence = [
        make_evidence(1, "Artemether 80 mg"),
        make_evidence(2, "Lumefantrine 480 mg")
    ]

    result = merge_product_evidence(
        evidence,
        record=SAMPLE_RECORD
    )

    ingredients = result["product_details"][
        "ingredient_evidence"
    ]

    assert ingredients["all_detected"] is True
    assert ingredients["undetected_ingredients"] == []

    assert ingredients["detected_ingredients"] == [
        "Artemether",
        "Lumefantrine"
    ]


def test_combined_brand_evidence():

    evidence = [
        make_evidence(1, "Artemether 80 mg"),
        make_evidence(2, "CHEMAL")
    ]

    result = merge_product_evidence(
        evidence,
        record=SAMPLE_RECORD
    )

    brand = result["product_details"]["brand_evidence"]

    assert brand["brand_detected"] is True
    assert brand["detected_brand"] == "chemal"


def test_company_roles_preserved():

    evidence = [
        make_evidence(
            1,
            "Manufactured by: Relax Biotech Pvt Ltd"
        ),
        make_evidence(
            2,
            "Marketed by: Mikchema Pharmaceuticals"
        )
    ]

    result = merge_product_evidence(evidence)

    companies = result["product_details"]["companies"]

    assert companies["manufacturer"] == [
        "Relax Biotech Pvt Ltd"
    ]

    assert companies["marketer"] == [
        "Mikchema Pharmaceuticals"
    ]


# =========================================
# COMPLETE EVIDENCE TESTS
# =========================================

def test_complete_evidence_merging():

    evidence = [
        make_evidence(
            1,
            """
            CHEMAL
            Artemether 80 mg
            Lumefantrine 480 mg
            Tablets
            NAFDAC Reg No: A4-100811
            """
        ),
        make_evidence(
            2,
            """
            Batch No: 413621
            MFG Date: JUL-2024
            EXP Date: JUN-2027
            Oral
            1 x 6 tablets
            """
        )
    ]

    result = merge_product_evidence(
        evidence,
        registration_number="A4-100811",
        record=SAMPLE_RECORD
    )

    details = result["product_details"]

    assert result["image_count"] == 2
    assert result["conflicts"] == []

    assert details["registration_number"] == "A4-100811"
    assert details["batch_number"] == "413621"
    assert details["manufacturing_date"] == "JUL-2024"
    assert details["expiry_date"] == "JUN-2027"
    assert details["strengths"] == ["80 mg", "480 mg"]
    assert details["dosage_forms"] == ["Tablet"]
    assert details["routes"] == ["Oral"]
    assert details["pack_sizes"] == ["1 x 6 tablets"]


def test_field_observations():

    evidence = [
        make_evidence(1, "Artemether 80 mg"),
        make_evidence(2, "Lumefantrine 480 mg")
    ]

    result = merge_product_evidence(evidence)

    observations = result["field_observations"]["strengths"]

    assert observations == [
        {
            "image_number": 1,
            "value": ["80 mg"]
        },
        {
            "image_number": 2,
            "value": ["480 mg"]
        }
    ]


def test_single_image_evidence():

    evidence = [
        make_evidence(
            1,
            "CHEMAL\nBatch No: 413621"
        )
    ]

    result = merge_product_evidence(evidence)

    assert result["image_count"] == 1
    assert result["conflicts"] == []

    assert result["product_details"][
        "batch_number"
    ] == "413621"


def test_empty_image_evidence():

    result = merge_product_evidence([])

    details = result["product_details"]

    assert result["image_count"] == 0
    assert result["conflicts"] == []
    assert details["registration_number"] is None
    assert details["batch_number"] is None
    assert details["strengths"] == []
    assert details["dosage_forms"] == []


def test_manual_registration_evidence():

    result = merge_product_evidence(
        [],
        registration_number="A4-100811",
        record=SAMPLE_RECORD
    )

    assert result["product_details"][
        "registration_number"
    ] == "A4-100811"

    assert result["image_count"] == 0

    assert result["product_details"][
        "brand_evidence"
    ]["brand_detected"] is False

    assert result["product_details"][
        "ingredient_evidence"
    ]["all_detected"] is False