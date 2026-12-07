
import streamlit as st


def show_nafdac_info():

    st.title("ⓘ NAFDAC Information")

    st.write(
        "Learn about NAFDAC, medicine registration "
        "and how to check registered pharmaceutical products in Nigeria."
    )

    st.divider()

    # ABOUT NAFDAC
    st.subheader("What is NAFDAC?")

    st.write(
        "The National Agency for Food and Drug Administration "
        "and Control (NAFDAC) is a Nigerian regulatory agency "
        "responsible for regulating and controlling the manufacture, "
        "importation, exportation, distribution, advertisement "
        "and sale of drugs and other regulated products."
    )

    st.divider()

    # MEDICINE REGISTRATION
    st.subheader("Understanding NAFDAC Registration")

    st.write(
        "Medicines intended for sale and use in Nigeria are "
        "required to be registered with NAFDAC, subject to "
        "applicable regulatory requirements."
    )

    st.info(
        "A NAFDAC Registration Number (NRN) identifies a "
        "registered product record. Always check that the "
        "registration details correspond with the medicine "
        "you are examining."
    )

    st.divider()

    # HOW TO CHECK A MEDICINE
    st.subheader("How to Check a Medicine")

    st.markdown("""
    1. Locate the NAFDAC registration number on the medicine package.
    2. Check that the number is readable.
    3. Compare the product name and manufacturer with the registration record.
    4. Check the expiry date and packaging condition.
    5. Consult NAFDAC or a qualified healthcare professional if you have concerns.
    """)

    st.divider()

    # MEDIVERIFY RESULTS
    st.subheader("Understanding MediVerify Results")

    st.success("Verified")
    st.write(
        "The supplied product information matches the registration record."
    )

    st.warning("Mismatch")
    st.write(
        "Some supplied product information does not match the registration record."
    )

    st.error("Not found")
    st.write(
        "No matching registration record was found."
    )

    st.info("Unverifiable")
    st.write(
        "The system could not complete the verification process."
    )

    st.divider()

    # IMPORTANT NOTICE
    st.subheader("Important Safety Notice")

    st.warning(
        "A matching NAFDAC registration number does not guarantee "
        "that the physical medicine package is genuine. Counterfeit "
        "products may copy legitimate registration numbers. "
        "MediVerify provides registration-record checks, not "
        "laboratory authentication."
    )

    st.divider()

    # OFFICIAL RESOURCES
    st.subheader("Official NAFDAC Resources")

    st.markdown(
        "[NAFDAC Official Website](https://nafdac.gov.ng/)"
    )

    st.markdown(
        "[NAFDAC Greenbook — Registered Drug Database]"
        "(https://greenbook.nafdac.gov.ng/)"
    )

    st.markdown(
        "[NAFDAC Drug Registration Information]"
        "(https://nafdac.gov.ng/drugs/)"
    )

    st.caption(
        "MediVerify is an educational project and is not an "
        "official NAFDAC application."
    )
