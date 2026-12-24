import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

FILE = BASE / "output" / "مدونة-التجارة" / "raw_extraction.json"

REPORT = BASE / "output" / "مدونة-التجارة" / "quality_report.txt"

data = json.loads(FILE.read_text(encoding="utf-8"))

pages = data["pages"]

texts = [p.get("text", "") for p in pages]

total_chars = sum(len(t.strip()) for t in texts)

empty_pages = [
    i + 1 for i, t in enumerate(texts) if not t.strip()
]

short_pages = [
    i + 1 for i, t in enumerate(texts) if 0 < len(t.strip()) < 100
]

all_text = "\n".join(texts)

arabic_chars = sum(
    1 for c in all_text
    if "\u0600" <= c <= "\u06FF"
)

replacement_chars = all_text.count("\uFFFD")

lines = []

lines.append("MOROCCAN LEGAL AI - EXTRACTION QUALITY REPORT")
lines.append("=" * 50)

lines.append(f"Total pages: {len(pages)}")
lines.append(f"Total characters: {total_chars}")
lines.append(f"Pages with text: {len(pages) - len(empty_pages)}")
lines.append(f"Empty pages: {len(empty_pages)}")
lines.append(f"Short pages: {len(short_pages)}")
lines.append(f"Arabic characters: {arabic_chars}")
lines.append(f"Replacement characters: {replacement_chars}")

lines.append(f"Empty page numbers: {empty_pages[:30]}")
lines.append(f"Short page numbers: {short_pages[:30]}")

lines.append("\nTEXT PREVIEW")
lines.append("=" * 50)

selected = sorted(set([1, 2, 3, 10, len(pages)]))

for number in selected:
    if number <= len(pages):
        lines.append(f"\nPAGE {number}")
        lines.append("-" * 30)
        lines.append(texts[number - 1][:1200])

REPORT.write_text("\n".join(lines), encoding="utf-8")

print("QUALITY CHECK COMPLETED")
print("Pages:", len(pages))
print("Characters:", total_chars)
print("Empty pages:", len(empty_pages))
print("Short pages:", len(short_pages))
print("Arabic characters:", arabic_chars)
print("Replacement characters:", replacement_chars)
print("Report:", REPORT)