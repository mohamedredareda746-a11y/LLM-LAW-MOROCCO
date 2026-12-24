from pathlib import Path
import json
import re

BASE = Path(__file__).resolve().parents[1]

SOURCE = (
    BASE / "output" /
    "مدونة-التجارة" /
    "articles_draft.json"
)

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "cleanup_audit_report.txt"
)

HEADER_TERMS = [
    "المجلس الأعلى للسلطة القضائية",
    "قطب الدراسات والشؤون القانونية"
]

SECTION_PATTERN = re.compile(
    r"^\s*(الكتاب|القسم|الباب)\s+"
)

FOOTNOTE_PATTERN = re.compile(
    r"^\s*[0-9٠-٩]+\s*[-–]\s*"
    r"(تم تغيير|تم تتميم|تم نسخ|صدر بتنفيذه)"
)

PAGE_NUMBER_PATTERN = re.compile(
    r"^\s*[0-9٠-٩]{1,4}\s*$"
)


def main():

    data = json.loads(
        SOURCE.read_text(encoding="utf-8")
    )

    suspicious = []
    total_issues = 0

    for article in data["articles"]:

        issues = []
        lines = article["original_text"].splitlines()

        for index, line in enumerate(lines, start=1):

            text = line.strip()

            if not text:
                continue

            if any(term in text for term in HEADER_TERMS):
                issues.append(
                    f"Line {index}: PAGE HEADER: {text}"
                )

            if SECTION_PATTERN.match(text):
                issues.append(
                    f"Line {index}: SECTION HEADING: {text}"
                )

            if FOOTNOTE_PATTERN.match(text):
                issues.append(
                    f"Line {index}: AMENDMENT FOOTNOTE: {text}"
                )

            if PAGE_NUMBER_PATTERN.fullmatch(text):
                issues.append(
                    f"Line {index}: POSSIBLE PAGE NUMBER: {text}"
                )

        if issues:

            total_issues += len(issues)

            suspicious.append({
                "number": article["article_number"],
                "pages": article["source_pages"],
                "issues": issues,
                "preview": article["original_text"][:700]
            })

    report = [
        "MOROCCAN LEGAL AI",
        "ARTICLE CLEANUP AUDIT",
        "=" * 55,
        f"Total detected articles: {len(data['articles'])}",
        f"Articles with possible contamination: {len(suspicious)}",
        f"Total flagged lines: {total_issues}",
        "",
        "DETAILED FINDINGS",
        "=" * 55
    ]

    for item in suspicious:

        report.append(
            f"\nARTICLE {item['number']}"
        )

        report.append(
            f"Source pages: {item['pages']}"
        )

        report.append("Detected issues:")

        for issue in item["issues"]:
            report.append(" - " + issue)

        report.append("\nText preview:")
        report.append(item["preview"])
        report.append("-" * 55)

    OUTPUT.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("AUDIT COMPLETED")
    print("Total articles:", len(data["articles"]))
    print("Articles flagged:", len(suspicious))
    print("Flagged lines:", total_issues)
    print("Report:", OUTPUT)


if __name__ == "__main__":
    main()