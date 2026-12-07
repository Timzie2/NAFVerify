
import streamlit as st


NAFDAC_PHONE = "0800-1-NAFDAC (0800-1-623322)"
NAFDAC_CALL_LINK = "tel:08001623322"


def show_report_page():

    st.markdown("# :material/report_problem: Report a Suspicious Product")

    st.write(
        "Use this form to prepare a report about a suspicious, "
        "unverifiable or potentially counterfeit medicine."
    )

    st.divider()

    st.subheader("Product Information")

    product_name = st.text_input(
        "Medicine / Product Name",
        placeholder="Enter the medicine name"
    )

    nrn = st.text_input(
        "NAFDAC Registration Number",
        placeholder="Enter the registration number"
    )

    purchase_location = st.text_input(
        "Where did you buy this product?",
        placeholder="Pharmacy, shop, market or online platform"
    )

    issue = st.selectbox(
        "Reason for reporting",
        [
            "Suspicious packaging",
            "Registration number mismatch",
            "Registration number not found",
            "Expired medicine",
            "Suspected counterfeit medicine",
            "Other"
        ]
    )

    description = st.text_area(
        "Additional details",
        placeholder="Describe what you noticed about the product..."
    )

    st.divider()

    st.subheader("Prepare Your Report")

    if st.button(
        "Generate Report",
        use_container_width=True
    ):

        if not product_name.strip():
            st.warning("Please enter the medicine name.")

        elif not description.strip():
            st.warning("Please provide additional details.")

        else:

            report = (
                "MEDIVERIFY PRODUCT REPORT\n\n"
                f"Product: {product_name}\n"
                f"NAFDAC Registration Number: {nrn or 'Not provided'}\n"
                f"Place of Purchase: {purchase_location or 'Not provided'}\n"
                f"Reason: {issue}\n"
                f"Additional Details: {description}\n"
            )

            st.session_state.generated_report = report

    if st.session_state.get("generated_report"):

        st.success("Your report has been prepared.")

        st.text_area(
            "Report Details",
            value=st.session_state.generated_report,
            height=250
        )

        st.info(
            "Copy this report and submit it through an official "
            "NAFDAC reporting channel. MediVerify does not submit "
            "reports directly to NAFDAC."
        )

    st.divider()

    st.subheader("NAFDAC Contact Information")

    st.write(f"**Phone:** {NAFDAC_PHONE}")

    st.markdown(
        f"[Call NAFDAC]({NAFDAC_CALL_LINK})"
    )

    st.markdown(
        "[Visit NAFDAC Official Website](https://nafdac.gov.ng/)"
    )
