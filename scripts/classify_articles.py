from pathlib import Path
import json
import re
import unicodedata

BASE = Path(__file__).resolve().parents[1]

SOURCE = (
    BASE / "output" /
    "مدونة-التجارة" /
    "articles_draft.json"
)

OUTPUT_DIR = BASE / "output" / "مدونة-التجارة"

TEST_LIMIT = 20

HEADER_TERMS = [
    "المجلس الأعلى للسلطة القضائية",
    "قطب الدراسات والشؤون القانونية",
    "الدراسات والشؤون القانونية"
]

ARTICLE_HEADING = re.compile(
    r"^\s*المادة\s+"
    r"[0-9٠-٩۰-۹]+"
    r"(?:\s*[-–]\s*[0-9٠-٩۰-۹]+)?"
    r"(?:\s+(?:مكرر|مكررة))?"
    r"\s*[.:：]?\s*$"
)

STRUCTURE_PATTERN = re.compile(
    r"^\s*(?:الكتاب|القسم|الباب|الفصل|الفرع)"
    r"(?:\s|:|$)"
)

AMENDMENT_PATTERN = re.compile(
    r"^\s*[0-9٠-٩۰-۹]+\s*[-–]\s*"
    r"(?:تم|تمت|حلت|حلّت|استبدل|نسخ)"
)

NUMBER_PATTERN = re.compile(
    r"^\s*[0-9٠-٩۰-۹]{1,4}\s*$"
)

DOT_NUMBER_PATTERN = re.compile(
    r"^\s*[.．]\s*[0-9٠-٩۰-۹]{2,5}\s*[.;،]?\s*$"
)

NOTE_TERMS = [
    "الظهير الشريف",
    "الجريدة الرسمية",
    "بتاريخ",
    "بتنفيذه",
    "السالف الذكر",
    "يناير",
    "فبراير",
    "مارس",
    "أبريل",
    "ماي",
    "يونيو",
    "أغسطس",
    "ديسمبر",
    "1440",
    "1439",
    "1432"
]

BIDI_CHARS = (
    "\u200e\u200f\u202a\u202b\u202c"
    "\u202d\u202e\u2066\u2067\u2068\u2069"
)


def normalize(text):

    text = unicodedata.normalize("NFC", text)

    for char in BIDI_CHARS:
        text = text.replace(char, "")

    return text.strip()


def is_header(text):
    return any(term in text for term in HEADER_TERMS)


def is_structure(text):
    return bool(STRUCTURE_PATTERN.match(text))


def is_article_heading(text):
    return bool(ARTICLE_HEADING.fullmatch(text))


def is_amendment(text):
    return bool(AMENDMENT_PATTERN.match(text))


def is_note_continuation(text):

    if DOT_NUMBER_PATTERN.fullmatch(text):
        return True

    return any(term in text for term in NOTE_TERMS)


def next_nonempty_line(lines, index):

    for i in range(index + 1, len(lines)):

        if lines[i].strip():
            return lines[i].strip()

    return ""


def classify_article(article):

    original_text = article.get("original_text", "")

    lines = original_text.splitlines()

    classified = []

    amendment_active = False

    for index, raw_line in enumerate(lines):

        text = normalize(raw_line)

        if not text:
            continue

        category = "body_candidate"
        reason = "Legal text candidate"

        if is_article_heading(text):

            category = "article_heading"
            reason = "Article identifier"

        elif is_header(text):

            category = "page_header"
            reason = "Recognized repeating document header"

        elif is_structure(text):

            category = "structural_heading"
            reason = "Document structure"

        elif is_amendment(text):

            category = "amendment_note"
            reason = "Legislative amendment reference"

            amendment_active = True

        elif amendment_active and is_note_continuation(text):

            category = "amendment_continuation"
            reason = "Continuation of amendment reference"

        else:

            amendment_active = False

            if NUMBER_PATTERN.fullmatch(text):

                following = next_nonempty_line(lines, index)

                if re.match(r"^[.．،\-–)]", following):

                    category = "possible_list_marker"
                    reason = "Number may belong to a legal list"

                else:

                    category = "ambiguous_numeric_line"
                    reason = "Possible page number or legal footnote marker"

            elif DOT_NUMBER_PATTERN.fullmatch(text):

                category = "ambiguous_numeric_line"
                reason = "Isolated numeric reference"

        classified.append({
            "line_number": index + 1,
            "text": raw_line,
            "classification": category,
            "reason": reason
        })

    def select(category):

        return [
            {
                "line_number": item["line_number"],
                "text": item["text"]
            }
            for item in classified
            if item["classification"] == category
        ]

    # Only unambiguous candidate text enters this field.
    # List markers remain because they may be legally meaningful.
    body = [
        item["text"]
        for item in classified
        if item["classification"] in (
            "body_candidate",
            "possible_list_marker"
        )
    ]

    categories_to_review = [
        "page_header",
        "structural_heading",
        "amendment_note",
        "amendment_continuation",
        "ambiguous_numeric_line"
    ]

    review_flags = [
        item for item in classified
        if item["classification"] in categories_to_review
    ]

    return {

        "article_number_raw": article["article_number"],

        "article_heading": select("article_heading"),

        # Never modify this original text.
        "original_text": original_text,

        "body_candidate_text": "\n".join(body),

        "page_headers": select("page_header"),

        "structural_headings": select("structural_heading"),

        "amendment_notes": select("amendment_note"),

        "amendment_continuations": select(
            "amendment_continuation"
        ),

        "ambiguous_numeric_lines": select(
            "ambiguous_numeric_line"
        ),

        "possible_list_markers": select(
            "possible_list_marker"
        ),

        "source_pages": article.get("source_pages", []),

        "classified_lines": classified,

        "review_flag_count": len(review_flags),

        "review_status": "needs_human_review"
    }


def main():

    if not SOURCE.exists():
        print("ERROR: Source JSON not found.")
        return

    data = json.loads(
        SOURCE.read_text(encoding="utf-8")
    )

    source_articles = data.get("articles", [])

    results = [
        classify_article(article)
        for article in source_articles[:TEST_LIMIT]
    ]

    categories = [
        "article_heading",
        "page_headers",
        "structural_headings",
        "amendment_notes",
        "amendment_continuations",
        "ambiguous_numeric_lines",
        "possible_list_markers"
    ]

    output = {

        "schema_version": "2.0",

        "document": data.get("document", {}),

        "test_scope": {
            "articles_tested": len(results),
            "total_detected_articles": len(source_articles),
            "training_ready": False,
            "purpose": "Improved conservative classification"
        },

        "articles": results
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # New filenames preserve the previous test.
    json_path = OUTPUT_DIR / "classification_test_20_v2.json"

    json_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    md_lines = [
        "# Classification Test V2",
        "",
        "First 20 articles",
        "",
        "Status: Experimental - Human review required.",
        ""
    ]

    for article in results:

        md_lines.extend([
            f"## المادة {article['article_number_raw']}",
            "",
            f"Source pages: {article['source_pages']}",
            "",
            "### Article heading",
            ""
        ])

        for item in article["article_heading"]:
            md_lines.append(item["text"])

        md_lines.extend([
            "",
            "### Body candidate",
            "",
            article["body_candidate_text"],
            "",
            "### Review items",
            ""
        ])

        for category in categories:

            for item in article[category]:

                if category == "article_heading":
                    continue

                md_lines.append(
                    f"- [{category}] {item['text']}"
                )

        md_lines.extend(["", "---", ""])

    md_path = OUTPUT_DIR / "classification_test_20_v2.md"

    md_path.write_text(
        "\n".join(md_lines),
        encoding="utf-8"
    )

    report = [
        "MOROCCAN LEGAL AI",
        "CLASSIFICATION TEST V2",
        "=" * 55,
        f"Articles tested: {len(results)}",
        ""
    ]

    for category in categories:

        total = sum(
            len(article[category])
            for article in results
        )

        report.append(f"{category}: {total}")

    report.extend([
        "",
        "ARTICLE REVIEW",
        "=" * 55
    ])

    for article in results:

        report.extend([
            "",
            f"ARTICLE {article['article_number_raw']}",
            f"Pages: {article['source_pages']}",
            "",
            "BODY CANDIDATE:",
            article["body_candidate_text"],
            "",
            "REVIEW ITEMS:"
        ])

        for category in categories:

            if category == "article_heading":
                continue

            for item in article[category]:

                report.append(
                    f"[{category}] {item['text']}"
                )

        report.append("-" * 55)

    report_path = (
        OUTPUT_DIR / "classification_test_20_v2_report.txt"
    )

    report_path.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\nCLASSIFICATION V2 COMPLETED")
    print("Articles tested:", len(results))

    for category in categories:

        total = sum(
            len(article[category])
            for article in results
        )

        print(category + ":", total)

    print("\nJSON:", json_path)
    print("Markdown:", md_path)
    print("Report:", report_path)

    print("\nOriginal data preserved.")
    print("Training ready: FALSE")


if __name__ == "__main__":
    main()