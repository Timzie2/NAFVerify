import re

from checker.extract import extract_nrn


# =========================================
# STRUCTURED PRODUCT INFORMATION EXTRACTION
# =========================================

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
        fields["NAFDAC Registration Number"] = extract_nrn(text)

    # Batch number: support a value on the same or following line.
    batch_match = re.search(
        r"BATCH\s*(?:NO\.?|NUMBER)?\s*[:.]?\s*"
        r"([A-Z0-9-]+)",
        text
    )

    if batch_match:
        value = batch_match.group(1).strip()

        if (
            value not in {
                "NO", "NUMBER", "CHECK",
                "SEE", "REFER", "PRINTED",
                "SIDE", "BOTTOM", "TOP"
            }
            and re.search(r"\d", value)
        ):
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
        r"(?P<month>"
        r"JAN|FEB|MAR|APR|MAY|JUN|"
        r"JUL|AUG|SEP|OCT|NOV|DEC"
        r"|0[1-9]|1[0-2]|[1-9])"
        r"[\s./-]+"
        r"(?P<year>20\d{2}|\d{2})"
        r"(?![\w/.-])"
    )

    compact_date_pattern = (
        r"(?<![\w/.-])"
        r"(?P<month>0[1-9]|1[0-2])"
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

        if not date_match:

            date_match = re.match(
                compact_date_pattern,
                section.lstrip(" :.\t")
            )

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

# =========================================
# PRODUCT STRENGTH EXTRACTION
# =========================================

STRENGTH_PATTERN = re.compile(
    r"(?<![\w.])"
    r"(\d+(?:\.\d+)?)"
    r"[ \t]*"
    r"(MCG|UG|ΜG|µG|MG|KG|G|ML|IU|L|%)"
    r"(?![\w])",
    re.IGNORECASE
)


# Preserve complete concentration expressions.
# Explicit mass-to-mass ratios remain ambiguous
# and are handled separately.

CONCENTRATION_PATTERN = re.compile(
    r"(?<![\w.])"
    r"(?P<amount>\d+(?:\.\d+)?)"
    r"[ \t]*"
    r"(?P<unit>MCG|UG|ΜG|µG|MG|KG|G|IU)"
    r"[ \t]*(?:/|\bper\b)[ \t]*"
    r"(?:"
    r"(?P<volume_amount>\d+(?:\.\d+)?)?"
    r"[ \t]*(?P<volume_unit>ML|L)"
    r"|"
    r"(?P<mass_unit>MCG|UG|ΜG|µG|MG|KG|G)"
    r")"
    r"(?![\w])",
    re.IGNORECASE
)


# =========================================
# NORMALIZE EXTRACTED UNITS
# =========================================

def normalize_extracted_unit(unit):

    unit = unit.lower()

    if unit in {"μg", "µg", "ug"}:
        return "mcg"

    return unit


# =========================================
# EXTRACT STRENGTH CANDIDATES
# =========================================

def extract_strengths(ocr_text):

    if not ocr_text:
        return []

    observations = []
    occupied_spans = []

    # =====================================
    # EXTRACT COMPLETE CONCENTRATIONS FIRST
    # =====================================

    for match in CONCENTRATION_PATTERN.finditer(
        ocr_text
    ):

        amount = match.group("amount")

        unit = normalize_extracted_unit(
            match.group("unit")
        )

        denominator_amount = match.group(
            "volume_amount"
        )

        denominator_unit = normalize_extracted_unit(
            match.group("volume_unit")
            or match.group("mass_unit")
        )

        denominator = (
            f"{denominator_amount} {denominator_unit}"
            if denominator_amount
            else denominator_unit
        )

        strength = (
            f"{amount} {unit}/{denominator}"
        )

        observations.append((
            match.start(),
            strength
        ))

        occupied_spans.append(
            match.span()
        )

    # =====================================
    # EXTRACT INDIVIDUAL MEASUREMENTS
    # =====================================

    for match in STRENGTH_PATTERN.finditer(
        ocr_text
    ):

        start, end = match.span()

        # Do not extract individual measurements
        # already captured within a concentration.

        if any(
            start < existing_end
            and end > existing_start
            for existing_start, existing_end
            in occupied_spans
        ):
            continue

        value = match.group(1)

        unit = normalize_extracted_unit(
            match.group(2)
        )

        strength = f"{value} {unit}"

        observations.append((
            start,
            strength
        ))

    # Preserve the original packaging text order.

    observations.sort(
        key=lambda observation: observation[0]
    )

    # Remove duplicate strength candidates.

    return list(dict.fromkeys(
        strength
        for _, strength in observations
    ))

# =========================================
# DOSAGE FORM EXTRACTION
# =========================================

DOSAGE_FORM_PATTERNS = {
    "Tablet": r"\btablets?\b",
    "Capsule": r"\b(?:capsules?|softgels?)\b",
    "Suspension": r"\bsuspensions?\b",
    "Syrup": r"\bsyrups?\b",
    "Injection": r"\b(?:injections?|injectable)\b",
    "Cream": r"\bcreams?\b",
    "Ointment": r"\bointments?\b",
    "Gel": r"\bgels?\b",
    "Drops": r"\bdrops?\b",
    "Solution": r"\bsolutions?\b",
    "Powder": r"\bpowders?\b",
    "Granules": r"\bgranules?\b",
    "Suppository": r"\bsuppositor(?:y|ies)\b",
    "Spray": r"\bsprays?\b",
    "Lotion": r"\blotions?\b",
    "Patch": r"\bpatch(?:es)?\b",
    "Inhaler": r"\binhalers?\b",
    "Emulsion": r"\bemulsions?\b",
    "Lozenge": r"\blozenges?\b"
}


def extract_dosage_forms(ocr_text):

    if not ocr_text:
        return []

    forms = []

    for dosage_form, pattern in DOSAGE_FORM_PATTERNS.items():

        if re.search(pattern, ocr_text, re.IGNORECASE):
            forms.append(dosage_form)

    return forms

# =========================================
# ROUTE OF ADMINISTRATION EXTRACTION
# =========================================

ROUTE_PATTERNS = {
    "Oral": r"\boral(?:ly)?\b|\bby mouth\b",
    "Topical": r"\btopical(?:ly)?\b",
    "External": r"\bexternal use\b",
    "Intravenous": r"\bintravenous(?:ly)?\b",
    "Intramuscular": r"\bintramuscular(?:ly)?\b",
    "Subcutaneous": r"\bsubcutaneous(?:ly)?\b",
    "Ophthalmic": r"\bophthalmic\b|\bocular\b",
    "Otic": r"\botic\b|\baural\b",
    "Nasal": r"\bnasal\b|\bintranasal\b",
    "Rectal": r"\brectal(?:ly)?\b",
    "Vaginal": r"\bvaginal(?:ly)?\b",
    "Inhalation": r"\binhalation\b",
    "Sublingual": r"\bsublingual(?:ly)?\b",
    "Transdermal": r"\btransdermal\b",
    "Buccal": r"\bbuccal\b"
}


def extract_routes(ocr_text):

    if not ocr_text:
        return []

    routes = []

    for route, pattern in ROUTE_PATTERNS.items():

        if re.search(pattern, ocr_text, re.IGNORECASE):
            routes.append(route)

    return routes

# =========================================
# PACK SIZE EXTRACTION
# =========================================

PACK_SIZE_PATTERNS = [
    # Multipack quantities
    r"\b\d+\s*[x×]\s*\d+"
    r"(?:\s*['’]?s\b|\s*(?:tablets?|capsules?|"
    r"sachets?|ampoules?|vials?)\b)?",

    # Individual unit quantities
    r"\b\d+\s*(?:tablets?|capsules?|"
    r"sachets?|ampoules?|vials?|softgels?)\b",

    # Explicit net weight or volume
    r"\bnet\s*(?:weight|volume|content[s]?)?"
    r"\s*[:.]?\s*\d+(?:\.\d+)?"
    r"\s*(?:kg|mg|g|ml|l)\b"
]


def extract_pack_sizes(ocr_text):

    if not ocr_text:
        return []

    pack_sizes = []
    occupied_spans = []

    for pattern in PACK_SIZE_PATTERNS:

        for match in re.finditer(
            pattern,
            ocr_text,
            re.IGNORECASE
        ):

            start, end = match.span()

            # Avoid extracting part of an existing match.
            if any(
                start < existing_end
                and end > existing_start
                for existing_start, existing_end
                in occupied_spans
            ):
                continue

            value = match.group().lower()

            value = re.sub(
                r"\s*[x×]\s*",
                " x ",
                value
            )

            value = re.sub(
                r"^net\s*(?:weight|volume|content[s]?)?"
                r"\s*[:.]?\s*",
                "",
                value
            )

            value = re.sub(r"\s+", " ", value).strip()

            occupied_spans.append((start, end))

            if value not in pack_sizes:
                pack_sizes.append(value)

    return pack_sizes

# =========================================
# COMPANY INFORMATION EXTRACTION
# =========================================

COMPANY_PATTERNS = {
    "manufacturer": (
        r"\b(?:manufactured|manutactured|"
        r"manufacture[d]?|manufacturcd|"
        r"produced|made|mfg\.?)"
        r"(?:[ \t]+in[ \t]+[A-Za-z]+"
        r"(?:[ \t]+[A-Za-z]+){0,3}?)?"
        r"[ \t]+by\b"
        r"(?:[ \t]*/[ \t]*fabriqu[eé]"
        r"[ \t]+par\b)?"
        r"|\bfabriqu[eé][ \t]+par\b"
        r"|\bmanufacturer\s*:"
    ),
    "manufactured_for": (
        r"\b(?:manufactured|produced|made|mfg\.?)"
        r"\s+for\b"
        r"|^[ \t]*for[ \t]*:"
        r"(?=[ \t]*[^\r\n]+"
        r"\b(?:limited|ltd|plc|inc|llc|gmbh)\b)"
    ),
    "marketer": (
        r"\b(?:marketed|promoted)\s+by\b"
        r"|\bmarketer\s*:"
    ),
    "distributor": (
        r"\bdistributed\s+by\b"
        r"|\bdistributor\s*:"
    ),
    "importer": (
        r"\bimported\s+by\b"
        r"|\bimporter\s*:"
    ),
    "applicant": (
        r"\b(?:registered\s+applicant|"
        r"registration\s+holder|"
        r"marketing\s+authori[sz]ation\s+holder)"
        r"\s*:?"
        r"|\bapplicant\s*:"
    )
}

def normalize_company_spacing(value):

    value = re.sub(
        r"(?<=[A-Z])"
        r"(PLC|LIMITED|LTD|GMBH|LLC)$",
        r" \1",
        value
    )

    value = re.sub(
        r"(?<=[A-Z])NIGERIA(?=\s|$)",
        " NIGERIA",
        value
    )

    return value


# =========================================
# COMPANY NAME RECOGNITION
# =========================================

COMPANY_SUFFIX_PATTERN = re.compile(
    r"\b(?:"
    r"limited|ltd|plc|inc|incorporated|"
    r"llc|corporation|corp|gmbh|"
    r"pvt\.?\s*ltd|"
    r"private\s+limited|"
    r"co\.?\s*ltd"
    r")\b\.?",
    re.IGNORECASE
)


COMPANY_KEYWORD_PATTERN = re.compile(
    r"\b(?:"
    r"pharmaceuticals?|pharma|"
    r"laboratories|industries|"
    r"healthcare|biotech|"
    r"enterprises|ventures"
    r")\b",
    re.IGNORECASE
)


COMPANY_STOP_PATTERN = re.compile(
    r"^(?:"
    r"NAFDAC|BATCH|EXPIRY|EXP\b|MFG\b|"
    r"MFD\b|COMPOSITION|DOSAGE|"
    r"INDICATIONS?|CONTRA[\s-]*INDICATIONS?|"
    r"ADMINISTRATION|"
    r"STORAGE|WARNING|CAUTION|"
    r"KEEP\b|STORE\b|"
    r"PROTECT\b|REFER\b|"
    r"EXCIPIENTS|COLOU?R\b|"
    r"ADDRESS\b|TEL\b|TELEPHONE\b|PHONE\b|"
    r"E[\s-]?MAIL\b|WEBSITE\b|"
    r"FAX\b|MOBILE\b|"
    r"FACEBOOK\b|INSTAGRAM\b|"
    r"TWITTER\b|WHATSAPP\b|"
    r"CUSTOMER\s+CARE\b|"
    r"TOLL[\s-]*FREE\b|"
    r"WWW\.|HTTPS?[:/]|"
    r"\d"
    r")",
    re.IGNORECASE
)

# =========================================
# CLEAN COMPANY NAME
# =========================================

def clean_company_name(value):

    value = re.sub(
        r"\s+",
        " ",
        value or ""
    ).strip(" :;,/")

    value = normalize_company_spacing(value)

    if not value:
        return ""

    if COMPANY_STOP_PATTERN.search(value):
        return ""

    if re.search(
        r"@|www\.|https?[:/]|"
        r"\b[\w.-]+\.(?:com|org|net|ng)\b",
        value,
        re.IGNORECASE
    ):
        return ""

    if re.fullmatch(
        r"(?:fabriqu[eé]\s+par|"
        r"manufactured\s+by|"
        r"manufactured\s+for|"
        r"for|manufacturer|address)",
        value,
        re.IGNORECASE
    ):
        return ""

    if len(value) > 160:
        return ""

    if not re.search(r"[A-Za-z]", value):
        return ""

    suffix = COMPANY_SUFFIX_PATTERN.search(value)

    if suffix:
        value = value[:suffix.end()]

    return value.strip(" :;,/")


# =========================================
# IDENTIFY POSSIBLE COMPANY NAME
# =========================================

def is_company_candidate(value):

    if not value:
        return False

    if COMPANY_STOP_PATTERN.search(value):
        return False

    if len(value) > 160:
        return False

    if len(value.split()) < 2:
        return False

    return bool(
        COMPANY_SUFFIX_PATTERN.search(value)
        or COMPANY_KEYWORD_PATTERN.search(value)
    )


# =========================================
# EXTRACT MULTILINE COMPANY NAME
# =========================================

def extract_company_name(section):

    lines = [
        line.strip(" :;,")
        for line in section.splitlines()
        if line.strip(" :;,")
    ]

    if not lines:
        return None

    first_line = lines[0]

    if COMPANY_STOP_PATTERN.search(first_line):
        return None

    if COMPANY_SUFFIX_PATTERN.search(first_line):
        return clean_company_name(first_line)

    company = first_line

    # Inspect up to two additional lines.
    for line in lines[1:3]:

        if COMPANY_STOP_PATTERN.search(line):
            break

        # Only join lines with company-related evidence.
        if not (
            COMPANY_SUFFIX_PATTERN.search(line)
            or COMPANY_KEYWORD_PATTERN.search(line)
        ):
            break

        candidate = f"{company} {line}"

        if len(candidate) > 160:
            break

        company = candidate

        if COMPANY_SUFFIX_PATTERN.search(company):
            break

    return clean_company_name(company)


# =========================================
# EXTRACT COMPANY INFORMATION
# =========================================

def extract_companies(ocr_text):

    companies = {
        role: []
        for role in COMPANY_PATTERNS
    }

    companies["unknown"] = []

    if not ocr_text:
        return companies

    combined_pattern = "|".join(
        f"(?P<{role}>{pattern})"
        for role, pattern in COMPANY_PATTERNS.items()
    )

    matches = list(
        re.finditer(
            combined_pattern,
            ocr_text,
            re.IGNORECASE | re.MULTILINE
        )
    )

    # Extract explicitly labelled company names.
    for index, match in enumerate(matches):

        role = match.lastgroup

                # A standalone "For:" label requires
        # preceding manufacturing context.
        if (
            role == "manufactured_for"
            and re.match(
                r"^\s*for\s*:",
                match.group(),
                re.IGNORECASE
            )
        ):
            if (
                index == 0
                or matches[index - 1].lastgroup
                != "manufacturer"
                or match.start()
                - matches[index - 1].end() > 300
            ):
                continue

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(ocr_text)
        )

        section = ocr_text[match.end():end]

        section = section.lstrip(" :.\t\r\n")

        company = extract_company_name(section)

        if company and company not in companies[role]:
            companies[role].append(company)

    # Preserve already identified company names.
    known_names = {
        normalize_product_text(company)
        for values in companies.values()
        for company in values
    }

    # Detect company names without explicit role labels.
    lines = [
        line.strip()
        for line in ocr_text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):

        if COMPANY_STOP_PATTERN.search(line):
            continue

        if re.search(
            combined_pattern,
            line,
            re.IGNORECASE
        ):
            continue

        company = extract_company_name(
            "\n".join(lines[index:index + 3])
        )

        if not is_company_candidate(company):
            continue

        normalized = normalize_product_text(company)

        # Avoid duplicating complete or partial known names.
        if any(
            normalized == known
            or f" {normalized} " in f" {known} "
            or f" {known} " in f" {normalized} "
            for known in known_names
        ):
            continue

        companies["unknown"].append(company)

        known_names.add(normalized)

    return companies

# =========================================
# PRODUCT NAME AND BRAND EVIDENCE
# =========================================

def normalize_product_text(text):

    if not text:
        return ""

    text = text.casefold()

    text = re.sub(r"[^\w\s]", " ", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_brand_evidence(ocr_text, official_name):

    result = {
        "official_name": official_name,
        "brand_candidate": None,
        "detected_brand": None,
        "brand_detected": False
    }

    if not official_name:
        return result

    normalized_name = normalize_product_text(
        official_name
    )

    words = normalized_name.split()

    if not words:
        return result

    # Initial brand candidate from the registered name.
    brand = words[0]

    result["brand_candidate"] = brand

    if not ocr_text:
        return result

    normalized_ocr = normalize_product_text(
        ocr_text
    )

    if re.search(
        rf"\b{re.escape(brand)}\b",
        normalized_ocr
    ):

        result["detected_brand"] = brand
        result["brand_detected"] = True

    return result

# =========================================
# ACTIVE INGREDIENT EVIDENCE
# =========================================

def extract_ingredient_evidence(
    ocr_text,
    official_ingredients
):

    result = {
        "expected_ingredients": [],
        "detected_ingredients": [],
        "undetected_ingredients": [],
        "all_detected": False
    }

    if not official_ingredients:
        return result

    ingredients = [
        ingredient.strip()
        for ingredient in re.split(
            r"[;\n]+",
            official_ingredients
        )
        if ingredient.strip()
    ]

    ingredients = list(dict.fromkeys(ingredients))

    result["expected_ingredients"] = ingredients

    normalized_ocr = normalize_product_text(
        ocr_text
    )

    for ingredient in ingredients:

        normalized_ingredient = normalize_product_text(
            ingredient
        )

        if normalized_ingredient and re.search(
            rf"\b{re.escape(normalized_ingredient)}\b",
            normalized_ocr
        ):

            result["detected_ingredients"].append(
                ingredient
            )

        else:

            result["undetected_ingredients"].append(
                ingredient
            )

    result["all_detected"] = (
        bool(ingredients)
        and not result["undetected_ingredients"]
    )

    return result

# =========================================
# UNIFIED PRODUCT INFORMATION EXTRACTION
# =========================================

def extract_product_details(
    ocr_text,
    registration_number=None,
    record=None
):

    record = record or {}
    ocr_text = ocr_text or ""

    # Extract basic packaging information.
    basic_fields = extract_ocr_fields(
        ocr_text,
        registration_number
    )

    # Extract additional packaging evidence.
    details = {
        "registration_number": basic_fields[
            "NAFDAC Registration Number"
        ],
        "batch_number": basic_fields["Batch Number"],
        "manufacturing_date": basic_fields[
            "Manufacturing Date"
        ],
        "expiry_date": basic_fields["Expiry Date"],

        "strengths": extract_strengths(ocr_text),

        "dosage_forms": extract_dosage_forms(
            ocr_text
        ),

        "routes": extract_routes(ocr_text),

        "pack_sizes": extract_pack_sizes(ocr_text),

        "companies": extract_companies(ocr_text),

        "brand_evidence": extract_brand_evidence(
            ocr_text,
            record.get("name")
        ),

        "ingredient_evidence": extract_ingredient_evidence(
            ocr_text,
            record.get("ingredients")
        )
    }

    return details