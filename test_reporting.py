import streamlit as st
from ui.reporting import show_report_button

st.set_page_config(page_title="MediVerify Reporting Test")

st.title("MediVerify — Reporting Test")

verdict = st.selectbox(
    "Choose a verification result",
    ["Mismatch", "Not found", "Verified"]
)

show_report_button(
    product="Paracetamol Tablets 500mg",
    nrn="A4-9566",
    verdict=verdict,
    reason="The product information does not match the registration record."
)