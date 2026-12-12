import html

import streamlit as st

from checker.decision import assess_product_usage


# =========================================
# THEME-AWARE VERIFICATION ALERTS
# =========================================

def render_alert(message, severity="info", icon=None):

    icons = {
        "success": "verified",
        "warning": "warning",
        "error": "dangerous",
        "info": "info"
    }

    if severity not in icons:

        severity = "info"

    icon = icon or icons[severity]

    safe_message = html.escape(str(message))

    safe_icon = html.escape(str(icon))

    st.markdown(
        f"""
        <div class="verification-alert {severity}">
            <span class="material-symbols-rounded">
                {safe_icon}
            </span>
            <span>{safe_message}</span>
        </div>
        """,
        unsafe_allow_html=True
    )

# =========================================
# FORMAT DISPLAY VALUES
# =========================================

def format_value(value, fallback="Not available"):

    if value is None or value == "":
        return fallback

    if isinstance(value, dict):

        parts = []

        for key, items in value.items():

            if items:

                label = key.replace("_", " ").title()

                parts.append(
                    f"{label}: {format_value(items)}"
                )

        return "\n".join(parts) or fallback

    if isinstance(value, (list, tuple, set)):

        return ", ".join(
            format_value(item)
            for item in value
        ) or fallback

    return str(value)


# =========================================
# VERIFICATION VERDICT
# =========================================

def render_verdict(result):

    verdict = result.get(
        "verdict", "Unverifiable"
    )

    decision_code = result.get(
        "decision_code"
    )

    registration = result.get(
        "registration_assessment"
    ) or {}

    expiry = result.get(
        "expiry_assessment"
    ) or {}

    warnings = result.get("warnings") or []

    registration_status = registration.get(
        "status", "Unknown"
    )

    reason = result.get(
        "reason",
        "No explanation was provided."
    )

    has_critical_warning = any(
        warning.get("severity") == "critical"
        for warning in warnings
    )

    # =====================================
    # PHYSICAL PRODUCT SAFETY
    # =====================================

    if expiry.get("is_expired") is True:

        render_alert(
            "Expired Product — Do Not Use",
            severity="error",
            icon="dangerous"
        )

        st.caption(
            f"Registration and packaging verdict: {verdict}"
        )

    # =====================================
    # FLAGGED REGISTRATION IDENTIFIERS
    # =====================================

    elif decision_code == "flagged_identifier":

        render_alert(
            "Flagged Registration Number",
            severity="error",
            icon="dangerous"
        )

    # =====================================
    # CONFLICTING PACKAGING EVIDENCE
    # =====================================

    elif decision_code == "conflicting_evidence":

        render_alert(
            "Conflicting Product Evidence",
            severity="warning",
            icon="warning"
        )

    # =====================================
    # REGISTRATION SERVICE AVAILABILITY
    # =====================================

    elif decision_code == "registration_unavailable":

        render_alert(
            "Registration Service Unavailable",
            severity="warning",
            icon="cloud_off"
        )

    elif verdict == "Not found":

        render_alert(
            "Registration Record Not Found",
            severity="warning",
            icon="search_off"
        )

    # =====================================
    # PRIMARY PACKAGING MISMATCH
    # =====================================

    elif decision_code == "primary_evidence_mismatch":

        render_alert(
            "Packaging Mismatch",
            severity="error",
            icon="cancel"
        )

    # =====================================
    # REGISTRATION VALIDITY
    # =====================================

    elif registration_status == "Expired":

        render_alert(
            "Registration Expired",
            severity="error",
            icon="event_busy"
        )

    elif registration_status == "Inactive":

        render_alert(
            "Registration Inactive",
            severity="error",
            icon="cancel"
        )

    elif registration_status == "Under renewal":

        render_alert(
            "Registration Under Renewal",
            severity="warning",
            icon="pending"
        )

    elif decision_code == "registration_not_active":

        render_alert(
            "Registration Validity Unconfirmed",
            severity="warning",
            icon="help"
        )

    # =====================================
    # SUPPORTING EVIDENCE
    # =====================================

    elif decision_code == "supporting_evidence_mismatch":

        render_alert(
            "Supporting Evidence Discrepancy",
            severity="warning",
            icon="warning"
        )

    # =====================================
    # SUCCESSFUL VERIFICATION
    # =====================================

    elif verdict == "Verified":

        if has_critical_warning:

            render_alert(
                "Matching Record — Safety Warning",
                severity="warning"
            )

        else:

            render_alert(
                "Registration and Packaging Match",
                severity="success"
            )

    # =====================================
    # MANUAL REGISTRATION LOOKUP
    # =====================================

    elif (
        decision_code == "insufficient_evidence"
        and registration_status == "Active"
        and result.get("manual_number")
        and result.get("image_count") == 0
        and not result.get("ocr_text")
        and not has_critical_warning
    ):

        render_alert(
            "Registration Record Found",
            severity="info",
            icon="fact_check"
        )

        reason = (
            "An active registration record was found "
            "in Greenbook. Upload clear product images "
            "to compare the physical packaging against "
            "the official registration information."
        )

    # =====================================
    # INSUFFICIENT VERIFICATION EVIDENCE
    # =====================================

    elif decision_code == "insufficient_evidence":

        render_alert(
            "Insufficient Verification Evidence",
            severity="warning",
            icon="info"
        )

    # =====================================
    # FALLBACK VERDICTS
    # =====================================

    elif verdict == "Mismatch":

        render_alert(
            "Verification Mismatch",
            severity="error",
            icon="cancel"
        )

    else:

        render_alert(
            "Unable to Verify",
            severity="warning",
            icon="info"
        )

    st.write(reason)

    st.caption(
        "Registration and packaging checks do not "
        "guarantee physical product authenticity or safety."
    )


# =========================================
# REGISTRATION AND PRODUCT EXPIRY
# =========================================

def render_assessments(result):

    registration = result.get(
        "registration_assessment"
    ) or {}

    expiry = result.get(
        "expiry_assessment"
    ) or {}

    st.markdown("#### Verification Assessments")

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            st.caption("REGISTRATION VALIDITY")

            status = registration.get(
                "status", "Unknown"
            )

            if status == "Active":

                render_alert(
                    status,
                    severity="success"
                )

            elif status in {"Expired", "Inactive"}:

                render_alert(
                    status,
                    severity="error",
                    icon="cancel"
                )

            else:

                render_alert(
                    status,
                    severity="warning"
                )

            st.caption(
                "Registration expiry: "
                + format_value(
                    registration.get("expiry_date")
                )
            )

    with col2:

        with st.container(border=True):

            st.caption("PHYSICAL PRODUCT EXPIRY")

            status = expiry.get(
                "status", "Unknown"
            )

            if status == "Expired":

                render_alert(
                    status,
                    severity="error",
                    icon="event_busy"
                )

            elif status == "Not expired":

                render_alert(
                    status,
                    severity="info",
                    icon="event_available"
                )

            else:

                render_alert(
                    status,
                    severity="warning",
                    icon="event_busy"
                )

            st.caption(
                "Detected expiry: "
                + format_value(
                    expiry.get("raw_expiry"),
                    "Not detected"
                )
            )


# =========================================
# VERIFICATION WARNINGS
# =========================================

def render_warnings(result):

    warnings = result.get("warnings") or []

    if not warnings:

        return

    st.markdown("#### Verification Warnings")

    severity_map = {
        "critical": "error",
        "warning": "warning",
        "info": "info"
    }

    for warning in warnings:

        render_alert(
            message=warning.get(
                "message",
                "Further review is required."
            ),
            severity=severity_map.get(
                warning.get("severity"),
                "info"
            )
        )


# =========================================
# OFFICIAL PRODUCT INFORMATION
# =========================================

def render_official_information(result):

    record = result.get("record") or {}

    st.markdown("#### Official Registration Information")

    if record.get("found") is not True:

        st.info(
            "No confirmed official registration record "
            "is available for this verification."
        )

        return

    fields = [
        ("Product Name", "name"),
        ("Registered Applicant", "applicant"),
        ("NAFDAC Registration Number", "nrn"),
        ("Registration Status", "status"),
        ("Registration Expiry", "expiry"),
        ("Product Category", "category"),
        ("Active Ingredients", "ingredients"),
        ("Product Strength", "strength"),
        ("Dosage Form", "dosage_form"),
        ("Pack Size", "pack_size"),
        ("Administration Route", "route")
    ]

    with st.container(border=True):

        for label, key in fields:

            label_col, value_col = st.columns([2, 3])

            with label_col:

                st.caption(label)

            with value_col:

                st.text(
                    format_value(record.get(key))
                )

    with st.expander("Additional Registration Details"):

        for label, key in [
            ("Approval Date", "approval_date"),
            ("Composition", "composition"),
            ("Product Description", "description"),
            ("Manufacturer ID", "manufacturer_id")
        ]:

            st.markdown(f"**{label}**")

            st.text(
                format_value(record.get(key))
            )

    st.caption(
        "The registered applicant is not necessarily "
        "the physical product manufacturer."
    )


# =========================================
# OFFICIAL PRODUCT DOCUMENTATION
# =========================================

def render_product_document(result):

    record = result.get("record") or {}

    if record.get("found") is not True:

        return

    smpc_url = record.get("smpc_url")

    if not isinstance(smpc_url, str):

        return

    if not smpc_url.startswith(
        "https://admin.greenbook.nafdac.gov.ng/"
    ):

        return

    st.markdown("#### Official Product Documentation")

    with st.container(border=True):

        st.markdown(
            """
            <div class="product-document">
                <div class="product-document-icon">
                    <span class="material-symbols-rounded">
                        description
                    </span>
                </div>
                <div>
                    <div class="product-document-title">
                        Summary of Product Characteristics
                    </div>
                    <div class="product-document-description">
                        Official pharmaceutical reference
                        information, including composition,
                        indications, precautions and storage
                        requirements.
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption("Source: NAFDAC Greenbook · PDF document")

        st.link_button(
            "View Official Product Document",
            smpc_url,
            icon=":material/open_in_new:",
            width="stretch"
        )

        st.caption(
            "This document describes the registered product. "
            "It does not certify the authenticity of the "
            "individual package scanned."
        )

# =========================================
# DETECTED PACKAGING INFORMATION
# =========================================

def render_packaging_information(result):

    details = result.get("product_details") or {}

    st.markdown("#### Detected Packaging Information")

    if not result.get("image_count"):

        st.info(
            "No product images were submitted."
        )

        return

    extracted_numbers = result.get(
        "extracted_numbers"
    ) or []

    fields = [
        (
            "Detected Registration Number",
            extracted_numbers
        ),
        (
            "Batch Number",
            details.get("batch_number")
        ),
        (
            "Manufacturing Date",
            details.get("manufacturing_date")
        ),
        (
            "Product Expiry Date",
            details.get("expiry_date")
        )
    ]

    with st.container(border=True):

        for label, value in fields:

            label_col, value_col = st.columns([2, 3])

            with label_col:

                st.caption(label)

            with value_col:

                st.text(
                    format_value(
                        value,
                        "Not detected or unresolved"
                    )
                )

    with st.expander("Additional Packaging Evidence"):

        for label, key in [
            ("Strength Candidates", "strengths"),
            ("Dosage Form Candidates", "dosage_forms"),
            ("Route Candidates", "routes"),
            ("Pack Size Candidates", "pack_sizes"),
            ("Detected Companies", "companies")
        ]:

            st.markdown(f"**{label}**")

            st.text(
                format_value(
                    details.get(key),
                    "Not detected"
                )
            )


# =========================================
# EVIDENCE COVERAGE SUMMARY
# =========================================

def render_evidence_summary(result):

    comparison = result.get("comparison") or {}

    summary = comparison.get("summary") or {}

    overall = summary.get("overall") or {}

    primary = summary.get("primary") or {}

    st.markdown("#### Evidence Summary")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Matched Fields",
            overall.get("matched", 0)
        )

        st.metric(
            "Not Detected",
            overall.get("not_detected", 0)
        )

    with col2:

        st.metric(
            "Mismatched Fields",
            overall.get("mismatched", 0)
        )

        st.metric(
            "Not Comparable",
            overall.get("not_comparable", 0)
        )

    st.caption("Primary evidence")

    total = primary.get("total", 0)

    matched = primary.get("matched", 0)

    st.progress(
        min(matched / total, 1.0) if total else 0.0,
        text=f"{matched} of {total} primary fields matched"
    )

    coverage = overall.get("coverage")

    if coverage is not None:

        st.caption(
            f"Comparable evidence coverage: {coverage:.1f}%"
        )

    else:

        st.caption(
            "Comparable evidence coverage: Not available"
        )

    st.caption(
        "Evidence coverage measures resolved comparisons, "
        "not product authenticity or OCR accuracy."
    )


# =========================================
# FIELD COMPARISON TABLES
# =========================================

def render_comparison_table(comparisons):

    if not comparisons:

        render_alert(
            "No comparison information available.",
            severity="info"
        )

        return

    status_config = {
        "Matched": ("matched", "check_circle"),
        "Mismatch": ("mismatch", "cancel"),
        "Not detected": ("not-detected", "search_off"),
        "Not comparable": ("not-comparable", "info")
    }

    for item in comparisons:

        status = item.get(
            "status", "Not comparable"
        )

        status_class, status_icon = status_config.get(
            status,
            ("not-comparable", "info")
        )

        label = html.escape(
            str(item.get("label") or item.get("field") or "Field")
        )

        detected = html.escape(
            format_value(
                item.get("detected"),
                "Not detected"
            )
        )

        official = html.escape(
            format_value(
                item.get("official"),
                "Not available"
            )
        )

        reason = html.escape(
            str(item.get("reason") or "")
        )

        safe_status = html.escape(status)

        st.markdown(
            f"""
            <div class="evidence-card">
                <div class="evidence-card-header">
                    <span class="evidence-field-name">
                        {label}
                    </span>
                    <span class="evidence-status {status_class}">
                        <span class="material-symbols-rounded"
                              style="font-size:16px">
                            {status_icon}
                        </span>
                        {safe_status}
                    </span>
                </div>
                <div class="evidence-values">
                    <div class="evidence-value">
                        <div class="evidence-value-label">
                            Detected
                        </div>
                        <div class="evidence-value-text">{detected}</div>
                    </div>
                    <div class="evidence-value">
                        <div class="evidence-value-label">
                            Official
                        </div>
                        <div class="evidence-value-text">{official}</div>
                    </div>
                </div>
                <div class="evidence-explanation">
                    {reason}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


def render_comparisons(result):

    comparison = result.get("comparison") or {}

    st.markdown("#### Detailed Evidence Comparison")

    with st.expander(
        "Primary Evidence",
        expanded=False
    ):

        render_comparison_table(
            comparison.get("primary_comparisons", [])
        )

    with st.expander("Supporting Evidence"):

        render_comparison_table(
            comparison.get("supporting_comparisons", [])
        )

    with st.expander("Additional Information"):

        informational_fields = [
            item
            for item in comparison.get(
                "informational_fields", []
            )
            if item.get("field") != "smpc_url"
        ]

        render_comparison_table(
            informational_fields
        )


# =========================================
# CONFLICTING EVIDENCE
# =========================================

def render_conflicts(result):

    conflicts = result.get("conflicts") or []

    if not conflicts:
        return

    st.markdown("#### Conflicting Packaging Evidence")

    for conflict in conflicts:

        with st.container(border=True):

            field = conflict.get(
                "field", "Unknown"
            ).replace("_", " ").title()

            st.markdown(f"**{field}**")

            st.warning(
                conflict.get(
                    "reason",
                    "Conflicting values detected."
                )
            )

            st.text(
                format_value(
                    conflict.get("values")
                )
            )

            for observation in conflict.get(
                "observations", []
            ):

                st.caption(
                    f"Image {observation.get('image_number')}"
                )

                st.text(
                    format_value(
                        observation.get("value")
                    )
                )


# =========================================
# INDIVIDUAL IMAGE EVIDENCE
# =========================================

def render_image_evidence(result):

    images = result.get("image_evidence") or []

    if not images:
        return

    st.markdown("#### Individual Image Evidence")

    st.caption(
        f"{len(images)} product image(s) processed independently."
    )

    for index, evidence in enumerate(images, start=1):

        image_number = evidence.get(
            "image_number", index
        )

        details = evidence.get(
            "product_details"
        ) or {}

        with st.expander(f"Image {image_number}"):

            fields = [
                (
                    "Registration Number",
                    evidence.get("registration_number")
                ),
                (
                    "Batch Number",
                    details.get("batch_number")
                ),
                (
                    "Manufacturing Date",
                    details.get("manufacturing_date")
                ),
                (
                    "Expiry Date",
                    details.get("expiry_date")
                ),
                (
                    "Strength Candidates",
                    details.get("strengths")
                ),
                (
                    "Dosage Forms",
                    details.get("dosage_forms")
                ),
                (
                    "Administration Routes",
                    details.get("routes")
                ),
                (
                    "Pack Sizes",
                    details.get("pack_sizes")
                ),
                (
                    "Detected Companies",
                    details.get("companies")
                ),
                (
                    "Company Extraction Method",
                    evidence.get("company_extraction_method")
                )
            ]

            for label, value in fields:

                st.markdown(f"**{label}**")

                st.text(
                    format_value(value, "Not detected")
                )

            st.markdown("**Original OCR Text**")

            st.text_area(
                "Extracted text",
                value=evidence.get("ocr_text") or "",
                height=180,
                disabled=True,
                key=f"verification_image_ocr_{index}"
            )


# =========================================
# RECOMMENDED USER ACTIONS
# =========================================

def render_recommended_actions(result):

    actions = result.get(
        "recommended_actions"
    ) or []

    if not actions:
        return

    st.markdown("#### Recommended Actions")

    with st.container(border=True):

        for index, action in enumerate(
            actions, start=1
        ):

            st.write(f"{index}. {action}")

# =========================================
# PRODUCT USAGE RECOMMENDATION
# =========================================

def render_usage_recommendation(result):

    recommendation = assess_product_usage(result)

    st.markdown("#### Product Usage Recommendation")

    with st.container(border=True):

        render_alert(
            recommendation["title"],
            severity=recommendation["severity"],
            icon=recommendation["icon"]
        )

        st.write(
            recommendation["message"]
        )

        st.caption(
            "Verification results do not guarantee "
            "physical product authenticity, quality or safety. "
            "For prescribed medication, consult your "
            "pharmacist or prescriber before interrupting treatment."
        )


# =========================================
# COMPLETE VERIFICATION RESULTS INTERFACE
# =========================================

def render_verification_results(result):

    render_verdict(result)

    render_usage_recommendation(result)

    render_assessments(result)

    render_warnings(result)

    render_recommended_actions(result)

    render_official_information(result)

    render_product_document(result)

    render_packaging_information(result)

    render_evidence_summary(result)

    render_comparisons(result)

    render_conflicts(result)

    render_image_evidence(result)