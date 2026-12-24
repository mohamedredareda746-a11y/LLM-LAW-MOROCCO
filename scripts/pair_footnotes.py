from pathlib import Path
import re
import json
import pymupdf

BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "footnote_pairing_report.txt"
)

ARABIC = re.compile(r"[\u0600-\u06FF]")

DIGITS = re.compile(r"^[0-9٠-٩]{1,2}$")


def get_text(span):
    return "".join(
        char.get("c", "")
        for char in span.get("chars", [])
    )


def get_bbox(span):
    return span.get("bbox", (0, 0, 0, 0))


def is_arabic_word(text):
    return len(ARABIC.findall(text)) >= 2


def vertical_overlap(a, b):
    top = max(a[1], b[1])
    bottom = min(a[3], b[3])

    if bottom <= top:
        return 0

    return bottom - top


def horizontal_gap(a, b):

    if a[2] < b[0]:
        return b[0] - a[2]

    if b[2] < a[0]:
        return a[0] - b[2]

    return 0


def main():

    report = []

    with pymupdf.open(PDF) as doc:

        for page_index, page in enumerate(doc):

            data = page.get_text("rawdict", sort=True)

            footnotes = []
            body_lines = []

            # First identify footnotes near the bottom.
            for block in data.get("blocks", []):

                if block.get("type") != 0:
                    continue

                for line in block.get("lines", []):

                    spans = line.get("spans", [])

                    texts = [get_text(s) for s in spans]

                    line_text = "".join(texts).strip()

                    bbox = line.get("bbox", (0, 0, 0, 0))

                    sizes = [
                        s.get("size", 0)
                        for s in spans
                        if get_text(s).strip()
                    ]

                    if not sizes:
                        continue

                    near_bottom = (
                        bbox[1] > page.rect.height * 0.82
                    )

                    small_text = min(sizes) <= 10

                    match = re.match(
                        r"^\s*([0-9٠-٩]+)\s*[-–]\s*",
                        line_text
                    )

                    if near_bottom and small_text and match:

                        footnotes.append({
                            "number": match.group(1),
                            "text": line_text,
                            "bbox": bbox,
                            "font_sizes": sizes
                        })

                    elif not near_bottom:

                        body_lines.append(line)

            note_numbers = {
                item["number"] for item in footnotes
            }

            if not note_numbers:
                continue

            # Find possible inline markers matching footnote numbers.
            for line in body_lines:

                spans = line.get("spans", [])

                for index, span in enumerate(spans):

                    marker = get_text(span).strip()

                    if not DIGITS.fullmatch(marker):
                        continue

                    if marker not in note_numbers:
                        continue

                    marker_box = get_bbox(span)

                    if index == 0:
                        continue

                    previous = spans[index - 1]

                    previous_text = get_text(previous).strip()
                    previous_box = get_bbox(previous)

                    if not is_arabic_word(previous_text):
                        continue

                    gap = horizontal_gap(
                        marker_box,
                        previous_box
                    )

                    overlap = vertical_overlap(
                        marker_box,
                        previous_box
                    )

                    previous_height = max(
                        1,
                        min(
                            previous_box[3] - previous_box[1],
                            marker_box[3] - marker_box[1]
                        )
                    )

                    overlap_ratio = overlap / previous_height

                    if gap > 2 or overlap_ratio < 0.6:
                        continue

                    matched_note = next(
                        item for item in footnotes
                        if item["number"] == marker
                    )

                    report.append(
                        f"\nPDF PAGE: {page_index + 1}\n"
                    )

                    report.append(
                        f"MARKER: {marker}"
                    )

                    report.append(
                        f"ATTACHED WORD: {previous_text}"
                    )

                    report.append(
                        f"MARKER FONT SIZE: {span.get('size')}"
                    )

                    report.append(
                        f"WORD FONT SIZE: {previous.get('size')}"
                    )

                    report.append(
                        f"HORIZONTAL GAP: {gap}"
                    )

                    report.append(
                        f"VERTICAL OVERLAP: {overlap_ratio:.2f}"
                    )

                    report.append(
                        "MATCHED FOOTNOTE: "
                        + matched_note["text"]
                    )

                    report.append("-" * 50)

    OUTPUT.write_text(
        "\n".join(report) if report else
        "No confident footnote pairs detected.",
        encoding="utf-8"
    )

    print("FOOTNOTE PAIRING TEST COMPLETED")
    print("Matches:", report.count("PDF PAGE:"))
    print("Report:", OUTPUT)


if __name__ == "__main__":
    main()