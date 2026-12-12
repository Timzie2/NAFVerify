# NAFVerify

### Intelligent OCR-Assisted Product Registration and Packaging Evidence Verification

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B?logo=streamlit&logoColor=white)
![PaddleOCR](https://img.shields.io/badge/PaddleOCR-3.3.2-006B54)
![Project](https://img.shields.io/badge/NCAIR-Cohort%2040-006B54)

**NCAIR Data Science Advanced · Cohort 40 · Group 4**

[Live Application](https://nafverify-cosnznxigevbrakhrupfto.streamlit.app/) | [Source Code](https://github.com/Timzie2/NAFVerify)

## Overview

NAFVerify is a web-based product registration verification application that combines optical character recognition (OCR), spatial and text-based packaging information extraction, registration record retrieval, structured evidence comparison and rule-based verification decisions.

Users can upload up to two images of the same product, capture an image using a camera or manually enter a NAFDAC registration number.

The application retrieves available NAFDAC Greenbook records, compares detected packaging evidence, identifies conflicting information and presents detailed verification assessments, warnings, product usage recommendations and recommended actions.

NAFVerify is an independent educational project, not an official NAFDAC service. A matching registration record does not establish the authenticity of an individual physical product.

## Table of Contents

- [Problem Statement](#problem-statement)
- [Aim and Objectives](#aim-and-objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Methodology](#methodology)
- [Evidence Comparison Framework](#evidence-comparison-framework)
- [Verification Verdicts](#verification-verdicts)
- [Product Usage Recommendations](#product-usage-recommendations)
- [Technology Stack](#technology-stack)
- [Performance Evaluation](#performance-evaluation)
- [Automated Testing](#automated-testing)
- [Installation and Setup](#installation-and-setup)
- [Usage](#usage)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)

## Problem Statement

Manual product registration checks can be inconvenient, particularly when registration numbers and other packaging information are difficult to read.

Counterfeit products may also carry copied registration identifiers and misleading packaging information.

NAFVerify aims to simplify access to registration records and improve packaging consistency checks by combining automated text extraction with structured evidence comparison, without presenting a database match as definitive proof of authenticity.

## Aim and Objectives

The aim is to develop an accessible OCR-assisted product registration and packaging evidence verification application.

- Extract packaging text using pretrained deep learning OCR models.
- Identify registration numbers, batch numbers, manufacturing dates and expiry dates.
- Extract product identity, ingredient, strength and other packaging evidence.
- Support multiple-image verification and evidence integration.
- Retrieve available NAFDAC Greenbook registration records.
- Compare detected packaging information with registration records.
- Identify conflicting evidence and potential discrepancies.
- Assess registration validity and physical product expiry independently.
- Generate understandable verification outcomes and recommended actions.
- Associate packaging labels and values using spatial OCR evidence.
- Distinguish company roles and reconcile text-based and spatial extraction.
- Provide independent, understandable product usage recommendations.
- Improve CPU-based OCR processing efficiency.

## Key Features

### Product Identification

- Single-image and multiple-image verification.
- Support for up to two images of the same product.
- Camera capture and image upload.
- Manual registration number lookup.
- Registration number correction and re-verification.
- Image previews retained during sidebar navigation within the current session.

### OCR and Information Extraction

- PaddleOCR PP-OCRv5 Mobile text detection and recognition.
- CPU-based deep learning inference.
- Image resizing and EXIF orientation correction.
- Adaptive rotation handling and early stopping.
- Registration number extraction.
- Batch number and date extraction.
- Ingredient, strength, dosage form and route evidence extraction.
- Pack size and company information extraction.
- OCR text regions with confidence scores, bounding boxes and spatial coordinates.
- Spatial association of packaging labels and nearby values.
- Grouped extraction of batch numbers, manufacturing dates and expiry dates from offset columns.
- Company role identification: manufacturer, manufactured-for company and marketer, where detected.
- Text and spatial evidence reconciliation, with extraction methods and grouped field corrections retained.
- Individual image OCR evidence.

### Registration Record Retrieval

- NAFDAC Greenbook registration lookup.
- Local SQLite caching.
- Product name and registered applicant information.
- Registration status and expiry.
- Active ingredients and product strength.
- Dosage form, composition, pack size and administration route.
- Approval date and available product documentation.

### Evidence and Verification Intelligence

- Independent processing of submitted images.
- Structured evidence merging.
- Registration number and packaging conflict detection.
- Primary and supporting evidence comparisons.
- Evidence coverage calculation.
- Registration validity assessment.
- Physical product expiry assessment.
- Enhanced rule-based verification decisions.
- Dynamic warnings and recommended actions.
- Independent product usage assessment based on registration, expiry and packaging evidence.

### User Interface

- Detailed verification results.
- Responsive evidence comparison cards.
- Official and detected packaging information.
- Individual image evidence inspection.
- Access to available official SmPC documents.
- Scan history with backward-compatible storage of complete verification results for new scans.
- Colour-coded product usage recommendations in light and dark modes.
- Suspicious product report preparation.
- NAFDAC information and project documentation.
- Light and dark appearance modes.

## System Architecture

```mermaid
flowchart TD
    A[Streamlit Interface] --> B{Input Type}

    B -->|One or Two Images| C[Image Preprocessing]
    C --> D[PaddleOCR PP-OCRv5 Mobile]
    D --> E[Registration Number Extraction]
    D --> F[Text-Based Packaging Extraction]
    D --> V[OCR Regions and Confidence Scores]
    V --> W[Spatial Label and Company Extraction]
    W --> X[Text and Spatial Reconciliation]
    F --> X

    B -->|Manual Number| G[Registration Number Resolution]
    E --> G

    G --> H{Registration Conflict?}
    H -->|No| I[NAFDAC Greenbook Lookup]
    H -->|Yes| K[Evidence Integration]

    I <--> J[SQLite Cache]
    I --> K
    X --> K

    K --> L[Evidence Comparison]
    K --> M[Conflict Assessment]
    I --> N[Registration Validity Assessment]
    K --> O[Physical Expiry Assessment]

    L --> P[Enhanced Decision Engine]
    M --> P
    N --> P
    O --> P

    P --> Q[Verdict and Explanations]
    P --> R[Warnings and Recommended Actions]

    Q --> S[Verification Results Interface]
    R --> S
    P --> Y[Independent Product Usage Assessment]
    Y --> S
    L --> S

    P --> T[SQLite Scan History and Evidence Storage]
    S --> U[Product Reporting Assistance]
```

## Methodology

### 1. Image Acquisition

The user uploads one or two images of the same physical product package or captures an image using a camera. Manual registration number entry is also supported.

### 2. Image Preprocessing

Pillow and OpenCV support image preparation, orientation correction and resizing to reduce unnecessary processing overhead.

### 3. OCR Inference

Pretrained PP-OCRv5 Mobile detection and recognition models identify text regions and convert them into machine-readable text using PaddleOCR and PaddlePaddle.

### 4. Adaptive Rotation

Alternative image orientations are attempted when initial OCR results do not meet the implemented registration-number and text-length criteria. Early stopping reduces unnecessary inference passes.

### 5. Structured Information Extraction

Pattern matching and normalization identify available packaging information, including:

- Registration numbers.
- Batch numbers.
- Manufacturing and expiry dates.
- Ingredient and brand evidence.
- Strength candidates.
- Dosage forms and administration routes.
- Pack sizes and company information.

### Spatial Packaging Evidence Extraction

PaddleOCR provides recognized text regions, confidence scores and bounding-box coordinates in the selected processed image orientation. NAFVerify uses these regions alongside conventional text extraction to associate packaging labels with nearby values.

The spatial extraction process includes:

1. Filtering low-confidence or invalid text regions.
2. Identifying labels for batch numbers, manufacturing dates, expiry dates and company roles.
3. Evaluating horizontal and vertical proximity and column alignment.
4. Normalizing candidate values and rejecting ambiguous associations.
5. Recognizing consistent groups of three packaging labels and their corresponding values, including offset columns.
6. Checking chronological consistency between grouped manufacturing and expiry dates.
7. Reconciling spatial and text-based evidence and retaining extraction methods and corrections.

Spatial company extraction distinguishes manufacturer, manufactured-for and marketer labels where sufficient evidence is available. Uncertain company roles are retained as unknown rather than treated as confirmed manufacturers.

These methods are heuristic, not a separately trained layout recognition model. Spatial evidence may be incomplete or incorrect, particularly on rotated, curved or poorly photographed packaging.

### 6. Registration Record Retrieval

The resolved registration number is checked against available NAFDAC Greenbook records.

SQLite caching reduces repeated external requests.

Conflicting registration identifiers can prevent a lookup until the conflict is resolved.

### 7. Evidence Integration

Evidence from each submitted image is retained independently and combined into a structured representation.

Conflicting single-value fields are identified rather than silently replaced.

### 8. Evidence Comparison

Detected packaging evidence is compared against available official registration information using field-specific matching and normalization rules.

### 9. Verification Decision

The decision engine evaluates registration validity, physical product expiry, evidence sufficiency, conflicting information and detected discrepancies.

### 10. Results Presentation

The application displays verification outcomes, detailed comparisons, safety warnings, an independent product usage recommendation, recommended actions and available product documentation.

New verification attempts are designed to store the complete structured result in SQLite alongside the existing scan summary. Older records are preserved by a backward-compatible schema migration. Original uploaded image files are not included in this stored result.

The OCR models are pretrained. This implementation does not claim to have trained a new OCR model.

## Evidence Comparison Framework

### Primary Evidence

| Field | Purpose |
|---|---|
| Registration Number | Compare detected registration identifiers |
| Product Identity | Identify expected product or brand evidence |
| Active Ingredients | Compare detected ingredient evidence |
| Product Strength | Compare normalized strength candidates |
| Dosage Form | Compare detected pharmaceutical forms |

### Supporting Evidence

| Field | Purpose |
|---|---|
| Administration Route | Compare detected route information |
| Pack Size | Compare packaging size candidates |
| Company Information | Compare detected companies with available applicant information |

Supporting evidence provides additional context but cannot independently establish a verified packaging match.

The registered applicant is the entity identified in the available official registration record. It may differ from the manufacturer, marketer or company for which a product was manufactured. A matching applicant and packaging company is supporting evidence, not independent confirmation of the physical manufacturer.

### Informational Evidence

Additional information includes batch numbers, manufacturing dates, physical expiry dates, registration validity, approval dates, composition and available product documentation.

Some fields cannot be compared directly because equivalent official information is unavailable.

## Evidence Comparison Statuses

| Status | Meaning |
|---|---|
| Matched | Detected evidence satisfies the implemented comparison rule |
| Mismatch | Contradictory evidence was identified |
| Not detected | Expected information was not detected or confirmed |
| Not comparable | Equivalent information is unavailable or cannot be reliably compared |

Evidence coverage is calculated as:

```text
Resolved comparable fields / Total comparable fields × 100
```

Resolved fields include matches and mismatches.

Evidence coverage is not an OCR accuracy score, authenticity score or probability that a product is genuine.

## Verification Verdicts

| Verdict | Meaning |
|---|---|
| Verified | Active registration and sufficient primary packaging evidence satisfy the implemented matching rules |
| Mismatch | Contradictory evidence or a flagged registration identifier requires further investigation |
| Not found | No corresponding registration record was retrieved |
| Unverifiable | Available evidence, registration validity or lookup outcome does not support a confirmed packaging match |

Manual registration lookup can retrieve a registration record but cannot independently establish physical packaging consistency.

A verified result is not proof of physical authenticity.

## Registration and Product Expiry Assessments

NAFVerify distinguishes between:

- Registration validity: the status and validity period of the available registration record.
- Physical product expiry: the expiry date detected on the submitted packaging.

An active registration does not mean an individual product has not expired.

Similarly, a non-expired product is not necessarily genuine or safe.

Detected expired products receive prominent safety warnings.

## Product Usage Recommendations

The usage assessment is independent of the registration and packaging verification verdict. It provides a prominent, colour-coded recommendation derived from the existing registration, expiry and evidence assessments.

| Recommendation | Colour | Trigger |
|---|---|---|
| Do Not Use | Red | Detected physical product expiry has passed |
| Do Not Use Until Confirmed | Red | Registration identifier matches the application's flagged list |
| Use Not Recommended | Red | Expired or inactive registration, or significant packaging mismatch |
| Verify Before Use | Amber | Registration, packaging evidence or verification outcome is inconclusive |
| Check Expiry Before Use | Amber | Registration and packaging checks pass, but physical expiry is unknown or invalid |
| No Detected Verification Concerns | Green | Active registration, sufficient matching evidence and detected expiry not passed |

Physical product expiry takes priority, followed by flagged identifiers, expired or inactive registration, significant mismatches and inconclusive evidence. A registration and packaging match can therefore coexist with a red or amber usage recommendation.

The interface uses theme-aware severity colours and explicit text labels rather than relying on colour alone. Green indicates no concerns detected by the implemented checks, not a guarantee of safety, quality or authenticity.

For prescribed medication, consult a pharmacist or prescriber before interrupting treatment. Confirm regulatory concerns through official NAFDAC channels.

## Scan History and Evidence Storage

The history page provides scan summaries, search, verdict filtering and record management. New scans are designed to retain structured verification results, including registration and expiry assessments, packaging details, comparisons, warnings and individual image OCR evidence.

The SQLite schema migration adds a `verification_data` field without deleting existing records. The migration was locally checked and preserved eight existing scans. Historical records created before the migration cannot recover evidence that was never stored. Complete historical evidence viewing is not claimed as a validated interface feature.

SQLite storage is local to the application environment; cloud persistence and isolation between users require further evaluation. Stored OCR text may contain information visible on submitted packaging.

## Official Product Documentation

Where available, NAFVerify provides access to Summary of Product Characteristics (SmPC) documents associated with registered medicinal products.

These documents may contain pharmaceutical composition, indications, dosage information, precautions and storage requirements.

An SmPC is a reference document and does not authenticate an individual physical product.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Application development |
| Streamlit 1.67.0 | Web interface |
| PaddleOCR 3.3.2 | Optical character recognition |
| PaddlePaddle 3.2.2 | Deep learning inference |
| PP-OCRv5 Mobile | Text detection and recognition |
| PaddleX 3.3.13 | OCR pipeline support |
| OpenCV 4.10.0.84 | Image processing |
| Pillow | Image preparation |
| NumPy | Numerical and image operations |
| RapidFuzz | Text similarity comparison |
| Requests | Registration record retrieval |
| Pandas | Tabular data handling |
| SQLite | Local history and registration caching |
| HTML and CSS | Interface styling |
| GitHub | Version control |
| Streamlit Community Cloud | Application hosting |

## Performance Evaluation

Local CPU benchmarks were conducted on the same eight product images during OCR optimization.

| Metric | Initial PaddleOCR | Adaptive Rotation | Final Optimized Version |
|---|---:|---:|---:|
| Average scan time | 21.62 s | 9.86 s | 9.75 s |
| Average excluding first scan | 16.51 s | 5.31 s | 5.26 s |
| Registration numbers detected | 8/8 | 8/8 | 8/8 |

Average processing time decreased by approximately 54.9%, while average processing time excluding the first scan decreased by approximately 68.1%.

| Sample | Final Processing Time |
|---|---:|
| Pack 1 | 41.17 s |
| Pack 2 | 2.64 s |
| Pack 3 | 5.11 s |
| Sample 4 | 5.89 s |
| Sample 5 | 6.44 s |
| Sample 6 | 5.02 s |
| Sample 7 | 9.28 s |
| Sample 8 | 2.42 s |

The first scan includes model initialization overhead.

These measurements describe an earlier local OCR optimization benchmark, not end-to-end performance of the enhanced multiple-image verification system.

The eight-image sample is insufficient to establish general OCR accuracy, counterfeit detection accuracy or production reliability.

### Enhanced Pipeline Validation

A subsequent local validation run processed the same eight product images using the enhanced extraction and verification pipeline.

| Metric | Observed result |
|---|---:|
| Images processed successfully | 8/8 |
| Runtime failures | 0 |
| Registration numbers detected | 8/8 |
| Verified | 1 |
| Unverifiable | 1 |
| Not found | 6 |
| Mismatch | 0 |

Spatial extraction improved selected company-role and packaging-date associations during development. In particular, grouped field extraction resolved an offset label/value layout that had previously produced incorrect batch and manufacturing-date candidates. These observations are limited to the development sample and are not independently annotated accuracy measurements. The verdict distribution describes lookup and evidence outcomes, not the number of genuine or counterfeit products.

## Automated Testing

During an earlier development stage, the following targeted test suite recorded 283 passing tests.

| Test Module | Passing Tests |
|---|---:|
| Verification pipeline | 33 |
| Structured product extraction | 30 |
| Evidence integration | 16 |
| Evidence comparison | 134 |
| Enhanced decision engine | 70 |
| Total | 283 |

These tests evaluate implemented software behaviour, including extraction rules, comparison logic, evidence merging, decision outcomes and pipeline integration.

They do not establish real-world OCR accuracy or physical product authentication accuracy.

A later targeted regression run recorded **240 passing tests in 15.31 seconds** after the spatial extraction and history storage changes. This run covered `test_spatial.py`, `test_pipeline.py`, `test_product_details.py`, `test_evidence.py` and `test_comparison.py`.

The two test runs cover different module sets and must not be added together. The repository also contains decision engine and product reporting tests. Dedicated tests for the latest usage recommendation logic, full history serialization and retrieval, and browser rendering remain to be confirmed.

For the targeted regression suite, run the following in a compatible environment with the project dependencies installed:

```bash
python -m pytest test_spatial.py test_pipeline.py test_product_details.py test_evidence.py test_comparison.py -q
```

Run the complete test suite from the repository root:

```bash
python -m pip install pytest
python -m pytest -v
```

## Repository Structure

```text
NAFVerify/
├── checker/
│   ├── __init__.py
│   ├── comparison.py
│   ├── decision.py
│   ├── evidence.py
│   ├── extract.py
│   ├── greenbook.py
│   ├── product_details.py
│   ├── read_text.py
│   ├── spatial.py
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
│   ├── reporting.py
│   └── verification_results.py
├── app.py
├── pipeline.py
├── test_comparison.py
├── test_decision.py
├── test_evidence.py
├── test_pipeline.py
├── test_product_details.py
├── test_reporting.py
├── test_spatial.py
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

On Debian-based Linux systems, the OpenCV runtime may require `libgl1` and `libglib2.0-0`, as listed in `packages.txt`.

Platform-specific PaddlePaddle wheel availability may vary.

Open `http://localhost:8501` in your browser.

The first OCR request may take longer while models are initialized or downloaded.

## Usage

1. Open Verify Product.
2. Upload one or two clear images of the same physical product package.
3. Alternatively, capture an image or enter the registration number manually.
4. Select Verify Product and wait for processing.
5. Review the verdict, product usage recommendation and registration validity.
6. Review the physical product expiry assessment and warnings.
7. Inspect detected packaging information and official registration details.
8. Expand the primary and supporting evidence comparisons.
9. Access official product documentation where available.
10. Review recommended actions.
11. Retake unclear images or correct a misread registration number where appropriate.
12. Use Scan History to review previous verification summaries.
13. Use Report Product to prepare a report for submission through appropriate official channels.

## Deployment

NAFVerify has a Streamlit Community Cloud deployment. The live deployment may not yet contain all of the latest local development changes.

Deployment configuration:

- Entry point: `app.py`
- Python version: 3.11
- Python dependencies: `requirements.txt`
- Linux system dependencies: `packages.txt`
- Deployment branch: `main`

[Open the Live Application](https://nafverify-cosnznxigevbrakhrupfto.streamlit.app/)

## Application Screenshots

The application provides light and dark appearance modes, multiple-image verification, detailed evidence comparisons and official product documentation.

Explore the live application to view the current interface.

<!-- Add verified repository-hosted screenshots here when available:
- Verification page — light mode
- Verification page — dark mode
- Multiple-image verification and evidence comparisons
- Expired registration and product usage recommendation
- Scan history
-->

## Limitations

- Available Greenbook records may not cover every NAFDAC-regulated product.
- Absence of a registration record does not prove counterfeiting.
- Greenbook retrieval depends on external website availability and structure and is not an official API integration.
- Cached registration records may not reflect recent regulatory changes.
- Poor lighting, blur, small text and damaged packaging can affect OCR extraction.
- Packaging evidence extraction uses heuristic rules and may produce incomplete or incorrect candidates.
- A copied registration number and matching packaging information can appear on counterfeit products.
- Registration expiry and physical product expiry are distinct.
- The registered applicant may differ from the physical manufacturer.
- Some product categories lack fields required by the current pharmaceutical-oriented comparison rules.
- The application's existing flagged identifier list requires independent validation.
- Manual registration correction may produce a conflict when it differs from detected OCR evidence.
- Older scan records contain summaries only; complete evidence storage and retrieval for new scans require end-to-end validation.
- Spatial extraction relies on layout heuristics and may fail on ambiguous or rotated packaging.
- Usage recommendations are precautionary, rule-based guidance and are not clinical or regulatory determinations.
- Local SQLite history and caching should not be assumed to provide durable cloud storage.
- Automated software tests do not establish real-world authentication accuracy.
- Production concurrency and repeated-scan reliability require further evaluation.

## Future Improvements

- Expand evaluation using independently annotated product images.
- Measure field-level OCR extraction and comparison accuracy.
- Improve support for non-medicinal product categories.
- Extend spatial extraction to more complex, rotated and curved packaging layouts.
- Improve registration correction and conflict resolution.
- Validate complete evidence persistence and improve historical evidence viewing.
- Expand automated coverage of product usage recommendations and verify severity colours in both appearance modes.
- Improve product report preparation and evidence export.
- Improve synchronization between newly selected images and displayed results.
- Evaluate cloud resource usage and concurrent OCR processing.
- Explore barcode and QR-code verification.
- Explore authorized registration data integrations.
- Improve persistent storage and history management.

## Contributors and Acknowledgements

Developed collaboratively by Group 4, NCAIR Data Science Advanced, Cohort 40, as part of the NAFDAC Barcode Verification project.

Acknowledgements to the National Centre for Artificial Intelligence and Robotics (NCAIR), National Information Technology Development Agency (NITDA), project facilitators and participating group members.

Additional acknowledgements to the maintainers of PaddleOCR, PaddlePaddle, Streamlit and the other open-source technologies used in this application.

## Disclaimer

NAFVerify is an independent educational project and is not affiliated with or endorsed by NAFDAC.

Results are informational and depend on available registration records, image quality and automated matching rules.

Do not use the application as the sole basis for deciding whether a product is genuine or safe. Usage recommendations are precautionary and do not replace advice from qualified professionals. For prescribed medication, consult a pharmacist or prescriber before interrupting treatment.

Consult official NAFDAC channels for authoritative regulatory guidance and reporting.
