import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import tempfile
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from pipeline import run_pipeline
from storage.history import get_history, clear_history
from ui.notifications import show_error
from ui.reporting import show_report_button
from ui.nafdac_info import show_nafdac_info
from ui.report_page import show_report_page
from ui.about import show_about
import traceback
import re
import html

# Set to True when Groups A and B are integrated
INTEGRATION_READY = True

# =========================================
# PAGE CONFIGURATION
# =========================================

st.set_page_config(
    page_title="NAFVerify | Product Verification",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================
# SESSION STATE
# =========================================

valid_pages = [
    "Verify Product",
    "Scan History",
    "Report Product",
    "NAFDAC Info",
    "About"
]

# Restore page and theme from URL
saved_page = st.query_params.get("page", "Verify Product")
saved_theme = st.query_params.get("theme", "light").lower()

if saved_page not in valid_pages:
    saved_page = "Verify Product"

if saved_theme not in ["light", "dark"]:
    saved_theme = "light"

if "theme" not in st.session_state:
    st.session_state.theme = saved_theme

if "page" not in st.session_state:
    st.session_state.page = saved_page

if "theme_selector" not in st.session_state:
    st.session_state.theme_selector = st.session_state.theme.capitalize()

if "uploaded_image" not in st.session_state:
    st.session_state.uploaded_image = None

if "show_camera" not in st.session_state:
    st.session_state.show_camera = False

if "verification_requested" not in st.session_state:
    st.session_state.verification_requested = False

if "manual_number" not in st.session_state:
    st.session_state.manual_number = ""

if "verification_result" not in st.session_state:
    st.session_state.verification_result = None

if "verification_error" not in st.session_state:
    st.session_state.verification_error = None

# =========================================
# LOAD CUSTOM CSS
# =========================================

css_path = Path("styles/main.css")

if css_path.exists():
    with open(css_path, "r", encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )

# =========================================
# THEME MANAGEMENT
# =========================================

if st.session_state.theme == "dark":

    theme_css = """
    :root {
        --primary: #0B241A;
        --primary-light: #153D2C;
        --accent: #48A878;

        --background: #101A15;
        --surface: #18251E;
        --surface-hover: #22342A;

        --text-primary: #E8F0EA;
        --text-secondary: #A0B2A6;

        --border: #304439;

        --success: #4DBB80;
        --warning: #E8B64D;
        --danger: #F07878;

        --shadow: 0 4px 18px rgba(0,0,0,0.2);
    }
    """

else:

    theme_css = """
    :root {
        --primary: #123D2B;
        --primary-light: #1B5A40;
        --accent: #2E8B57;

        --background: #F5F7F5;
        --surface: #FFFFFF;
        --surface-hover: #EDF3EF;

        --text-primary: #1C2922;
        --text-secondary: #718078;

        --border: #E1E9E3;

        --success: #21865A;
        --warning: #D99A27;
        --danger: #D94C4C;

        --shadow: 0 4px 16px rgba(18,61,43,0.06);
    }
    """

st.markdown(
    f"<style>{theme_css}</style>",
    unsafe_allow_html=True
)

if st.session_state.theme == "dark":
    st.markdown(
        '<div class="dark-theme-marker"></div>',
        unsafe_allow_html=True
    )

# =========================================
# SIDEBAR
# =========================================

with st.sidebar:

    
    # Brand
    st.markdown(
        """
        <div class="brand-container">
            <div class="brand-logo">
                <svg viewBox="0 0 24 24" width="46" height="46"
                     fill="none" stroke="currentColor"
                     stroke-width="1.8" stroke-linecap="round"
                     stroke-linejoin="round">
                    <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z"/>
                    <path d="m9 12 2 2 4-4"/>
                </svg>
            </div>
            <div>
                <div class="brand-name">NAFVerify</div>
                <div class="brand-subtitle">
                    NAFDAC Product Verification
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.markdown(
        '<p class="sidebar-section-title">MENU</p>',
        unsafe_allow_html=True
    )

    navigation = [
        (":material/qr_code_scanner:", "Verify Product"),
        (":material/history:", "Scan History"),
        (":material/report_problem:", "Report Product"),
        (":material/info:", "NAFDAC Info"),
        (":material/menu_book:", "About")
    ]

    for icon, label in navigation:

        if st.button(
            label,
            key=f"nav_{label}",
            icon=icon,
            use_container_width=True,
            type=(
                "primary"
                if st.session_state.page == label
                else "secondary"
            )
        ):
            st.session_state.page = label
            st.query_params["page"] = label
            st.rerun()


    st.markdown("---")

    # Appearance
    st.markdown(
        '<p class="sidebar-section-title">APPEARANCE</p>',
        unsafe_allow_html=True
    )

    selected_theme = st.radio(
        "Choose theme",
        options=["Light", "Dark"],
        horizontal=True,
        index=0 if st.session_state.theme == "light" else 1,
        key="theme_selector",
        label_visibility="collapsed"
    )

    if selected_theme.lower() != st.session_state.theme:
        st.session_state.theme = selected_theme.lower()
        st.query_params["theme"] = selected_theme.lower()
        st.rerun()

    # Sidebar footer
    st.markdown(
        """
        <div class="nafdac-panel">
            <div class="nafdac-icon">🇳🇬</div>
            <div>
                <div class="nafdac-title">
                    NAFDAC Greenbook
                </div>
                <div class="nafdac-description">
                    Registration Data Source
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================
# MEDICINE VERIFICATION PROCESS
# =========================================

def process_verification(image=None, manual_nrn=None, source=None):

    st.session_state.verification_result = None
    st.session_state.verification_error = None

    # Do not run placeholder OCR or lookup functions
    if not INTEGRATION_READY:
        st.session_state.integration_pending = True
        return

    st.session_state.integration_pending = False

    try:

        with st.spinner("Verifying medicine... Please wait."):

            if image is not None:

                # Read uploaded image bytes
                image_bytes = image.getvalue()

                # Validate that the uploaded file is a real image
                try:
                    with Image.open(BytesIO(image_bytes)) as img:
                        img.verify()

                except (UnidentifiedImageError, OSError):
                    raise ValueError(
                        "The uploaded file is not a valid image. "
                        "Please upload a clear JPG, JPEG or PNG image."
                    )

                # Save validated image temporarily
                image_extension = Path(image.name).suffix or ".jpg"

                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=image_extension
                ) as temp_file:

                    temp_file.write(image_bytes)
                    image_path = temp_file.name

                try:

                    result = run_pipeline(
                        image_path,
                        manual_nrn=manual_nrn,
                        source=source)

                finally:
                    Path(image_path).unlink(missing_ok=True)

            else:

                result = run_pipeline(
                    None,
                    manual_nrn=manual_nrn,
                    source="typed")

            st.session_state.verification_result = result
            
    
    except ValueError as error:

        print(f"MediVerify Validation Error: {error}")
        st.session_state.verification_error = "bad_image"

    except Exception as error:

        print(f"MediVerify Error: {error}")
        traceback.print_exc()
        st.session_state.verification_error = "unexpected"


# =========================================
# REUSABLE RESULT ROW
# =========================================

def result_row(icon, label, value):

    icon_column, label_column, value_column = st.columns(
        [0.08, 0.37, 0.55],
        vertical_alignment="center"
    )

    with icon_column:
        st.markdown(f":material/{icon}:")

    with label_column:
        st.markdown(label)

    with value_column:
        st.markdown(f"**{value}**")

    st.divider()


def extract_ocr_fields(ocr_text, registration_number=None):

    fields = {
        "NAFDAC Registration Number": registration_number,
        "Batch Number": None,
        "Manufacturing Date": None,
        "Expiry Date": None
    }

    if not ocr_text:
        return fields

    text = ocr_text.upper()
    text = text.replace("：", ":")
    text = text.replace("（", "(").replace("）", ")")

    # NAFDAC number: reuse the pipeline's extracted value.
    if not fields["NAFDAC Registration Number"]:
        from checker.extract import extract_nrn
        fields["NAFDAC Registration Number"] = extract_nrn(text)

    # Batch number: support a value on the same or following line.
    batch_match = re.search(
        r"BATCH\s*(?:NO\.?|NUMBER)?\s*[:.]?\s*"
        r"([A-Z0-9-]+)",
        text
    )

    if batch_match:
        value = batch_match.group(1).strip()
        if value not in {"NO", "NUMBER"}:
            fields["Batch Number"] = value

        # Supported month names
    months = [
        "JAN", "FEB", "MAR", "APR",
        "MAY", "JUN", "JUL", "AUG",
        "SEP", "OCT", "NOV", "DEC"
    ]

    # Support textual and numerical month-year formats
    date_pattern = (
        r"(?<![\w/.-])"
        r"(?P<month>JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC"
        r"|0[1-9]|1[0-2]|[1-9])"
        r"[\s./-]+"
        r"(?P<year>20\d{2}|\d{2})"
        r"(?![\w/.-])"
    )

    # Normalize detected dates to MMM-YYYY
    def normalize_date(match):

        month = match.group("month")
        year = match.group("year")

        if month.isdigit():
            month = months[int(month) - 1]

        if len(year) == 2:
            year = "20" + year

        return f"{month}-{year}"

    # Recognize manufacturing and expiry labels
    label_pattern = (
        r"(?P<mfg>\b(?:MFG|MFD|MANUFACTURING|MANUFACTURE)"
        r"\.?\s*(?:DATE\b)?)"
        r"|"
        r"(?P<exp>\b(?:EXPIRATION|EXPIRY|EXP)"
        r"\.?\s*(?:DATE\b)?)"
    )

    labels = list(re.finditer(label_pattern, text))

    # Search within each date label's section
    for index, label in enumerate(labels):

        start = label.end()

        end = (
            labels[index + 1].start()
            if index + 1 < len(labels)
            else len(text)
        )

        section = text[start:min(end, start + 80)]

        date_match = re.search(date_pattern, section)

        if date_match:

            field = (
                "Manufacturing Date"
                if label.group("mfg")
                else "Expiry Date"
            )

            if fields[field] is None:
                fields[field] = normalize_date(date_match)

    # Handle expiry dates appearing before their label
    if fields["Expiry Date"] is None:

        for index, label in enumerate(labels):

            if not label.group("exp") or index == 0:
                continue

            previous_label = labels[index - 1]

            if not previous_label.group("mfg"):
                continue

            section = text[
                previous_label.end():label.start()
            ]

            dates = list(re.finditer(date_pattern, section))

            if len(dates) == 2:

                manufacturing = normalize_date(dates[0])
                expiry = normalize_date(dates[1])

                if fields["Manufacturing Date"] != manufacturing:
                    continue

                mfg_month, mfg_year = manufacturing.split("-")
                exp_month, exp_year = expiry.split("-")

                mfg_value = (
                    int(mfg_year),
                    months.index(mfg_month) + 1
                )

                exp_value = (
                    int(exp_year),
                    months.index(exp_month) + 1
                )

                if exp_value > mfg_value:
                    fields["Expiry Date"] = expiry
                    break

    return fields



def format_ocr_text(ocr_text):

    if not ocr_text:
        return ""

    text = ocr_text.replace("：", ":")
    text = text.replace("（", "(").replace("）", ")")

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    cleaned_lines = []
    i = 0

    while i < len(lines):

        line = lines[i]

        # Join a standalone colon and its value to the preceding label.
        if line in [":", "."] and cleaned_lines and i + 1 < len(lines):
            cleaned_lines[-1] = (
                cleaned_lines[-1] + line + " " + lines[i + 1]
            )
            i += 2
            continue

        # Improve spacing in common OCR-extracted phrases.
        line = line.replace("Storebelow", "Store below")
        line = line.replace("light &moisture", "light & moisture")
        line = line.replace("Mfg.Date", "Mfg. Date")
        line = line.replace("Exp.Date", "Exp. Date")
        line = line.replace("Batch No.", "Batch No.")

        cleaned_lines.append(line)
        i += 1

    return "\n".join(cleaned_lines)




# =========================================
# VERIFY MEDICINE PAGE
# =========================================

if st.session_state.page == "Verify Product":

    st.markdown(
        """
        <div class="page-heading">
            <h1>Verify Your Product</h1>
<p>
    Check whether a product has a registration record
    with NAFDAC before purchase or use.
</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Two-column workspace
    scan_column, result_column = st.columns(
        [1, 1.12],
        gap="medium"
    )

    # =====================================
    # LEFT PANEL: SCANNING
    # =====================================

    with scan_column:

        with st.container(border=True):

            st.markdown(
                '<h3 class="panel-heading">Product Identification</h3>',
                unsafe_allow_html=True
            )

            upload_tab, manual_tab = st.tabs(
                ["Scan / Upload", "Enter NAFDAC No."]
                )

            # ---------------------------------
            # UPLOAD TAB
            # ---------------------------------

            with upload_tab:

                st.markdown(
                    """
                    <div class="upload-instructions">
                    <div class="upload-icon">◎</div>
                    <h4>Upload a product image</h4>
                    <p>Choose a clear image of the product packaging</p>
                    <span>JPG, JPEG or PNG</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                uploaded_file = st.file_uploader(
                    "Choose medicine image",
                    type=["jpg", "jpeg", "png"],
                    label_visibility="collapsed"
                )

                # Camera activation button
                if st.button(
                    "Take a Photo",
                    key="open_camera",
                    icon=":material/photo_camera:",
                    use_container_width=True
                ):
                    st.session_state.show_camera = True

                camera_image = None

                # Camera only appears after user requests it
                if st.session_state.show_camera:

                    st.markdown("#### Take a picture of your medicine")

                    camera_image = st.camera_input(
                        "Capture medicine package",
                        key="medicine_camera"
                    )

                    if st.button(
                        "Close Camera",
                        key="close_camera"
                    ):
                        st.session_state.show_camera = False
                        st.rerun()

                # Prefer captured image, otherwise use uploaded image
                selected_image = (
                    camera_image
                    if camera_image is not None
                    else uploaded_file
                )

                if selected_image is not None:

                    image_bytes = selected_image.getvalue()

                    try:

                        # Validate image before displaying its preview
                        with Image.open(BytesIO(image_bytes)) as preview_image:
                            preview_image.verify()

                        # Display image only after successful validation
                        st.image(
                            image_bytes,
                            caption="Selected product image",
                            use_container_width=True
                        )

                        st.session_state.uploaded_image = selected_image

                        if st.button(
                            "Verify Product",
                            key="verify_image",
                            icon=":material/search:",
                            use_container_width=True
                        ):

                            
                            process_verification(
                                image=selected_image,
                                manual_nrn=None,
                                source="camera" if camera_image is not None else "upload"
                            )

                            if st.session_state.verification_result:
                                st.session_state["corrected_registration_number"] = (
                                    st.session_state.verification_result.get(
                                        "registration_number"
                                    ) or ""
                                )

                            st.session_state.verification_requested = True


                    except (UnidentifiedImageError, OSError):

                        st.session_state.uploaded_image = None

                        st.error(
                            "The uploaded file is not a valid image. "
                            "Please upload a clear JPG, JPEG or PNG image."
                        )

            # ---------------------------------
            # MANUAL ENTRY TAB
            # ---------------------------------

            with manual_tab:

                st.markdown(
                    """
                    <div class="manual-instructions">
                        <h4>Enter NAFDAC Registration Number</h4>
                        <p>
                            Type the registration number printed
                            on the medicine packaging.
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                registration_number = st.text_input(
                    "NAFDAC Registration Number",
                    placeholder="e.g. A4-9566",
                    key="manual_registration_number"
                )

                if st.button(
                    "Verify Registration Number",
                    key="verify_manual",
                    icon=":material/search:",
                    use_container_width=True
                ):

                    if registration_number.strip():

                        st.session_state.manual_number = registration_number.strip()

                        process_verification(
                            manual_nrn=registration_number.strip(),
                            source="typed"
                        )

                        st.session_state.verification_requested = True

                    else:
                        st.warning(
                            "Please enter a NAFDAC registration number."
                        )

    # =====================================
    # RIGHT PANEL: VERIFICATION RESULT
    # =====================================

    with result_column:

        with st.container(border=True):

            st.markdown(
                '<h3 class="panel-heading">Verification Result</h3>',
                unsafe_allow_html=True
            )
            
            if st.session_state.get("integration_pending", False):

                st.info(
                    "Medicine verification is not available yet. "
                    "We're waiting for the OCR and NAFDAC verification "
                    "components to be integrated."
                )

            elif st.session_state.verification_error:

                show_error(st.session_state.verification_error)

            elif st.session_state.verification_result:

                result = st.session_state.verification_result

                verdict = result.get("verdict", "Unverifiable")
                reason = result.get("reason", "No explanation was provided.")

                if verdict == "Verified":
                    st.success(verdict, icon=":material/verified:")

                elif verdict == "Mismatch":
                    st.error(verdict, icon=":material/cancel:")

                elif verdict == "Not found":
                    st.warning(verdict, icon=":material/warning:")

                else:
                    st.info(verdict, icon=":material/info:")

                st.write(reason)

                record = result.get("record") or {}
                
                show_report_button(
                    
                    product=record.get("name") or "Unknown product",
                    nrn=(
                        result.get("registration_number")
                        or st.session_state.get("manual_number")
                        or "Not provided"
                        ),
                        verdict=verdict,
                        reason=reason)

            else:

                st.markdown(
                    """
                    <div class="result-status empty">
                        <div class="status-icon">ⓘ</div>
                        <div>
                            <h4>Ready to Verify</h4>
                            <p>
                                Your product verification result will appear here.
                            </p>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                st.markdown(
                    """
                    <div class="empty-result">
                    <div class="empty-result-icon">

                    <span class="material-symbols-rounded">
                    inventory_2

                    </span>
                    </div>

                    <h4>No product selected yet</h4>

                    <p>
                    Upload a product image, take a photo,
                    or enter a NAFDAC registration number
                    to get started.
                    </p>
                    </div>
                    """,
                    unsafe_allow_html=True
                    )

                       
            
            # =====================================
            # PRODUCT INFORMATION
            # =====================================

            st.markdown("#### Product Information")

            if st.session_state.verification_result:

                result = st.session_state.verification_result
                record = result.get("record") or {}

                registration_no = (
                    result.get("registration_number")
                    or record.get("nrn")
                    or "Not provided"
                )

                if record.get("found") is True:

                    product_name = record.get("name") or "Not listed"
                    manufacturer = record.get("applicant") or "Not listed"
                    registration_status = record.get("status") or "Not listed"
                    expiry_date = record.get("expiry") or "Not listed"

                else:

                    product_name = "Not found in Greenbook"
                    manufacturer = "Not available"

                    if record.get("error"):
                        registration_status = "Lookup unavailable"
                    else:
                        registration_status = "No matching record"

                    expiry_date = "Not available"

            else:

                product_name = "—"
                manufacturer = "—"
                registration_no = "—"
                registration_status = "—"
                expiry_date = "—"

            result_row("inventory_2", "Product Name", product_name)
            result_row("business", "Manufacturer", manufacturer)
            result_row("tag", "NAFDAC Registration No.", registration_no)
            result_row("verified", "Registration Status", registration_status)
            result_row("event", "Expiry Date", expiry_date)




            # =====================================
            # STRUCTURED EXTRACTED OCR INFORMATION
            # =====================================

            if st.session_state.verification_result:

                ocr_text = result.get("ocr_text", "")

                st.markdown("#### Information Captured from Image")

                if ocr_text:

                    ocr_fields = extract_ocr_fields(
                        ocr_text,
                        result.get("registration_number")
                        )

                    with st.container(border=True):

                        st.caption("INFORMATION DETECTED BY OCR")

                        col1, col2 = st.columns(2)

                        with col1:
                            st.markdown("**NAFDAC Registration Number**")
                            st.write(
                                ocr_fields["NAFDAC Registration Number"]
                                or "Not detected"
                            )

                            st.markdown("**Manufacturing Date**")
                            st.write(
                                ocr_fields["Manufacturing Date"]
                                or "Not detected"
                            )

                        with col2:
                            st.markdown("**Batch Number**")
                            st.write(
                                ocr_fields["Batch Number"]
                                or "Not detected"
                            )

                            st.markdown("**Expiry Date**")
                            st.write(
                                ocr_fields["Expiry Date"]
                                or "Not detected"
                            )

                        cleaned_ocr_text = format_ocr_text(ocr_text)

                        with st.container(border=True):
                            st.markdown("**CLEANED EXTRACTED TEXT**")
                            st.markdown(
                                f"""
                                <div style="
                                color: var(--text-color);
                                background-color: var(--secondary-background-color);
                                padding: 18px;
                                border-radius: 8px;
                                border: 1px solid var(--text-color);
                                font-size: 15px;
                                line-height: 1.8;
                                white-space: pre-wrap;
                                overflow-wrap: break-word;
                                ">{html.escape(cleaned_ocr_text)}</div>
                                """,
                                unsafe_allow_html=True
                            )

                            with st.expander("View Original Raw OCR Output"):
                                st.text_area(
                                    "Original OCR Output",
                                    value=ocr_text,
                                    height=180,
                                    disabled=True
                                )

                else:
                    st.info("No extracted text is available.")


            # =====================================
            # CORRECT REGISTRATION NUMBER
            # =====================================

            if st.session_state.verification_result:

                st.markdown("#### Correct Registration Number")

                corrected_nrn = st.text_input(
                    "Edit NAFDAC Registration Number",
                    value=result.get("registration_number") or "",
                    key="corrected_registration_number"
                )

                if st.button(
                    "Re-verify Registration Number",
                    key="reverify_registration",
                    icon=":material/refresh:",
                    use_container_width=True
                ):

                    if corrected_nrn.strip():

                        process_verification(
                            manual_nrn=corrected_nrn.strip(),
                            source="typed"
                        )

                        st.session_state.verification_requested = True

                        st.rerun()

                    else:
                        st.warning(
                            "Please enter a NAFDAC registration number."
                        )

                        # =====================================
            # DYNAMIC NEXT STEP RECOMMENDATION
            # =====================================

            next_steps = {
                "Verified": (
                    "✅",
                    "Your medicine has a matching registration record. "
                    "Still check the packaging, batch number and expiry "
                    "date before use."
                ),

                "Mismatch": (
                    "❌",
                    "The product information does not match the "
                    "registration record. Do not use the product until "
                    "the discrepancy has been investigated."
                ),

                "Not found": (
                    "⚠️",
                    "No matching registration record was found. "
                    "Do not assume the product is registered. "
                    "Contact NAFDAC for guidance."
                ),

                "Unverifiable": (
                    "ℹ️",
                    "Verification could not be completed. "
                    "Try again with a clearer image or seek assistance "
                    "from NAFDAC."
                )
            }

            if st.session_state.verification_result:

                current_verdict = st.session_state.verification_result.get(
                    "verdict",
                    "Unverifiable"
                )

                icon, recommendation = next_steps.get(
                    current_verdict,
                    next_steps["Unverifiable"]
                )

            elif st.session_state.verification_error:

                icon = "⚠️"
                recommendation = (
                    "An error occurred during verification. "
                    "Please try again."
                )

            else:

                icon = "ⓘ"
                recommendation = (
                    "Complete a verification to see "
                    "the recommended next action."
                )


# =========================================
# OTHER SIDEBAR PAGES
# =========================================

elif st.session_state.page == "Scan History":

    st.markdown(
    """
    <div class="history-heading">
        <h1>Scan History</h1>
        <p>Review and manage your previous product verification records.</p>
    </div>
    """,
    unsafe_allow_html=True
)

    history = get_history(100)

    if history:

        total = len(history)
        verified = sum(r["verdict"] == "Verified" for r in history)
        mismatch = sum(r["verdict"] == "Mismatch" for r in history)
        not_found = sum(r["verdict"] == "Not found" for r in history)

        # Summary cards
        stats = [
            ("Total Scans", total, "#2E8B57"),
            ("Verified", verified, "#16834D"),
            ("Mismatch", mismatch, "#B4232C"),
            ("Not Found", not_found, "#94620D")
        ]

        stat_columns = st.columns(4)

        for column, (label, value, color) in zip(stat_columns, stats):
            with column:
                st.markdown(
                    f"""
                    <div class="history-stat">
                        <div class="history-stat-label">{label}</div>
                        <div class="history-stat-value" style="color:{color}">
                            {value}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        st.markdown("")

        # Search and filter
        search_col, filter_col = st.columns([2, 1])

        with search_col:
            search_query = st.text_input(
                "Search history",
                placeholder="Search registration number or product...",
                key="history_search"
            )

        with filter_col:
            selected_verdict = st.selectbox(
                "Filter by verdict",
                ["All", "Verified", "Mismatch", "Not found", "Unverifiable"],
                key="history_filter"
            )

        filtered_history = history

        if search_query:
            query = search_query.lower()
            filtered_history = [
                record for record in filtered_history
                if any(
                    query in str(record.get(field) or "").lower()
                    for field in ["nrn", "product", "maker", "reason"]
                )
            ]

        if selected_verdict != "All":
            filtered_history = [
                record for record in filtered_history
                if record.get("verdict") == selected_verdict
            ]

        st.markdown("### Verification Records")

        
        if filtered_history:

            history_df = pd.DataFrame(filtered_history)

            # Main table columns
            history_df = history_df[
                [
                    "scanned_at",
                    "nrn",
                    "verdict",
                    "product",
                    "maker",
                    "source"
                ]
            ].fillna("—")

            history_df = history_df.rename(columns={
                "scanned_at": "Date Scanned",
                "nrn": "NAFDAC No.",
                "verdict": "Verdict",
                "product": "Product",
                "maker": "Manufacturer",
                "source": "Source"
            })

            history_df["Source"] = history_df["Source"].replace({
                "upload": "Image Upload",
                "typed": "Manual Entry"
            })

            history_html = history_df.to_html(
                classes="history-html-table",
                index=False,
                border=0,
                escape=True
            )

            st.html(
                '<div class="history-table-scroll">'
                + history_html
                + '</div>'
            )

            # Expandable verification details
            st.markdown("### Verification Details")

            for index, record in enumerate(filtered_history):

                with st.expander(
                    f"{record.get('nrn', 'Unknown')} — "
                    f"{record.get('verdict', 'Unknown')}"
                ):

                    source = record.get("source", "Unknown")

                    if source.lower() == "image":
                        source = "Image Upload"
                    elif source.lower() == "typed":
                        source = "Manual Entry"

                    st.write(
                        f"**Date Scanned:** "
                        f"{record.get('scanned_at', '—')}"
                    )

                    st.write(f"**Source:** {source}")

                    st.write(
                        f"**Verification Details:** "
                        f"{record.get('reason', '—')}"
                    )

            st.caption(
                f"Showing {len(filtered_history)} of {total} records."
            )

        else:
            st.info("No records match your search or filter.")

        st.divider()

        # Clear history
        if st.button(
            "Clear History",
            icon=":material/delete:",
            type="secondary"):
            st.session_state.confirm_clear_history = True

        if st.session_state.get("confirm_clear_history", False):

            st.warning(
                "Are you sure you want to permanently delete all scan history?"
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:
                if st.button("Yes, clear history", type="primary"):
                    clear_history()
                    st.session_state.confirm_clear_history = False
                    st.success("Scan history cleared successfully.")
                    st.rerun()

            with cancel_col:
                if st.button("Cancel"):
                    st.session_state.confirm_clear_history = False
                    st.rerun()

    else:
        st.info("No verification history is available yet.")



elif st.session_state.page == "Report Product":

    show_report_page()


elif st.session_state.page == "NAFDAC Info":

    show_nafdac_info()


elif st.session_state.page == "About":

    show_about()