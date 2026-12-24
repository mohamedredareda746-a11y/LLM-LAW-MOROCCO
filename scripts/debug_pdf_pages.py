from pathlib import Path
import pymupdf

BASE = Path(__file__).resolve().parents[1]

PDF = BASE / "input_pdfs" / "مدونة-التجارة.pdf"

OUTPUT = (
    BASE / "output" /
    "مدونة-التجارة" /
    "pdf_layout_debug.txt"
)


def main():

    results = []

    if not PDF.exists():
        print("PDF NOT FOUND")
        return

    with pymupdf.open(PDF) as doc:

        # Inspect PDF pages 5, 6 and 7.
        for page_number in [5, 6, 7]:

            if page_number > len(doc):
                continue

            page = doc[page_number - 1]

            results.append(
                f"\n{'=' * 60}\n"
                f"PDF PAGE {page_number}\n"
                f"{'=' * 60}"
            )

            data = page.get_text("rawdict", sort=True)

            span_number = 0

            for block in data.get("blocks", []):

                if block.get("type") != 0:
                    continue

                for line in block.get("lines", []):

                    for span in line.get("spans", []):

                        span_number += 1

                        chars = span.get("chars", [])

                        text = "".join(
                            char.get("c", "")
                            for char in chars
                        )

                        results.append(
                            f"\nSPAN {span_number}"
                        )

                        results.append(
                            "TEXT: " + repr(text)
                        )

                        results.append(
                            "FONT: " + str(span.get("font"))
                        )

                        results.append(
                            "SIZE: " + str(span.get("size"))
                        )

                        results.append(
                            "BBOX: " + str(span.get("bbox"))
                        )

                        # Print positions of numeric characters.
                        for char in chars:

                            value = char.get("c", "")

                            if value in "0123456789٠١٢٣٤٥٦٧٨٩":

                                results.append(
                                    "DIGIT: "
                                    + repr(value)
                                    + " | BBOX: "
                                    + str(char.get("bbox"))
                                    + " | ORIGIN: "
                                    + str(char.get("origin"))
                                )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        "\n".join(results),
        encoding="utf-8"
    )

    print("DEBUG COMPLETED")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()