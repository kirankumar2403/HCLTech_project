import unittest
import retail_app as app


def loaded_db():
    db = app.RetailDB(":memory:")
    app.load_file(db, "products.csv", "products")
    return db


class Tests(unittest.TestCase):
    def test_missing_price(self):
        with self.assertRaises(ValueError):
            app.Product("P9", "X", "", 5)

    def test_negative_quantity(self):
        with self.assertRaises(ValueError):
            app.Sale("S", "P001", -1, "2026-01-01")

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            app.Sale("S", "P001", 1, "2026-13-45")

    def test_duplicate_product_skipped(self):
        db = app.RetailDB(":memory:")
        self.assertEqual(app.load_file(db, "products.csv", "products"), (6, 2))

    def test_unknown_product_id(self):
        db = loaded_db()
        with self.assertRaises(ValueError):
            db.add_sale(app.Sale("S", "P999", 1, "2026-01-01"))

    def test_sales_load_skips_bad_records(self):
        db = loaded_db()
        self.assertEqual(app.load_file(db, "sales.json", "sales"), (7, 3))

    def test_analysis(self):
        db = loaded_db()
        app.load_file(db, "sales.json", "sales")
        r = app.analyze(db, reorder_level=10)
        self.assertEqual(r["total_units"], 56)
        self.assertAlmostEqual(r["total_revenue"], 10*45.5 + 2*799 + 20*30 + 3*520 + 15*45.5 + 1299 + 5*150)
        self.assertEqual(r["top"].index[0], "Backpack")
        self.assertEqual(set(r["low_stock"]["product_id"]), {"P002", "P004", "P006"})
        self.assertEqual(list(r["monthly"].index), ["2026-01", "2026-02", "2026-04"])  # March has no sales

    def test_no_sales(self):
        r = app.analyze(loaded_db())
        self.assertEqual(r["total_units"], 0)

    def test_update_product(self):
        db = loaded_db()
        db.update_product("P001", stock=500)
        self.assertEqual(int(db.search_products("P001").iloc[0]["stock"]), 500)
        with self.assertRaises(ValueError):
            db.update_product("NOPE", price=5)

    def test_missing_file(self):
        self.assertEqual(app.load_file(app.RetailDB(":memory:"), "nope.csv", "products"), (0, 0))


if __name__ == "__main__":
    unittest.main()
