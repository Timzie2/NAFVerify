from datetime import date

import pytest

from checker.decision import (
    assess_known_fake_identifiers,
    parse_registration_date,
    assess_registration,
    assess_product_expiry,
    assess_primary_evidence,
    assess_supporting_evidence,
    assess_conflicts,
    determine_verdict
)

from checker.comparison import (
    MATCHED,
    MISMATCH,
    NOT_DETECTED,
    NOT_COMPARABLE
)


# =========================================
# TEST FIXTURES
# =========================================

TODAY = date(2026, 12, 11)


@pytest.fixture
def active_record():

    return {
        "nrn": "A4-100811",
        "found": True,
        "status": "Active",
        "expiry": "2029-05-01"
    }


@pytest.fixture
def matching_comparison():

    return {
        "record_found": True,
        "primary_comparisons": [
            {"field": field, "status": MATCHED}
            for field in [
                "registration_number",
                "product_identity",
                "active_ingredients",
                "strength",
                "dosage_form"
            ]
        ],
        "supporting_comparisons": [
            {"field": "route", "status": MATCHED},
            {"field": "pack_size", "status": MATCHED},
            {"field": "company", "status": NOT_COMPARABLE}
        ]
    }


# =========================================
# FLAGGED IDENTIFIER TESTS
# =========================================

@pytest.mark.parametrize(
    "arguments, expected",
    [
        ({"extracted_numbers": ["04-6433"]}, True),
        ({"manual_number": "A4-9566"}, True),
        ({"record": {"nrn": "A11-100025"}}, True),
        ({"ocr_text": "NAFDAC O4-6433"}, True),
        ({"extracted_numbers": ["A4-100811", "04-6433"]}, True),
        ({"extracted_numbers": ["A4-100811"]}, False),
        ({}, False)
    ]
)
def test_flagged_identifiers(arguments, expected):

    result = assess_known_fake_identifiers(
        **arguments
    )

    assert result["flagged"] is expected


def test_flagged_identifier_deduplication():

    result = assess_known_fake_identifiers(
        extracted_numbers=["04-6433"],
        manual_number="04-6433",
        ocr_text="NAFDAC 04-6433"
    )

    assert result["flagged_identifiers"] == ["04-6433"]

    assert len(result["warnings"]) == 1

    assert result["warnings"][0]["severity"] == "critical"


# =========================================
# REGISTRATION DATE TESTS
# =========================================

@pytest.mark.parametrize(
    "value, expected",
    [
        ("2029-05-01", date(2029, 5, 1)),
        ("2029-05-01 00:00:00", date(2029, 5, 1)),
        ("01/05/2029", date(2029, 5, 1)),
        ("01-05-2029", date(2029, 5, 1)),
        ("Invalid", None),
        (None, None),
        ("2029-02-30", None)
    ]
)
def test_registration_date_parser(value, expected):

    assert parse_registration_date(value) == expected


# =========================================
# REGISTRATION ASSESSMENT TESTS
# =========================================

@pytest.mark.parametrize(
    "status, expiry, expected",
    [
        ("Active", "2029-05-01", "Active"),
        ("Active", "2026-12-11", "Active"),
        ("Active", "2025-05-01", "Expired"),
        ("Active", None, "Unknown"),
        ("Active", "Invalid", "Unknown"),
        ("Suspended", "2029-05-01", "Inactive"),
        ("Cancelled", "2029-05-01", "Inactive"),
        ("Expired", "2025-05-01", "Expired"),
        ("Ongoing renewal", "2025-05-01", "Under renewal"),
        ("Unknown", "2029-05-01", "Unknown")
    ]
)
def test_registration_status(status, expiry, expected):

    result = assess_registration(
        {
            "nrn": "A4-100811",
            "found": True,
            "status": status,
            "expiry": expiry
        },
        today=TODAY
    )

    assert result["status"] == expected


def test_registration_not_found():

    result = assess_registration(
        {"nrn": "A4-100811", "found": False},
        today=TODAY
    )

    assert result["status"] == "Not found"


def test_registration_unavailable():

    result = assess_registration(
        {"error": "Connection failed"},
        today=TODAY
    )

    assert result["status"] == "Unavailable"


def test_registration_missing():

    result = assess_registration(
        {},
        today=TODAY
    )

    assert result["status"] == "Unknown"


def test_renewal_preserves_expiry_warning():

    result = assess_registration(
        {
            "nrn": "A4-100811",
            "found": True,
            "status": "Ongoing renewal",
            "expiry": "2025-05-01"
        },
        today=TODAY
    )

    assert result["expiry_passed"] is True

    assert any(
        warning["code"] == "recorded_expiry_passed"
        for warning in result["warnings"]
    )


# =========================================
# PHYSICAL PRODUCT EXPIRY TESTS
# =========================================

@pytest.mark.parametrize(
    "expiry, expected",
    [
        ("JUN-2027", "Not expired"),
        ("DEC-2026", "Not expired"),
        ("NOV-2026", "Expired"),
        ("JAN-2025", "Expired"),
        ("INVALID", "Invalid"),
        (None, "Unknown")
    ]
)
def test_product_expiry(expiry, expected):

    result = assess_product_expiry(
        {"expiry_date": expiry},
        today=TODAY
    )

    assert result["status"] == expected


def test_product_expiry_month_end():

    result = assess_product_expiry(
        {"expiry_date": "FEB-2028"},
        today=TODAY
    )

    assert result["expiry_date"] == "2028-02-29"


def test_expired_product_warning():

    result = assess_product_expiry(
        {"expiry_date": "NOV-2026"},
        today=TODAY
    )

    assert result["is_expired"] is True

    assert result["warnings"][0]["severity"] == "critical"


# =========================================
# PRIMARY EVIDENCE TESTS
# =========================================

def test_complete_primary_evidence(matching_comparison):

    result = assess_primary_evidence(
        matching_comparison
    )

    assert result["sufficient"] is True

    assert result["matched_count"] == 5


@pytest.mark.parametrize(
    "field",
    ["registration_number", "product_identity"]
)
def test_required_primary_evidence(
    matching_comparison,
    field
):

    for item in matching_comparison["primary_comparisons"]:

        if item["field"] == field:

            item["status"] = NOT_DETECTED

    result = assess_primary_evidence(
        matching_comparison
    )

    assert result["sufficient"] is False


def test_four_matching_primary_fields(
    matching_comparison
):

    matching_comparison["primary_comparisons"][-1][
        "status"
    ] = NOT_COMPARABLE

    result = assess_primary_evidence(
        matching_comparison
    )

    assert result["sufficient"] is True

    assert result["matched_count"] == 4


def test_unmatched_comparable_primary_field(
    matching_comparison
):

    matching_comparison["primary_comparisons"][-1][
        "status"
    ] = NOT_DETECTED

    result = assess_primary_evidence(
        matching_comparison
    )

    assert result["sufficient"] is False


def test_primary_evidence_mismatch(
    matching_comparison
):

    matching_comparison["primary_comparisons"][-1][
        "status"
    ] = MISMATCH

    result = assess_primary_evidence(
        matching_comparison
    )

    assert result["status"] == "Contradictory"

    assert result["sufficient"] is False


def test_empty_primary_evidence():

    result = assess_primary_evidence({})

    assert result["sufficient"] is False


def test_primary_evidence_without_record(
    matching_comparison
):

    matching_comparison["record_found"] = False

    result = assess_primary_evidence(
        matching_comparison
    )

    assert result["sufficient"] is False


# =========================================
# SUPPORTING EVIDENCE TESTS
# =========================================

def test_supporting_matches(matching_comparison):

    result = assess_supporting_evidence(
        matching_comparison
    )

    assert result["matched_count"] == 2

    assert result["has_supporting_matches"] is True


def test_supporting_mismatch(matching_comparison):

    matching_comparison["supporting_comparisons"][0][
        "status"
    ] = MISMATCH

    result = assess_supporting_evidence(
        matching_comparison
    )

    assert result["has_supporting_mismatches"] is True


def test_empty_supporting_evidence():

    result = assess_supporting_evidence({})

    assert result["matched_count"] == 0


# =========================================
# CONFLICT ASSESSMENT TESTS
# =========================================

@pytest.mark.parametrize(
    "field, registration_conflict, packaging_conflict",
    [
        ("registration_number", True, False),
        ("batch_number", False, True),
        ("manufacturing_date", False, True),
        ("expiry_date", False, True)
    ]
)
def test_conflict_classification(
    field,
    registration_conflict,
    packaging_conflict
):

    result = assess_conflicts([
        {"field": field, "reason": "Conflicting values"}
    ])

    assert result["has_conflicts"] is True

    assert (
        result["has_registration_conflicts"]
        is registration_conflict
    )

    assert (
        result["has_packaging_conflicts"]
        is packaging_conflict
    )


def test_no_conflicts():

    result = assess_conflicts([])

    assert result["has_conflicts"] is False


# =========================================
# FINAL VERDICT TESTS
# =========================================

def test_verified_decision(
    active_record,
    matching_comparison
):

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        product_details={"expiry_date": "JUN-2027"},
        ocr_text="CHEMAL A4-100811",
        today=TODAY
    )

    assert result["verdict"] == "Verified"

    assert result["decision_code"] == (
        "sufficient_matching_evidence"
    )

    assert result["recommended_actions"]


def test_flagged_identifier_overrides_conflicts():

    result = determine_verdict(
        extracted_numbers=["04-6433", "A4-100811"],
        conflicts=[
            {"field": "registration_number"}
        ],
        today=TODAY
    )

    assert result["verdict"] == "Mismatch"

    assert result["decision_code"] == "flagged_identifier"


def test_flagged_identifier_overrides_network_failure():

    result = determine_verdict(
        manual_number="04-6433",
        record={"error": "Connection failed"},
        today=TODAY
    )

    assert result["verdict"] == "Mismatch"


def test_conflicting_evidence_decision(
    active_record,
    matching_comparison
):

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        conflicts=[
            {"field": "batch_number"}
        ],
        today=TODAY
    )

    assert result["verdict"] == "Unverifiable"

    assert result["decision_code"] == "conflicting_evidence"


def test_not_found_decision():

    result = determine_verdict(
        record={
            "nrn": "A4-100811",
            "found": False
        },
        today=TODAY
    )

    assert result["verdict"] == "Not found"


def test_unavailable_registration_decision():

    result = determine_verdict(
        record={"error": "Connection failed"},
        today=TODAY
    )

    assert result["verdict"] == "Unverifiable"

    assert result["decision_code"] == (
        "registration_unavailable"
    )


def test_primary_mismatch_decision(
    active_record,
    matching_comparison
):

    matching_comparison["primary_comparisons"][0][
        "status"
    ] = MISMATCH

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        today=TODAY
    )

    assert result["verdict"] == "Mismatch"


@pytest.mark.parametrize(
    "status",
    ["Suspended", "Expired", "Ongoing renewal", "Unknown"]
)
def test_non_active_registration_decision(
    active_record,
    matching_comparison,
    status
):

    active_record["status"] = status

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        today=TODAY
    )

    assert result["verdict"] == "Unverifiable"


def test_supporting_mismatch_decision(
    active_record,
    matching_comparison
):

    matching_comparison["supporting_comparisons"][0][
        "status"
    ] = MISMATCH

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        today=TODAY
    )

    assert result["verdict"] == "Unverifiable"

    assert result["decision_code"] == (
        "supporting_evidence_mismatch"
    )


def test_insufficient_evidence_decision(active_record):

    result = determine_verdict(
        record=active_record,
        comparison={},
        today=TODAY
    )

    assert result["verdict"] == "Unverifiable"

    assert result["decision_code"] == "insufficient_evidence"


def test_manual_only_decision(active_record):

    result = determine_verdict(
        record=active_record,
        manual_number="A4-100811",
        today=TODAY
    )

    assert result["verdict"] == "Unverifiable"

    assert result["compared"] is False


def test_expired_product_independent_warning(
    active_record,
    matching_comparison
):

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        product_details={"expiry_date": "NOV-2026"},
        today=TODAY
    )

    assert result["expiry_assessment"]["is_expired"] is True

    assert any(
        warning["code"] == "product_expired"
        for warning in result["warnings"]
    )

    assert "Do not use the expired product." in (
        result["recommended_actions"]
    )


def test_legacy_scores_preserved(
    active_record,
    matching_comparison
):

    result = determine_verdict(
        record=active_record,
        comparison=matching_comparison,
        legacy_result={
            "name_score": 95,
            "maker_score": 80
        },
        today=TODAY
    )

    assert result["name_score"] == 95

    assert result["maker_score"] == 80


def test_complete_decision_structure():

    result = determine_verdict(today=TODAY)

    assert {
        "verdict",
        "reason",
        "decision_code",
        "compared",
        "name_score",
        "maker_score",
        "registration_assessment",
        "expiry_assessment",
        "evidence_assessment",
        "warnings",
        "recommended_actions"
    }.issubset(result)