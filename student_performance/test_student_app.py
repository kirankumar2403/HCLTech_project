import os
import tempfile
import unittest
import student_app as app

GOOD = dict(maths=80, physics=70, chemistry=60, english=90, cs=75)


def make(roll="1", name="A", marks=None):
    return app.Student(roll, name, "CSE", marks or GOOD)


class Tests(unittest.TestCase):
    def setUp(self):
        self.db = app.StudentDB(":memory:")

    def test_blank_name(self):
        with self.assertRaises(ValueError):
            make(name=" ")

    def test_marks_out_of_range(self):
        with self.assertRaises(ValueError):
            make(marks={**GOOD, "maths": 101})
        with self.assertRaises(ValueError):
            make(marks={**GOOD, "maths": -1})

    def test_non_numeric_and_missing_marks(self):
        with self.assertRaises(ValueError):
            make(marks={**GOOD, "maths": "abc"})
        with self.assertRaises(ValueError):
            make(marks={k: v for k, v in GOOD.items() if k != "cs"})

    def test_duplicate_roll(self):
        self.db.add(make())
        with self.assertRaises(ValueError):
            self.db.add(make())

    def test_update_and_search(self):
        self.db.add(make())
        self.db.update(make(name="Zed"))
        self.assertEqual(self.db.search("zed").iloc[0]["name"], "Zed")
        with self.assertRaises(ValueError):
            self.db.update(make(roll="999"))

    def test_failed_subject_gives_fail(self):
        self.db.add(make(marks={**GOOD, "maths": 30}))
        df, s = app.analyze(self.db.all())
        self.assertEqual(df.iloc[0]["result"], "FAIL")
        self.assertEqual(df.iloc[0]["grade"], "F")
        self.assertEqual(s["pass_percentage"], 0.0)

    def test_grade_and_totals(self):
        self.db.add(make())
        df, s = app.analyze(self.db.all())
        self.assertEqual(df.iloc[0]["total"], 375)
        self.assertEqual(df.iloc[0]["grade"], "C")
        self.assertEqual(s["pass_percentage"], 100.0)

    def test_empty_database(self):
        df, s = app.analyze(self.db.all())
        self.assertEqual(s["students"], 0)

    def test_empty_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "e.csv")
            open(p, "w").close()
            self.assertEqual(self.db.import_csv(p)[0], 0)
            self.assertEqual(self.db.import_csv(os.path.join(d, "nope.csv"))[0], 0)

    def test_sample_import_skips_bad_rows(self):
        added, errors = self.db.import_csv("sample_students.csv")
        self.assertEqual((added, len(errors)), (7, 3))


if __name__ == "__main__":
    unittest.main()
