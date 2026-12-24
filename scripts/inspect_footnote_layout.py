from pathlib import Path
import pymupdf

BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "footnote_layout_report.txt"
)


def main():

    if not PDF.exists():
        print("ERROR: Original PDF not found.")
        return

    results = []
    matches = 0

    with pymupdf.open(PDF) as doc:

        for page_index, page in enumerate(doc):

            raw = page.get_text("rawdict", sort=True)

            for block in raw.get("blocks", []):

                if block.get("type") != 0:
                    continue

                for line in block.get("lines", []):

                    spans = line.get("spans", [])

                    line_parts = []

                    for span in spans:
                        chars = span.get("chars", [])
                        span_text = "".join(
                            char.get("c", "")
                            for char in chars
                        )
                        line_parts.append(span_text)

                    line_text = "".join(line_parts)

                    if "التوطين" not in line_text:
                        continue

                    matches += 1

                    results.append(
                        f"\nPDF PAGE: {page_index + 1}\n"
                    )

                    results.append(
                        "LINE TEXT: " + line_text + "\n"
                    )

                    results.append(
                        "LINE BBOX: " + str(line.get("bbox"))
                    )

                    results.append("\nSPAN DETAILS:")

                    for span in spans:

                        chars = span.get("chars", [])

                        span_text = "".join(
                            c.get("c", "") for c in chars
                        )

                        results.append(
                            "\nText: " + repr(span_text)
                        )

                        results.append(
                            "Font: " + str(span.get("font"))
                        )

                        results.append(
                            "Font size: " + str(span.get("size"))
                        )

                        results.append(
                            "Flags: " + str(span.get("flags"))
                        )

                        results.append(
                            "Bounding box: " + str(span.get("bbox"))
                        )

                        # Inspect character positions.
                        for char in chars:

                            value = char.get("c", "")

                            if value.isdigit() or value in "٠١٢٣٤٥٦٧٨٩":
                                results.append(
                                    "NUMBER CHARACTER: "
                                    + repr(value)
                                    + " | bbox: "
                                    + str(char.get("bbox"))
                                    + " | origin: "
                                    + str(char.get("origin"))
                                )

                    results.append("\n" + "=" * 45)

                    if matches >= 5:
                        break

                if matches >= 5:
                    break

            if matches >= 5:
                break

    if not results:
        print("No matching text found.")
        return

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    OUTPUT.write_text(
        "\n".join(results),
        encoding="utf-8"
    )

    print("FOOTNOTE LAYOUT INSPECTION COMPLETED")
    print("Matching lines:", matches)
    print("Report:", OUTPUT)


if __name__ == "__main__":
    main()