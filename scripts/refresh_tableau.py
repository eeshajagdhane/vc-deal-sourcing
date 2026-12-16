"""Put the latest pipeline CSVs inside the packaged Tableau workbook.

A .twbx file is a zip holding the workbook (.twb) and its own copies of the data.
This swaps those copies for the fresh files in output/ and leaves the design alone.

Usage: python scripts/refresh_tableau.py
"""
import csv
import io
import os
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = ROOT / "tableau" / "VC deal sourcing dashboard.twbx"
OUTPUT = ROOT / "output"


def header_and_rows(data):
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    return (rows[0] if rows else []), max(len(rows) - 1, 0)


def main():
    tmp = WORKBOOK.with_suffix(".tmp")
    swapped = 0
    try:
        with zipfile.ZipFile(WORKBOOK) as old, zipfile.ZipFile(
            tmp, "w", zipfile.ZIP_DEFLATED
        ) as new:
            for item in old.infolist():
                data = old.read(item)
                name = PurePosixPath(item.filename).name
                if name.lower().endswith(".csv"):
                    fresh = (OUTPUT / name).read_bytes()
                    old_cols, old_n = header_and_rows(data)
                    new_cols, new_n = header_and_rows(fresh)
                    # Changed columns would break the charts, so stop instead.
                    if new_cols != old_cols:
                        sys.exit(f"{name}: columns changed, workbook not updated.\n"
                                 f"  was: {old_cols}\n  now: {new_cols}")
                    if new_n == 0:
                        sys.exit(f"{name}: no rows, workbook not updated.")
                    print(f"{name}: {old_n} -> {new_n} rows")
                    data = fresh
                    swapped += 1
                new.writestr(item, data, zipfile.ZIP_DEFLATED)
        if swapped == 0:
            sys.exit("No CSV files found inside the workbook; nothing to update.")
        os.replace(tmp, WORKBOOK)
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
