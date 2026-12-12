from checker.product_details import (
    extract_ocr_fields,
    extract_strengths,
    extract_dosage_forms,
    extract_routes,
    extract_pack_sizes,
    extract_companies,
    extract_brand_evidence,
    extract_ingredient_evidence,
    extract_product_details
)


# =========================================
# SAMPLE PRODUCT DATA
# =========================================

SAMPLE_TEXT = """
CHEMAL
Artemether 80mg and Lumefantrine 480mg
Tablets
1 x 6 tablets
For oral use
NAFDAC Reg No: A4-100811
Batch No: 413621
MFG: JUL-2024
EXP: JUN-2027
Manufactured by: Relax Biotech Pvt Ltd
Marketed by: Mikchema Pharmaceuticals & Resources Ltd
"""

SAMPLE_RECORD = {
    "nrn": "A4-100811",
    "name": (
        "Chemal Artemether and Lumefantrine "
        "Tablets 80 mg/480 mg"
    ),
    "ingredients": "Artemether; Lumefantrine",
    "strength": "80 mg; 480 mg",
    "dosage_form": "Tablet",
    "route": "Oral"
}


# =========================================
# BASIC PACKAGING INFORMATION
# =========================================

def test_basic_fields():

    fields = extract_ocr_fields(SAMPLE_TEXT)

    assert fields["NAFDAC Registration Number"] == "A4-100811"
    assert fields["Batch Number"] == "413621"
    assert fields["Manufacturing Date"] == "JUL-2024"
    assert fields["Expiry Date"] == "JUN-2027"


def test_reversed_dates():

    text = """
    NAFDAC Reg. No.: A11-100901
    Batch No.:
    5V0106
    Mfg.Date:
    10/25
    09/28
    Exp. Date:
    """

    fields = extract_ocr_fields(text)

    assert fields["Batch Number"] == "5V0106"
    assert fields["Manufacturing Date"] == "OCT-2025"
    assert fields["Expiry Date"] == "SEP-2028"


# =========================================
# STRENGTH EXTRACTION
# =========================================

def test_strengths():

    assert extract_strengths(SAMPLE_TEXT) == [
        "80 mg",
        "480 mg"
    ]


def test_strength_duplicates():

    assert extract_strengths(
        "500mg 500 MG 500 mg"
    ) == ["500 mg"]


def test_missing_strength():

    assert extract_strengths(
        "Medicine packaging"
    ) == []


# =========================================
# DOSAGE FORM EXTRACTION
# =========================================

def test_dosage_form():

    assert extract_dosage_forms(
        SAMPLE_TEXT
    ) == ["Tablet"]


def test_multiple_dosage_forms():

    assert extract_dosage_forms(
        "Solution for Injection"
    ) == ["Injection", "Solution"]


# =========================================
# ROUTE EXTRACTION
# =========================================

def test_route():

    assert extract_routes(SAMPLE_TEXT) == ["Oral"]


# =========================================
# PACK SIZE EXTRACTION
# =========================================

def test_pack_size():

    assert extract_pack_sizes(
        SAMPLE_TEXT
    ) == ["1 x 6 tablets"]


def test_strength_is_not_pack_size():

    assert extract_pack_sizes(
        "Paracetamol 500mg"
    ) == []


# =========================================
# COMPANY EXTRACTION
# =========================================

def test_company_roles():

    companies = extract_companies(SAMPLE_TEXT)

    assert companies["manufacturer"] == [
        "Relax Biotech Pvt Ltd"
    ]

    assert companies["marketer"] == [
        "Mikchema Pharmaceuticals & Resources Ltd"
    ]

    assert companies["distributor"] == []


# =========================================
# BRAND EVIDENCE
# =========================================

def test_brand_detected():

    evidence = extract_brand_evidence(
        SAMPLE_TEXT,
        SAMPLE_RECORD["name"]
    )

    assert evidence["brand_detected"] is True
    assert evidence["detected_brand"] == "chemal"


def test_brand_not_detected():

    evidence = extract_brand_evidence(
        "Paracetamol Tablets 500mg",
        SAMPLE_RECORD["name"]
    )

    assert evidence["brand_detected"] is False
    assert evidence["detected_brand"] is None


def test_missing_official_name():

    evidence = extract_brand_evidence(
        SAMPLE_TEXT,
        None
    )

    assert evidence["brand_detected"] is False
    assert evidence["brand_candidate"] is None


# =========================================
# INGREDIENT EVIDENCE
# =========================================

def test_all_ingredients_detected():

    evidence = extract_ingredient_evidence(
        SAMPLE_TEXT,
        SAMPLE_RECORD["ingredients"]
    )

    assert evidence["all_detected"] is True

    assert evidence["detected_ingredients"] == [
        "Artemether",
        "Lumefantrine"
    ]


def test_partial_ingredients():

    evidence = extract_ingredient_evidence(
        "Artemether 80mg",
        SAMPLE_RECORD["ingredients"]
    )

    assert evidence["all_detected"] is False

    assert evidence["detected_ingredients"] == [
        "Artemether"
    ]

    assert evidence["undetected_ingredients"] == [
        "Lumefantrine"
    ]


def test_missing_official_ingredients():

    evidence = extract_ingredient_evidence(
        SAMPLE_TEXT,
        None
    )

    assert evidence["all_detected"] is False
    assert evidence["expected_ingredients"] == []


# =========================================
# UNIFIED EXTRACTION
# =========================================

def test_unified_extraction():

    details = extract_product_details(
        SAMPLE_TEXT,
        record=SAMPLE_RECORD
    )

    assert details["registration_number"] == "A4-100811"
    assert details["batch_number"] == "413621"
    assert details["manufacturing_date"] == "JUL-2024"
    assert details["expiry_date"] == "JUN-2027"

    assert details["strengths"] == [
        "80 mg",
        "480 mg"
    ]

    assert details["dosage_forms"] == ["Tablet"]
    assert details["routes"] == ["Oral"]
    assert details["pack_sizes"] == ["1 x 6 tablets"]

    assert details["brand_evidence"]["brand_detected"] is True

    assert details["ingredient_evidence"]["all_detected"] is True

    assert details["companies"]["manufacturer"] == [
        "Relax Biotech Pvt Ltd"
    ]


def test_empty_ocr_text():

    details = extract_product_details(
        "",
        record=SAMPLE_RECORD
    )

    assert details["registration_number"] is None
    assert details["batch_number"] is None
    assert details["manufacturing_date"] is None
    assert details["expiry_date"] is None
    assert details["strengths"] == []
    assert details["dosage_forms"] == []
    assert details["routes"] == []
    assert details["pack_sizes"] == []

    assert details["brand_evidence"]["brand_detected"] is False

    assert details["ingredient_evidence"]["all_detected"] is False


def test_extraction_without_greenbook_record():

    details = extract_product_details(SAMPLE_TEXT)

    assert details["registration_number"] == "A4-100811"
    assert details["dosage_forms"] == ["Tablet"]

    assert details["brand_evidence"]["brand_detected"] is False

    assert details["ingredient_evidence"]["expected_ingredients"] == []

# =========================================
# ENHANCED STRENGTH EXTRACTION TESTS
# =========================================

def test_extract_concentration():

    assert extract_strengths(
        "Paracetamol 125 mg/5 ml"
    ) == ["125 mg/5 ml"]


def test_concentration_without_spaces():

    assert extract_strengths(
        "250mg/5ml"
    ) == ["250 mg/5 ml"]


def test_combination_strengths():

    assert extract_strengths(
        "Artemether/Lumefantrine 80 mg/480 mg"
    ) == ["80 mg", "480 mg"]


def test_mass_concentration():

    assert extract_strengths(
        "10 mg/g"
    ) == ["10 mg/g"]


def test_international_unit_concentration():

    assert extract_strengths(
        "1000 IU/2 ml"
    ) == ["1000 iu/2 ml"]


def test_concentration_per_notation():

    assert extract_strengths(
        "125 mg per 5 ml"
    ) == ["125 mg/5 ml"]


def test_duplicate_concentrations():

    assert extract_strengths(
        "125 mg/5 ml\n125mg/5ml"
    ) == ["125 mg/5 ml"]


def test_mixed_strength_extraction():

    assert extract_strengths(
        "500 mg\n125 mg/5 ml\n1000 IU"
    ) == [
        "500 mg",
        "125 mg/5 ml",
        "1000 iu"
    ]


def test_microgram_strength():

    assert extract_strengths(
        "500 µg"
    ) == ["500 mcg"]


def test_concentration_without_denominator_amount():

    assert extract_strengths(
        "25 mg/ml"
    ) == ["25 mg/ml"]

# =========================================
# COMPANY EXTRACTION REGRESSION TESTS
# =========================================

def test_bilingual_company_extraction():

    companies = extract_companies(
        "Manufactured by/Fabriqué par:\n"
        "Fidson Healthcare Plc"
    )

    assert companies["manufacturer"] == [
        "Fidson Healthcare Plc"
    ]


def test_country_specific_company_extraction():

    companies = extract_companies(
        "Manufactured in Nigeria by:\n"
        "SKG-Pharma Limited\n"
        "7/9 Sapara Street, Ikeja, Lagos.\n"
        "For:Avro Pharma Limited"
    )

    assert companies["manufacturer"] == [
        "SKG-Pharma Limited"
    ]

    assert companies["manufactured_for"] == [
        "Avro Pharma Limited"
    ]


def test_reject_company_contact_information():

    companies = extract_companies(
        "Manufactured by:\n"
        "info@example.com"
    )

    assert companies["manufacturer"] == []


def test_merged_company_name_extraction():

    companies = extract_companies(
        "Manufactured by/Fabrique par:\n"
        "MAY & BAKERNIGERIAPLC"
    )

    assert companies["manufacturer"] == [
        "MAY & BAKER NIGERIA PLC"
    ]

# =========================================
# COMPACT DATE REGRESSION TESTS
# =========================================

def test_compact_six_digit_dates():

    fields = extract_ocr_fields(
        "MFD 122025\nEXP 112028"
    )

    assert fields["Manufacturing Date"] == "DEC-2025"
    assert fields["Expiry Date"] == "NOV-2028"


def test_compact_four_digit_dates():

    fields = extract_ocr_fields(
        "MFG 0725\nEXP 0728"
    )

    assert fields["Manufacturing Date"] == "JUL-2025"
    assert fields["Expiry Date"] == "JUL-2028"


def test_invalid_compact_date():

    fields = extract_ocr_fields(
        "EXP 132028"
    )

    assert fields["Expiry Date"] is None

def test_reject_batch_instruction():

    fields = extract_ocr_fields(
        "BATCH NO.: CHECK SIDE OF BOTTLE"
    )

    assert fields["Batch Number"] is None