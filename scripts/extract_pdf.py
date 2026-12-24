from pathlib import Path
import json
import pymupdf

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_DIR = BASE_DIR / "input_pdfs"
OUTPUT_DIR = BASE_DIR / "output"


def main():
    pdf_files = sorted(INPUT_DIR.glob("*.pdf"))

    if not pdf_files:
        print("ERROR: No PDF found.")
        return

    if len(pdf_files) > 1:
        print("Please keep only ONE PDF for this test.")
        return

    pdf_path = pdf_files[0]
    print(f"Reading: {pdf_path.name}")

    try:
        with pymupdf.open(pdf_path) as doc:
            pages = []

            for number, page in enumerate(doc, start=1):
                page_text = page.get_text("text", sort=True)

                pages.append({
                    "page_number": number,
                    "text": page_text,
                    "character_count": len(page_text.strip())
                })

            metadata = doc.metadata or {}
            total_chars = sum(p["character_count"] for p in pages)

            result = {
                "document": {
                    "filename": pdf_path.name,
                    "title": metadata.get("title"),
                    "page_count": len(pages),
                    "extraction_method": "PyMuPDF"
                },
                "statistics": {
                    "total_characters": total_chars,
                    "pages_with_text": sum(
                        1 for p in pages if p["character_count"] > 0
                    ),
                    "pages_without_text": sum(
                        1 for p in pages if p["character_count"] == 0
                    )
                },
                "pages": pages
            }

        output_folder = OUTPUT_DIR / pdf_path.stem
        output_folder.mkdir(parents=True, exist_ok=True)

        json_path = output_folder / "raw_extraction.json"

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        md_path = output_folder / "raw_extraction.md"

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# {pdf_path.name}\n\n")

            for page in pages:
                f.write(f"\n## Page {page['page_number']}\n\n")
                f.write(page["text"] or "*No text detected.*")
                f.write("\n\n---\n")

        print("\nSUCCESS!")
        print("JSON:", json_path)
        print("Markdown:", md_path)
        print("Pages:", len(pages))
        print("Characters:", total_chars)

        if total_chars == 0:
            print("WARNING: This PDF may need OCR.")

    except Exception as error:
        print("ERROR:", error)


if __name__ == "__main__":
    main()