"""Spatial association of OCR text regions."""

import re

from checker.product_details import (
    COMPANY_PATTERNS,
    COMPANY_STOP_PATTERN,
    COMPANY_SUFFIX_PATTERN,
    extract_company_name,
    normalize_product_text
)


# =========================================
# COMPANY LABEL PATTERN
# =========================================

COMPANY_LABEL_PATTERN = re.compile(
    "|".join(
        f"(?P<{role}>{pattern})"
        for role, pattern in COMPANY_PATTERNS.items()
    ),
    re.IGNORECASE
)


# =========================================
# FILTER OCR REGIONS
# =========================================

def filter_regions(regions, min_confidence=0.60):

    filtered = []

    for region in regions or []:

        text = (region.get("text") or "").strip()

        bounds = region.get("bounds")

        confidence = region.get("confidence")

        if not text or not bounds:
            continue

        if (
            confidence is not None
            and confidence < min_confidence
        ):
            continue

        if (
            bounds["width"] <= 0
            or bounds["height"] <= 0
        ):
            continue

        filtered.append(region)

    return sorted(
        filtered,
        key=lambda region: (
            region["bounds"]["center_y"],
            region["bounds"]["x_min"]
        )
    )


# =========================================
# CHECK HORIZONTAL ALIGNMENT
# =========================================

def is_same_column(anchor, candidate):

    anchor_bounds = anchor["bounds"]
    candidate_bounds = candidate["bounds"]

    tolerance = max(
        anchor_bounds["height"] * 2,
        20
    )

    left_difference = abs(
        anchor_bounds["x_min"]
        - candidate_bounds["x_min"]
    )

    overlap = max(
        0,
        min(
            anchor_bounds["x_max"],
            candidate_bounds["x_max"]
        )
        - max(
            anchor_bounds["x_min"],
            candidate_bounds["x_min"]
        )
    )

    minimum_width = min(
        anchor_bounds["width"],
        candidate_bounds["width"]
    )

    overlap_ratio = (
        overlap / minimum_width
        if minimum_width > 0
        else 0
    )

    return (
        left_difference <= tolerance
        or overlap_ratio >= 0.60
    )


# =========================================
# FIND TEXT ASSOCIATED WITH COMPANY LABEL
# =========================================

def collect_company_lines(anchor, regions):

    anchor_bounds = anchor["bounds"]

    max_distance = max(
        anchor_bounds["height"] * 6,
        100
    )

    candidates = []

    for region in regions:

        if region is anchor:
            continue

        bounds = region["bounds"]

        distance = (
            bounds["center_y"]
            - anchor_bounds["center_y"]
        )

        if distance <= 0:
            continue

        if distance > max_distance:
            continue

        if not is_same_column(anchor, region):
            continue

                # Avoid associating vertically oriented
        # text with horizontal company labels.
        if bounds["height"] > bounds["width"] * 1.5:
            continue

        candidates.append(region)

    lines = []

    for region in candidates:

        text = region["text"].strip()

        # Stop at the next company role.
        if COMPANY_LABEL_PATTERN.search(text):
            break

        # Stop at unrelated information or addresses.
        if COMPANY_STOP_PATTERN.search(text):
            if lines:
                break

            continue

        cleaned = extract_company_name(text)

        if not cleaned:
            continue

        lines.append(cleaned)

        if COMPANY_SUFFIX_PATTERN.search(text):
            break

        if len(lines) >= 3:
            break

    return lines


# =========================================
# EXTRACT SPATIAL COMPANY INFORMATION
# =========================================

def extract_spatial_companies(regions):

    companies = {
        role: []
        for role in COMPANY_PATTERNS
    }

    companies["unknown"] = []

    regions = filter_regions(regions)

    for region in regions:

        text = region["text"]

        match = COMPANY_LABEL_PATTERN.search(text)

        if not match:
            continue

        role = match.lastgroup

        bounds = region["bounds"]

        # Do not apply horizontal association
        # rules to vertically oriented labels.
        if bounds["height"] > bounds["width"] * 1.5:
            continue

        # Standalone "For:" requires nearby
        # manufacturing context.
        if (
            role == "manufactured_for"
            and re.match(
                r"^\s*for\s*:",
                match.group(),
                re.IGNORECASE
            )
        ):

            has_manufacturer_context = any(
                re.search(
                    COMPANY_PATTERNS["manufacturer"],
                    previous["text"],
                    re.IGNORECASE
                )
                and 0 < (
                    bounds["center_y"]
                    - previous["bounds"]["center_y"]
                ) <= max(bounds["height"] * 12, 150)
                and is_same_column(previous, region)
                for previous in regions
            )

            if not has_manufacturer_context:
                continue

        inline_name = text[
            match.end():
        ].strip(" :;,")

        lines = []

        if inline_name:
            lines.append(inline_name)

        if not COMPANY_SUFFIX_PATTERN.search(
            inline_name
        ):

            lines.extend(
                collect_company_lines(
                    region,
                    regions
                )
            )

        company = extract_company_name(
            "\n".join(lines)
        )

        if not company:
            continue

        if COMPANY_STOP_PATTERN.search(company):
            continue

        normalized = normalize_product_text(
            company
        )

        if not normalized:
            continue

        existing = {
            normalize_product_text(value)
            for value in companies[role]
        }

        if normalized not in existing:
            companies[role].append(company)

    return companies

# =========================================
# SPATIAL PACKAGING FIELD EXTRACTION
# =========================================

FIELD_LABEL_PATTERNS = {
    "batch_number": (
        r"\bBATCH(?:\s*(?:NO\.?|NUMBER))?"
        r"\s*[:.]?"
    ),
    "manufacturing_date": (
        r"\b(?:MFG|MFD|MANUFACTURING|"
        r"MANUFACTURE)\b"
        r"\.?\s*(?:DATE\b)?\s*[:.]?"
    ),
    "expiry_date": (
        r"\b(?:EXP|EXPIRY|EXPIRATION)\b"
        r"\.?\s*(?:DATE\b)?\s*[:.]?"
    )
}


# =========================================
# NORMALIZE PACKAGING FIELD VALUES
# =========================================

def normalize_spatial_field(field, value):

    value = value.strip(" :;,").upper()

    if field == "batch_number":

        if (
            re.fullmatch(r"[A-Z0-9-]{3,25}", value)
            and re.search(r"\d", value)
        ):
            return value

        return None

    months = [
        "JAN", "FEB", "MAR", "APR",
        "MAY", "JUN", "JUL", "AUG",
        "SEP", "OCT", "NOV", "DEC"
    ]

    match = re.fullmatch(
        r"(JAN|FEB|MAR|APR|MAY|JUN|"
        r"JUL|AUG|SEP|OCT|NOV|DEC|"
        r"0[1-9]|1[0-2]|[1-9])"
        r"[\s./-]+"
        r"(20\d{2}|\d{2})",
        value
    )

    if not match:

        match = re.fullmatch(
            r"(0[1-9]|1[0-2])"
            r"(20\d{2}|\d{2})",
            value
        )

    if not match:
        return None

    month, year = match.groups()

    if month.isdigit():
        month = months[int(month) - 1]

    if len(year) == 2:
        year = "20" + year

    return f"{month}-{year}"

# =========================================
# EXTRACT GROUPED PACKAGING FIELDS
# =========================================

def extract_grouped_fields(regions):

    regions = filter_regions(regions)

    field_order = [
        "batch_number",
        "manufacturing_date",
        "expiry_date"
    ]

    anchors = {}

    for region in regions:

        for field, pattern in FIELD_LABEL_PATTERNS.items():

            if re.fullmatch(
                pattern,
                region["text"].strip(),
                re.IGNORECASE
            ):

                if field in anchors:
                    return {}

                anchors[field] = region

    if len(anchors) != 3:
        return {}

    labels = [
        anchors[field]["bounds"]
        for field in field_order
    ]

    height = max(
        bounds["height"]
        for bounds in labels
    )

    # Labels must form an ordered column.
    if not (
        labels[0]["center_y"]
        < labels[1]["center_y"]
        < labels[2]["center_y"]
    ):
        return {}

    if any(
        not is_same_column(
            anchors[field_order[0]],
            anchors[field]
        )
        for field in field_order[1:]
    ):
        return {}

    if (
        labels[2]["center_y"]
        - labels[0]["center_y"]
        > height * 5
    ):
        return {}

    left = min(b["x_min"] for b in labels)
    right = max(b["x_max"] for b in labels)

    top = labels[0]["center_y"] - height * 2
    bottom = labels[2]["center_y"] + height * 2

    groups = []

    # Inspect both sides of the label column.
    for side in ("left", "right"):

        candidates = []

        for region in regions:

            bounds = region["bounds"]

            if not top <= bounds["center_y"] <= bottom:
                continue

            if bounds["height"] > bounds["width"] * 1.5:
                continue

            if side == "right":

                gap = bounds["x_min"] - right

            else:

                gap = left - bounds["x_max"]

            if not 0 <= gap <= height * 6:
                continue

            if not normalize_spatial_field(
                "batch_number",
                region["text"]
            ) and not normalize_spatial_field(
                "expiry_date",
                region["text"]
            ):
                continue

            candidates.append(region)

        if len(candidates) != 3:
            continue

        candidates.sort(
            key=lambda region:
            region["bounds"]["center_y"]
        )

        if any(
            not is_same_column(candidates[0], candidate)
            for candidate in candidates[1:]
        ):
            continue

        values = {}

        for field, candidate in zip(
            field_order,
            candidates
        ):

            values[field] = normalize_spatial_field(
                field,
                candidate["text"]
            )

        if not all(values.values()):
            continue

        # Reject inconsistent vertical offsets.
        offsets = [
            candidate["bounds"]["center_y"]
            - label["center_y"]
            for candidate, label in zip(
                candidates,
                labels
            )
        ]

        if max(offsets) - min(offsets) > height:
            continue

        # Manufacturing must precede expiry.
        from datetime import datetime

        manufacturing = datetime.strptime(
            values["manufacturing_date"],
            "%b-%Y"
        )

        expiry = datetime.strptime(
            values["expiry_date"],
            "%b-%Y"
        )

        if manufacturing >= expiry:
            continue

        groups.append(values)

    if len(groups) != 1:
        return {}

    return groups[0]


# =========================================
# EXTRACT SPATIAL PACKAGING FIELDS
# =========================================

def extract_spatial_fields(regions):

    fields = {
        field: None
        for field in FIELD_LABEL_PATTERNS
    }

    regions = filter_regions(regions)

    proposals = {
        field: []
        for field in fields
    }

    for anchor in regions:

        text = anchor["text"].strip()

        bounds = anchor["bounds"]

        if bounds["height"] > bounds["width"] * 1.5:
            continue

        for field, pattern in FIELD_LABEL_PATTERNS.items():

            match = re.match(
                pattern,
                text,
                re.IGNORECASE
            )

            if not match:
                continue

            # Prefer values on the same OCR line.
            inline = normalize_spatial_field(
                field,
                text[match.end():]
            )

            if inline:

                proposals[field].append(
                    (0, inline, id(anchor))
                )

                continue

            # Search nearby standalone values.
            for candidate in regions:

                if candidate is anchor:
                    continue

                candidate_bounds = candidate["bounds"]

                if (
                    candidate_bounds["height"]
                    > candidate_bounds["width"] * 1.5
                ):
                    continue

                value = normalize_spatial_field(
                    field,
                    candidate["text"]
                )

                if not value:
                    continue

                dx = (
                    candidate_bounds["center_x"]
                    - bounds["center_x"]
                )

                dy = (
                    candidate_bounds["center_y"]
                    - bounds["center_y"]
                )

                height = max(
                    bounds["height"],
                    candidate_bounds["height"],
                    1
                )

                # Same row, either side of the label.
                same_row = (
                    abs(dy) <= height * 0.6
                    and abs(dx) <= max(
                        bounds["width"] * 2,
                        height * 8
                    )
                )

                # Nearby value above or below the label.
                same_column = (
                    is_same_column(anchor, candidate)
                    and abs(dy) <= height * 3
                )

                if not same_row and not same_column:
                    continue

                if same_row:

                    score = (
                        abs(dx) / height
                        + abs(dy) / height
                    )

                else:

                    score = (
                        2
                        + abs(dy) / height
                        + abs(dx) / height
                    )

                proposals[field].append(
                    (score, value, id(candidate))
                )

    # Select the closest unambiguous value.
    selected = {}

    for field, candidates in proposals.items():

        if not candidates:
            continue

        candidates.sort(key=lambda item: item[0])

        best = candidates[0]

        if any(
            candidate[1] != best[1]
            and candidate[0] - best[0] < 0.5
            for candidate in candidates[1:]
        ):
            continue

        selected[field] = best

    # Prevent the same OCR region from supplying
    # multiple unrelated packaging fields.
    for field, best in selected.items():

        if any(
            other_field != field
            and other[2] == best[2]
            for other_field, other in selected.items()
        ):
            continue

        fields[field] = best[1]

    # Prefer a consistent grouped association
    # over independent nearest-value matching.
    grouped_fields = extract_grouped_fields(regions)

    fields.update(grouped_fields)

    return fields