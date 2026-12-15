"""Database creation script: builds retail.db (SQLite) from products.csv and sales.json."""
import os
from retail_app import RetailDB, load_file

if os.path.exists("retail.db"):
    os.remove("retail.db")
db = RetailDB("retail.db")
print("products (loaded, skipped):", load_file(db, "products.csv", "products"))
print("sales (loaded, skipped):", load_file(db, "sales.json", "sales"))
