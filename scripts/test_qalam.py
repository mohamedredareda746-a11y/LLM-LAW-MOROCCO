from pathlib import Path
import qalam

BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "qalam_test.txt"
)


def main():
    print("Starting Arabic extraction test...")

    doc = qalam.Document(str(PDF))

    results = []

    for index, page in enumerate(doc):
        if index >= 3:
            break

        results.append(
            f"\n========== PAGE {page.number} ==========\n"
        )

        if page.needs_ocr:
            results.append(
                f"OCR required: {page.reasons}\n"
            )
        else:
            results.append(page.text or "")

    OUTPUT.write_text(
        "\n".join(results),
        encoding="utf-8"
    )

    print("\nTEST COMPLETED")
    print("Confidence:", doc.confidence)
    print("Pages needing OCR:", doc.pages_needing_ocr)
    print("Preview:", OUTPUT)


if __name__ == "__main__":
    main()