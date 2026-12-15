# Retail Sales and Inventory Analysis

Small tool for a retail shop: load products and sales, validate them, store them in SQLite,
and produce sales summaries, low-stock alerts and charts.

**Tech:** Python 3, OOP (`Product`, `Sale`), CSV/JSON, SQLite, Pandas, Matplotlib, exception handling, logging, unittest.

## Setup
    pip install pandas matplotlib

## Run
    python main.py            (or: python retail_app.py)

1. Menu **1** loads `products.csv`, then **2** loads `sales.json` (sample files included; some rows are deliberately bad).
2. **3** search a product, **4** update price/stock.
3. **5** report + charts (asks for reorder level): total sales, revenue by product, monthly revenue,
   top sellers, low-stock products. Saves `sales_inventory_report.txt`, `monthly_sales.png`, `top_products.png`.
4. **6** exports low-stock products to `low_stock.csv`.

## SQLite database
Products and sales are stored in `retail.db` (tables `products` and `sales`). A pre-built copy with the sample data is included; rebuild it with `python create_db.py`. The menu app reads and writes this same file.

## Validation and logging
Rejected records are skipped and written to `retail.log`: unknown product ID, negative/zero quantity, invalid date,
duplicate product or sale, missing price. A month with no sales simply does not appear in monthly revenue.


## Tests
    python -m unittest -v

## Files
`retail_app.py` code, `test_retail_app.py` tests, `products.csv` + `sales.json` sample data, `create_db.py` + `retail.db` SQLite database. Add your own screenshots for submission.
