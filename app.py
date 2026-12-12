import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import tempfile
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from pipeline import run_pipeline
from ui.verification_results import render_verification_results
from storage.history import (
    get_history,
    get_scan_details,
    clear_history
)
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

if "verification_images" not in st.session_state:
    st.session_state.verification_images = []

if "verification_source" not in st.session_state:
    st.session_state.verification_source = None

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

def process_verification(
    image=None,
    manual_nrn=None,
    source=None,
    images=None
):

    st.session_state.verification_result = None
    st.session_state.verification_error = None

    if not INTEGRATION_READY:
        st.session_state.integration_pending = True
        return

    st.session_state.integration_pending = False

    temporary_paths = []

    try:

        uploaded_images = list(images or [])

        if image is not None:
            uploaded_images.insert(0, image)

        if len(uploaded_images) > 2:
            raise ValueError(
                "A maximum of two product images is allowed."
            )

        with st.spinner(
            "Verifying product... Please wait."
        ):

            # Validate and prepare each uploaded image.
            for uploaded_image in uploaded_images:

                image_bytes = uploaded_image.getvalue()

                try:

                    with Image.open(
                        BytesIO(image_bytes)
                    ) as img:

                        img.verify()

                except (UnidentifiedImageError, OSError):

                    raise ValueError(
                        "The uploaded file is not a valid image. "
                        "Please upload a clear JPG, JPEG or PNG image."
                    )

                image_extension = (
                    Path(uploaded_image.name).suffix
                    or ".jpg"
                )

                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=image_extension
                ) as temp_file:

                    temporary_paths.append(
                        temp_file.name
                    )

                    temp_file.write(image_bytes)

            # Determine verification source.
            if len(temporary_paths) > 1:

                scan_source = "multi_image"

            elif temporary_paths:

                scan_source = source or "upload"

            else:

                scan_source = source or "typed"

            # Run verification once for all images.
            result = run_pipeline(
                image_paths=temporary_paths,
                manual_nrn=manual_nrn,
                source=scan_source
            )
            
            st.session_state.verification_result = result

            st.session_state.verification_images = (
                uploaded_images.copy()
            )

            st.session_state.verification_source = (
                scan_source
            )

    except ValueError as error:

        print(f"NAFVerify Validation Error: {error}")

        st.session_state.verification_error = "bad_image"

    except Exception as error:

        print(f"NAFVerify Error: {error}")

        traceback.print_exc()

        st.session_state.verification_error = "unexpected"

    finally:

        # Clean up all temporary image files.
        for temporary_path in temporary_paths:

            try:

                Path(temporary_path).unlink(
                    missing_ok=True
                )

            except OSError as error:

                print(
                    f"Temporary file cleanup failed: {error}"
                )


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
                    <h4>Upload product images</h4>
                    <p>Upload one or two clear images of the same product packaging</p>
                    <span>JPG, JPEG or PNG · Maximum 2 images</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                uploaded_files = st.file_uploader(
                    "Choose product images",
                    type=["jpg", "jpeg", "png"],
                    accept_multiple_files=True,
                    label_visibility="collapsed",
                    key="product_image_upload"
                )

                st.caption(
                    "For better verification, upload the front "
                    "and back or side of the same product. "
                    "The second image is optional."
                )

                if len(uploaded_files) > 2:
                    st.warning(
                        "Please select a maximum of two product images.",
                        icon=":material/warning:"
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

                                # Prefer camera capture, otherwise use uploaded images
                selected_images = (
                    [camera_image]
                    if camera_image is not None
                    else uploaded_files
                )

                # Restore previously verified images
                # when returning to the verification page.
                restored_images = False

                if (
                    not selected_images
                    and st.session_state.verification_result
                    and st.session_state.verification_images
                ):

                    selected_images = (
                        st.session_state.verification_images.copy()
                    )

                    restored_images = True

                if selected_images and len(selected_images) <= 2:

                    try:

                        # Validate every selected image
                        for selected_image in selected_images:

                            image_bytes = selected_image.getvalue()

                            with Image.open(
                                BytesIO(image_bytes)
                            ) as preview_image:

                                preview_image.verify()

                        # Display selected or restored image count.
                        if restored_images:

                            st.markdown(
                                f"**Verified images ({len(selected_images)}/2)**"
                            )

                            st.caption(
                                "Images from your last verification."
                            )

                        else:

                            st.markdown(
                                f"**Selected images ({len(selected_images)}/2)**"
                            )

                        # Display image previews
                        preview_columns = st.columns(
                            len(selected_images)
                        )

                        for index, selected_image in enumerate(
                            selected_images
                        ):

                            with preview_columns[index]:

                                st.image(
                                    selected_image.getvalue(),
                                    caption=f"Product image {index + 1}",
                                    width="stretch"
                                )

                        st.session_state.uploaded_image = (
                            selected_images[0]
                        )

                        # Verify all selected images together
                        if st.button(
                            "Verify Product",
                            key="verify_image",
                            icon=":material/search:",
                            width="stretch",
                            disabled=restored_images
                        ):

                            process_verification(
                                images=selected_images,
                                manual_nrn=None,
                                source=(
                                    "camera"
                                    if camera_image is not None
                                    else "upload"
                                )
                            )

                            if st.session_state.verification_result:

                                st.session_state[
                                    "corrected_registration_number"
                                ] = (
                                    st.session_state.verification_result.get(
                                        "registration_number"
                                    ) or ""
                                )

                            st.session_state.verification_requested = True

                    except (UnidentifiedImageError, OSError):

                        st.session_state.uploaded_image = None

                        st.error(
                            "One or more selected files are invalid images. "
                            "Please upload clear JPG, JPEG or PNG images."
                        )

                else:

                    st.session_state.uploaded_image = None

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

                        if st.session_state.verification_result:

                            st.session_state[
                                "corrected_registration_number"
                            ] = (
                                st.session_state.verification_result.get(
                                    "registration_number"
                                ) or ""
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

                render_verification_results(result)

                record = result.get("record") or {}

                show_report_button(
                    product=record.get("name") or "Unknown product",
                    nrn=(
                        result.get("registration_number")
                        or result.get("manual_number")
                        or "Not provided"
                    ),
                    verdict=result.get(
                        "verdict", "Unverifiable"
                    ),
                    reason=result.get(
                        "reason", "No explanation was provided."
                    )
                )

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
                            images=st.session_state.verification_images,
                            manual_nrn=corrected_nrn.strip(),
                            source=(
                                st.session_state.verification_source
                                or "typed"
                            )
                        )

                        st.session_state.verification_requested = True

                        st.rerun()

                    else:
                        st.warning(
                            "Please enter a NAFDAC registration number."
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
                "maker": "Registered Applicant",
                "source": "Source"
            })

            history_df["Source"] = history_df["Source"].replace({
                "upload": "Image Upload",
                "image": "Image Upload",
                "multi_image": "Multiple Images",
                "camera": "Camera Capture",
                "typed": "Manual Entry",
                "manual": "Manual Entry"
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

            # =========================================
            # DETAILED VERIFICATION HISTORY
            # =========================================

            st.markdown("### Verification Details")

            source_labels = {
                "upload": "Image Upload",
                "image": "Image Upload",
                "multi_image": "Multiple Images",
                "camera": "Camera Capture",
                "typed": "Manual Entry",
                "manual": "Manual Entry"
            }

            scan_options = {
                record["id"]: record
                for record in filtered_history
            }

            selected_scan_id = st.selectbox(
                "Select a verification record",
                options=list(scan_options.keys()),
                format_func=lambda scan_id: (
                    f"{scan_options[scan_id].get('nrn') or 'Unknown'}"
                    f" — "
                    f"{scan_options[scan_id].get('verdict') or 'Unknown'}"
                    f" — "
                    f"{scan_options[scan_id].get('scanned_at')}"
                ),
                key="history_selected_scan"
            )

            selected_scan = get_scan_details(
                selected_scan_id
            )

            if selected_scan:

                source = (
                    selected_scan.get("source")
                    or "Unknown"
                )

                source = source_labels.get(
                    source.lower(),
                    source
                )

                with st.container(border=True):

                    st.markdown("#### Scan Information")

                    st.write(
                        f"**Date Scanned:** "
                        f"{selected_scan.get('scanned_at')}"
                    )

                    st.write(
                        f"**Source:** {source}"
                    )

                    st.write(
                        f"**Registration Number:** "
                        f"{selected_scan.get('nrn') or 'Unknown'}"
                    )

                    verification_data = selected_scan.get(
                        "verification_data"
                    )

                    if verification_data:

                        st.divider()

                        render_verification_results(
                            verification_data
                        )

                    else:

                        st.write(
                            f"**Verdict:** "
                            f"{selected_scan.get('verdict')}"
                        )

                        st.write(
                            f"**Verification Details:** "
                            f"{selected_scan.get('reason') or 'Unavailable'}"
                        )

                        st.caption(
                            "This scan was recorded before "
                            "enhanced verification history "
                            "was introduced. Detailed evidence "
                            "is not available."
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