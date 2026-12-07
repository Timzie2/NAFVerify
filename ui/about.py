
import streamlit as st


def show_about():

    st.markdown("# :material/shield: About NAFVerify")

    st.write(
        "NAFVerify is an independent product verification application "
        "designed to help users check product registration information "
        "against available NAFDAC records."
    )

    st.divider()

    st.subheader("Our Project")

    st.write(
        "NAFVerify aims to make product registration checks more "
        "accessible by combining image-based text extraction, "
        "registration record lookup and an easy-to-use interface."
    )

    st.divider()

    st.subheader("Project Objectives")

    st.markdown("""
    - Make NAFDAC product registration checks easier.
    - Extract NAFDAC registration numbers from product images.
    - Compare product information with available registration records.
    - Help users identify registration mismatches.
    - Maintain a history of verification attempts.
    - Provide a way to prepare reports about suspicious products.
    """)

    st.divider()

    st.subheader("Key Features")

    features = [
        (":material/photo_camera:", "Image Scanning",
         "Upload or capture product packaging."),
        (":material/search:", "Registration Lookup",
         "Check available NAFDAC registration records."),
        (":material/verified:", "Verification Results",
         "Display the outcome of registration checks."),
        (":material/history:", "Scan History",
         "Review previous verification attempts."),
        (":material/report_problem:", "Product Reporting",
         "Prepare reports about suspicious products."),
        (":material/menu_book:", "NAFDAC Information",
         "Learn about product registration and safety.")
    ]

    for icon, title, description in features:
        with st.container(border=True):
            st.markdown(f"{icon} **{title}**")
            st.write(description)

    st.divider()

    st.subheader("How NAFVerify Works")

    st.markdown("""
    1. The user uploads or captures a product image.
    2. OCR extracts relevant text from the image.
    3. The system identifies the NAFDAC registration number.
    4. The registration number is checked against available records.
    5. The system displays the verification result.
    6. The verification attempt can be saved in scan history.
    """)

    st.divider()

    st.subheader("Project Information")

    st.write("**Project:** NAFVerify")
    st.write("**Focus:** NAFDAC Product Registration Verification")
    st.write("**Programme:** NCAIR Data Science Advanced Cohort 40")

    st.divider()

    st.subheader("Disclaimer")

    st.warning(
        "NAFVerify is an independent educational project and is not "
        "an official NAFDAC application. A matching registration "
        "record does not guarantee that a physical product package "
        "is genuine. Always consult NAFDAC or the appropriate "
        "regulatory authority when in doubt."
    )

    st.caption(
        "NAFVerify — Your Trusted Product Verification Platform."
    )
