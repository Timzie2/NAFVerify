# NAFVerify

### OCR-Powered NAFDAC Product Registration Verification

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B?logo=streamlit&logoColor=white) ![PaddleOCR](https://img.shields.io/badge/PaddleOCR-3.3.2-006B54) ![Project](https://img.shields.io/badge/NCAIR-Cohort%2040-006B54)

**NCAIR Data Science Advanced · Cohort 40 · Group 4**

[Live application](https://nafverify-cosnznxigevbrakhrupfto.streamlit.app/) | [Source code](https://github.com/Timzie2/NAFVerify)

## Overview

NAFVerify is a web-based product registration verification system that combines optical character recognition (OCR), registration number extraction and NAFDAC Greenbook record lookup. Users can upload a photograph of product packaging or manually enter a NAFDAC registration number to check available registration information.

The application is an independent educational project, not an official NAFDAC service. A matching registration record does not establish the authenticity of an individual physical product.

## Problem Statement

Checking registration information manually can be inconvenient, particularly when registration numbers are small, poorly printed or difficult to read. Counterfeit products may also carry copied or misleading registration identifiers. NAFVerify aims to simplify access to registration information and highlight discrepancies between packaging text and available records without presenting a database match as definitive proof of authenticity.

## Aim and Objectives

The aim is to develop an accessible OCR-assisted product registration checking application.

- Extract text from product packaging using pretrained deep learning OCR models.
- Identify NAFDAC registration numbers, batch numbers and manufacturing and expiry dates where available.
- Retrieve corresponding registration records from the NAFDAC Greenbook.
- Compare available packaging information against registration records and communicate the result.
- Improve CPU-based OCR processing efficiency and provide a user-friendly interface.

## Key Features

- Product image upload and preview.
- Official PaddleOCR text detection and recognition using PP-OCRv5 Mobile models.
- Image resizing, EXIF orientation correction and adaptive rotation handling.
- Automatic registration number extraction and manual number entry or correction.
- Structured display of batch numbers and product dates when detected.
- Greenbook registration lookup and record comparison.
- Human-readable verification verdicts and explanations.
- Cleaned extracted text and original raw OCR output.
- Scan history, product reporting assistance and NAFDAC information pages.
- Light and dark appearance modes.

## System Architecture

```mermaid
flowchart TD
    A[Streamlit interface] --> B{Input type}
    B -->|Product image| C[Image preprocessing]
    C --> D[PaddleOCR: PP-OCRv5 Mobile]
    D --> E[Registration number extraction]
    B -->|Manual number| F[Greenbook lookup]
    E --> F
    F --> G[Verification engine]
    D --> G
    G --> H[Results and explanations]
    D --> I[Batch and date extraction]
    I --> H
    H --> J[Scan history]
```

## Methodology

1. **Image acquisition:** The user supplies a photograph of product packaging.
2. **Preprocessing:** Pillow corrects image orientation and resizes large images to reduce processing overhead.
3. **OCR inference:** PP-OCRv5 Mobile detection and recognition models identify text regions and convert them into machine-readable text using PaddleOCR on the CPU.
4. **Adaptive rotation:** Alternative orientations are attempted when the initial OCR result does not meet the registration-number and text-length criteria. Early stopping reduces unnecessary inference passes.
5. **Information extraction:** Pattern matching identifies registration numbers, batch numbers and supported date formats, including numeric month/year formats. Date parsing also handles some OCR reading-order variations.
6. **Registration lookup:** The extracted or manually entered number is checked against available Greenbook records. Cached results reduce repeated requests.
7. **Verification:** The checking engine considers registration information, known flagged identifiers and available packaging text. Fuzzy matching supports comparison of product and company names.
8. **Presentation:** Streamlit displays the verdict, explanation, available record, extracted fields and OCR text, with scan history support.

The OCR models are pretrained; this implementation does not claim to have trained a new OCR model.

## Verification Verdicts

| Verdict | Meaning |
|---|---|
| Verified | Available registration and packaging information satisfy the implemented matching rules. This is not proof of physical authenticity. |
| Mismatch | A known flagged number, registration issue or packaging discrepancy is detected by the checking rules. |
| Not found | No corresponding record was retrieved from Greenbook. This does not prove that a product is counterfeit. |
| Unverifiable | Available evidence is insufficient to establish a packaging match, or the lookup cannot be completed. |

Manual registration number checks can retrieve a record but cannot establish whether physical packaging matches it.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Application development |
| Streamlit 1.67.0 | Web interface |
| PaddleOCR 3.3.2 | Optical character recognition |
| PaddlePaddle 3.2.2 | Deep learning inference |
| PP-OCRv5 Mobile | Text detection and recognition models |
| PaddleX 3.3.13 | OCR pipeline support |
| OpenCV 4.10.0.84, Pillow, NumPy | Image processing |
| RapidFuzz | Fuzzy text matching |
| Requests | Greenbook retrieval |
| Pandas | Tabular data handling |
| SQLite | Local history and lookup caching |
| GitHub | Version control |
| Streamlit Community Cloud | Hosting |

## Performance Evaluation

Local CPU benchmarks were conducted on the same eight product images during OCR optimization.

| Metric | Initial PaddleOCR | Adaptive rotation | Final optimized version |
|---|---:|---:|---:|
| Average scan time | 21.62 s | 9.86 s | 9.75 s |
| Average excluding first scan | 16.51 s | 5.31 s | 5.26 s |
| Registration numbers detected | 8/8 | 8/8 | 8/8 |

The final implementation completed all eight scans with zero execution failures in the recorded run. Average processing time decreased by approximately **54.9%**, while average time excluding the first scan decreased by **68.1%**, relative to the initial PaddleOCR benchmark.

| Sample | Final processing time |
|---|---:|
| Pack 1 | 41.17 s |
| Pack 2 | 2.64 s |
| Pack 3 | 5.11 s |
| Sample 4 | 5.89 s |
| Sample 5 | 6.44 s |
| Sample 6 | 5.02 s |
| Sample 7 | 9.28 s |
| Sample 8 | 2.42 s |

The first scan includes initialization overhead. These measurements are environment-specific, and the eight-image sample is too small to establish general OCR accuracy or production reliability. Registration number detection is not equivalent to character-level accuracy or successful product authentication.

## Repository Structure

```text
NAFVerify/
├── checker/
│   ├── __init__.py
│   ├── extract.py
│   ├── greenbook.py
│   ├── read_text.py
│   ├── verdict.py
│   ├── README.txt
│   └── requirements.txt
├── storage/
│   └── history.py
├── styles/
│   └── main.css
├── ui/
│   ├── about.py
│   ├── nafdac_info.py
│   ├── notifications.py
│   ├── report_page.py
│   └── reporting.py
├── app.py
├── pipeline.py
├── test_pipeline.py
├── test_reporting.py
├── requirements.txt
├── packages.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.11 (64-bit recommended)
- Git
- Internet access for initial model downloads and live Greenbook queries

### Windows (PowerShell)

```powershell
git clone https://github.com/Timzie2/NAFVerify.git
cd NAFVerify
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Linux / macOS

```bash
git clone https://github.com/Timzie2/NAFVerify.git
cd NAFVerify
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Debian-based Linux systems, the OpenCV runtime may require `libgl1` and `libglib2.0-0`, as listed in `packages.txt`. Platform-specific PaddlePaddle wheel availability may vary.

Open `http://localhost:8501` in your browser. The first OCR request may take longer while models are initialized or downloaded.

## Usage

1. Open **Verify Product**.
2. Upload a clear photograph showing the NAFDAC number and relevant packaging details, or enter the registration number manually.
3. Select **Verify Product** and wait for processing.
4. Review the registration record, verdict, explanation and extracted information.
5. Correct the registration number if OCR misreads it, or retake the photograph if important text is missing.
6. Use **Scan History** to review available previous checks or **Report Product** to prepare a report for submission through appropriate official channels.

## Testing

The integrated repository contains `test_pipeline.py` and `test_reporting.py`. Install pytest if needed and run from the repository root:

```bash
python -m pip install pytest
python -m pytest test_pipeline.py test_reporting.py -q
```

Group B's original checker documentation describes additional tests and utilities from its development environment; those files are not all included in the integrated repository. No current automated-test pass count is asserted here.

## Deployment

The application is hosted on Streamlit Community Cloud using `app.py` as its entry point, Python 3.11, `requirements.txt` for Python dependencies and `packages.txt` for Linux system dependencies.

## Application Screenshots

Explore the [live application](https://nafverify-cosnznxigevbrakhrupfto.streamlit.app/) to view the verification interface, scan history, reporting and appearance modes.

<!-- Add repository-hosted screenshots here after capturing and reviewing them. -->

## Limitations

- Greenbook coverage is incomplete; absence of a record is not evidence of counterfeiting.
- Greenbook lookup depends on external website availability and structure; it is not an official API integration.
- Poor lighting, blur, small text, packaging damage and OCR reading order may affect extraction.
- A copied registration number can appear on counterfeit packaging.
- Registration expiry and physical product expiry are distinct; the registration applicant may also differ from the physical manufacturer.
- Local SQLite history and cache should not be assumed to provide durable cloud storage.
- The small local benchmark does not establish general accuracy or concurrent cloud reliability.

## Future Improvements

- Expand evaluation using independently annotated product images and field-level accuracy metrics.
- Improve spatial association of OCR labels and values, especially on complex packaging.
- Improve support for varied packaging layouts, languages and date formats.
- Evaluate cloud resource usage, concurrent requests and repeated-scan stability.
- Improve record coverage through authorized data sources where available.
- Explore barcode and QR-code support and more robust history persistence.

## Contributors and Acknowledgements

Developed collaboratively by **Group 4, NCAIR Data Science Advanced, Cohort 40**, as part of the NAFDAC Barcode Verification project.

Acknowledgements to the National Centre for Artificial Intelligence and Robotics (NCAIR), National Information Technology Development Agency (NITDA), project facilitators and participating group members, as well as the maintainers of PaddleOCR, PaddlePaddle and Streamlit.

## Disclaimer

NAFVerify is an independent educational project and is not affiliated with or endorsed by NAFDAC. Results are informational and depend on available registration records, image quality and automated matching rules. Do not use the application as the sole basis for deciding whether a product is genuine or safe. Consult official NAFDAC channels for authoritative guidance and reporting.
