from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.metadata_extraction_service import metadata_extraction_service


def normalize(value: str | None) -> str:
    if not value:
        return ""
    return "".join(str(value).replace("：", ":").split()).strip()


def split_authors(value: str) -> list[str]:
    return [item.strip() for item in value.replace("，", ",").split(",") if item.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate metadata extraction against labeled PDFs.")
    parser.add_argument(
        "--pdf-dir",
        default="/Users/coding/Desktop/数字人文PDF",
        help="Directory containing PDF files.",
    )
    parser.add_argument(
        "--truth",
        default=str(ROOT / "tests" / "metadata_ground_truth.csv"),
        help="CSV with filename, expected_title, expected_authors.",
    )
    args = parser.parse_args()

    pdf_dir = Path(args.pdf_dir)
    truth_path = Path(args.truth)
    rows = list(csv.DictReader(truth_path.open(encoding="utf-8-sig")))
    failures: list[str] = []

    for row in rows:
        filename = row["filename"].strip()
        pdf_path = pdf_dir / filename
        if not pdf_path.exists():
            failures.append(f"MISSING FILE: {filename}")
            continue

        actual = metadata_extraction_service.preview(filename, pdf_path.read_bytes())
        expected_title = row["expected_title"].strip()
        expected_authors = split_authors(row["expected_authors"])
        actual_authors = actual.get("authors", [])

        title_ok = normalize(actual.get("title")) == normalize(expected_title)
        authors_ok = [normalize(a) for a in actual_authors] == [normalize(a) for a in expected_authors]

        status = "PASS" if title_ok and authors_ok else "FAIL"
        print(f"[{status}] {filename}")
        print(f"  title expected: {expected_title}")
        print(f"  title actual:   {actual.get('title')}")
        print(f"  author expected: {', '.join(expected_authors)}")
        print(f"  author actual:   {', '.join(actual_authors)}")

        if not title_ok:
            failures.append(f"TITLE: {filename}")
        if not authors_ok:
            failures.append(f"AUTHORS: {filename}")

    print()
    print(f"Total: {len(rows)}, Passed: {len(rows) - len(set(failures))}, Issues: {len(failures)}")
    if failures:
        print("Issues:")
        for item in failures:
            print(f"  - {item}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
