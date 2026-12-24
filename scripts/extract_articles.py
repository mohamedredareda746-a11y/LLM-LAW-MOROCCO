from pathlib import Path
from collections import Counter
import json
import re
import unicodedata
import qalam

# Project configuration
BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة"
)

# Recognize article headings appearing on separate lines.
ARTICLE_PATTERN = re.compile(
    r"^\s*المادة\s+"
    r"([0-9٠-٩۰-۹]+"
    r"(?:\s*[-–]\s*[0-9٠-٩۰-۹]+)?"
    r"(?:\s+(?:مكرر|مكررة|bis|ter))?)"
    r"\s*[.:：]?\s*[¹²³⁴⁵⁶⁷⁸⁹⁰]*\s*$",
    re.IGNORECASE
)

BIDI_CHARS = "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"


def normalize_heading(line):
    line = unicodedata.normalize("NFC", line)

    for char in BIDI_CHARS:
        line = line.replace(char, "")

    return line.strip()


def main():

    if not PDF.exists():
        print("ERROR: PDF file not found.")
        return

    print("Reading Moroccan Commercial Code...")

    doc = qalam.Document(str(PDF))

    all_lines = []
    headings = []

    # Read all pages and detect exact article headings.
    for page in doc:

        page_number = page.number
        page_text = page.text or ""

        for line_number, line in enumerate(
            page_text.splitlines(), start=1
        ):

            normalized = normalize_heading(line)

            position = len(all_lines)

            all_lines.append({
                "text": line,
                "page": page_number,
                "line": line_number
            })

            match = ARTICLE_PATTERN.fullmatch(normalized)

            if match:

                article_number = re.sub(
                    r"\s+", "",
                    match.group(1)
                )

                article_number = article_number.replace("–", "-")

                headings.append({
                    "article_number": article_number,
                    "position": position,
                    "page": page_number,
                    "line": line_number,
                    "heading": line
                })

    if not headings:
        print("ERROR: No article headings detected.")
        return

    # Preserve everything before the first article.
    front_matter = "\n".join(
        item["text"] for item in all_lines[:headings[0]["position"]]
    )

    articles = []

    # Split the document between detected article headings.
    for index, heading in enumerate(headings):

        start = heading["position"]

        if index + 1 < len(headings):
            end = headings[index + 1]["position"]
        else:
            end = len(all_lines)

        section = all_lines[start:end]

        article_text = "\n".join(
            item["text"] for item in section
        ).strip()

        source_pages = sorted(set(
            item["page"] for item in section
        ))

        articles.append({
            "article_number": heading["article_number"],
            "original_language": "ar",
            "original_text": article_text,
            "source_pages": source_pages,
            "start_page": heading["page"],
            "end_page": source_pages[-1],
            "extraction_method": "Qalam",
            "review_status": "needs_review"
        })

    # Detect repeated article numbers.
    counts = Counter(
        item["article_number"] for item in articles
    )

    duplicates = {
        number: count
        for number, count in counts.items()
        if count > 1
    }

    # Build JSON output.
    result = {
        "schema_version": "1.0",
        "document": {
            "title": "مدونة التجارة المغربية",
            "law_number": "15.95",
            "country": "Morocco",
            "original_language": "ar",
            "source_pdf": PDF.name,
            "extraction_method": "Qalam",
            "segmentation_status": "provisional"
        },
        "statistics": {
            "detected_article_headings": len(headings),
            "unique_article_numbers": len(counts),
            "duplicate_numbers": duplicates
        },
        "front_matter": front_matter,
        "articles": articles
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)

    # Save JSON.
    json_path = OUTPUT / "articles_draft.json"

    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    # Save Markdown.
    md_path = OUTPUT / "articles_draft.md"

    md_lines = [
        "# مدونة التجارة المغربية",
        "",
        "Law number: 15.95",
        "",
        f"Detected headings: {len(headings)}",
        "",
        "**Status: Provisional extraction. Legal verification required.**",
        ""
    ]

    for article in articles:

        md_lines.append(
            f"## المادة {article['article_number']}"
        )

        md_lines.append("")

        md_lines.append(
            f"Source pages: {article['start_page']}"
            f"–{article['end_page']}"
        )

        md_lines.append("")

        md_lines.append(article["original_text"])

        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    md_path.write_text(
        "\n".join(md_lines),
        encoding="utf-8"
    )

    # Generate a review report.
    report = [
        "MOROCCAN LEGAL AI",
        "ARTICLE DETECTION REPORT",
        "=" * 50,
        f"Pages processed: {len(list(doc))}",
        f"Detected headings: {len(headings)}",
        f"Unique article numbers: {len(counts)}",
        f"Duplicate article numbers: {duplicates}",
        "",
        "FIRST 15 ARTICLES",
        "=" * 50
    ]

    for article in articles[:15]:

        report.append(
            f"\nARTICLE {article['article_number']}"
        )

        report.append(
            f"Pages: {article['start_page']}"
            f"–{article['end_page']}"
        )

        report.append(
            article["original_text"][:1000]
        )

        report.append("-" * 40)

    report_path = OUTPUT / "article_detection_report.txt"

    report_path.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\nEXTRACTION COMPLETED")
    print("Detected headings:", len(headings))
    print("Unique numbers:", len(counts))
    print("Duplicate numbers:", duplicates)
    print("\nJSON:", json_path)
    print("Markdown:", md_path)
    print("Report:", report_path)


if __name__ == "__main__":
    main()