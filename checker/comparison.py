import re

from decimal import Decimal, InvalidOperation

from checker.greenbook import norm

# =========================================
# INTELLIGENT PRODUCT COMPARISON ENGINE
# =========================================

from checker.product_details import (
    normalize_product_text,
    extract_dosage_forms,
    extract_routes,
    extract_pack_sizes
)


# =========================================
# COMPARISON STATUSES
# =========================================

MATCHED = "Matched"
MISMATCH = "Mismatch"
NOT_DETECTED = "Not detected"
NOT_COMPARABLE = "Not comparable"


# =========================================
# COMPARISON IMPORTANCE LEVELS
# =========================================

PRIMARY = "primary"
SUPPORTING = "supporting"
INFORMATIONAL = "informational"


# =========================================
# CREATE STANDARD COMPARISON RESULT
# =========================================

def create_comparison_result(
    field,
    label,
    detected,
    official,
    status,
    reason,
    importance=SUPPORTING
):

    return {
        "field": field,
        "label": label,
        "detected": detected,
        "official": official,
        "status": status,
        "reason": reason,
        "importance": importance
    }


# =========================================
# CHECK WHETHER A VALUE IS AVAILABLE
# =========================================

def has_value(value):

    if value is None:
        return False

    if isinstance(value, str):
        return bool(value.strip())

    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)

    return True


# =========================================
# NORMALIZE COMPARISON VALUES
# =========================================

def normalize_comparison_value(value):

    if not has_value(value):
        return ""

    return normalize_product_text(str(value))

# =========================================
# REGISTRATION NUMBER COMPARISON
# =========================================

def compare_registration_number(
    extracted_numbers,
    record=None,
    manual_number=None
):

    record = record or {}

    official_number = (
        record.get("nrn")
        if record.get("found")
        else None
    )

    detected_numbers = list(dict.fromkeys(
        norm(number)
        for number in (extracted_numbers or [])
        if number and number.strip()
    ))

    manual_number = (
        norm(manual_number)
        if manual_number
        else None
    )

    # No official registration record available.

    if not official_number:

        status = NOT_COMPARABLE

        reason = (
            "No official registration record is "
            "available for comparison."
        )

    # No registration number detected on packaging.

    elif not detected_numbers:

        status = NOT_DETECTED

        reason = (
            "The registration number was not "
            "detected on the product packaging."
        )

        if manual_number:

            reason += (
                " A manually entered number was "
                "used for the Greenbook lookup."
            )

    # Conflicting registration numbers detected.

    elif len(detected_numbers) > 1:

        status = MISMATCH

        reason = (
            "Different registration numbers were "
            "detected across the uploaded images."
        )

    # Manual number contradicts packaging evidence.

    elif (
        manual_number
        and manual_number != detected_numbers[0]
    ):

        status = MISMATCH

        reason = (
            "The manually entered registration number "
            "differs from the detected packaging number."
        )

    # Detected number matches the official record.

    elif detected_numbers[0] == norm(official_number):

        status = MATCHED

        reason = (
            "The registration number detected on the "
            "packaging matches the official Greenbook record."
        )

    # Detected number contradicts the official record.

    else:

        status = MISMATCH

        reason = (
            "The registration number detected on the "
            "packaging differs from the official record."
        )

    return create_comparison_result(
        field="registration_number",
        label="NAFDAC Registration Number",
        detected=detected_numbers,
        official=official_number,
        status=status,
        reason=reason,
        importance=PRIMARY
    )

# =========================================
# PRODUCT IDENTITY AND BRAND COMPARISON
# =========================================

def compare_product_identity(
    product_details,
    record=None
):

    record = record or {}
    product_details = product_details or {}

    official_name = (
        record.get("name")
        if record.get("found")
        else None
    )

    brand_evidence = (
        product_details.get("brand_evidence") or {}
    )

    expected_brand = brand_evidence.get(
        "brand_candidate"
    )

    detected_brand = brand_evidence.get(
        "detected_brand"
    )

    brand_detected = brand_evidence.get(
        "brand_detected",
        False
    )

    # No official product name available.

    if not official_name:

        status = NOT_COMPARABLE

        reason = (
            "No official product name is available "
            "for comparison."
        )

    # No reliable brand candidate available.

    elif not expected_brand:

        status = NOT_DETECTED

        reason = (
            "A brand candidate could not be "
            "established from the official product name."
        )

    # Expected brand detected on the packaging.

    elif (
        brand_detected
        and detected_brand
        and normalize_comparison_value(detected_brand)
        == normalize_comparison_value(expected_brand)
    ):

        status = MATCHED

        reason = (
            f"The expected brand candidate "
            f"'{expected_brand}' was detected "
            "in the packaging text."
        )

    # Insufficient product identity evidence.

    else:

        status = NOT_DETECTED

        reason = (
            f"The expected brand candidate "
            f"'{expected_brand}' was not reliably "
            "detected in the packaging text."
        )

    return create_comparison_result(
        field="product_identity",
        label="Product Identity / Brand",
        detected=detected_brand,
        official=official_name,
        status=status,
        reason=reason,
        importance=PRIMARY
    )

# =========================================
# ACTIVE INGREDIENT COMPARISON
# =========================================

def compare_active_ingredients(
    product_details,
    record=None
):

    record = record or {}
    product_details = product_details or {}

    official_ingredients = (
        record.get("ingredients")
        if record.get("found")
        else None
    )

    ingredient_evidence = (
        product_details.get("ingredient_evidence") or {}
    )

    expected = (
        ingredient_evidence.get("expected_ingredients") or []
    )

    detected = (
        ingredient_evidence.get("detected_ingredients") or []
    )

    detected_normalized = {
        normalize_comparison_value(ingredient)
        for ingredient in detected
    }

    undetected = [
        ingredient
        for ingredient in expected
        if normalize_comparison_value(ingredient)
        not in detected_normalized
    ]

    # No official ingredient information available.

    if not has_value(official_ingredients):

        status = NOT_COMPARABLE

        reason = (
            "No official active ingredient information "
            "is available for comparison."
        )

    # No expected ingredients could be established.

    elif not expected:

        status = NOT_DETECTED

        reason = (
            "The expected active ingredients could "
            "not be reliably established."
        )

    # No expected ingredients detected.

    elif not detected:

        status = NOT_DETECTED

        reason = (
            "None of the expected active ingredients "
            "were reliably detected in the packaging text."
        )

    # All expected ingredients detected.

    elif not undetected:

        status = MATCHED

        reason = (
            "All expected active ingredients were "
            "detected in the packaging text: "
            + ", ".join(expected)
            + "."
        )

    # Only some expected ingredients detected.

    else:

        status = NOT_DETECTED

        reason = (
            f"{len(expected) - len(undetected)} of "
            f"{len(expected)} expected active ingredients "
            "were detected. Undetected ingredients: "
            + ", ".join(undetected)
            + "."
        )

    result = create_comparison_result(
        field="active_ingredients",
        label="Active Ingredients",
        detected=detected,
        official=official_ingredients,
        status=status,
        reason=reason,
        importance=PRIMARY
    )

    # Preserve detailed ingredient coverage.

    result["expected_ingredients"] = expected
    result["detected_ingredients"] = detected
    result["undetected_ingredients"] = undetected

    result["coverage"] = {
        "expected": len(expected),
        "detected": len(expected) - len(undetected),
        "undetected": len(undetected)
    }

    return result

# =========================================
# STRENGTH UNIT NORMALIZATION
# =========================================

STRENGTH_UNIT_CONVERSIONS = {
    # Mass normalized to milligrams.
    "mcg": ("mass", Decimal("0.001")),
    "ug": ("mass", Decimal("0.001")),
    "mg": ("mass", Decimal("1")),
    "g": ("mass", Decimal("1000")),
    "kg": ("mass", Decimal("1000000")),

    # Volume normalized to millilitres.
    "ml": ("volume", Decimal("1")),
    "l": ("volume", Decimal("1000")),

    # International units.
    "iu": ("international_unit", Decimal("1")),

    # Percentage concentration.
    "%": ("percentage", Decimal("1"))
}


def normalize_strength(value):

    if not has_value(value):
        return None

    text = str(value).strip().casefold()

    text = (
        text.replace("μ", "u")
        .replace("µ", "u")
    )

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*(mcg|ug|mg|kg|g|ml|l|iu|%)",
        text
    )

    if not match:
        return None

    try:

        amount = Decimal(match.group(1))
        unit = match.group(2)

        if amount <= 0:
            return None

        dimension, multiplier = (
            STRENGTH_UNIT_CONVERSIONS[unit]
        )

        normalized_amount = amount * multiplier

        return (
            dimension,
            normalized_amount
        )

    except (InvalidOperation, KeyError):

        return None

# =========================================
# CONCENTRATION NORMALIZATION
# =========================================

def normalize_concentration(value):

    if not has_value(value):
        return None

    text = str(value).strip().casefold()

    text = (
        text.replace("μ", "u")
        .replace("µ", "u")
    )

    # Support slash and "per" notation.
    text = re.sub(r"\bper\b", "/", text)

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*"
        r"(mcg|ug|mg|kg|g|iu)"
        r"\s*/\s*"
        r"(\d+(?:\.\d+)?)?\s*"
        r"(ml|l|mcg|ug|mg|kg|g)",
        text
    )

    if not match:
        return None

    numerator_amount = match.group(1)
    numerator_unit = match.group(2)

    denominator_amount = match.group(3) or "1"
    denominator_unit = match.group(4)

    numerator = normalize_strength(
        f"{numerator_amount} {numerator_unit}"
    )

    denominator = normalize_strength(
        f"{denominator_amount} {denominator_unit}"
    )

    if numerator is None or denominator is None:
        return None

    numerator_dimension, numerator_value = numerator

    denominator_dimension, denominator_value = denominator

    if denominator_value <= 0:
        return None

    concentration_dimension = (
        f"{numerator_dimension}_per_"
        f"{denominator_dimension}"
    )

    try:

        concentration_value = (
            numerator_value / denominator_value
        )

        return (
            concentration_dimension,
            concentration_value
        )

    except InvalidOperation:

        return None

# =========================================
# UNIFIED STRENGTH NORMALIZATION
# =========================================

def normalize_strength_candidate(value):

    if not has_value(value):
        return None

    text = str(value).strip()

    # Attempt individual strength normalization.

    normalized = normalize_strength(text)

    if normalized is not None:
        return normalized

    # Explicit mass-to-mass measurements with
    # numeric denominators may represent
    # combination medicine strengths.

    ambiguous_mass_ratio = re.fullmatch(
        r"\d+(?:\.\d+)?\s*"
        r"(?:mcg|ug|μg|µg|mg|kg|g)"
        r"\s*(?:/|per)\s*"
        r"\d+(?:\.\d+)?\s*"
        r"(?:mcg|ug|μg|µg|mg|kg|g)",
        text,
        re.IGNORECASE
    )

    if ambiguous_mass_ratio:
        return None

    # Attempt concentration normalization.

    return normalize_concentration(text)

# =========================================
# PRODUCT STRENGTH COMPARISON
# =========================================

def compare_strengths(product_details, record=None):

    product_details = product_details or {}
    record = record or {}

    official_strength = (
        record.get("strength")
        if record.get("found")
        else None
    )

    detected_strengths = (
        product_details.get("strengths") or []
    )

    expected_strengths = []
    matched_strengths = []
    undetected_strengths = []
    unsupported_strengths = []

    # =====================================
    # PREPARE OFFICIAL STRENGTHS
    # =====================================

    if has_value(official_strength):

        expected_strengths = list(dict.fromkeys(
            value.strip()
            for value in re.split(
                r"[;\n]+",
                str(official_strength)
            )
            if value.strip()
        ))

    # =====================================
    # NORMALIZE PACKAGING STRENGTHS
    # =====================================

    normalized_detected = {}

    for strength in detected_strengths:

        normalized = normalize_strength_candidate(
            strength
        )

        if normalized is not None:

            normalized_detected.setdefault(
                normalized,
                []
            ).append(strength)

    # =====================================
    # COMPARE EXPECTED STRENGTHS
    # =====================================

    for strength in expected_strengths:

        normalized = normalize_strength_candidate(
            strength
        )

        if normalized is None:

            unsupported_strengths.append(
                strength
            )

            continue

        if normalized in normalized_detected:

            matched_strengths.append({
                "official": strength,
                "detected": normalized_detected[
                    normalized
                ]
            })

        else:

            undetected_strengths.append(
                strength
            )

    # =====================================
    # DETERMINE COMPARISON STATUS
    # =====================================

    if not has_value(official_strength):

        status = NOT_COMPARABLE

        reason = (
            "No official strength information "
            "is available for comparison."
        )

    elif not expected_strengths:

        status = NOT_COMPARABLE

        reason = (
            "The official strength information "
            "could not be interpreted."
        )

    elif len(unsupported_strengths) == len(
        expected_strengths
    ):

        status = NOT_COMPARABLE

        reason = (
            "The official strength format requires "
            "additional contextual interpretation."
        )

    elif not detected_strengths:

        status = NOT_DETECTED

        reason = (
            "No strength measurements were "
            "detected on the packaging."
        )

    elif (
        matched_strengths
        and not undetected_strengths
        and not unsupported_strengths
    ):

        status = MATCHED

        reason = (
            "All expected strength measurements "
            "were found among the packaging "
            "measurement candidates."
        )

    elif matched_strengths:

        status = NOT_DETECTED

        reason = (
            f"{len(matched_strengths)} of "
            f"{len(expected_strengths)} expected "
            "strength measurements were matched. "
            "Complete strength agreement could "
            "not be established."
        )

    else:

        status = NOT_DETECTED

        reason = (
            "The expected strength measurements "
            "could not be confirmed from the "
            "available packaging evidence."
        )

    # =====================================
    # BUILD STRUCTURED COMPARISON RESULT
    # =====================================

    result = create_comparison_result(
        field="strength",
        label="Product Strength",
        detected=detected_strengths,
        official=official_strength,
        status=status,
        reason=reason,
        importance=PRIMARY
    )

    result["expected_strengths"] = (
        expected_strengths
    )

    result["matched_strengths"] = (
        matched_strengths
    )

    result["undetected_strengths"] = (
        undetected_strengths
    )

    result["unsupported_strengths"] = (
        unsupported_strengths
    )

    result["coverage"] = {
        "expected": len(expected_strengths),
        "matched": len(matched_strengths),
        "undetected": len(undetected_strengths),
        "unsupported": len(unsupported_strengths)
    }

    return result

# =========================================
# DOSAGE FORM COMPARISON
# =========================================

def compare_dosage_forms(product_details, record=None):

    product_details = product_details or {}
    record = record or {}

    official_form = (
        record.get("dosage_form")
        if record.get("found")
        else None
    )

    detected_forms = (
        product_details.get("dosage_forms") or []
    )

    expected_forms = (
        extract_dosage_forms(str(official_form))
        if has_value(official_form)
        else []
    )

    normalized_detected = {
        normalize_comparison_value(form)
        for form in detected_forms
    }

    matched_forms = []
    undetected_forms = []

    for form in expected_forms:

        normalized = normalize_comparison_value(
            form
        )

        if normalized in normalized_detected:

            matched_forms.append(form)

        else:

            undetected_forms.append(form)

    # =====================================
    # DETERMINE COMPARISON STATUS
    # =====================================

    if not has_value(official_form):

        status = NOT_COMPARABLE

        reason = (
            "No official dosage form information "
            "is available for comparison."
        )

    elif not expected_forms:

        status = NOT_COMPARABLE

        reason = (
            "The official dosage form requires "
            "additional interpretation."
        )

    elif not detected_forms:

        status = NOT_DETECTED

        reason = (
            "No dosage form was detected "
            "on the packaging."
        )

    elif matched_forms and not undetected_forms:

        status = MATCHED

        reason = (
            "All expected dosage form terms "
            "were found among the packaging "
            "evidence candidates."
        )

    elif matched_forms:

        status = NOT_DETECTED

        reason = (
            "Some expected dosage form terms "
            "were detected, but complete "
            "agreement could not be established."
        )

    else:

        status = NOT_DETECTED

        reason = (
            "The expected dosage form could "
            "not be confirmed from the "
            "available packaging evidence."
        )

    # =====================================
    # BUILD STRUCTURED COMPARISON RESULT
    # =====================================

    result = create_comparison_result(
        field="dosage_form",
        label="Dosage Form",
        detected=detected_forms,
        official=official_form,
        status=status,
        reason=reason,
        importance=PRIMARY
    )

    result["expected_forms"] = expected_forms

    result["matched_forms"] = matched_forms

    result["undetected_forms"] = undetected_forms

    result["coverage"] = {
        "expected": len(expected_forms),
        "matched": len(matched_forms),
        "undetected": len(undetected_forms)
    }

    return result

# =========================================
# ADMINISTRATION ROUTE COMPARISON
# =========================================

def compare_routes(product_details, record=None):

    product_details = product_details or {}
    record = record or {}

    official_route = (
        record.get("route")
        if record.get("found")
        else None
    )

    detected_routes = (
        product_details.get("routes") or []
    )

    expected_routes = (
        extract_routes(str(official_route))
        if has_value(official_route)
        else []
    )

    normalized_detected = {
        normalize_comparison_value(route)
        for route in detected_routes
    }

    matched_routes = []
    undetected_routes = []

    # =====================================
    # COMPARE EXPECTED ROUTES
    # =====================================

    for route in expected_routes:

        normalized = normalize_comparison_value(
            route
        )

        if normalized in normalized_detected:

            matched_routes.append(route)

        else:

            undetected_routes.append(route)

    # =====================================
    # DETERMINE COMPARISON STATUS
    # =====================================

    if not has_value(official_route):

        status = NOT_COMPARABLE

        reason = (
            "No official administration route "
            "is available for comparison."
        )

    elif not expected_routes:

        status = NOT_COMPARABLE

        reason = (
            "The official administration route "
            "requires additional interpretation."
        )

    elif not detected_routes:

        status = NOT_DETECTED

        reason = (
            "No administration route was "
            "detected on the packaging."
        )

    elif matched_routes and not undetected_routes:

        status = MATCHED

        reason = (
            "All expected administration route "
            "terms were found among the "
            "packaging evidence candidates."
        )

    elif matched_routes:

        status = NOT_DETECTED

        reason = (
            "Some expected administration routes "
            "were detected, but complete "
            "agreement could not be established."
        )

    else:

        status = NOT_DETECTED

        reason = (
            "The expected administration route "
            "could not be confirmed from the "
            "available packaging evidence."
        )

    # =====================================
    # BUILD STRUCTURED COMPARISON RESULT
    # =====================================

    result = create_comparison_result(
        field="route",
        label="Administration Route",
        detected=detected_routes,
        official=official_route,
        status=status,
        reason=reason,
        importance=SUPPORTING
    )

    result["expected_routes"] = expected_routes

    result["matched_routes"] = matched_routes

    result["undetected_routes"] = undetected_routes

    result["coverage"] = {
        "expected": len(expected_routes),
        "matched": len(matched_routes),
        "undetected": len(undetected_routes)
    }

    return result

# =========================================
# PACK SIZE NORMALIZATION
# =========================================

def normalize_pack_size(value):

    if not has_value(value):
        return None

    text = str(value).strip().casefold()

    text = (
        text.replace("×", "x")
        .replace("’", "'")
    )

    # =====================================
    # MULTIPACK CONFIGURATION
    # =====================================

    multipack = re.fullmatch(
        r"(\d+)\s*x\s*(\d+)"
        r"(?:'s)?"
        r"(?:\s+(?:tablets?|capsules?|"
        r"pieces?|units?|sachets?))?",
        text
    )

    if multipack:

        outer_count = int(multipack.group(1))
        inner_count = int(multipack.group(2))

        if outer_count <= 0 or inner_count <= 0:
            return None

        return (
            "multipack",
            outer_count,
            inner_count
        )

    # =====================================
    # INDIVIDUAL UNIT COUNT
    # =====================================

    unit_count = re.fullmatch(
        r"(\d+)\s*"
        r"(tablets?|capsules?|pieces?|"
        r"units?|sachets?|bottles?|vials?)",
        text
    )

    if unit_count:

        count = int(unit_count.group(1))

        if count <= 0:
            return None

        unit = unit_count.group(2).rstrip("s")

        return (
            "unit_count",
            unit,
            count
        )

    # =====================================
    # NET WEIGHT OR VOLUME
    # =====================================

    text = re.sub(
        r"^(?:net\s+(?:weight|volume|content|contents)"
        r"|net\s+wt\.?)\s*:?\s*",
        "",
        text
    )

    normalized = normalize_strength(text)

    if normalized is not None:

        dimension, amount = normalized

        if dimension in {"mass", "volume"}:

            return (
                dimension,
                amount
            )

    return None

# =========================================
# OFFICIAL PACK SIZE EXTRACTION
# =========================================

def extract_official_pack_sizes(value):

    if not has_value(value):
        return []

    text = str(value).strip()

    text = (
        text.replace("×", "x")
        .replace("’", "'")
    )

    candidates = []

    # Separate official packaging alternatives.

    for part in re.split(r"[;\n]+", text):

        part = part.strip()

        if not part:
            continue

        # Attempt direct normalization first.

        if normalize_pack_size(part) is not None:

            candidates.append(part)

            continue

        # Remove descriptive packaging suffixes.

        cleaned = re.sub(
            r"\s*\([^()]*\)\s*$",
            "",
            part
        ).strip()

        if normalize_pack_size(cleaned) is not None:

            candidates.append(cleaned)

            continue

        # Fall back to structured pack extraction.

        candidates.extend(
            extract_pack_sizes(part)
        )

    return list(dict.fromkeys(candidates))

# =========================================
# PACK SIZE COMPARISON
# =========================================

def compare_pack_sizes(product_details, record=None):

    product_details = product_details or {}
    record = record or {}

    official_pack_size = (
        record.get("pack_size")
        if record.get("found")
        else None
    )

    detected_pack_sizes = (
        product_details.get("pack_sizes") or []
    )

    expected_pack_sizes = (
        extract_official_pack_sizes(
            official_pack_size
        )
    )

    normalized_detected = {}

    matched_pack_sizes = []
    undetected_pack_sizes = []
    unsupported_pack_sizes = []

    # =====================================
    # NORMALIZE PACKAGING EVIDENCE
    # =====================================

    for pack_size in detected_pack_sizes:

        normalized = normalize_pack_size(
            pack_size
        )

        if normalized is not None:

            normalized_detected.setdefault(
                normalized,
                []
            ).append(pack_size)

    # =====================================
    # COMPARE OFFICIAL PACK SIZES
    # =====================================

    for pack_size in expected_pack_sizes:

        normalized = normalize_pack_size(
            pack_size
        )

        if normalized is None:

            unsupported_pack_sizes.append(
                pack_size
            )

            continue

        if normalized in normalized_detected:

            matched_pack_sizes.append({
                "official": pack_size,
                "detected": normalized_detected[
                    normalized
                ]
            })

        else:

            undetected_pack_sizes.append(
                pack_size
            )

    # =====================================
    # DETERMINE COMPARISON STATUS
    # =====================================

    if not has_value(official_pack_size):

        status = NOT_COMPARABLE

        reason = (
            "No official pack size information "
            "is available for comparison."
        )

    elif (
        not expected_pack_sizes
        or len(unsupported_pack_sizes)
        == len(expected_pack_sizes)
    ):

        status = NOT_COMPARABLE

        reason = (
            "The official pack size format "
            "requires additional interpretation."
        )

    elif not detected_pack_sizes:

        status = NOT_DETECTED

        reason = (
            "No pack size information was "
            "detected on the packaging."
        )

    elif matched_pack_sizes:

        status = MATCHED

        reason = (
            "At least one official pack size "
            "matches a detected packaging "
            "quantity candidate."
        )

    else:

        status = NOT_DETECTED

        reason = (
            "The official pack size could "
            "not be confirmed from the "
            "available packaging evidence."
        )

    # =====================================
    # BUILD STRUCTURED COMPARISON RESULT
    # =====================================

    result = create_comparison_result(
        field="pack_size",
        label="Pack Size",
        detected=detected_pack_sizes,
        official=official_pack_size,
        status=status,
        reason=reason,
        importance=SUPPORTING
    )

    result["expected_pack_sizes"] = (
        expected_pack_sizes
    )

    result["matched_pack_sizes"] = (
        matched_pack_sizes
    )

    result["undetected_pack_sizes"] = (
        undetected_pack_sizes
    )

    result["unsupported_pack_sizes"] = (
        unsupported_pack_sizes
    )

    result["coverage"] = {
        "expected": len(expected_pack_sizes),
        "matched": len(matched_pack_sizes),
        "undetected": len(undetected_pack_sizes),
        "unsupported": len(unsupported_pack_sizes)
    }

    return result

# =========================================
# COMPANY INFORMATION COMPARISON
# =========================================

def compare_companies(product_details, record=None):

    product_details = product_details or {}
    record = record or {}

    detected_companies = (
        product_details.get("companies") or {}
    )

    official_applicant = (
        record.get("applicant")
        if record.get("found")
        else None
    )

    matched_companies = []

    # =====================================
    # COMPARE COMPANY NAME EVIDENCE
    # =====================================

    normalized_applicant = (
        normalize_comparison_value(
            official_applicant
        )
    )

    if normalized_applicant:

        for role, companies in detected_companies.items():

            for company in companies:

                normalized_company = (
                    normalize_comparison_value(
                        company
                    )
                )

                if normalized_company == normalized_applicant:

                    matched_companies.append({
                        "role": role,
                        "company": company
                    })

    # =====================================
    # DETERMINE COMPARISON STATUS
    # =====================================

    if not has_value(official_applicant):

        status = NOT_COMPARABLE

        reason = (
            "No official applicant information "
            "is available for comparison."
        )

    elif not any(detected_companies.values()):

        status = NOT_DETECTED

        reason = (
            "No company information was "
            "detected on the packaging."
        )

    elif matched_companies:

        status = MATCHED

        reason = (
            "The registered applicant's company "
            "name was detected among the packaging "
            "company candidates. Its registered "
            "role has not been independently confirmed."
        )

    else:

        status = NOT_COMPARABLE

        reason = (
            "The detected company names do not "
            "confirm the registered applicant. "
            "Manufacturers, distributors, importers "
            "and applicants may be different entities."
        )

    # =====================================
    # BUILD STRUCTURED COMPARISON RESULT
    # =====================================

    result = create_comparison_result(
        field="company",
        label="Company Information",
        detected=detected_companies,
        official=official_applicant,
        status=status,
        reason=reason,
        importance=SUPPORTING
    )

    result["official_applicant"] = (
        official_applicant
    )

    result["matched_companies"] = (
        matched_companies
    )

    result["manufacturer_id"] = (
        record.get("manufacturer_id")
        if record.get("found")
        else None
    )

    result["manufacturer_verified"] = False

    return result

# =========================================
# INFORMATIONAL FIELD RESULTS
# =========================================

def build_informational_fields(
    product_details,
    record=None
):

    product_details = product_details or {}
    record = record or {}

    official_record = (
        record if record.get("found") else {}
    )

    results = []

    # =====================================
    # PACKAGING INFORMATION
    # =====================================

    packaging_fields = [
        (
            "batch_number",
            "Batch Number",
            "Batch information supports product "
            "traceability, but no official batch "
            "reference is available."
        ),
        (
            "manufacturing_date",
            "Manufacturing Date",
            "The manufacturing date is extracted "
            "from the packaging."
        ),
        (
            "expiry_date",
            "Product Expiry Date",
            "The physical product expiry date "
            "is separate from the NAFDAC "
            "registration expiry date."
        )
    ]

    for field, label, reason in packaging_fields:

        detected = product_details.get(field)

        result = create_comparison_result(
            field=field,
            label=label,
            detected=detected,
            official=None,
            status=(
                NOT_COMPARABLE
                if has_value(detected)
                else NOT_DETECTED
            ),
            reason=(
                reason
                if has_value(detected)
                else f"{label} was not detected "
                     "on the packaging."
            ),
            importance=INFORMATIONAL
        )

        results.append(result)

    # =====================================
    # OFFICIAL REGISTRATION INFORMATION
    # =====================================

    official_fields = [
        (
            "registration_status",
            "Registration Status",
            "status"
        ),
        (
            "registration_expiry",
            "Registration Expiry Date",
            "expiry"
        ),
        (
            "approval_date",
            "Registration Approval Date",
            "approval_date"
        ),
        (
            "category",
            "Product Category",
            "category"
        ),
        (
            "composition",
            "Official Composition",
            "composition"
        ),
        (
            "manufacturer_id",
            "Manufacturer ID",
            "manufacturer_id"
        ),
        (
            "smpc_url",
            "Official Product Documentation",
            "smpc_url"
        )
    ]

    for field, label, record_key in official_fields:

        official = official_record.get(
            record_key
        )

        result = create_comparison_result(
            field=field,
            label=label,
            detected=None,
            official=official,
            status=NOT_COMPARABLE,
            reason=(
                "Official reference information "
                "provided by Greenbook."
                if has_value(official)
                else f"No official {label.lower()} "
                     "information is available."
            ),
            importance=INFORMATIONAL
        )

        results.append(result)

    return results

# =========================================
# UNIFIED PRODUCT COMPARISON ENGINE
# =========================================

def compare_product_details(
    product_details,
    record=None,
    extracted_numbers=None,
    manual_number=None
):

    product_details = product_details or {}
    record = record or {}
    extracted_numbers = extracted_numbers or []

    # =====================================
    # PRIMARY COMPARISON FIELDS
    # =====================================

    primary_comparisons = [

        compare_registration_number(
            extracted_numbers,
            record,
            manual_number
        ),

        compare_product_identity(
            product_details,
            record
        ),

        compare_active_ingredients(
            product_details,
            record
        ),

        compare_strengths(
            product_details,
            record
        ),

        compare_dosage_forms(
            product_details,
            record
        )
    ]

    # =====================================
    # SUPPORTING COMPARISON FIELDS
    # =====================================

    supporting_comparisons = [

        compare_routes(
            product_details,
            record
        ),

        compare_pack_sizes(
            product_details,
            record
        ),

        compare_companies(
            product_details,
            record
        )
    ]

    # =====================================
    # INFORMATIONAL FIELDS
    # =====================================

    informational_fields = (
        build_informational_fields(
            product_details,
            record
        )
    )

    # =====================================
    # COMBINE COMPARISON RESULTS
    # =====================================

    comparisons = (
        primary_comparisons
        + supporting_comparisons
    )

    all_fields = (
        comparisons
        + informational_fields
    )

    # =====================================
    # BUILD FIELD LOOKUP
    # =====================================

    fields = {
        result["field"]: result
        for result in all_fields
    }

    # =====================================
    # BUILD COMPARISON SUMMARIES
    # =====================================

    summary = {
        "overall": summarize_comparisons(
            comparisons
        ),
        "primary": summarize_comparisons(
            primary_comparisons
        ),
        "supporting": summarize_comparisons(
            supporting_comparisons
        )
    }

    # =====================================
    # RETURN STRUCTURED RESULTS
    # =====================================

    return {
        "record_found": bool(
            record.get("found")
        ),
        "primary_comparisons": (
            primary_comparisons
        ),
        "supporting_comparisons": (
            supporting_comparisons
        ),
        "informational_fields": (
            informational_fields
        ),
        "comparisons": comparisons,
        "all_fields": all_fields,
        "fields": fields,
        "summary": summary
    }

# =========================================
# COMPARISON SUMMARY
# =========================================

def summarize_comparisons(comparisons):

    comparisons = [
        result
        for result in (comparisons or [])
        if result.get("importance") != INFORMATIONAL
    ]

    matched = [
        result["field"]
        for result in comparisons
        if result["status"] == MATCHED
    ]

    mismatched = [
        result["field"]
        for result in comparisons
        if result["status"] == MISMATCH
    ]

    not_detected = [
        result["field"]
        for result in comparisons
        if result["status"] == NOT_DETECTED
    ]

    not_comparable = [
        result["field"]
        for result in comparisons
        if result["status"] == NOT_COMPARABLE
    ]

    total = len(comparisons)

    comparable = total - len(not_comparable)

    resolved = len(matched) + len(mismatched)

    # =====================================
    # CALCULATE EVIDENCE COVERAGE
    # =====================================

    coverage = (
        round((resolved / comparable) * 100, 2)
        if comparable > 0
        else None
    )

    # =====================================
    # RETURN SUMMARY
    # =====================================

    return {
        "total": total,
        "comparable": comparable,
        "resolved": resolved,
        "matched": len(matched),
        "mismatched": len(mismatched),
        "not_detected": len(not_detected),
        "not_comparable": len(not_comparable),
        "coverage": coverage,
        "matched_fields": matched,
        "mismatched_fields": mismatched,
        "not_detected_fields": not_detected,
        "not_comparable_fields": not_comparable
    }