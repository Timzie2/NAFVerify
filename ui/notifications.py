
import streamlit as st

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
