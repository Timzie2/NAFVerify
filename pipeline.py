from checker.read_text import read_text_details
from checker.spatial import (
    extract_spatial_companies,
    extract_spatial_fields,
    extract_grouped_fields
)
from checker.extract import extract_nrn
from checker.greenbook import lookup, norm
from checker.verdict import verdict
from checker.product_details import (
    extract_product_details,
    normalize_product_text
)
from checker.evidence import merge_product_evidence
from checker.comparison import compare_product_details
from checker.decision import determine_verdict

from storage.history import save_scan

# =========================================
# RECONCILE COMPANY EVIDENCE
# =========================================

def reconcile_company_evidence(
    text_companies,
    spatial_companies
):

    text_companies = text_companies or {}
    spatial_companies = spatial_companies or {}

    roles = [
        "manufacturer",
        "manufactured_for",
        "marketer",
        "distributor",
        "importer",
        "applicant"
    ]

    companies = {
        role: []
        for role in roles
    }

    companies["unknown"] = []

    # Prefer spatially associated company names.
    for role in roles:

        companies[role] = list(
            spatial_companies.get(role) or []
        )

    # Preserve names already associated with a role.
    known_names = {
        normalize_product_text(company)
        for role in roles
        for company in companies[role]
    }

    # Preserve additional text-based company candidates
    # without assigning an unsupported company role.
    candidates = []

    for values in text_companies.values():
        candidates.extend(values or [])

    candidates.extend(
        spatial_companies.get("unknown") or []
    )

    for company in candidates:

        normalized = normalize_product_text(company)

        if not normalized:
            continue

        if any(
            normalized == known
            or f" {normalized} " in f" {known} "
            for known in known_names
        ):
            continue

        companies["unknown"].append(company)

        known_names.add(normalized)

    return companies

# =========================================
# PRODUCT VERIFICATION PIPELINE
# =========================================

def run_pipeline(
    image_path=None,
    manual_nrn=None,
    source=None,
    image_paths=None
):

    # =====================================
    # PREPARE IMAGE INPUTS
    # =====================================

    paths = list(image_paths or [])

    if image_path is not None:
        paths.insert(0, image_path)

    if len(paths) > 2:
        raise ValueError(
            "A maximum of two product images is allowed."
        )

    # =====================================
    # PROCESS EACH IMAGE INDEPENDENTLY
    # =====================================

    image_evidence = []
    extracted_numbers = []

    for index, path in enumerate(paths):

        ocr_result = read_text_details(path)

        text = ocr_result.get("text") or ""

        regions = ocr_result.get("regions") or []

        nrn = extract_nrn(text)

        if nrn:

            nrn = norm(nrn)

            if nrn not in extracted_numbers:
                extracted_numbers.append(nrn)

        image_evidence.append({
            "image_number": index + 1,
            "ocr_text": text,
            "ocr_regions": regions,
            "ocr_rotation": ocr_result.get("rotation", 0),
            "registration_number": nrn
        })

    # =====================================
    # COMBINE OCR TEXT
    # =====================================

    ocr_text = "\n\n".join(
        evidence["ocr_text"]
        for evidence in image_evidence
        if evidence["ocr_text"]
    )

    extracted_nrn = (
        extracted_numbers[0]
        if len(extracted_numbers) == 1
        else None
    )

    manual_number = (
        norm(manual_nrn.strip())
        if manual_nrn and manual_nrn.strip()
        else None
    )

    # =====================================
    # REGISTRATION NUMBER CONFLICT DETECTION
    # =====================================

    conflicts = []

    if len(extracted_numbers) > 1:

        conflicts.append({
            "field": "registration_number",
            "values": extracted_numbers.copy(),
            "reason": (
                "Different registration numbers were "
                "detected across the uploaded images."
            )
        })

    if manual_number and any(
        number != manual_number
        for number in extracted_numbers
    ):

        conflicts.append({
            "field": "registration_number",
            "values": list(dict.fromkeys([
                manual_number,
                *extracted_numbers
            ])),
            "reason": (
                "The manually entered registration number "
                "differs from the number detected on "
                "the product packaging."
            )
        })

    registration_number = (
        None
        if conflicts
        else manual_number or extracted_nrn
    )

    # =====================================
    # GREENBOOK LOOKUP AND VERDICT
    # =====================================

    if conflicts:

        record = {
            "nrn": None,
            "found": False
        }

        result = {
            "verdict": "Unverifiable",
            "reason": " ".join(
                conflict["reason"]
                for conflict in conflicts
            ),
            "compared": False,
            "name_score": None,
            "maker_score": None
        }

    else:

        record = lookup(registration_number)

        result = verdict(record, ocr_text)

    # =====================================
    # STRUCTURED PRODUCT EVIDENCE
    # =====================================

    # Extract structured information independently
    # from each uploaded image.

    for evidence in image_evidence:

        details = extract_product_details(
            evidence["ocr_text"],
            record=record
        )

        regions = evidence.get("ocr_regions") or []

        # Use spatial company extraction when
        # usable bounding coordinates are available.
        if any(
            region.get("bounds")
            for region in regions
        ):

            spatial_companies = (
                extract_spatial_companies(regions)
            )

            details["companies"] = (
                reconcile_company_evidence(
                    details.get("companies"),
                    spatial_companies
                )
            )

            evidence["company_extraction_method"] = (
                "spatial"
            )

        else:

            evidence["company_extraction_method"] = (
                "text"
            )

        # =====================================
        # SPATIAL PACKAGING FIELD EXTRACTION
        # =====================================

        spatial_fields = extract_spatial_fields(
            regions
        )

        grouped_fields = extract_grouped_fields(
            regions
        )

        field_methods = {}
        field_corrections = []

        for field, value in spatial_fields.items():

            previous = details.get(field)

            if field in grouped_fields:

                details[field] = grouped_fields[field]

                field_methods[field] = "spatial_grouped"

                if previous and previous != details[field]:

                    field_corrections.append({
                        "field": field,
                        "text_value": previous,
                        "spatial_value": details[field]
                    })

            elif value and not previous:

                details[field] = value

                field_methods[field] = "spatial"

            elif previous:

                field_methods[field] = "text"

            else:

                field_methods[field] = "not_detected"

        evidence["field_extraction_methods"] = (
            field_methods
        )

        evidence["spatial_fields"] = spatial_fields

        evidence["field_corrections"] = field_corrections

        evidence["product_details"] = details

    # Merge independently extracted product evidence.

    merged_evidence = merge_product_evidence(
        image_evidence,
        registration_number=registration_number,
        record=record
    )

    product_details = merged_evidence["product_details"]

    field_observations = merged_evidence[
        "field_observations"
    ]

    # Preserve additional packaging conflicts.

    conflicts.extend(
        merged_evidence["conflicts"]
    )

    # =====================================
    # COMPARE PACKAGING AND OFFICIAL RECORD
    # =====================================

    comparison = compare_product_details(
        product_details=product_details,
        record=record,
        extracted_numbers=extracted_numbers,
        manual_number=manual_number
    )

    # =====================================
    # ENHANCED VERIFICATION DECISION
    # =====================================

    legacy_result = result

    result = determine_verdict(
        record=record,
        product_details=product_details,
        comparison=comparison,
        conflicts=conflicts,
        extracted_numbers=extracted_numbers,
        manual_number=manual_number,
        ocr_text=ocr_text,
        legacy_result=legacy_result
    )

    # =====================================
    # DETERMINE SUBMISSION SOURCE
    # =====================================

    scan_source = source or (
        "multi_image"
        if len(paths) > 1
        else "image"
        if paths
        else "manual"
    )

    # =====================================
    # RETURN COMPLETE VERIFICATION RESULT
    # =====================================

    verification_result = {
        "ocr_text": ocr_text,
        "extracted_nrn": extracted_nrn,
        "registration_number": registration_number,
        "record": record,

        "verdict": result.get(
            "verdict",
            "Unverifiable"
        ),

        "reason": result.get(
            "reason",
            "Verification could not be completed."
        ),

        "compared": result.get("compared", False),
        "name_score": result.get("name_score"),
        "maker_score": result.get("maker_score"),
        
        # Enhanced decision information
        "decision_code": result.get("decision_code"),

        "registration_assessment": result.get(
            "registration_assessment", {}
        ),

        "expiry_assessment": result.get(
            "expiry_assessment", {}
        ),

        "evidence_assessment": result.get(
            "evidence_assessment", {}
        ),

        "warnings": result.get(
            "warnings", []
        ),

        "recommended_actions": result.get(
            "recommended_actions", []
        ),

        # Enhanced verification information
        "image_count": len(paths),
        "image_evidence": image_evidence,
        "extracted_numbers": extracted_numbers,
        "manual_number": manual_number,
        "product_details": product_details,
        "comparison": comparison,
        "field_observations": field_observations,
        "conflicts": conflicts
    }

    # =====================================
    # SAVE COMPLETE VERIFICATION RESULT
    # =====================================

    save_scan(
        source=scan_source,
        nrn=registration_number,
        record=record,
        result=verification_result
    )

    return verification_result