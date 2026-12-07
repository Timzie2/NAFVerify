import streamlit as st


def show_report_button(product, nrn, verdict, reason):
    """Allow users to prepare a report for suspicious products."""

    if verdict not in ["Mismatch", "Not found"]:
        return

    st.divider()

    if st.button(
        "⚠️ Report this product",
        key="report_product_button"
    ):
        st.session_state.show_report_form = True

    if st.session_state.get("show_report_form", False):

        st.subheader("Report this product")

        where_bought = st.text_input(
            "Where did you buy this product?",
            key="report_where_bought"
        )

        report_message = (
            f"Product name: {product}\n"
            f"NAFDAC Registration Number: {nrn}\n"
            f"Verification result: {verdict}\n"
            f"Reason: {reason}\n"
            f"Place of purchase: {where_bought}"
        )

        st.text_area(
            "Report details — copy this message",
            value=report_message,
            height=200
        )