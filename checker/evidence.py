# =========================================
# PRODUCT EVIDENCE MERGING
# =========================================

from checker.product_details import (
    normalize_product_text,
    extract_product_details
)


# =========================================
# MERGE UNIQUE VALUES
# =========================================

def merge_unique_values(values):

    merged = []
    seen = set()

    for value in values:

        if not value:
            continue

        normalized = str(value).strip().casefold()

        if not normalized or normalized in seen:
            continue

        seen.add(normalized)
        merged.append(value)

    return merged


# =========================================
# COLLECT FIELD EVIDENCE FROM EACH IMAGE
# =========================================

def collect_field_evidence(image_evidence, field):

    collected = []

    for evidence in image_evidence:

        details = evidence.get("product_details") or {}

        value = details.get(field)

        if not value:
            continue

        collected.append({
            "image_number": evidence.get("image_number"),
            "value": value
        })

    return collected


# =========================================
# MERGE SINGLE-VALUE FIELDS
# =========================================

def merge_single_value_field(
    image_evidence,
    field,
    field_label
):

    observations = collect_field_evidence(
        image_evidence,
        field
    )

    values = merge_unique_values([
        observation["value"]
        for observation in observations
    ])

    conflict = None

    if len(values) > 1:

        conflict = {
            "field": field,
            "values": values,
            "observations": observations,
            "reason": (
                f"Different {field_label.lower()} values "
                "were detected across the uploaded images."
            )
        }

    return {
        "value": values[0] if len(values) == 1 else None,
        "values": values,
        "observations": observations,
        "conflict": conflict
    }


# =========================================
# MERGE MULTIPLE-VALUE FIELDS
# =========================================

def merge_list_field(image_evidence, field):

    values = []

    for evidence in image_evidence:

        details = evidence.get("product_details") or {}

        values.extend(
            details.get(field) or []
        )

    return merge_unique_values(values)

# =========================================
# MERGE COMPANY INFORMATION
# =========================================

def merge_company_evidence(image_evidence):

    roles = [
        "manufacturer",
        "manufactured_for",
        "marketer",
        "distributor",
        "importer",
        "applicant",
        "unknown"
    ]

    companies = {
        role: []
        for role in roles
    }

    for evidence in image_evidence:

        details = evidence.get("product_details") or {}

        detected_companies = details.get("companies") or {}

        for role in roles:

            companies[role].extend(
                detected_companies.get(role) or []
            )

    return {
        role: merge_unique_values(values)
        for role, values in companies.items()
    }


# =========================================
# MERGE BRAND EVIDENCE
# =========================================

def merge_brand_evidence(image_evidence, record=None):

    record = record or {}

    merged = extract_product_details(
        "",
        record=record
    )["brand_evidence"]

    for evidence in image_evidence:

        details = evidence.get("product_details") or {}

        brand = details.get("brand_evidence") or {}

        if brand.get("brand_detected"):

            merged["brand_detected"] = True

            merged["detected_brand"] = (
                brand.get("detected_brand")
            )

            break

    return merged


# =========================================
# MERGE ACTIVE INGREDIENT EVIDENCE
# =========================================

def merge_ingredient_evidence(
    image_evidence,
    record=None
):

    record = record or {}

    baseline = extract_product_details(
        "",
        record=record
    )["ingredient_evidence"]

    expected = baseline["expected_ingredients"]

    detected = []

    for evidence in image_evidence:

        details = evidence.get("product_details") or {}

        ingredients = (
            details.get("ingredient_evidence") or {}
        )

        detected.extend(
            ingredients.get("detected_ingredients") or []
        )

    detected = merge_unique_values(detected)

    detected_normalized = {
        normalize_product_text(ingredient)
        for ingredient in detected
    }

    undetected = [
        ingredient
        for ingredient in expected
        if normalize_product_text(ingredient)
        not in detected_normalized
    ]

    return {
        "expected_ingredients": expected,
        "detected_ingredients": detected,
        "undetected_ingredients": undetected,
        "all_detected": bool(expected) and not undetected
    }

# =========================================
# UNIFIED PRODUCT EVIDENCE MERGING
# =========================================

def merge_product_evidence(
    image_evidence,
    registration_number=None,
    record=None
):

    image_evidence = image_evidence or []
    record = record or {}

    conflicts = []
    field_observations = {}

    # Initialize the merged product details.
    merged_details = {
        "registration_number": registration_number
    }

    # =====================================
    # MERGE SINGLE-VALUE FIELDS
    # =====================================

    single_value_fields = {
        "batch_number": "Batch number",
        "manufacturing_date": "Manufacturing date",
        "expiry_date": "Expiry date"
    }

    for field, label in single_value_fields.items():

        merged_field = merge_single_value_field(
            image_evidence,
            field,
            label
        )

        merged_details[field] = merged_field["value"]

        field_observations[field] = (
            merged_field["observations"]
        )

        if merged_field["conflict"]:

            conflicts.append(
                merged_field["conflict"]
            )

    # Preserve registration number observations.
    field_observations["registration_number"] = (
        collect_field_evidence(
            image_evidence,
            "registration_number"
        )
    )

    # =====================================
    # MERGE MULTIPLE-VALUE FIELDS
    # =====================================

    multiple_value_fields = [
        "strengths",
        "dosage_forms",
        "routes",
        "pack_sizes"
    ]

    for field in multiple_value_fields:

        merged_details[field] = merge_list_field(
            image_evidence,
            field
        )

        field_observations[field] = (
            collect_field_evidence(
                image_evidence,
                field
            )
        )

    # =====================================
    # MERGE COMPANY INFORMATION
    # =====================================

    merged_details["companies"] = (
        merge_company_evidence(image_evidence)
    )

    # =====================================
    # MERGE BRAND EVIDENCE
    # =====================================

    merged_details["brand_evidence"] = (
        merge_brand_evidence(
            image_evidence,
            record=record
        )
    )

    # =====================================
    # MERGE INGREDIENT EVIDENCE
    # =====================================

    merged_details["ingredient_evidence"] = (
        merge_ingredient_evidence(
            image_evidence,
            record=record
        )
    )

    # Preserve individual evidence observations.
    for field in [
        "companies",
        "brand_evidence",
        "ingredient_evidence"
    ]:

        field_observations[field] = (
            collect_field_evidence(
                image_evidence,
                field
            )
        )

    # =====================================
    # RETURN COMPLETE MERGED EVIDENCE
    # =====================================

    return {
        "product_details": merged_details,
        "field_observations": field_observations,
        "conflicts": conflicts,
        "image_count": len(image_evidence)
    }