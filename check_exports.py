"""Quick checks for exported CSV/JSON files.

Usage: python src/check_exports.py EXPORT_FOLDER
"""
import csv
import json
import sys
from pathlib import Path

BAD_NUMBERS = {"nan", "inf", "-inf", "infinity", "-infinity"}


def check_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f, strict=True))
    if len(rows) < 2:
        return ["no data rows"]
    header, problems = rows[0], []
    if any(not name.strip() for name in header):
        problems.append("blank column name")
    if len(set(header)) != len(header):
        problems.append("duplicate column names")
    uneven = sum(len(r) != len(header) for r in rows[1:])
    if uneven:
        problems.append(f"{uneven} rows have the wrong number of columns")
    if any(v.strip().lower() in BAD_NUMBERS for r in rows[1:] for v in r):
        problems.append("contains NaN or infinity")
    return problems


def reject(value):
    raise ValueError(f"invalid JSON value {value}")


def check_json(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject)
    return [] if data else ["file is empty"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    checks = {".csv": check_csv, ".json": check_json}
    files = sorted(p for p in Path(sys.argv[1]).rglob("*") if p.suffix.lower() in checks)
    if not files:
        sys.exit("No CSV or JSON files found")
    failed = 0
    for path in files:
        try:
            problems = checks[path.suffix.lower()](path)
        except (ValueError, csv.Error, OSError) as error:
            problems = [str(error)]
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'OK  '} {path} {'; '.join(problems)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
