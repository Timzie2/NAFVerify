from datetime import date, datetime
from calendar import monthrange

from checker.greenbook import norm

from checker.verdict import (
    FAKE_NRNS,
    _fake_in_text,
    _status_kind
)

from checker.comparison import (
    MATCHED,
    MISMATCH,
    NOT_DETECTED,
    NOT_COMPARABLE
)


# =========================================
# VERIFICATION VERDICTS
# =========================================

VERIFIED = "Verified"
VERDICT_MISMATCH = "Mismatch"
NOT_FOUND = "Not found"
UNVERIFIABLE = "Unverifiable"


# =========================================
# REGISTRATION ASSESSMENT STATUS
# =========================================

REGISTRATION_ACTIVE = "Active"
REGISTRATION_INACTIVE = "Inactive"
REGISTRATION_EXPIRED = "Expired"
REGISTRATION_RENEWAL = "Under renewal"
REGISTRATION_UNKNOWN = "Unknown"
REGISTRATION_NOT_FOUND = "Not found"
REGISTRATION_UNAVAILABLE = "Unavailable"


# =========================================
# PRODUCT EXPIRY STATUS
# =========================================

PRODUCT_NOT_EXPIRED = "Not expired"
PRODUCT_EXPIRED = "Expired"
PRODUCT_EXPIRY_UNKNOWN = "Unknown"
PRODUCT_EXPIRY_INVALID = "Invalid"


# =========================================
# EVIDENCE ASSESSMENT STATUS
# =========================================

EVIDENCE_SUFFICIENT = "Sufficient"
EVIDENCE_INSUFFICIENT = "Insufficient"
EVIDENCE_CONFLICTING = "Conflicting"
EVIDENCE_CONTRADICTORY = "Contradictory"


# =========================================
# WARNING SEVERITY
# =========================================

SEVERITY_INFO = "info"
SEVERITY_WARNING = "warning"
SEVERITY_CRITICAL = "critical"

# =========================================
# CREATE VERIFICATION DECISION
# =========================================

def create_decision_result(
    verdict=UNVERIFIABLE,
    reason="Verification could not be completed.",
    decision_code="verification_incomplete",
    compared=False,
    name_score=None,
    maker_score=None,
    registration_assessment=None,
    expiry_assessment=None,
    evidence_assessment=None,
    warnings=None,
    recommended_actions=None
):

    return {
        # Backward-compatible verdict fields
        "verdict": verdict,
        "reason": reason,
        "compared": compared,
        "name_score": name_score,
        "maker_score": maker_score,

        # Enhanced decision information
        "decision_code": decision_code,

        "registration_assessment": (
            registration_assessment or {}
        ),

        "expiry_assessment": (
            expiry_assessment or {}
        ),

        "evidence_assessment": (
            evidence_assessment or {}
        ),

        "warnings": list(warnings or []),

        "recommended_actions": list(
            recommended_actions or []
        )
    }

# =========================================
# CREATE STRUCTURED WARNING
# =========================================

def create_warning(
    code,
    message,
    severity=SEVERITY_WARNING,
    field=None
):

    return {
        "code": code,
        "message": message,
        "severity": severity,
        "field": field
    }

# =========================================
# KNOWN COUNTERFEIT IDENTIFIER ASSESSMENT
# =========================================

def assess_known_fake_identifiers(
    extracted_numbers=None,
    manual_number=None,
    record=None,
    ocr_text=None
):

    record = record or {}

    flagged_identifiers = []
    observations = []

    # Collect registration number candidates.

    candidates = [
        *[
            (number, "extracted")
            for number in (extracted_numbers or [])
        ],
        (manual_number, "manual"),
        (record.get("nrn"), "official_record")
    ]

    # Check submitted and detected identifiers.

    for number, source in candidates:

        if not number:
            continue

        normalized_number = norm(str(number))

        if normalized_number in FAKE_NRNS:

            if normalized_number not in flagged_identifiers:

                flagged_identifiers.append(
                    normalized_number
                )

            observations.append({
                "registration_number": normalized_number,
                "source": source
            })

    # Check the complete OCR text for additional
    # flagged identifiers and possible OCR slips.

    text_match = _fake_in_text(
        ocr_text or ""
    )

    if text_match:

        if text_match not in flagged_identifiers:

            flagged_identifiers.append(text_match)

        observations.append({
            "registration_number": text_match,
            "source": "ocr_text"
        })

    # Generate structured warnings.

    warnings = []

    for number in flagged_identifiers:

        warnings.append(
            create_warning(
                code="flagged_registration_number",
                message=(
                    f"The registration number {number} "
                    "matches an identifier in the application's "
                    "existing counterfeit warning list. "
                    "Confirm with NAFDAC before using "
                    "the product."
                ),
                severity=SEVERITY_CRITICAL,
                field="registration_number"
            )
        )

    return {
        "flagged": bool(flagged_identifiers),
        "flagged_identifiers": flagged_identifiers,
        "observations": observations,
        "warnings": warnings
    }

# =========================================
# PARSE OFFICIAL REGISTRATION DATE
# =========================================

def parse_registration_date(value):

    if not value:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    value = str(value).strip()

    formats = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%d-%m-%Y"
    ]

    for date_format in formats:

        try:

            return datetime.strptime(
                value,
                date_format
            ).date()

        except ValueError:

            continue

    return None

# =========================================
# REGISTRATION STATUS AND EXPIRY ASSESSMENT
# =========================================

def assess_registration(record=None, today=None):

    record = record or {}

    today = today or date.today()

    raw_status = record.get("status")

    raw_expiry = record.get("expiry")

    expiry_date = parse_registration_date(
        raw_expiry
    )

    status_kind = _status_kind(raw_status)

    warnings = []

    expiry_passed = (
        expiry_date < today
        if expiry_date is not None
        else None
    )

    # =====================================
    # RECORD AVAILABILITY
    # =====================================

    if record.get("error"):

        status = REGISTRATION_UNAVAILABLE

        reason = (
            "The official registration record "
            "could not be retrieved."
        )

    elif not record.get("nrn"):

        status = REGISTRATION_UNKNOWN

        reason = (
            "No usable registration number "
            "was available for assessment."
        )

    elif record.get("found") is False:

        status = REGISTRATION_NOT_FOUND

        reason = (
            "The registration number was not "
            "found in the Greenbook database."
        )

    elif record.get("found") is not True:

        status = REGISTRATION_UNKNOWN

        reason = (
            "The registration record could "
            "not be confirmed."
        )

    # =====================================
    # REGISTRATION STATUS
    # =====================================

    elif status_kind == "bad":

        if "expired" in str(raw_status).casefold():

            status = REGISTRATION_EXPIRED

        else:

            status = REGISTRATION_INACTIVE

        reason = (
            f"The official registration status "
            f"is recorded as {raw_status}."
        )

    elif status_kind == "renewal":

        status = REGISTRATION_RENEWAL

        if expiry_passed is True:

            reason = (
                "The recorded registration expiry date "
                "has passed, and the official registration "
                "is currently recorded as undergoing renewal. "
                "Current registration validity cannot be confirmed."
            )

        else:

            reason = (
                "The official registration is currently "
                "recorded as undergoing renewal. "
                "Confirm its current validity with NAFDAC."
            )

    elif expiry_passed is True:

        status = REGISTRATION_EXPIRED

        reason = (
            "The official registration expiry "
            "date has passed."
        )

    elif status_kind == "active":

        if expiry_date is None:

            status = REGISTRATION_UNKNOWN

            reason = (
                "The registration is listed as active, "
                "but its expiry date could not "
                "be confirmed."
            )

        else:

            status = REGISTRATION_ACTIVE

            reason = (
                "The official registration is active "
                "and its recorded expiry date "
                "has not passed."
            )

    else:

        status = REGISTRATION_UNKNOWN

        reason = (
            "The official registration status "
            "could not be established."
        )

    # =====================================
    # REGISTRATION WARNINGS
    # =====================================

    if status == REGISTRATION_INACTIVE:

        warnings.append(
            create_warning(
                code="registration_inactive",
                message=reason,
                severity=SEVERITY_CRITICAL,
                field="registration_status"
            )
        )

    elif status == REGISTRATION_EXPIRED:

        warnings.append(
            create_warning(
                code="registration_expired",
                message=reason,
                severity=SEVERITY_CRITICAL,
                field="registration_expiry"
            )
        )

    elif status == REGISTRATION_RENEWAL:

        warnings.append(
            create_warning(
                code="registration_under_renewal",
                message=(
                    "Registration renewal is in progress. "
                    "Confirm the current registration "
                    "validity with NAFDAC."
                ),
                severity=SEVERITY_WARNING,
                field="registration_status"
            )
        )

    elif status != REGISTRATION_ACTIVE:

        warnings.append(
            create_warning(
                code="registration_not_confirmed",
                message=reason,
                severity=SEVERITY_WARNING,
                field="registration_status"
            )
        )

    # Preserve expiry warnings during renewal
    # or other inactive registration conditions.

    if (
        record.get("found") is True
        and expiry_passed is True
        and status != REGISTRATION_EXPIRED
    ):

        warnings.append(
            create_warning(
                code="recorded_expiry_passed",
                message=(
                    "The recorded registration expiry "
                    "date has passed. Confirm the "
                    "current validity with NAFDAC."
                ),
                severity=SEVERITY_WARNING,
                field="registration_expiry"
            )
        )

    # =====================================
    # RETURN REGISTRATION ASSESSMENT
    # =====================================

    return {
        "status": status,
        "reason": reason,

        "record_found": (
            record.get("found") is True
        ),

        "registration_number": record.get("nrn"),

        "raw_status": raw_status,
        "status_kind": status_kind,

        "raw_expiry": raw_expiry,

        "expiry_date": (
            expiry_date.isoformat()
            if expiry_date is not None
            else None
        ),

        "expiry_passed": expiry_passed,

        "assessed_on": today.isoformat(),

        "is_active": (
            status == REGISTRATION_ACTIVE
        ),

        "warnings": warnings
    }

# =========================================
# PHYSICAL PRODUCT EXPIRY ASSESSMENT
# =========================================

def assess_product_expiry(product_details=None, today=None):

    product_details = product_details or {}
    today = today or date.today()

    raw_expiry = product_details.get("expiry_date")

    expiry_date = None
    warnings = []

    if not raw_expiry:

        status = PRODUCT_EXPIRY_UNKNOWN

        reason = (
            "The product expiry date could not be detected."
        )

    else:

        try:

            parsed = datetime.strptime(
                str(raw_expiry).strip().upper(),
                "%b-%Y"
            )

            expiry_date = date(
                parsed.year,
                parsed.month,
                monthrange(parsed.year, parsed.month)[1]
            )

        except ValueError:

            expiry_date = None

        if expiry_date is None:

            status = PRODUCT_EXPIRY_INVALID

            reason = (
                "The detected product expiry date "
                "could not be interpreted."
            )

        elif expiry_date < today:

            status = PRODUCT_EXPIRED

            reason = (
                "The detected physical product expiry "
                "date has passed. Do not use this product."
            )

        else:

            status = PRODUCT_NOT_EXPIRED

            reason = (
                "The detected product expiry date "
                "has not passed."
            )

    if status == PRODUCT_EXPIRED:

        warnings.append(
            create_warning(
                code="product_expired",
                message=reason,
                severity=SEVERITY_CRITICAL,
                field="expiry_date"
            )
        )

    elif status != PRODUCT_NOT_EXPIRED:

        warnings.append(
            create_warning(
                code="product_expiry_not_confirmed",
                message=reason,
                severity=SEVERITY_WARNING,
                field="expiry_date"
            )
        )

    return {
        "status": status,
        "reason": reason,
        "raw_expiry": raw_expiry,
        "expiry_date": (
            expiry_date.isoformat()
            if expiry_date is not None
            else None
        ),
        "assessed_on": today.isoformat(),
        "is_expired": (
            True if status == PRODUCT_EXPIRED
            else False if status == PRODUCT_NOT_EXPIRED
            else None
        ),
        "warnings": warnings
    }

# =========================================
# PRIMARY EVIDENCE ASSESSMENT
# =========================================

def assess_primary_evidence(comparison=None):

    comparison = comparison or {}

    primary = comparison.get(
        "primary_comparisons", []
    )

    matched = []
    mismatched = []
    not_detected = []
    not_comparable = []

    for item in primary:

        field = item["field"]
        status = item["status"]

        if status == MATCHED:

            matched.append(field)

        elif status == MISMATCH:

            mismatched.append(field)

        elif status == NOT_DETECTED:

            not_detected.append(field)

        elif status == NOT_COMPARABLE:

            not_comparable.append(field)

    required_fields = [
        "registration_number",
        "product_identity"
    ]

    additional_fields = [
        "active_ingredients",
        "strength",
        "dosage_form"
    ]

    required_matched = all(
        field in matched
        for field in required_fields
    )

    additional_matched = [
        field
        for field in additional_fields
        if field in matched
    ]

    additional_comparable = [
        field
        for field in additional_fields
        if field in matched
        or field in mismatched
        or field in not_detected
    ]

    sufficient = (
        comparison.get("record_found") is True
        and required_matched
        and len(additional_matched) >= 2
        and not mismatched
        and all(
            field in matched
            for field in additional_comparable
        )
    )

    if mismatched:

        status = EVIDENCE_CONTRADICTORY

        reason = (
            "One or more primary packaging fields "
            "contradict the official registration record."
        )

    elif sufficient:

        status = EVIDENCE_SUFFICIENT

        reason = (
            "The registration number, product identity "
            "and sufficient additional primary evidence "
            "match the official registration record."
        )

    else:

        status = EVIDENCE_INSUFFICIENT

        reason = (
            "Insufficient primary packaging evidence "
            "was available to establish a reliable match."
        )

    return {
        "status": status,
        "reason": reason,
        "sufficient": sufficient,
        "matched_fields": matched,
        "mismatched_fields": mismatched,
        "not_detected_fields": not_detected,
        "not_comparable_fields": not_comparable,
        "required_fields": required_fields,
        "required_matched": required_matched,
        "additional_matched": additional_matched,
        "additional_comparable": additional_comparable,
        "matched_count": len(matched),
        "mismatched_count": len(mismatched)
    }

# =========================================
# SUPPORTING EVIDENCE ASSESSMENT
# =========================================

def assess_supporting_evidence(comparison=None):

    comparison = comparison or {}

    supporting = comparison.get(
        "supporting_comparisons", []
    )

    matched = []
    mismatched = []
    not_detected = []
    not_comparable = []

    for item in supporting:

        field = item["field"]
        status = item["status"]

        if status == MATCHED:

            matched.append(field)

        elif status == MISMATCH:

            mismatched.append(field)

        elif status == NOT_DETECTED:

            not_detected.append(field)

        elif status == NOT_COMPARABLE:

            not_comparable.append(field)

    return {
        "matched_fields": matched,
        "mismatched_fields": mismatched,
        "not_detected_fields": not_detected,
        "not_comparable_fields": not_comparable,
        "matched_count": len(matched),
        "mismatched_count": len(mismatched),
        "has_supporting_matches": bool(matched),
        "has_supporting_mismatches": bool(mismatched)
    }

# =========================================
# CONFLICT ASSESSMENT
# =========================================

def assess_conflicts(conflicts=None):

    conflicts = list(conflicts or [])

    registration_conflicts = [
        conflict
        for conflict in conflicts
        if conflict.get("field") == "registration_number"
    ]

    packaging_conflicts = [
        conflict
        for conflict in conflicts
        if conflict.get("field") != "registration_number"
    ]

    warnings = [
        create_warning(
            code="conflicting_evidence",
            message=conflict.get(
                "reason",
                "Conflicting packaging evidence was detected."
            ),
            severity=SEVERITY_WARNING,
            field=conflict.get("field")
        )
        for conflict in conflicts
    ]

    return {
        "has_conflicts": bool(conflicts),
        "has_registration_conflicts": bool(
            registration_conflicts
        ),
        "has_packaging_conflicts": bool(
            packaging_conflicts
        ),
        "registration_conflicts": registration_conflicts,
        "packaging_conflicts": packaging_conflicts,
        "conflict_count": len(conflicts),
        "warnings": warnings
    }

# =========================================
# RECOMMENDED USER ACTIONS
# =========================================

def build_recommended_actions(
    verdict,
    decision_code,
    registration_assessment,
    expiry_assessment,
    evidence_assessment
):

    actions = []

    if decision_code == "flagged_identifier":

        actions.extend([
            "Do not use the product until its authenticity is confirmed.",
            "Contact NAFDAC to confirm the flagged registration number.",
            "Retain the packaging and purchase receipt for reporting."
        ])

    elif verdict == VERDICT_MISMATCH:

        actions.extend([
            "Avoid using the product until the discrepancy is resolved.",
            "Confirm the packaging details with NAFDAC.",
            "Consider reporting the suspected product."
        ])

    elif verdict == NOT_FOUND:

        actions.extend([
            "Double-check the NAFDAC registration number.",
            "Confirm the product registration directly with NAFDAC.",
            "Do not assume the product is counterfeit solely because no record was found."
        ])

    elif decision_code == "registration_unavailable":

        actions.extend([
            "Check your internet connection.",
            "Retry the verification when Greenbook is available."
        ])

    elif decision_code == "conflicting_evidence":

        actions.extend([
            "Ensure all uploaded images belong to the same physical product.",
            "Retake clear photographs of the product packaging.",
            "Check the registration number, batch number and printed dates."
        ])

    elif decision_code == "registration_not_active":

        actions.append(
            "Confirm the current registration validity with NAFDAC before use."
        )

    elif verdict == UNVERIFIABLE:

        actions.extend([
            "Upload clear photographs of the front and back of the product.",
            "Ensure the registration number and product details are visible."
        ])

    elif verdict == VERIFIED:

        actions.extend([
            "Confirm the packaging is intact and has not been tampered with.",
            "Purchase products from authorized and reputable suppliers.",
            "Remember that a matching registration record does not guarantee physical authenticity."
        ])

            # Independent registration safety recommendations.

    registration_status = registration_assessment.get(
        "status"
    )

    if registration_status in {
        REGISTRATION_EXPIRED,
        REGISTRATION_INACTIVE
    }:

        actions.insert(
            0,
            "Avoid using the product until its current "
            "registration validity is confirmed with NAFDAC."
        )

    elif registration_status != REGISTRATION_ACTIVE:

        actions.append(
            "Confirm the product registration with "
            "NAFDAC before use."
        )

    # Independent product safety recommendations.

    expiry_status = expiry_assessment.get("status")

    if expiry_status == PRODUCT_EXPIRED:

        actions.insert(
            0,
            "Do not use the expired product."
        )

    elif expiry_status in {
        PRODUCT_EXPIRY_UNKNOWN,
        PRODUCT_EXPIRY_INVALID
    }:

        actions.append(
            "Check the expiry date printed on the physical packaging, where applicable."
        )

    if evidence_assessment.get(
        "supporting", {}
    ).get("has_supporting_mismatches"):

        actions.append(
            "Review the supporting packaging discrepancies before using the product."
        )

    return list(dict.fromkeys(actions))

# =========================================
# PRODUCT USAGE RECOMMENDATION
# =========================================

def assess_product_usage(result):

    registration = (
        result.get("registration_assessment") or {}
    )

    expiry = (
        result.get("expiry_assessment") or {}
    )

    evidence = (
        result.get("evidence_assessment") or {}
    )

    warnings = result.get("warnings") or []

    verdict = result.get("verdict")
    decision_code = result.get("decision_code")

    registration_status = registration.get("status")
    expiry_status = expiry.get("status")

    # Physical product expiry takes priority.

    if (
        expiry_status == PRODUCT_EXPIRED
        or expiry.get("is_expired") is True
    ):

        return {
            "status": "do_not_use",
            "title": "Do Not Use",
            "severity": "error",
            "icon": "dangerous",
            "message": (
                "The detected product expiry date has passed. "
                "Do not use this product. Confirm the printed "
                "expiry date and consult a pharmacist where applicable."
            )
        }

    # Flagged registration identifiers.

    if (
        decision_code == "flagged_identifier"
        or evidence.get(
            "flagged_identifiers", {}
        ).get("flagged")
    ):

        return {
            "status": "do_not_use",
            "title": "Do Not Use Until Confirmed",
            "severity": "error",
            "icon": "gpp_bad",
            "message": (
                "The registration number has been flagged. "
                "Avoid using this product until its "
                "authenticity is confirmed with NAFDAC."
            )
        }

    # Expired or inactive registration.

    if registration_status in {
        REGISTRATION_EXPIRED,
        REGISTRATION_INACTIVE
    }:

        return {
            "status": "use_not_recommended",
            "title": "Use Not Recommended",
            "severity": "error",
            "icon": "gpp_bad",
            "message": (
                f"The product registration is "
                f"{registration_status.lower()}. "
                "Avoid purchasing or using this product "
                "until its current registration validity "
                "has been confirmed with NAFDAC."
            )
        }

    # Significant packaging discrepancies.

    if (
        verdict == VERDICT_MISMATCH
        or evidence.get(
            "primary", {}
        ).get("mismatched_fields")
    ):

        return {
            "status": "use_not_recommended",
            "title": "Use Not Recommended",
            "severity": "error",
            "icon": "gpp_bad",
            "message": (
                "The detected packaging information "
                "contradicts the official registration record. "
                "Avoid using the product until the "
                "discrepancies have been resolved."
            )
        }

    # Unconfirmed registration or packaging evidence.

    if (
        registration_status != REGISTRATION_ACTIVE
        or verdict != VERIFIED
        or evidence.get("sufficient") is not True
        or evidence.get(
            "conflicts", {}
        ).get("has_conflicts")
        or evidence.get(
            "supporting", {}
        ).get("has_supporting_mismatches")
        or any(
            warning.get("severity") == SEVERITY_CRITICAL
            for warning in warnings
        )
    ):

        return {
            "status": "verify_before_use",
            "title": "Verify Before Use",
            "severity": "warning",
            "icon": "warning",
            "message": (
                "The product registration or packaging "
                "information could not be sufficiently "
                "confirmed. Seek further verification "
                "before using this product."
            )
        }

    # Unconfirmed physical product expiry.

    if expiry_status != PRODUCT_NOT_EXPIRED:

        return {
            "status": "check_expiry",
            "title": "Check Expiry Before Use",
            "severity": "warning",
            "icon": "event_busy",
            "message": (
                "The registration and packaging checks "
                "passed, but the physical product expiry "
                "date could not be confirmed. Check the "
                "printed expiry date before use, where applicable."
            )
        }

    # Successful verification with confirmed expiry.

    return {
        "status": "no_detected_concerns",
        "title": "No Detected Verification Concerns",
        "severity": "success",
        "icon": "verified_user",
        "message": (
            "The registration is active, the packaging "
            "information matches the official record, "
            "and the detected product expiry date has "
            "not passed. Follow the product instructions "
            "and applicable professional advice."
        )
    }

# =========================================
# ENHANCED VERIFICATION DECISION ENGINE
# =========================================

def determine_verdict(
    record=None,
    product_details=None,
    comparison=None,
    conflicts=None,
    extracted_numbers=None,
    manual_number=None,
    ocr_text=None,
    legacy_result=None,
    today=None
):

    record = record or {}
    product_details = product_details or {}
    comparison = comparison or {}
    legacy_result = legacy_result or {}

    today = today or date.today()

    # =====================================
    # INDEPENDENT ASSESSMENTS
    # =====================================

    fake_assessment = assess_known_fake_identifiers(
        extracted_numbers=extracted_numbers,
        manual_number=manual_number,
        record=record,
        ocr_text=ocr_text
    )

    registration_assessment = assess_registration(
        record=record,
        today=today
    )

    expiry_assessment = assess_product_expiry(
        product_details=product_details,
        today=today
    )

    primary_assessment = assess_primary_evidence(
        comparison
    )

    supporting_assessment = assess_supporting_evidence(
        comparison
    )

    conflict_assessment = assess_conflicts(
        conflicts
    )

    # =====================================
    # COMBINE EVIDENCE ASSESSMENTS
    # =====================================

    evidence_assessment = {
        "status": primary_assessment["status"],
        "sufficient": primary_assessment["sufficient"],
        "primary": primary_assessment,
        "supporting": supporting_assessment,
        "conflicts": conflict_assessment,
        "flagged_identifiers": fake_assessment
    }

    if conflict_assessment["has_conflicts"]:

        evidence_assessment["status"] = (
            EVIDENCE_CONFLICTING
        )

        evidence_assessment["sufficient"] = False

    # =====================================
    # COLLECT ALL WARNINGS
    # =====================================

    warnings = [
        *fake_assessment["warnings"],
        *registration_assessment["warnings"],
        *expiry_assessment["warnings"],
        *conflict_assessment["warnings"]
    ]

    if primary_assessment["mismatched_fields"]:

        warnings.append(
            create_warning(
                code="primary_evidence_mismatch",
                message=(
                    "One or more primary packaging "
                    "fields contradict the official record."
                ),
                severity=SEVERITY_CRITICAL
            )
        )

    if supporting_assessment["has_supporting_mismatches"]:

        warnings.append(
            create_warning(
                code="supporting_evidence_mismatch",
                message=(
                    "Supporting packaging discrepancies "
                    "require further review."
                ),
                severity=SEVERITY_WARNING
            )
        )

    # =====================================
    # FINAL DECISION PRECEDENCE
    # =====================================

    registration_status = registration_assessment[
        "status"
    ]

    if fake_assessment["flagged"]:

        final_verdict = VERDICT_MISMATCH

        decision_code = "flagged_identifier"

        identifiers = ", ".join(
            fake_assessment["flagged_identifiers"]
        )

        reason = (
            f"The registration identifier(s) {identifiers} "
            "match the application's counterfeit warning list. "
            "Further confirmation with NAFDAC is required."
        )

    elif conflict_assessment["has_conflicts"]:

        final_verdict = UNVERIFIABLE

        decision_code = "conflicting_evidence"

        reason = (
            "Conflicting information was detected "
            "in the submitted packaging evidence. "
            "A reliable verification decision cannot "
            "be established."
        )

    elif registration_status == REGISTRATION_UNAVAILABLE:

        final_verdict = UNVERIFIABLE

        decision_code = "registration_unavailable"

        reason = registration_assessment["reason"]

    elif registration_status == REGISTRATION_NOT_FOUND:

        final_verdict = NOT_FOUND

        decision_code = "registration_not_found"

        reason = (
            "The registration number was not found "
            "in Greenbook. This does not independently "
            "establish that the product is counterfeit."
        )

    elif primary_assessment["mismatched_fields"]:

        final_verdict = VERDICT_MISMATCH

        decision_code = "primary_evidence_mismatch"

        reason = primary_assessment["reason"]

    elif registration_status != REGISTRATION_ACTIVE:

        final_verdict = UNVERIFIABLE

        decision_code = "registration_not_active"

        reason = registration_assessment["reason"]

    elif supporting_assessment["has_supporting_mismatches"]:

        final_verdict = UNVERIFIABLE

        decision_code = "supporting_evidence_mismatch"

        reason = (
            "Supporting packaging discrepancies "
            "require further review before verification."
        )

    elif primary_assessment["sufficient"]:

        final_verdict = VERIFIED

        decision_code = "sufficient_matching_evidence"

        reason = (
            "The official registration is active, "
            "and sufficient primary packaging evidence "
            "matches the registration record. "
            "This confirms packaging consistency, "
            "not guaranteed physical authenticity."
        )

    else:

        final_verdict = UNVERIFIABLE

        decision_code = "insufficient_evidence"

        reason = primary_assessment["reason"]

    # =====================================
    # INDEPENDENT PRODUCT EXPIRY WARNING
    # =====================================

    if expiry_assessment["status"] == PRODUCT_EXPIRED:

        reason += (
            " Warning: The detected physical product "
            "expiry date has passed. Do not use this product."
        )

    # =====================================
    # RECOMMENDED ACTIONS
    # =====================================

    recommended_actions = build_recommended_actions(
        verdict=final_verdict,
        decision_code=decision_code,
        registration_assessment=registration_assessment,
        expiry_assessment=expiry_assessment,
        evidence_assessment=evidence_assessment
    )

    # =====================================
    # RETURN COMPLETE DECISION
    # =====================================

    return create_decision_result(
        verdict=final_verdict,
        reason=reason,
        decision_code=decision_code,
        compared=bool(
            comparison.get("record_found")
            and ocr_text
        ),
        name_score=legacy_result.get("name_score"),
        maker_score=legacy_result.get("maker_score"),
        registration_assessment=registration_assessment,
        expiry_assessment=expiry_assessment,
        evidence_assessment=evidence_assessment,
        warnings=warnings,
        recommended_actions=recommended_actions
    )