from checker.comparison import (
    compare_registration_number,
    compare_product_identity,
    compare_active_ingredients,
    compare_strengths,
    normalize_strength,
    normalize_concentration,
    normalize_strength_candidate,
    compare_dosage_forms,
    compare_routes,
    compare_pack_sizes,
    compare_companies,
    build_informational_fields,
    compare_product_details,
    summarize_comparisons,
    MATCHED,
    MISMATCH,
    NOT_DETECTED,
    NOT_COMPARABLE,
    PRIMARY,
    SUPPORTING,
    INFORMATIONAL
)

from checker.product_details import extract_product_details


# =========================================
# DOSAGE FORM COMPARISON TESTS
# =========================================

def test_matching_dosage_form():

    result = compare_dosage_forms(
        {"dosage_forms": ["Tablet"]},
        {"found": True, "dosage_form": "Tablet"}
    )

    assert result["status"] == MATCHED


def test_plural_dosage_form():

    result = compare_dosage_forms(
        {"dosage_forms": ["Capsule"]},
        {"found": True, "dosage_form": "Capsules"}
    )

    assert result["status"] == MATCHED


def test_oral_suspension():

    result = compare_dosage_forms(
        {"dosage_forms": ["Suspension"]},
        {"found": True, "dosage_form": "Oral Suspension"}
    )

    assert result["status"] == MATCHED


def test_different_dosage_form():

    result = compare_dosage_forms(
        {"dosage_forms": ["Syrup"]},
        {"found": True, "dosage_form": "Tablet"}
    )

    assert result["status"] == NOT_DETECTED


def test_multiple_detected_forms():

    result = compare_dosage_forms(
        {"dosage_forms": ["Solution", "Injection"]},
        {"found": True, "dosage_form": "Injection"}
    )

    assert result["status"] == MATCHED


def test_missing_detected_form():

    result = compare_dosage_forms(
        {"dosage_forms": []},
        {"found": True, "dosage_form": "Tablet"}
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_form():

    result = compare_dosage_forms(
        {"dosage_forms": ["Tablet"]},
        {"found": True, "dosage_form": None}
    )

    assert result["status"] == NOT_COMPARABLE


def test_unsupported_official_form():

    result = compare_dosage_forms(
        {"dosage_forms": ["Tablet"]},
        {"found": True, "dosage_form": "Unknown"}
    )

    assert result["status"] == NOT_COMPARABLE


def test_dosage_form_without_record():

    result = compare_dosage_forms(
        {"dosage_forms": ["Tablet"]},
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_dosage_form_coverage():

    result = compare_dosage_forms(
        {"dosage_forms": ["Tablet"]},
        {"found": True, "dosage_form": "Tablet"}
    )

    assert result["coverage"] == {
        "expected": 1,
        "matched": 1,
        "undetected": 0
    }

# =========================================
# ADMINISTRATION ROUTE COMPARISON TESTS
# =========================================

def test_matching_oral_route():

    result = compare_routes(
        {"routes": ["Oral"]},
        {"found": True, "route": "Oral"}
    )

    assert result["status"] == MATCHED


def test_matching_intravenous_route():

    result = compare_routes(
        {"routes": ["Intravenous"]},
        {"found": True, "route": "Intravenous"}
    )

    assert result["status"] == MATCHED


def test_matching_topical_route():

    result = compare_routes(
        {"routes": ["Topical"]},
        {"found": True, "route": "Topical"}
    )

    assert result["status"] == MATCHED


def test_different_administration_route():

    result = compare_routes(
        {"routes": ["Oral"]},
        {"found": True, "route": "Intramuscular"}
    )

    assert result["status"] == NOT_DETECTED


def test_multiple_detected_routes():

    result = compare_routes(
        {"routes": ["Oral", "Topical"]},
        {"found": True, "route": "Oral"}
    )

    assert result["status"] == MATCHED


def test_missing_detected_route():

    result = compare_routes(
        {"routes": []},
        {"found": True, "route": "Oral"}
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_route():

    result = compare_routes(
        {"routes": ["Oral"]},
        {"found": True, "route": None}
    )

    assert result["status"] == NOT_COMPARABLE


def test_unsupported_official_route():

    result = compare_routes(
        {"routes": ["Oral"]},
        {"found": True, "route": "Unknown"}
    )

    assert result["status"] == NOT_COMPARABLE


def test_route_without_record():

    result = compare_routes(
        {"routes": ["Oral"]},
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_route_coverage():

    result = compare_routes(
        {"routes": ["Oral"]},
        {"found": True, "route": "Oral"}
    )

    assert result["coverage"] == {
        "expected": 1,
        "matched": 1,
        "undetected": 0
    }

# =========================================
# PACK SIZE COMPARISON TESTS
# =========================================

def test_matching_multipack():

    result = compare_pack_sizes(
        {"pack_sizes": ["1 x 6 tablets"]},
        {"found": True, "pack_size": "1 x 6's"}
    )

    assert result["status"] == MATCHED


def test_official_packaging_description():

    result = compare_pack_sizes(
        {"pack_sizes": ["1 x 6 tablets"]},
        {
            "found": True,
            "pack_size": "1 x 6's (in Alu/PVC blister)"
        }
    )

    assert result["status"] == MATCHED


def test_equivalent_pack_volume():

    result = compare_pack_sizes(
        {"pack_sizes": ["500 ml"]},
        {"found": True, "pack_size": "0.5 L"}
    )

    assert result["status"] == MATCHED


def test_equivalent_pack_weight():

    result = compare_pack_sizes(
        {"pack_sizes": ["1000 g"]},
        {"found": True, "pack_size": "1 kg"}
    )

    assert result["status"] == MATCHED


def test_different_pack_configuration():

    result = compare_pack_sizes(
        {"pack_sizes": ["2 x 10 tablets"]},
        {"found": True, "pack_size": "1 x 20 tablets"}
    )

    assert result["status"] == NOT_DETECTED


def test_alternative_official_pack_sizes():

    result = compare_pack_sizes(
        {"pack_sizes": ["500 ml"]},
        {"found": True, "pack_size": "250 ml; 500 ml"}
    )

    assert result["status"] == MATCHED

    assert result["coverage"] == {
        "expected": 2,
        "matched": 1,
        "undetected": 1,
        "unsupported": 0
    }


def test_different_pack_volume():

    result = compare_pack_sizes(
        {"pack_sizes": ["250 ml"]},
        {"found": True, "pack_size": "500 ml"}
    )

    assert result["status"] == NOT_DETECTED


def test_missing_detected_pack_size():

    result = compare_pack_sizes(
        {"pack_sizes": []},
        {"found": True, "pack_size": "500 ml"}
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_pack_size():

    result = compare_pack_sizes(
        {"pack_sizes": ["500 ml"]},
        {"found": True, "pack_size": None}
    )

    assert result["status"] == NOT_COMPARABLE


def test_unsupported_official_pack_size():

    result = compare_pack_sizes(
        {"pack_sizes": ["500 ml"]},
        {"found": True, "pack_size": "Unknown"}
    )

    assert result["status"] == NOT_COMPARABLE


def test_pack_size_without_record():

    result = compare_pack_sizes(
        {"pack_sizes": ["500 ml"]},
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_pack_size_coverage():

    result = compare_pack_sizes(
        {"pack_sizes": ["1 x 6 tablets"]},
        {"found": True, "pack_size": "1 x 6's"}
    )

    assert result["coverage"] == {
        "expected": 1,
        "matched": 1,
        "undetected": 0,
        "unsupported": 0
    }

# =========================================
# COMPANY INFORMATION COMPARISON TESTS
# =========================================

def test_matching_company_name():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["Example Pharma Ltd"]
            }
        },
        {
            "found": True,
            "applicant": "Example Pharma Ltd"
        }
    )

    assert result["status"] == MATCHED


def test_normalized_company_name():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["EXAMPLE PHARMA LTD."]
            }
        },
        {
            "found": True,
            "applicant": "Example Pharma Ltd"
        }
    )

    assert result["status"] == MATCHED


def test_different_manufacturer_and_applicant():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": [
                    "Relax Biotech Pvt Ltd"
                ]
            }
        },
        {
            "found": True,
            "applicant": (
                "Mikchema Pharmaceuticals & Resources Ltd"
            )
        }
    )

    assert result["status"] == NOT_COMPARABLE


def test_matching_manufactured_for_company():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["Example Manufacturer"],
                "manufactured_for": ["Example Applicant Ltd"]
            }
        },
        {
            "found": True,
            "applicant": "Example Applicant Ltd"
        }
    )

    assert result["status"] == MATCHED

    assert result["matched_companies"] == [
        {
            "role": "manufactured_for",
            "company": "Example Applicant Ltd"
        }
    ]


def test_different_distributor():

    result = compare_companies(
        {
            "companies": {
                "distributor": ["Example Distributor Ltd"]
            }
        },
        {
            "found": True,
            "applicant": "Example Applicant Ltd"
        }
    )

    assert result["status"] == NOT_COMPARABLE


def test_missing_detected_companies():

    result = compare_companies(
        {"companies": {}},
        {
            "found": True,
            "applicant": "Example Pharma Ltd"
        }
    )

    assert result["status"] == NOT_DETECTED


def test_empty_company_roles():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": [],
                "distributor": [],
                "importer": []
            }
        },
        {
            "found": True,
            "applicant": "Example Pharma Ltd"
        }
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_applicant():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["Example Pharma Ltd"]
            }
        },
        {
            "found": True,
            "applicant": None
        }
    )

    assert result["status"] == NOT_COMPARABLE


def test_company_without_record():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["Example Pharma Ltd"]
            }
        },
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_manufacturer_id_preserved():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["Relax Biotech Pvt Ltd"]
            }
        },
        {
            "found": True,
            "applicant": "Example Applicant Ltd",
            "manufacturer_id": "57"
        }
    )

    assert result["manufacturer_id"] == "57"

    assert result["manufacturer_verified"] is False


def test_company_match_does_not_verify_manufacturer():

    result = compare_companies(
        {
            "companies": {
                "manufacturer": ["Example Pharma Ltd"]
            }
        },
        {
            "found": True,
            "applicant": "Example Pharma Ltd"
        }
    )

    assert result["status"] == MATCHED

    assert result["manufacturer_verified"] is False


def test_company_roles_preserved_in_comparison():

    companies = {
        "manufacturer": ["Example Manufacturer"],
        "distributor": ["Example Distributor"],
        "importer": ["Example Importer"]
    }

    result = compare_companies(
        {"companies": companies},
        {
            "found": True,
            "applicant": "Example Importer"
        }
    )

    assert result["detected"] == companies

    assert result["matched_companies"] == [
        {
            "role": "importer",
            "company": "Example Importer"
        }
    ]

# =========================================
# INFORMATIONAL FIELD TESTS
# =========================================

def test_informational_field_count():

    results = build_informational_fields({}, {})

    assert len(results) == 10


def test_informational_field_importance():

    results = build_informational_fields({}, {})

    assert all(
        result["importance"] == INFORMATIONAL
        for result in results
    )


def test_batch_number_information():

    results = build_informational_fields(
        {"batch_number": "413621"},
        {}
    )

    fields = {
        result["field"]: result
        for result in results
    }

    assert fields["batch_number"]["detected"] == "413621"

    assert fields["batch_number"]["official"] is None

    assert fields["batch_number"]["status"] == NOT_COMPARABLE


def test_manufacturing_date_information():

    results = build_informational_fields(
        {"manufacturing_date": "JUL-2024"},
        {}
    )

    fields = {
        result["field"]: result
        for result in results
    }

    assert (
        fields["manufacturing_date"]["detected"]
        == "JUL-2024"
    )


def test_separate_expiry_dates():

    results = build_informational_fields(
        {"expiry_date": "JUN-2027"},
        {
            "found": True,
            "expiry": "2029-05-01"
        }
    )

    fields = {
        result["field"]: result
        for result in results
    }

    assert (
        fields["expiry_date"]["detected"]
        == "JUN-2027"
    )

    assert fields["expiry_date"]["official"] is None

    assert (
        fields["registration_expiry"]["official"]
        == "2029-05-01"
    )

    assert fields["registration_expiry"]["detected"] is None


def test_registration_status_information():

    results = build_informational_fields(
        {},
        {
            "found": True,
            "status": "Active"
        }
    )

    fields = {
        result["field"]: result
        for result in results
    }

    assert (
        fields["registration_status"]["official"]
        == "Active"
    )


def test_official_reference_information():

    results = build_informational_fields(
        {},
        {
            "found": True,
            "approval_date": "2024-04-30",
            "category": "Drugs",
            "composition": "Artemether 80 mg",
            "manufacturer_id": "57",
            "smpc_url": "https://example.com/product.pdf"
        }
    )

    fields = {
        result["field"]: result
        for result in results
    }

    assert fields["approval_date"]["official"] == "2024-04-30"

    assert fields["category"]["official"] == "Drugs"

    assert (
        fields["composition"]["official"]
        == "Artemether 80 mg"
    )

    assert fields["manufacturer_id"]["official"] == "57"

    assert (
        fields["smpc_url"]["official"]
        == "https://example.com/product.pdf"
    )


def test_missing_packaging_information():

    results = build_informational_fields({}, {})

    fields = {
        result["field"]: result
        for result in results
    }

    for field in [
        "batch_number",
        "manufacturing_date",
        "expiry_date"
    ]:

        assert fields[field]["status"] == NOT_DETECTED

        assert fields[field]["detected"] is None


def test_missing_official_information():

    results = build_informational_fields(
        {},
        {"found": True}
    )

    official_fields = results[3:]

    assert all(
        result["official"] is None
        for result in official_fields
    )

    assert all(
        result["status"] == NOT_COMPARABLE
        for result in official_fields
    )


def test_unavailable_registration_record():

    results = build_informational_fields(
        {},
        {
            "found": False,
            "status": "Active",
            "expiry": "2029-05-01"
        }
    )

    fields = {
        result["field"]: result
        for result in results
    }

    assert fields["registration_status"]["official"] is None

    assert fields["registration_expiry"]["official"] is None


def test_informational_fields_not_counted_as_matches():

    results = build_informational_fields(
        {
            "batch_number": "413621",
            "manufacturing_date": "JUL-2024",
            "expiry_date": "JUN-2027"
        },
        {
            "found": True,
            "status": "Active",
            "expiry": "2029-05-01"
        }
    )

    assert all(
        result["status"] != MATCHED
        for result in results
    )


def test_informational_field_identifiers_unique():

    results = build_informational_fields({}, {})

    field_names = [
        result["field"]
        for result in results
    ]

    assert len(field_names) == len(set(field_names))

# =========================================
# UNIFIED COMPARISON ENGINE TESTS
# =========================================

def test_unified_comparison_structure():

    result = compare_product_details({}, {})

    assert len(result["primary_comparisons"]) == 5

    assert len(result["supporting_comparisons"]) == 3

    assert len(result["informational_fields"]) == 10

    assert len(result["comparisons"]) == 8

    assert len(result["all_fields"]) == 18

    assert len(result["fields"]) == 18


def test_unified_field_identifiers():

    result = compare_product_details({}, {})

    expected_fields = {
        "registration_number",
        "product_identity",
        "active_ingredients",
        "strength",
        "dosage_form",
        "route",
        "pack_size",
        "company",
        "batch_number",
        "manufacturing_date",
        "expiry_date",
        "registration_status",
        "registration_expiry",
        "approval_date",
        "category",
        "composition",
        "manufacturer_id",
        "smpc_url"
    }

    assert set(result["fields"]) == expected_fields


def test_unified_comparison_importance():

    result = compare_product_details({}, {})

    assert all(
        field["importance"] == PRIMARY
        for field in result["primary_comparisons"]
    )

    assert all(
        field["importance"] == SUPPORTING
        for field in result["supporting_comparisons"]
    )

    assert all(
        field["importance"] == INFORMATIONAL
        for field in result["informational_fields"]
    )


def test_unified_without_record():

    result = compare_product_details({}, {})

    assert result["record_found"] is False

    assert result["summary"]["overall"]["total"] == 8

    assert result["summary"]["overall"]["matched"] == 0

    assert result["summary"]["overall"]["not_comparable"] == 8

    assert result["summary"]["overall"]["coverage"] is None


def test_unified_matching_registration_number():

    result = compare_product_details(
        {},
        {
            "found": True,
            "nrn": "A4-100811"
        },
        extracted_numbers=["A4-100811"]
    )

    assert result["record_found"] is True

    assert (
        result["fields"]["registration_number"]["status"]
        == MATCHED
    )


def test_unified_manual_registration_number():

    result = compare_product_details(
        {},
        {
            "found": True,
            "nrn": "A4-100811"
        },
        manual_number="A4-100811"
    )

    assert (
        result["fields"]["registration_number"]["status"]
        == NOT_DETECTED
    )


def test_unified_summary_categories():

    result = compare_product_details({}, {})

    summary = result["summary"]

    assert set(summary) == {
        "overall",
        "primary",
        "supporting"
    }

    assert summary["overall"]["total"] == 8

    assert summary["primary"]["total"] == 5

    assert summary["supporting"]["total"] == 3


def test_unified_field_lookup():

    result = compare_product_details(
        {
            "dosage_forms": ["Tablet"],
            "routes": ["Oral"],
            "pack_sizes": ["1 x 6 tablets"]
        },
        {
            "found": True,
            "dosage_form": "Tablet",
            "route": "Oral",
            "pack_size": "1 x 6's"
        }
    )

    assert result["fields"]["dosage_form"]["status"] == MATCHED

    assert result["fields"]["route"]["status"] == MATCHED

    assert result["fields"]["pack_size"]["status"] == MATCHED

# =========================================
# COMPARISON SUMMARY TESTS
# =========================================

def make_test_comparison(
    field,
    status,
    importance=PRIMARY
):

    return {
        "field": field,
        "status": status,
        "importance": importance
    }


def test_empty_comparison_summary():

    summary = summarize_comparisons([])

    assert summary["total"] == 0

    assert summary["comparable"] == 0

    assert summary["resolved"] == 0

    assert summary["coverage"] is None


def test_all_fields_matched():

    comparisons = [
        make_test_comparison("strength", MATCHED),
        make_test_comparison("dosage_form", MATCHED)
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["total"] == 2

    assert summary["matched"] == 2

    assert summary["resolved"] == 2

    assert summary["coverage"] == 100.0


def test_mixed_comparison_statuses():

    comparisons = [
        make_test_comparison(
            "registration_number", MATCHED
        ),
        make_test_comparison(
            "strength", MISMATCH
        ),
        make_test_comparison(
            "dosage_form", NOT_DETECTED
        ),
        make_test_comparison(
            "company", NOT_COMPARABLE
        )
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["total"] == 4

    assert summary["matched"] == 1

    assert summary["mismatched"] == 1

    assert summary["not_detected"] == 1

    assert summary["not_comparable"] == 1

    assert summary["comparable"] == 3

    assert summary["resolved"] == 2

    assert summary["coverage"] == 66.67


def test_mismatch_counts_as_resolved():

    comparisons = [
        make_test_comparison("strength", MISMATCH)
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["matched"] == 0

    assert summary["mismatched"] == 1

    assert summary["resolved"] == 1

    assert summary["coverage"] == 100.0


def test_not_detected_coverage():

    comparisons = [
        make_test_comparison("strength", NOT_DETECTED),
        make_test_comparison("dosage_form", NOT_DETECTED)
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["comparable"] == 2

    assert summary["resolved"] == 0

    assert summary["coverage"] == 0.0


def test_not_comparable_coverage():

    comparisons = [
        make_test_comparison("company", NOT_COMPARABLE)
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["comparable"] == 0

    assert summary["coverage"] is None


def test_summary_excludes_informational_fields():

    comparisons = [
        make_test_comparison(
            "strength",
            MATCHED
        ),
        make_test_comparison(
            "batch_number",
            NOT_COMPARABLE,
            INFORMATIONAL
        ),
        make_test_comparison(
            "expiry_date",
            NOT_DETECTED,
            INFORMATIONAL
        )
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["total"] == 1

    assert summary["matched"] == 1

    assert summary["not_comparable"] == 0

    assert summary["not_detected"] == 0

    assert summary["coverage"] == 100.0


def test_summary_field_identifiers():

    comparisons = [
        make_test_comparison("strength", MATCHED),
        make_test_comparison("route", MISMATCH),
        make_test_comparison("dosage_form", NOT_DETECTED),
        make_test_comparison("company", NOT_COMPARABLE)
    ]

    summary = summarize_comparisons(comparisons)

    assert summary["matched_fields"] == ["strength"]

    assert summary["mismatched_fields"] == ["route"]

    assert summary["not_detected_fields"] == ["dosage_form"]

    assert summary["not_comparable_fields"] == ["company"]

# =========================================
# REGISTRATION NUMBER COMPARISON TESTS
# =========================================

def test_matching_registration_number():

    result = compare_registration_number(
        ["A4-100811"],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["status"] == MATCHED


def test_normalized_registration_number():

    result = compare_registration_number(
        ["a4-100811"],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["status"] == MATCHED


def test_different_registration_number():

    result = compare_registration_number(
        ["A4-100812"],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["status"] == MISMATCH


def test_duplicate_registration_numbers():

    result = compare_registration_number(
        ["A4-100811", "A4-100811"],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["status"] == MATCHED


def test_conflicting_registration_numbers():

    result = compare_registration_number(
        ["A4-100811", "A4-100812"],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["status"] == MISMATCH


def test_missing_detected_registration_number():

    result = compare_registration_number(
        [],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["status"] == NOT_DETECTED


def test_manual_number_without_packaging_evidence():

    result = compare_registration_number(
        [],
        {"found": True, "nrn": "A4-100811"},
        manual_number="A4-100811"
    )

    assert result["status"] == NOT_DETECTED


def test_manual_and_detected_number_match():

    result = compare_registration_number(
        ["A4-100811"],
        {"found": True, "nrn": "A4-100811"},
        manual_number="A4-100811"
    )

    assert result["status"] == MATCHED


def test_manual_and_detected_number_conflict():

    result = compare_registration_number(
        ["A4-100812"],
        {"found": True, "nrn": "A4-100811"},
        manual_number="A4-100811"
    )

    assert result["status"] == MISMATCH


def test_missing_official_registration_number():

    result = compare_registration_number(
        ["A4-100811"],
        {"found": True, "nrn": None}
    )

    assert result["status"] == NOT_COMPARABLE


def test_registration_number_without_record():

    result = compare_registration_number(
        ["A4-100811"],
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_registration_number_importance():

    result = compare_registration_number(
        ["A4-100811"],
        {"found": True, "nrn": "A4-100811"}
    )

    assert result["importance"] == PRIMARY

# =========================================
# PRODUCT IDENTITY COMPARISON TESTS
# =========================================

def test_matching_product_identity():

    record = {
        "found": True,
        "name": "Chemal Artemether and Lumefantrine Tablets"
    }

    details = extract_product_details(
        "CHEMAL Artemether and Lumefantrine Tablets",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["status"] == MATCHED


def test_case_insensitive_product_identity():

    record = {
        "found": True,
        "name": "Chemal Tablets"
    }

    details = extract_product_details(
        "CHEMAL TABLETS",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["status"] == MATCHED


def test_product_identity_with_punctuation():

    record = {
        "found": True,
        "name": "Chemal Tablets"
    }

    details = extract_product_details(
        "CHEMAL: Tablets 80 mg",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["status"] == MATCHED


def test_different_product_identity():

    record = {
        "found": True,
        "name": "Chemal Tablets"
    }

    details = extract_product_details(
        "Example Pharma Tablets",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["status"] == NOT_DETECTED


def test_partial_brand_word_not_matched():

    record = {
        "found": True,
        "name": "Chemal Tablets"
    }

    details = extract_product_details(
        "CHEMALPLUS Tablets",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["status"] == NOT_DETECTED


def test_missing_product_identity_evidence():

    result = compare_product_identity(
        {},
        {
            "found": True,
            "name": "Chemal Tablets"
        }
    )

    assert result["status"] == NOT_DETECTED


def test_empty_product_identity_text():

    record = {
        "found": True,
        "name": "Chemal Tablets"
    }

    details = extract_product_details(
        "",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_product_name():

    result = compare_product_identity(
        {},
        {
            "found": True,
            "name": None
        }
    )

    assert result["status"] == NOT_COMPARABLE


def test_product_identity_without_record():

    result = compare_product_identity(
        {},
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_product_identity_importance():

    record = {
        "found": True,
        "name": "Chemal Tablets"
    }

    details = extract_product_details(
        "CHEMAL TABLETS",
        record=record
    )

    result = compare_product_identity(
        details,
        record
    )

    assert result["importance"] == PRIMARY

# =========================================
# ACTIVE INGREDIENT COMPARISON TESTS
# =========================================

def test_matching_single_ingredient():

    record = {
        "found": True,
        "ingredients": "Paracetamol"
    }

    details = extract_product_details(
        "PARACETAMOL 500 mg Tablets",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == MATCHED


def test_matching_multiple_ingredients():

    record = {
        "found": True,
        "ingredients": "Artemether; Lumefantrine"
    }

    details = extract_product_details(
        "Artemether 80 mg and Lumefantrine 480 mg",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == MATCHED


def test_partial_ingredient_match():

    record = {
        "found": True,
        "ingredients": "Artemether; Lumefantrine"
    }

    details = extract_product_details(
        "Artemether 80 mg",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == NOT_DETECTED

    assert result["coverage"] == {
        "expected": 2,
        "detected": 1,
        "undetected": 1
    }


def test_different_active_ingredients():

    record = {
        "found": True,
        "ingredients": "Paracetamol"
    }

    details = extract_product_details(
        "Ibuprofen 200 mg",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == NOT_DETECTED


def test_case_insensitive_ingredient_match():

    record = {
        "found": True,
        "ingredients": "Paracetamol"
    }

    details = extract_product_details(
        "PARACETAMOL",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == MATCHED


def test_partial_ingredient_word_not_matched():

    record = {
        "found": True,
        "ingredients": "Paracetamol"
    }

    details = extract_product_details(
        "PARACETAMOLPLUS",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == NOT_DETECTED


def test_duplicate_official_ingredients():

    record = {
        "found": True,
        "ingredients": "Paracetamol; Paracetamol"
    }

    details = extract_product_details(
        "Paracetamol 500 mg",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["status"] == MATCHED

    assert result["coverage"]["expected"] == 1


def test_missing_detected_ingredients():

    result = compare_active_ingredients(
        {},
        {
            "found": True,
            "ingredients": "Paracetamol"
        }
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_ingredients_comparison():

    result = compare_active_ingredients(
        {},
        {
            "found": True,
            "ingredients": None
        }
    )

    assert result["status"] == NOT_COMPARABLE


def test_ingredient_comparison_without_record():

    result = compare_active_ingredients(
        {},
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_complete_ingredient_coverage():

    record = {
        "found": True,
        "ingredients": "Artemether; Lumefantrine"
    }

    details = extract_product_details(
        "Artemether 80 mg Lumefantrine 480 mg",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["coverage"] == {
        "expected": 2,
        "detected": 2,
        "undetected": 0
    }


def test_active_ingredient_importance():

    record = {
        "found": True,
        "ingredients": "Paracetamol"
    }

    details = extract_product_details(
        "Paracetamol 500 mg",
        record=record
    )

    result = compare_active_ingredients(
        details,
        record
    )

    assert result["importance"] == PRIMARY

# =========================================
# STRENGTH COMPARISON TESTS
# =========================================

def test_matching_product_strength():

    result = compare_strengths(
        {"strengths": ["500 mg"]},
        {"found": True, "strength": "500 mg"}
    )

    assert result["status"] == MATCHED


def test_equivalent_mass_strength():

    result = compare_strengths(
        {"strengths": ["0.5 g"]},
        {"found": True, "strength": "500 mg"}
    )

    assert result["status"] == MATCHED


def test_equivalent_microgram_strength():

    result = compare_strengths(
        {"strengths": ["1000 mcg"]},
        {"found": True, "strength": "1 mg"}
    )

    assert result["status"] == MATCHED


def test_matching_combination_strengths():

    result = compare_strengths(
        {"strengths": ["80 mg", "480 mg"]},
        {
            "found": True,
            "strength": "80 mg; 480 mg"
        }
    )

    assert result["status"] == MATCHED

    assert result["coverage"]["matched"] == 2


def test_partial_combination_strengths():

    result = compare_strengths(
        {"strengths": ["80 mg"]},
        {
            "found": True,
            "strength": "80 mg; 480 mg"
        }
    )

    assert result["status"] == NOT_DETECTED

    assert result["coverage"]["matched"] == 1

    assert result["coverage"]["undetected"] == 1


def test_different_product_strength():

    result = compare_strengths(
        {"strengths": ["250 mg"]},
        {"found": True, "strength": "500 mg"}
    )

    assert result["status"] == NOT_DETECTED


def test_matching_concentration():

    result = compare_strengths(
        {"strengths": ["125 mg/5 ml"]},
        {"found": True, "strength": "125 mg/5 ml"}
    )

    assert result["status"] == MATCHED


def test_equivalent_concentration():

    result = compare_strengths(
        {"strengths": ["250 mg/10 ml"]},
        {"found": True, "strength": "125 mg/5 ml"}
    )

    assert result["status"] == MATCHED


def test_different_concentrations():

    result = compare_strengths(
        {"strengths": ["125 mg/10 ml"]},
        {"found": True, "strength": "125 mg/5 ml"}
    )

    assert result["status"] == NOT_DETECTED


def test_equivalent_mass_concentration():

    result = compare_strengths(
        {"strengths": ["10 mg/g"]},
        {"found": True, "strength": "10 mg/g"}
    )

    assert result["status"] == MATCHED


def test_equivalent_iu_concentration():

    result = compare_strengths(
        {"strengths": ["1000 IU/2 ml"]},
        {"found": True, "strength": "500 IU/ml"}
    )

    assert result["status"] == MATCHED


def test_incompatible_strength_dimensions():

    result = compare_strengths(
        {"strengths": ["500 ml"]},
        {"found": True, "strength": "500 mg"}
    )

    assert result["status"] == NOT_DETECTED


def test_missing_detected_strengths():

    result = compare_strengths(
        {"strengths": []},
        {"found": True, "strength": "500 mg"}
    )

    assert result["status"] == NOT_DETECTED


def test_missing_official_strength():

    result = compare_strengths(
        {"strengths": ["500 mg"]},
        {"found": True, "strength": None}
    )

    assert result["status"] == NOT_COMPARABLE


def test_unsupported_official_strength():

    result = compare_strengths(
        {"strengths": ["500 mg"]},
        {"found": True, "strength": "Unknown"}
    )

    assert result["status"] == NOT_COMPARABLE


def test_ambiguous_combination_strength():

    result = compare_strengths(
        {"strengths": ["80 mg", "480 mg"]},
        {
            "found": True,
            "strength": "80 mg/480 mg"
        }
    )

    assert result["status"] == NOT_COMPARABLE


def test_strength_comparison_without_record():

    result = compare_strengths(
        {"strengths": ["500 mg"]},
        {"found": False}
    )

    assert result["status"] == NOT_COMPARABLE


def test_strength_comparison_importance():

    result = compare_strengths(
        {"strengths": ["500 mg"]},
        {"found": True, "strength": "500 mg"}
    )

    assert result["importance"] == PRIMARY

# =========================================
# STRENGTH NORMALIZATION TESTS
# =========================================

def test_normalize_equivalent_mass_units():

    assert (
        normalize_strength("1 g")
        == normalize_strength("1000 mg")
    )


def test_normalize_equivalent_volume_units():

    assert (
        normalize_strength("1 L")
        == normalize_strength("1000 ml")
    )


def test_normalize_microgram_units():

    assert (
        normalize_strength("1000 mcg")
        == normalize_strength("1 mg")
    )


def test_normalize_invalid_strength():

    assert normalize_strength("Unknown") is None


def test_normalize_zero_strength():

    assert normalize_strength("0 mg") is None


def test_normalize_equivalent_concentrations():

    assert (
        normalize_concentration("125 mg/5 ml")
        == normalize_concentration("25 mg/ml")
    )


def test_normalize_concentration_per_notation():

    assert (
        normalize_concentration("125 mg per 5 ml")
        == normalize_concentration("125 mg/5 ml")
    )


def test_normalize_ambiguous_mass_ratio():

    assert (
        normalize_strength_candidate("80 mg/480 mg")
        is None
    )


def test_normalize_invalid_concentration():

    assert (
        normalize_concentration("125 mg/0 ml")
        is None
    )


def test_normalize_percentage_strength():

    assert (
        normalize_strength("5%")
        == normalize_strength("5 %")
    )