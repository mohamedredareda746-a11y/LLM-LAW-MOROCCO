from pathlib import Path
import re
import json
import pymupdf

BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "footnote_pairing_v2_report.txt"
)

ARABIC = re.compile(r"[\u0600-\u06FF]")

DIGITS = {
    "٠": "0", "١": "1", "٢": "2",
    "٣": "3", "٤": "4", "٥": "5",
    "٦": "6", "٧": "7", "٨": "8",
    "٩": "9"
}

SUPER = {
    "¹": "1", "²": "2", "³": "3",
    "⁴": "4", "⁵": "5", "⁶": "6"
}


def get_text(span):
    return "".join(
        char.get("c", "")
        for char in span.get("chars", [])
    ).strip()


def normalize_number(value):
    value = value.translate(str.maketrans(DIGITS))
    return SUPER.get(value, value)


def gap_x(a, b):
    if a[2] < b[0]:
        return b[0] - a[2]

    if b[2] < a[0]:
        return a[0] - b[2]

    return 0


def overlap_ratio(a, b):
    overlap = max(
        0,
        min(a[3], b[3]) - max(a[1], b[1])
    )

    height = min(
        a[3] - a[1],
        b[3] - b[1]
    )

    if height <= 0:
        return 0

    return overlap / height


def is_arabic_word(text):
    return len(ARABIC.findall(text)) >= 2


def collect_spans(page):

    result = []

    data = page.get_text("rawdict")

    for block in data.get("blocks", []):

        if block.get("type") != 0:
            continue

        for line in block.get("lines", []):

            for span in line.get("spans", []):

                text = get_text(span)

                if not text:
                    continue

                result.append({
                    "text": text,
                    "bbox": span.get("bbox"),
                    "size": span.get("size", 0),
                    "font": span.get("font", "")
                })

    return result


def main():

    matches = []
    diagnostics = []

    with pymupdf.open(PDF) as doc:

        for page_index, page in enumerate(doc):

            spans = collect_spans(page)

            body_limit = page.rect.height * 0.80

            # Find footnote numbers near page bottom.
            footnotes = []

            for digit in spans:

                number = normalize_number(digit["text"])

                if not number.isdigit():
                    continue

                digit_box = digit["bbox"]

                if digit_box[1] < body_limit:
                    continue

                for dash in spans:

                    if dash["text"].strip() not in ("-", "–", "−"):
                        continue

                    dash_box = dash["bbox"]

                    if (
                        gap_x(digit_box, dash_box) <= 6
                        and overlap_ratio(digit_box, dash_box) >= 0.5
                    ):

                        footnotes.append({
                            "number": number,
                            "marker": digit,
                            "dash": dash
                        })

                        break

            # Search for matching digits next to Arabic words.
            for footnote in footnotes:

                number = footnote["number"]

                for digit in spans:

                    if normalize_number(digit["text"]) != number:
                        continue

                    digit_box = digit["bbox"]

                    if digit_box[1] >= body_limit:
                        continue

                    for word in spans:

                        if not is_arabic_word(word["text"]):
                            continue

                        word_box = word["bbox"]

                        gap = gap_x(digit_box, word_box)
                        overlap = overlap_ratio(
                            digit_box, word_box
                        )

                        if gap <= 3 and overlap >= 0.60:

                            matches.append({
                                "page": page_index + 1,
                                "number": number,
                                "attached_text": word["text"],
                                "marker_font": digit["font"],
                                "marker_size": digit["size"],
                                "word_size": word["size"],
                                "horizontal_gap": round(gap, 3),
                                "vertical_overlap": round(overlap, 3),
                                "footnote_marker": footnote["marker"]["text"],
                                "footnote_dash": footnote["dash"]["text"]
                            })

                            break

            # Keep information about detected bottom footnotes.
            for note in footnotes:

                diagnostics.append({
                    "page": page_index + 1,
                    "note_number": note["number"],
                    "marker_size": note["marker"]["size"]
                })

    lines = [
        "MOROCCAN LEGAL AI",
        "FOOTNOTE PAIRING V2",
        "=" * 50,
        f"Footnote candidates: {len(diagnostics)}",
        f"Probable pairs: {len(matches)}",
        "",
        "FOOTNOTE CANDIDATES",
        "=" * 50
    ]

    for item in diagnostics:
        lines.append(
            f"Page {item['page']} | "
            f"Note {item['note_number']} | "
            f"Size {item['marker_size']}"
        )

    lines.extend([
        "",
        "PROBABLE MATCHES",
        "=" * 50
    ])

    for item in matches:

        for key, value in item.items():
            lines.append(f"{key}: {value}")

        lines.append("-" * 40)

    if not matches:
        lines.append("No probable pairs detected.")

    OUTPUT.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("FOOTNOTE PAIRING V2 COMPLETED")
    print("Footnote candidates:", len(diagnostics))
    print("Probable pairs:", len(matches))
    print("Report:", OUTPUT)


if __name__ == "__main__":
    main()