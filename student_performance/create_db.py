"""Database creation script: builds students.db (SQLite) from sample_students.csv."""
import os
from student_app import StudentDB

if os.path.exists("students.db"):
    os.remove("students.db")
db = StudentDB("students.db")
added, errors = db.import_csv("sample_students.csv")
print(f"students.db created with {added} students; {len(errors)} bad rows skipped")
