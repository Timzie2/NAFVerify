import streamlit as st

from ui.verification_results import render_alert


def show_nafdac_info():

    st.markdown("# :material/info: NAFDAC Information")

    st.write(
        "Learn about NAFDAC, product registration, "
        "packaging verification and how to understand "
        "your NAFVerify results."
    )

    st.divider()

    # ABOUT NAFDAC
    st.subheader("What is NAFDAC?")

    st.write(
        "The National Agency for Food and Drug Administration "
        "and Control (NAFDAC) is a Nigerian regulatory agency "
        "responsible for regulating the manufacture, importation, "
        "exportation, distribution, advertisement and sale of "
        "regulated products."
    )

    st.markdown("""
    NAFDAC regulates products including:

    - Medicines and pharmaceutical products.
    - Food and beverages.
    - Cosmetics.
    - Medical devices.
    - Chemicals and other regulated products.
    """)

    st.divider()

    # PRODUCT REGISTRATION
    st.subheader("Understanding NAFDAC Registration")

    st.write(
        "A NAFDAC Registration Number (NRN) identifies a "
        "registered product record. Registration information "
        "should correspond with the product being examined."
    )

    render_alert(
        "A registration number alone does not establish "
        "the authenticity of a physical product.",
        severity="info"
    )

    st.divider()

    # VERIFICATION GUIDE
    st.subheader("How to Verify a Product")

    st.markdown("""
    1. Locate the NAFDAC registration number on the packaging.
    2. Upload one or two clear images of the same product.
    3. Ensure important packaging information is visible.
    4. Select Verify Product to begin processing.
    5. Review the registration and packaging comparisons.
    6. Check the physical expiry date and safety warnings.
    7. Contact NAFDAC if you have unresolved concerns.
    """)

    st.caption(
        "You can also enter a registration number manually. "
        "Manual lookup does not verify physical packaging."
    )

    st.divider()

    # VERIFICATION OUTCOMES
    st.subheader("Understanding NAFVerify Results")

    render_alert(
        "Verified - Registration and Packaging Match",
        severity="success"
    )

    st.write(
        "The registration is active and sufficient primary "
        "packaging evidence satisfies the implemented "
        "matching rules. Physical authenticity is not guaranteed."
    )

    render_alert(
        "Mismatch",
        severity="error",
        icon="cancel"
    )

    st.write(
        "The system detected contradictory evidence or "
        "a flagged registration identifier requiring "
        "further investigation."
    )

    render_alert(
        "Not found",
        severity="warning",
        icon="search_off"
    )

    st.write(
        "No corresponding registration record was retrieved "
        "from the available Greenbook records. This does "
        "not automatically mean the product is counterfeit."
    )

    render_alert(
        "Unverifiable",
        severity="warning",
        icon="info"
    )

    st.write(
        "The available evidence, registration status or "
        "lookup outcome does not support a confirmed "
        "registration and packaging match."
    )

    st.divider()

    # REGISTRATION ASSESSMENT
    st.subheader("Registration Validity")

    st.write(
        "Registration validity describes the status of "
        "the available official registration record."
    )

    registration_statuses = [
        (
            "Active",
            "The available record indicates active registration "
            "within its recorded validity period.",
            "success"
        ),
        (
            "Expired",
            "The recorded registration validity period has passed.",
            "error"
        ),
        (
            "Inactive",
            "The record indicates an inactive or otherwise "
            "unfavourable registration status.",
            "error"
        ),
        (
            "Under renewal",
            "The record indicates an ongoing renewal process. "
            "Current validity requires further confirmation.",
            "warning"
        ),
        (
            "Unknown or unavailable",
            "Registration validity could not be established.",
            "info"
        )
    ]

    for title, description, severity in registration_statuses:

        render_alert(title, severity=severity)

        st.write(description)

    st.divider()

    # PHYSICAL PRODUCT EXPIRY
    st.subheader("Physical Product Expiry")

    st.write(
        "The expiry date printed on a physical product is "
        "different from the expiry date of its registration."
    )

    render_alert(
        "Not expired",
        severity="info",
        icon="event_available"
    )

    st.write(
        "The detected product expiry date has not passed. "
        "This does not independently establish product safety."
    )

    render_alert(
        "Expired - Do Not Use",
        severity="error"
    )

    st.write(
        "The detected physical product expiry date has passed."
    )

    render_alert(
        "Unknown expiry",
        severity="warning",
        icon="event_busy"
    )

    st.write(
        "The expiry date could not be detected or interpreted "
        "reliably. Check the physical packaging directly."
    )

    st.divider()

    # EVIDENCE COMPARISON
    st.subheader("Understanding Verification Evidence")

    with st.expander("Primary Evidence", expanded=True):

        st.write(
            "Primary evidence contains the main fields "
            "used to assess packaging consistency."
        )

        st.markdown("""
        - NAFDAC registration number.
        - Product identity or brand.
        - Active ingredients.
        - Product strength.
        - Dosage form.
        """)

    with st.expander("Supporting Evidence"):

        st.write(
            "Supporting evidence provides additional "
            "context but cannot independently establish "
            "a verified packaging match."
        )

        st.markdown("""
        - Administration route.
        - Pack size.
        - Company information.
        """)

    with st.expander("Additional Information"):

        st.markdown("""
        - Batch number.
        - Manufacturing date.
        - Physical product expiry.
        - Registration status and expiry.
        - Approval date.
        - Product category and composition.
        """)

        st.caption(
            "Some packaging information cannot be compared "
            "directly because the official record does not "
            "contain equivalent fields."
        )

    st.subheader("Evidence Comparison Statuses")

    for title, description, severity in [
        (
            "Matched",
            "The detected evidence satisfies the comparison rule.",
            "success"
        ),
        (
            "Mismatch",
            "Contradictory information was identified.",
            "error"
        ),
        (
            "Not detected",
            "Expected information was not detected or "
            "could not be confirmed from the supplied images.",
            "warning"
        ),
        (
            "Not comparable",
            "Equivalent information is unavailable or "
            "cannot be reliably compared.",
            "info"
        )
    ]:

        render_alert(title, severity=severity)

        st.write(description)

    st.subheader("Evidence Coverage")

    st.write(
        "Evidence coverage describes the proportion of "
        "comparable fields that have a resolved comparison "
        "outcome, including matches and mismatches."
    )

    render_alert(
        "Evidence coverage is not an authenticity score, "
        "OCR accuracy score or probability that a product "
        "is genuine.",
        severity="info"
    )

    st.divider()

    # MULTIPLE IMAGES
    st.subheader("Multiple Image Verification")

    st.write(
        "NAFVerify supports up to two images of the same "
        "product. Each image is processed independently "
        "before the extracted evidence is combined."
    )

    st.write(
        "Conflicting registration numbers, batch numbers "
        "or product dates may prevent a reliable verification."
    )

    st.caption(
        "Use images of the same physical package, "
        "not different packages of the same product."
    )

    st.divider()

    # PRODUCT DOCUMENTATION
    st.subheader("Official Product Documentation")

    st.write(
        "Where available, NAFVerify provides access to "
        "the Summary of Product Characteristics (SmPC) "
        "associated with a registered medicinal product."
    )

    st.markdown("""
    These documents may contain:

    - Pharmaceutical composition.
    - Therapeutic indications.
    - Dosage and administration information.
    - Contraindications and precautions.
    - Storage requirements.
    """)

    st.caption(
        "An SmPC describes the registered medicinal product. "
        "It does not certify the authenticity of an "
        "individual physical package."
    )

    st.divider()

    # IMPORTANT SAFETY NOTICE
    st.subheader("Important Safety Notice")

    render_alert(
        "Counterfeit products may copy legitimate registration "
        "numbers and packaging information. NAFVerify provides "
        "registration and packaging evidence checks, not "
        "laboratory authentication.",
        severity="warning"
    )

    st.write(
        "Do not rely solely on automated verification when "
        "deciding whether a product is genuine or safe. "
        "Consult NAFDAC or an appropriate qualified "
        "professional when in doubt."
    )

    st.divider()

    # OFFICIAL RESOURCES
    st.subheader("Official NAFDAC Resources")

    st.link_button(
        "NAFDAC Official Website",
        "https://nafdac.gov.ng/",
        icon=":material/open_in_new:",
        width="stretch"
    )

    st.link_button(
        "NAFDAC Greenbook",
        "https://greenbook.nafdac.gov.ng/",
        icon=":material/open_in_new:",
        width="stretch"
    )

    st.link_button(
        "NAFDAC Drug Registration Information",
        "https://nafdac.gov.ng/drugs/",
        icon=":material/open_in_new:",
        width="stretch"
    )

    st.caption(
        "NAFVerify is an independent educational project "
        "and is not an official NAFDAC application."
    )