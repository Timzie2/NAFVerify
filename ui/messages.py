
# ERROR MESSAGE PART.

import streamlit as st
import sqlite3
from storage.history import get_history, DB_PATH

ERROR_MESSAGES = {
    "no_number": (
        "Could not find a NAFDAC number. Retake closer, in good light, "
        "without glare, or type the number."
    ),

    "registry_unreachable": (
        "Could not reach the NAFDAC registry. Check the connection "
        "and try again. This is not a pass."
    ),

    "bad_image": (
        "That image could not be read. Use a jpg or png photo."
    ),

    "unexpected": (
        "Something went wrong. Try again."
    )
}


def get_error_message(error_type):
    return ERROR_MESSAGES.get(
        error_type,
        ERROR_MESSAGES["unexpected"]
    )


def show_error(error_type):
    message = get_error_message(error_type)
    st.error(message)


# REPORT ERROR PART.

NAFDAC_PHONE = "0800-1-NAFDAC (0800-1-623322)"
NAFDAC_CALL_LINK = "tel:08001623322"


def show_report_button(product, nrn, verdict, reason):
    """Show the report option for Mismatch and Not found results."""

    if verdict not in ["Mismatch", "Not found"]:
        return

    if st.button("Report this product", key="report_product"):
        st.session_state["show_report_form"] = True

    if st.session_state.get("show_report_form", False):
        st.subheader("Report this product")

        st.write(f"NAFDAC: {NAFDAC_PHONE}")
        st.markdown(f"[Call NAFDAC]({NAFDAC_CALL_LINK})")

        where_bought = st.text_input(
            "Where did you buy this product?"
        )

        report_message = (
            f"Product name: {product}\n"
            f"Registration number: {nrn}\n"
            f"Verdict reason: {reason}\n"
            f"Where bought: {where_bought}"
        )

        st.text_area(
            "Report message (you can copy this)",
            value=report_message,
            height=150
        )


def show_sidebar_report_link():
    """Keep NAFDAC reporting information available in the sidebar."""

    with st.sidebar:
        st.subheader("Report a product")
        st.write(NAFDAC_PHONE)
        st.markdown(f"[Call NAFDAC]({NAFDAC_CALL_LINK})")


# HISTORY DISPLAY AND CLEAR HISTORY PART.

def show_history():
    st.subheader("Scan History")

    history = get_history(100)

    if history:
        st.dataframe(history, use_container_width=True)
    else:
        st.info("No previous scans found.")

    if st.button("Clear History"):
        st.session_state["confirm_clear"] = True

    if st.session_state.get("confirm_clear", False):
        st.warning("Are you sure you want to clear all scan history?")

        if st.button("Confirm Clear"):
            connection = sqlite3.connect(DB_PATH)
            connection.execute("DELETE FROM scans")
            connection.commit()
            connection.close()

            st.session_state["confirm_clear"] = False
            st.success("History cleared successfully.")
            st.rerun()

        if st.button("Cancel"):
            st.session_state["confirm_clear"] = False
            st.rerun()
