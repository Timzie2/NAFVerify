from checker.spatial import extract_spatial_companies
from pipeline import reconcile_company_evidence
from checker.spatial import extract_spatial_fields


# =========================================
# TEST REGION HELPER
# =========================================

def make_region(
    text,
    x,
    y,
    width=150,
    height=20,
    confidence=0.95
):

    return {
        "text": text,
        "confidence": confidence,
        "bounds": {
            "x_min": x,
            "y_min": y,
            "x_max": x + width,
            "y_max": y + height,
            "center_x": x + width / 2,
            "center_y": y + height / 2,
            "width": width,
            "height": height
        }
    }


# =========================================
# SPATIAL COMPANY EXTRACTION TESTS
# =========================================

def test_extract_companies_from_multiple_columns():

    regions = [
        make_region("Marketed by:", 680, 100),
        make_region("Contra-Indications:", 230, 110),
        make_region(
            "am", 680, 125,
            confidence=0.49
        ),
        make_region("MIKCHEMA", 687, 150),
        make_region(
            "Protect from light & moisture.",
            230, 165
        ),
        make_region(
            "Pharmaceuticals & Resources Ltd.",
            693, 180,
            width=240
        ),
        make_region("Manufactured For:", 695, 300),
        make_region("Vaishali Pharma Ltd", 696, 330),
        make_region(
            "Manutactured by:Relax Biotech Pvt. Ltd.",
            702, 450,
            width=250
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["marketer"] == [
        "MIKCHEMA Pharmaceuticals & Resources Ltd."
    ]

    assert companies["manufacturer"] == [
        "Relax Biotech Pvt. Ltd."
    ]

    assert companies["manufactured_for"] == [
        "Vaishali Pharma Ltd"
    ]


def test_ignore_unrelated_column():

    regions = [
        make_region("Marketed by:", 680, 100),
        make_region("Contra-Indications:", 230, 125)
    ]

    companies = extract_spatial_companies(regions)

    assert companies["marketer"] == []


def test_ignore_low_confidence_company():

    regions = [
        make_region("Manufactured by:", 680, 100),
        make_region(
            "Incorrect Company Ltd",
            680, 130,
            confidence=0.35
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == []


def test_extract_inline_manufacturer():

    regions = [
        make_region(
            "Manufactured by: Example Pharma Ltd",
            100, 100,
            width=300
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == [
        "Example Pharma Ltd"
    ]


def test_empty_spatial_regions():

    companies = extract_spatial_companies([])

    assert all(
        not values
        for values in companies.values()
    )


def test_spatial_company_takes_priority():

    text_companies = {
        "marketer": ["Pharmaceuticals & Resources Ltd."]
    }

    spatial_companies = {
        "marketer": [
            "MIKCHEMA Pharmaceuticals & Resources Ltd."
        ]
    }

    companies = reconcile_company_evidence(
        text_companies,
        spatial_companies
    )

    assert companies["marketer"] == [
        "MIKCHEMA Pharmaceuticals & Resources Ltd."
    ]

    assert companies["unknown"] == []


def test_preserve_unlabelled_company():

    text_companies = {
        "unknown": ["Example Pharma Ltd"]
    }

    companies = reconcile_company_evidence(
        text_companies,
        {}
    )

    assert companies["unknown"] == [
        "Example Pharma Ltd"
    ]

    assert companies["manufacturer"] == []

# =========================================
# REAL-IMAGE REGRESSION TESTS
# =========================================

def test_bilingual_manufacturer_label():

    regions = [
        make_region(
            "Manufactured by/Fabriqué par:",
            100, 100
        ),
        make_region(
            "Fidson Healthcare Plc",
            100, 130
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == [
        "Fidson Healthcare Plc"
    ]


def test_merged_company_name():

    regions = [
        make_region(
            "Manufactured by/Fabrique par:",
            100, 100
        ),
        make_region(
            "MAY & BAKERNIGERIAPLC",
            100, 130
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == [
        "MAY & BAKER NIGERIA PLC"
    ]


def test_country_specific_manufacturer():

    regions = [
        make_region(
            "Manufactured in Nigeria by:",
            100, 100
        ),
        make_region(
            "SKG-Pharma Limited",
            100, 130
        ),
        make_region(
            "7/9 Sapara Street, Ikeja, Lagos.",
            100, 160
        ),
        make_region(
            "For:Avro Pharma Limited",
            100, 190
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == [
        "SKG-Pharma Limited"
    ]

    assert companies["manufactured_for"] == [
        "Avro Pharma Limited"
    ]


def test_reject_email_as_manufacturer():

    regions = [
        make_region(
            "Manufactured by:",
            100, 100
        ),
        make_region(
            "E-MAIL:info@example.com",
            100, 130
        ),
        make_region(
            "info@example.com",
            100, 160
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == []


def test_reject_vertical_false_association():

    regions = [
        make_region(
            "Manufactured by:",
            900, 315,
            width=46,
            height=148
        ),
        make_region(
            "E-MAIL:info@example.com",
            798, 330,
            width=44,
            height=170
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufacturer"] == []


def test_ignore_for_without_manufacturer():

    regions = [
        make_region(
            "For:Example Pharma Limited",
            100, 100
        )
    ]

    companies = extract_spatial_companies(regions)

    assert companies["manufactured_for"] == []

# =========================================
# SPATIAL PACKAGING FIELD TESTS
# =========================================

def test_spatial_compact_dates():

    regions = [
        make_region("MFD 122025", 100, 100),
        make_region("EXP 112028", 100, 140)
    ]

    fields = extract_spatial_fields(regions)

    assert fields["manufacturing_date"] == "DEC-2025"
    assert fields["expiry_date"] == "NOV-2028"


def test_spatial_values_before_labels():

    regions = [
        make_region("0725", 100, 100, width=50),
        make_region("MFG", 170, 100, width=50),
        make_region("0728", 100, 160, width=50),
        make_region("EXP", 170, 160, width=50),
        make_region("A62503", 100, 220, width=60),
        make_region("BATCH NO", 180, 220, width=80)
    ]

    fields = extract_spatial_fields(regions)

    assert fields["manufacturing_date"] == "JUL-2025"
    assert fields["expiry_date"] == "JUL-2028"
    assert fields["batch_number"] == "A62503"


def test_spatial_invalid_month():

    regions = [
        make_region("EXP 132028", 100, 100)
    ]

    fields = extract_spatial_fields(regions)

    assert fields["expiry_date"] is None


def test_spatial_fields_without_labels():

    regions = [
        make_region("0725", 100, 100),
        make_region("A62503", 100, 140)
    ]

    fields = extract_spatial_fields(regions)

    assert all(
        value is None
        for value in fields.values()
    )


def test_spatial_low_confidence_date():

    regions = [
        make_region("EXP", 100, 100),
        make_region(
            "112028", 100, 130,
            confidence=0.35
        )
    ]

    fields = extract_spatial_fields(regions)

    assert fields["expiry_date"] is None

def test_offset_packaging_field_columns():

    regions = [
        make_region(
            "A62503", 459, 702,
            width=80, height=24
        ),
        make_region(
            "Batch No.:", 362, 718,
            width=61, height=18
        ),
        make_region(
            "0725", 458, 723,
            width=56, height=25
        ),
        make_region(
            "Mfg.Date:", 363, 744,
            width=60, height=18
        ),
        make_region(
            "0728", 458, 744,
            width=57, height=25
        ),
        make_region(
            "Expiry:", 363, 770,
            width=41, height=19
        )
    ]

    fields = extract_spatial_fields(regions)

    assert fields["batch_number"] == "A62503"
    assert fields["manufacturing_date"] == "JUL-2025"
    assert fields["expiry_date"] == "JUL-2028"