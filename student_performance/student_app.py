"""Student Performance Analytics System: menu app, SQLite storage, Pandas analysis, Matplotlib chart."""
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save charts to file; no GUI window needed
import matplotlib.pyplot as plt

SUBJECTS = ["maths", "physics", "chemistry", "english", "cs"]
PASS_MARK = 40


class Student:
    def __init__(self, roll, name, department, marks):
        self.roll = str(roll).strip()
        self.name = str(name).strip()
        self.department = str(department).strip()
        if not self.roll:
            raise ValueError("Roll number is required")
        if not self.name:
            raise ValueError("Name is required")
        if not self.department:
            raise ValueError("Department is required")
        self.marks = {}
        for s in SUBJECTS:
            if s not in marks or str(marks[s]).strip() == "":
                raise ValueError(f"Missing marks for {s}")
            try:
                m = float(marks[s])
            except ValueError:
                raise ValueError(f"Marks for {s} must be a number")
            if not 0 <= m <= 100:
                raise ValueError(f"Marks for {s} must be between 0 and 100")
            self.marks[s] = m


class StudentDB:
    def __init__(self, path="students.db"):
        self.conn = sqlite3.connect(path)
        cols = ", ".join(f"{s} REAL" for s in SUBJECTS)
        self.conn.execute(
            f"CREATE TABLE IF NOT EXISTS students (roll TEXT PRIMARY KEY, name TEXT, department TEXT, {cols})")

    def add(self, st):
        try:
            self.conn.execute(
                "INSERT INTO students VALUES (?,?,?,?,?,?,?,?)",
                (st.roll, st.name, st.department, *[st.marks[s] for s in SUBJECTS]))
            self.conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"Roll number {st.roll} already exists")

    def update(self, st):
        cur = self.conn.execute(
            "UPDATE students SET name=?, department=?, " + ", ".join(f"{s}=?" for s in SUBJECTS) + " WHERE roll=?",
            (st.name, st.department, *[st.marks[s] for s in SUBJECTS], st.roll))
        self.conn.commit()
        if cur.rowcount == 0:
            raise ValueError(f"Roll number {st.roll} not found")

    def search(self, text):
        like = f"%{text.strip()}%"
        return pd.read_sql_query(
            "SELECT * FROM students WHERE roll LIKE ? OR name LIKE ?", self.conn, params=(like, like))

    def all(self):
        return pd.read_sql_query("SELECT * FROM students", self.conn)

    def import_csv(self, path):
        """Load students from CSV. Returns (added, list of error messages)."""
        try:
            df = pd.read_csv(path, dtype=str).fillna("")
        except FileNotFoundError:
            return 0, [f"File not found: {path}"]
        except pd.errors.EmptyDataError:
            return 0, ["Input file is empty"]
        added, errors = 0, []
        for i, r in df.iterrows():
            try:
                self.add(Student(r.get("roll", ""), r.get("name", ""), r.get("department", ""), r.to_dict()))
                added += 1
            except ValueError as e:
                errors.append(f"Row {i + 2}: {e}")
        return added, errors

    def export_csv(self, path):
        self.all().to_csv(path, index=False)


def grade_for(avg, failed):
    if failed:
        return "F"
    for cut, g in [(90, "A"), (80, "B"), (70, "C"), (60, "D")]:
        if avg >= cut:
            return g
    return "E"


def analyze(df):
    """Return (df with total/average/grade/result, summary dict)."""
    df = df.copy()
    if df.empty:
        return df, {"students": 0, "pass_percentage": 0.0, "subject_averages": {}}
    df["total"] = df[SUBJECTS].sum(axis=1)
    df["average"] = df["total"] / len(SUBJECTS)
    failed = (df[SUBJECTS] < PASS_MARK).any(axis=1)
    df["result"] = failed.map({True: "FAIL", False: "PASS"})
    df["grade"] = [grade_for(a, f) for a, f in zip(df["average"], failed)]
    summary = {
        "students": len(df),
        "pass_percentage": round((~failed).mean() * 100, 2),
        "subject_averages": df[SUBJECTS].mean().round(2).to_dict(),
        "needs_support": df.loc[failed, "name"].tolist(),
    }
    return df, summary


def plot_grades(df, path="grade_distribution.png"):
    counts = df["grade"].value_counts().reindex(["A", "B", "C", "D", "E", "F"], fill_value=0)
    ax = counts.plot(kind="bar", color="steelblue")
    ax.set(title="Grade Distribution", xlabel="Grade", ylabel="Students")
    plt.tight_layout()
    plt.savefig(path)
    plt.close()
    return path


def print_report(db):
    df, s = analyze(db.all())
    if df.empty:
        print("No student records yet.")
        return
    print(df[["roll", "name", "department", "total", "average", "grade", "result"]].to_string(index=False))
    print(f"\nStudents: {s['students']}   Pass %: {s['pass_percentage']}")
    print("Subject averages:", s["subject_averages"])
    print("Need academic support:", ", ".join(s["needs_support"]) or "none")
    print("Chart saved to", plot_grades(df))


def ask_student():
    roll = input("Roll number: ")
    name = input("Name: ")
    dept = input("Department: ")
    marks = {s: input(f"{s} marks (0-100): ") for s in SUBJECTS}
    return Student(roll, name, dept, marks)


def main():
    db = StudentDB()
    menu = """
1. Add student   2. Update student   3. Search student
4. Show all      5. Performance report + chart
6. Import from CSV   7. Export to CSV   0. Exit"""
    while True:
        print(menu)
        choice = input("Choice: ").strip()
        try:
            if choice == "1":
                db.add(ask_student()); print("Added.")
            elif choice == "2":
                db.update(ask_student()); print("Updated.")
            elif choice == "3":
                print(db.search(input("Roll or name: ")).to_string(index=False))
            elif choice == "4":
                print(db.all().to_string(index=False))
            elif choice == "5":
                print_report(db)
            elif choice == "6":
                n, errs = db.import_csv(input("CSV path [sample_students.csv]: ") or "sample_students.csv")
                print(f"Imported {n} students.")
                for e in errs:
                    print("  skipped -", e)
            elif choice == "7":
                db.export_csv("students_export.csv"); print("Saved students_export.csv")
            elif choice == "0":
                break
            else:
                print("Invalid choice.")
        except ValueError as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
