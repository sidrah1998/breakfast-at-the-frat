"""
Step 0: turn dunnhumby's Excel file into three clean CSV files.

Usage (from the repo root):
    python src/prepare_data.py data/raw/dunnhumby_-_Breakfast_at_the_Frat.xlsx

Why: the Excel file is ~30 MB and slow to open (about a minute). Converting it
once to CSV makes every later step fast. Each sheet has a title row above the
real header, so we read with header=1 (the 2nd row) and drop empty columns.
"""
import sys
from pathlib import Path

import pandas as pd

SHEETS = {
    "dh Transaction Data": "transactions",
    "dh Products Lookup": "products",
    "dh Store Lookup": "stores",
}


def main(xlsx_path: str, out_dir: str = "data/processed") -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    sheets = pd.read_excel(xlsx_path, sheet_name=list(SHEETS), header=1, engine="openpyxl")
    for sheet, name in SHEETS.items():
        df = sheets[sheet].dropna(axis=1, how="all").dropna(axis=0, how="all")
        df.columns = [c.lower() for c in df.columns]
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"{name:13s} {df.shape[0]:>8,} rows x {df.shape[1]} cols -> {out / (name + '.csv')}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python src/prepare_data.py <path to Breakfast at the Frat .xlsx>")
    main(sys.argv[1])
