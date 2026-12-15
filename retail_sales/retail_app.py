"""Retail Sales and Inventory Analysis: CSV/JSON loading, validation, SQLite, Pandas reports, charts, logging."""
import json
import logging
import sqlite3
from datetime import datetime
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save charts to file; no GUI window needed
import matplotlib.pyplot as plt

logging.basicConfig(filename="retail.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("retail")


class Product:
    def __init__(self, product_id, name, price, stock):
        self.product_id = str(product_id).strip()
        self.name = str(name).strip()
        if not self.product_id or not self.name:
            raise ValueError("Product id and name are required")
        try:
            self.price = float(price)
            self.stock = int(float(stock))
        except (TypeError, ValueError):
            raise ValueError("Price and stock must be numbers (price missing?)")
        if self.price <= 0:
            raise ValueError("Price must be positive")
        if self.stock < 0:
            raise ValueError("Stock cannot be negative")


class Sale:
    def __init__(self, sale_id, product_id, quantity, date):
        self.sale_id = str(sale_id).strip()
        self.product_id = str(product_id).strip()
        try:
            self.quantity = int(float(quantity))
        except (TypeError, ValueError):
            raise ValueError("Quantity must be a number")
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        try:
            self.date = datetime.strptime(str(date).strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise ValueError(f"Invalid date '{date}' (use YYYY-MM-DD)")


class RetailDB:
    def __init__(self, path="retail.db"):
        self.conn = sqlite3.connect(path)
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS products (product_id TEXT PRIMARY KEY, name TEXT, price REAL, stock INTEGER);
            CREATE TABLE IF NOT EXISTS sales (sale_id TEXT PRIMARY KEY, product_id TEXT, quantity INTEGER, date TEXT);""")

    def add_product(self, p):
        try:
            self.conn.execute("INSERT INTO products VALUES (?,?,?,?)", (p.product_id, p.name, p.price, p.stock))
            self.conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"Duplicate product {p.product_id}")

    def add_sale(self, s):
        if not self.conn.execute("SELECT 1 FROM products WHERE product_id=?", (s.product_id,)).fetchone():
            raise ValueError(f"Unknown product id {s.product_id}")
        try:
            self.conn.execute("INSERT INTO sales VALUES (?,?,?,?)", (s.sale_id, s.product_id, s.quantity, s.date))
            self.conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"Duplicate sale {s.sale_id}")

    def search_products(self, text):
        like = f"%{text.strip()}%"
        return pd.read_sql_query("SELECT * FROM products WHERE product_id LIKE ? OR name LIKE ?",
                                 self.conn, params=(like, like))

    def update_product(self, product_id, price=None, stock=None):
        row = self.conn.execute("SELECT price, stock FROM products WHERE product_id=?", (product_id,)).fetchone()
        if not row:
            raise ValueError(f"Unknown product id {product_id}")
        p = Product(product_id, "x", price if price is not None else row[0], stock if stock is not None else row[1])
        self.conn.execute("UPDATE products SET price=?, stock=? WHERE product_id=?", (p.price, p.stock, product_id))
        self.conn.commit()

    def products(self):
        return pd.read_sql_query("SELECT * FROM products", self.conn)

    def sales(self):
        return pd.read_sql_query("SELECT * FROM sales", self.conn)


def _read_records(path):
    """Read a .csv or .json file into a list of dicts."""
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return pd.read_csv(path, dtype=str).fillna("").to_dict("records")


def load_file(db, path, kind):
    """kind = 'products' or 'sales'. Bad records are logged and skipped. Returns (loaded, skipped)."""
    try:
        records = _read_records(path)
    except FileNotFoundError:
        log.error("File not found: %s", path)
        return 0, 0
    except (json.JSONDecodeError, pd.errors.EmptyDataError) as e:
        log.error("Cannot read %s: %s", path, e)
        return 0, 0
    loaded = skipped = 0
    for i, r in enumerate(records, 1):
        try:
            if kind == "products":
                db.add_product(Product(r.get("product_id", ""), r.get("name", ""), r.get("price"), r.get("stock")))
            else:
                db.add_sale(Sale(r.get("sale_id", ""), r.get("product_id", ""), r.get("quantity"), r.get("date")))
            loaded += 1
        except (ValueError, AttributeError) as e:
            skipped += 1
            log.warning("%s record %d skipped: %s | %s", kind, i, e, r)
    log.info("%s: loaded %d, skipped %d from %s", kind, loaded, skipped, path)
    return loaded, skipped


def analyze(db, reorder_level=10):
    prod, sales = db.products(), db.sales()
    if sales.empty:
        empty = pd.DataFrame()
        return {"total_units": 0, "total_revenue": 0.0, "by_product": empty, "monthly": empty,
                "top": empty, "low_stock": prod[prod["stock"] < reorder_level]}
    df = sales.merge(prod, on="product_id")
    df["revenue"] = df["quantity"] * df["price"]
    df["month"] = df["date"].str[:7]
    by_product = df.groupby("name")[["quantity", "revenue"]].sum().sort_values("revenue", ascending=False)
    monthly = df.groupby("month")[["quantity", "revenue"]].sum()
    return {"total_units": int(df["quantity"].sum()), "total_revenue": float(df["revenue"].sum()),
            "by_product": by_product, "monthly": monthly, "top": by_product.head(3),
            "low_stock": prod[prod["stock"] < reorder_level]}


def make_charts(result):
    if result["monthly"].empty:
        return []
    paths = []
    for key, title, path in [("monthly", "Monthly Revenue", "monthly_sales.png"),
                             ("top", "Top Products by Revenue", "top_products.png")]:
        ax = result[key]["revenue"].plot(kind="bar", color="seagreen", title=title)
        ax.set_ylabel("Revenue")
        plt.tight_layout()
        plt.savefig(path)
        plt.close()
        paths.append(path)
    return paths


def report(db, reorder_level=10):
    r = analyze(db, reorder_level)
    lines = [f"Total units sold: {r['total_units']}", f"Total revenue: {r['total_revenue']:.2f}", ""]
    if r["monthly"].empty:
        lines.append("No sales recorded.")
    else:
        lines += ["Revenue by product:", r["by_product"].to_string(), "",
                  "Monthly revenue:", r["monthly"].to_string(), "",
                  "Top selling items:", ", ".join(r["top"].index)]
    low = r["low_stock"]
    lines += ["", f"Low stock (below {reorder_level}):",
              low.to_string(index=False) if not low.empty else "none"]
    text = "\n".join(lines)
    with open("sales_inventory_report.txt", "w", encoding="utf-8") as f:
        f.write(text)
    return text, make_charts(r)


def main():
    db = RetailDB()
    menu = """
1. Load products file   2. Load sales file   3. Search product   4. Update product
5. Report + charts      6. Export low-stock CSV   0. Exit"""
    while True:
        print(menu)
        c = input("Choice: ").strip()
        try:
            if c == "1":
                print("loaded, skipped =", load_file(db, input("File [products.csv]: ") or "products.csv", "products"))
            elif c == "2":
                print("loaded, skipped =", load_file(db, input("File [sales.json]: ") or "sales.json", "sales"))
            elif c == "3":
                print(db.search_products(input("Id or name: ")).to_string(index=False))
            elif c == "4":
                pid = input("Product id: ")
                price, stock = input("New price (blank=keep): "), input("New stock (blank=keep): ")
                db.update_product(pid, price or None, stock or None)
                print("Updated.")
            elif c in ("5", "6"):
                level = int(input("Reorder level [10]: ") or 10)
                if c == "5":
                    text, charts = report(db, level)
                    print(text, "\nSaved: sales_inventory_report.txt", *charts)
                else:
                    analyze(db, level)["low_stock"].to_csv("low_stock.csv", index=False)
                    print("Saved low_stock.csv")
            elif c == "0":
                break
            else:
                print("Invalid choice.")
        except ValueError as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
