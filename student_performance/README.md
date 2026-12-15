# Student Performance Analytics System

Menu-driven app that stores student records, calculates results and shows a grade chart.

**Tech:** Python 3, OOP (`Student`), SQLite, Pandas, Matplotlib, unittest.

## Setup
    pip install pandas matplotlib

## Run
    python main.py            (or: python student_app.py)

Menu: add / update / search / show all / report + chart / import CSV / export CSV.
Choose **6** to load `sample_students.csv` (3 of its 10 rows are intentionally bad and are skipped with a message).
Choose **5** for totals, averages, grades, pass %, subject averages, students needing support, and
`grade_distribution.png`.

## SQLite database
Student records are stored in the SQLite file `students.db` (table `students`, roll number is the primary key). A pre-built copy with the sample data is included; rebuild it any time with `python create_db.py`. The menu app reads and writes this same file.

## Rules
- Marks must be numbers 0-100; name, roll number and department are required.
- Roll numbers are unique.
- A student FAILS if any subject is below 40 and gets grade F; otherwise grade A>=90, B>=80, C>=70, D>=60, else E.

## Tests
    python -m unittest -v
Covers: duplicate roll, blank name, marks outside range, non-numeric/missing marks, failed subject, empty/missing input file.

## Files
`student_app.py` code, `test_student_app.py` tests, `sample_students.csv` sample data, `create_db.py` + `students.db` SQLite database.
Add your own screenshots of the input, search and report screens for submission.
