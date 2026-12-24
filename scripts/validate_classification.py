from pathlib import Path
import json
import re

BASE = Path(__file__).resolve().parents[1]

SOURCE = (
    BASE / "output" /
    "مدونة-التجارة" /
    "classification_test_20_v2.json"
)

ALLOWED = {
    "body_candidate",
    "possible_list_marker"
}

def main():

    data = json.loads(
        SOURCE.read_text(encoding="utf-8")
    )

    mismatches = []
    attached_markers = []

    for article in data["articles"]:

        classified = article["classified_lines"]

        expected_lines = [
            item["text"]
            for item in classified
            if item["classification"] in ALLOWED
        ]

        expected = "\n".join(expected_lines)

        actual = article["body_candidate_text"]

        if expected != actual:

            mismatches.append(
                article["article_number_raw"]
            )

        for item in classified:

            line = item["text"].strip()

            match = re.search(
                r"([\u0621-\u064A])([0-9٠-٩]{1,2})([.؛،]?)$",
                line
            )

            if match:

                attached_markers.append({
                    "article": article["article_number_raw"],
                    "text": line,
                    "possible_marker": match.group(2)
                })

    print("VALIDATION RESULTS")
    print("===================")

    print("Articles checked:", len(data["articles"]))
    print("Body mismatches:", len(mismatches))
    print("Mismatch articles:", mismatches)

    print("\nPossible attached footnote markers:")

    for item in attached_markers:
        print(
            "Article", item["article"],
            "|", item["text"],
            "| marker:", item["possible_marker"]
        )

    print("\nValidation finished.")


if __name__ == "__main__":
    main()