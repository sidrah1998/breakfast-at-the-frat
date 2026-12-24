# Data

This project uses **Breakfast at the Frat**, a free "Source File" from dunnhumby.

1. Download it from <https://www.dunnhumby.com/source-files/> (scroll to "Breakfast at the Frat").
2. Put the Excel file in `data/raw/`.
3. From the repo root run: `python src/prepare_data.py data/raw/dunnhumby_-_Breakfast_at_the_Frat.xlsx`

That writes `transactions.csv`, `products.csv` and `stores.csv` to `data/processed/`.
The raw and processed files are git-ignored, so the data is not re-published in this repo.

| Table | Rows | One row = |
|---|---|---|
| transactions | 524,950 | one product, in one store, in one week |
| products | 58 (55 have sales) | one product (UPC) |
| stores | 79 | one store |
