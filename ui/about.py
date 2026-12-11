import streamlit as st

from ui.verification_results import render_alert


def show_about():

    st.markdown("# :material/shield: About NAFVerify")

    st.write(
        "NAFVerify is an independent OCR-powered product "
        "registration verification application designed to "
        "help users assess product packaging against "
        "available NAFDAC registration records."
    )

    st.divider()

    st.subheader("Our Project")

    st.write(
        "NAFVerify combines deep learning-based optical "
        "character recognition, structured information "
        "extraction, registration record retrieval and "
        "evidence-based verification decisions."
    )

    st.write(
        "The application aims to make registration checks "
        "more accessible while helping users identify "
        "potential packaging discrepancies and safety concerns."
    )

    st.divider()

    st.subheader("Project Objectives")

    st.markdown("""
    - Simplify access to available NAFDAC registration records.
    - Extract structured information from product packaging.
    - Support verification using multiple product images.
    - Compare detected evidence against registration records.
    - Identify conflicting packaging information.
    - Assess registration validity and physical product expiry.
    - Provide understandable results and recommended actions.
    - Support scan history and suspicious product reporting.
    """)

    st.divider()

    st.subheader("Key Features")

    features = [
        (
            "photo_camera",
            "Multiple Image Verification",
            "Upload up to two images of the same product "
            "or capture an image using your camera."
        ),
        (
            "document_scanner",
            "Intelligent Text Extraction",
            "Extract packaging text using pretrained "
            "PaddleOCR PP-OCRv5 Mobile models."
        ),
        (
            "search",
            "Registration Record Lookup",
            "Retrieve available product registration "
            "information from NAFDAC Greenbook."
        ),
        (
            "fact_check",
            "Structured Evidence Comparison",
            "Compare product identity, ingredients, strength, "
            "dosage form and supporting packaging information."
        ),
        (
            "rule",
            "Conflict Detection",
            "Identify conflicting registration numbers, "
            "batch numbers and dates across submitted images."
        ),
        (
            "verified",
            "Enhanced Verification Decisions",
            "Generate evidence-based verdicts, explanations "
            "and registration validity assessments."
        ),
        (
            "event_busy",
            "Product Expiry Assessment",
            "Assess detected physical expiry dates "
            "independently of registration expiry."
        ),
        (
            "description",
            "Official Product Documentation",
            "Access available Summary of Product "
            "Characteristics documents."
        ),
        (
            "recommend",
            "Recommended Actions",
            "Receive guidance based on verification "
            "outcomes and detected warnings."
        ),
        (
            "history",
            "Scan History",
            "Review summaries of previous verification attempts."
        ),
        (
            "report_problem",
            "Product Reporting",
            "Prepare reports about suspicious products "
            "for submission through appropriate channels."
        ),
        (
            "contrast",
            "Adaptive Appearance",
            "Switch between light and dark appearance modes."
        )
    ]

    for icon, title, description in features:

        with st.container(border=True):

            st.markdown(
                f":material/{icon}: **{title}**"
            )

            st.write(description)

    st.divider()

    st.subheader("How NAFVerify Works")

    workflow = [
        (
            "Image Acquisition",
            "Upload or capture product packaging, "
            "or enter a registration number manually."
        ),
        (
            "Image Preprocessing",
            "Correct image orientation and resize "
            "large images where necessary."
        ),
        (
            "OCR Processing",
            "Extract text using pretrained "
            "PaddleOCR recognition models."
        ),
        (
            "Information Extraction",
            "Identify registration numbers, batch numbers, "
            "dates and other packaging evidence."
        ),
        (
            "Registration Lookup",
            "Retrieve the corresponding available "
            "NAFDAC Greenbook registration record."
        ),
        (
            "Evidence Integration",
            "Combine evidence from submitted images "
            "and identify conflicting values."
        ),
        (
            "Evidence Comparison",
            "Compare primary and supporting packaging "
            "information against the registration record."
        ),
        (
            "Decision and Safety Assessment",
            "Evaluate registration validity, physical expiry, "
            "evidence sufficiency and detected discrepancies."
        ),
        (
            "Results Presentation",
            "Display verification outcomes, detailed evidence, "
            "warnings and recommended actions."
        ),
        (
            "Scan History",
            "Store a summary of the verification attempt."
        )
    ]

    for index, (title, description) in enumerate(
        workflow, start=1
    ):

        st.markdown(f"**{index}. {title}**")

        st.write(description)

    st.divider()

    st.subheader("Technology Stack")

    technologies = [
        ("Python", "Application and verification logic"),
        ("Streamlit", "Interactive web interface"),
        ("PaddleOCR", "Optical character recognition"),
        ("PaddlePaddle", "Deep learning inference"),
        ("PP-OCRv5 Mobile", "Text detection and recognition"),
        ("OpenCV and Pillow", "Image preprocessing"),
        ("RapidFuzz", "Text similarity comparison"),
        ("SQLite", "Local history and registration caching"),
        ("NAFDAC Greenbook", "Registration record source"),
        ("Streamlit Community Cloud", "Application hosting")
    ]

    for technology, purpose in technologies:

        st.markdown(f"**{technology}**")

        st.caption(purpose)

    st.divider()

    st.subheader("Project Information")

    with st.container(border=True):

        st.write("**Project:** NAFVerify")

        st.write(
            "**Focus:** OCR-Powered Product Registration Verification"
        )

        st.write(
            "**Programme:** NCAIR Data Science Advanced"
        )

        st.write("**Cohort:** 40")

        st.write("**Group:** 4")

    st.link_button(
        "View Project on GitHub",
        "https://github.com/Timzie2/NAFVerify",
        icon=":material/code:",
        width="stretch"
    )

    st.divider()

    st.subheader("Acknowledgements")

    st.write(
        "Developed collaboratively by Group 4 of the "
        "NCAIR Data Science Advanced programme, Cohort 40."
    )

    st.write(
        "Acknowledgements to NCAIR, NITDA, project "
        "facilitators, participating group members and "
        "the maintainers of the open-source technologies "
        "used in this application."
    )

    st.divider()

    st.subheader("Disclaimer")

    render_alert(
        "NAFVerify is an independent educational project "
        "and is not affiliated with or endorsed by NAFDAC. "
        "A matching registration record does not guarantee "
        "that a physical product is genuine or safe.",
        severity="warning"
    )

    st.caption(
        "NAFVerify - Making product registration "
        "information more accessible."
    )