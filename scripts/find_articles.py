from pathlib import Path
import re
import qalam

BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "article_search.txt"
)


def main():
    doc = qalam.Document(str(PDF))

    results = []
    count = 0

    for page in doc:
        text = page.text or ""

        matches = list(re.finditer("المادة", text))

        for match in matches:
            start = max(0, match.start() - 150)
            end = min(len(text), match.end() + 350)

            excerpt = text[start:end]

            results.append(
                f"\nPDF PAGE: {page.number}\n"
                + "-" * 40
                + "\n"
                + excerpt
            )

            count += 1

            if count >= 20:
                break

        if count >= 20:
            break

    if count == 0:
        results.append("No occurrences of المادة found.")

    OUTPUT.write_text(
        "\n".join(results),
        encoding="utf-8"
    )

    print("ARTICLE SEARCH COMPLETED")
    print("Occurrences found:", count)
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()