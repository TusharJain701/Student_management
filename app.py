import streamlit as st
import csv
import sqlite3
import pandas as pd

# ── Page Config ────────────────────────────────────────────────
st.set_page_config(page_title="Student Management System", layout="wide")

FILE = 'students.csv'

# ══════════════════════════════════════════════════════════════
# CORE FUNCTIONS
# ══════════════════════════════════════════════════════════════

def get_grade(marks):
    marks = int(marks)
    if marks >= 90:   return 'A'
    elif marks >= 80: return 'B'
    elif marks >= 70: return 'C'
    elif marks >= 60: return 'D'
    else:             return 'F'

def read_csv():
    try:
        return pd.read_csv(FILE)
    except FileNotFoundError:
        return pd.DataFrame(columns=['student_id', 'name', 'age', 'marks', 'grade'])

def update_grades():
    with open(FILE, 'r') as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)

    conn = sqlite3.connect(':memory:')
    conn.create_function('get_grade', 1, get_grade)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE students (
            student_id TEXT, name TEXT, age INTEGER, marks INTEGER, grade TEXT
        )
    """)
    for row in rows:
        cursor.execute("INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                       (row['student_id'], row['name'], row['age'], row['marks'], row['grade']))
    cursor.execute("UPDATE students SET grade = get_grade(marks) WHERE marks != '' AND marks IS NOT NULL")

    cursor.execute("SELECT * FROM students")
    updated_rows = cursor.fetchall()
    with open(FILE, 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in updated_rows:
            writer.writerow(dict(zip(fieldnames, row)))
    conn.close()

def add_student(student_id, name, age, marks):
    with open(FILE, 'r') as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)

    # check duplicate ID
    existing_ids = {row['student_id'] for row in rows}
    if student_id in existing_ids:
        return False, f"Student ID '{student_id}' already exists!"

    conn = sqlite3.connect(':memory:')
    conn.create_function('get_grade', 1, get_grade)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE students (
            student_id TEXT, name TEXT, age INTEGER, marks INTEGER, grade TEXT
        )
    """)
    for row in rows:
        cursor.execute("INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                       (row['student_id'], row['name'], row['age'], row['marks'], row['grade']))
    cursor.execute("INSERT INTO students VALUES (?, ?, ?, ?, get_grade(?))",
                   (student_id, name, age, marks, marks))

    cursor.execute("SELECT * FROM students")
    updated_rows = cursor.fetchall()
    with open(FILE, 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in updated_rows:
            writer.writerow(dict(zip(fieldnames, row)))
    conn.close()
    return True, f"Student '{name}' added with Grade {get_grade(marks)}!"

def delete_student(student_id):
    with open(FILE, 'r') as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)

    conn = sqlite3.connect(':memory:')
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE students (
            student_id TEXT, name TEXT, age INTEGER, marks INTEGER, grade TEXT
        )
    """)
    for row in rows:
        cursor.execute("INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                       (row['student_id'], row['name'], row['age'], row['marks'], row['grade']))

    cursor.execute("SELECT * FROM students WHERE student_id = ?", (student_id,))
    student = cursor.fetchone()
    if not student:
        conn.close()
        return False, f"Student ID '{student_id}' not found!"

    cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
    cursor.execute("SELECT * FROM students")
    updated_rows = cursor.fetchall()
    with open(FILE, 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in updated_rows:
            writer.writerow(dict(zip(fieldnames, row)))
    conn.close()
    return True, f"Student '{student[1]}' deleted successfully!"

def search_student(search_by, value):
    df = read_csv()
    if search_by == 'ID':
        result = df[df['student_id'].astype(str) == str(value)]
    elif search_by == 'Name':
        result = df[df['name'].str.contains(value, case=False, na=False)]
    elif search_by == 'Grade':
        result = df[df['grade'] == value.upper()]
    return result

def top_student(by):
    df = read_csv()
    if by == 'Marks':
        return df[df['marks'] == df['marks'].max()]
    elif by == 'Grade':
        return df[df['grade'] == df['grade'].min()]

# ══════════════════════════════════════════════════════════════
# UI LAYOUT — Left: Controls | Right: Live CSV
# ══════════════════════════════════════════════════════════════

st.title("🎓 Student Management System")
st.markdown("---")

left, right = st.columns([1.2, 1.8])

# ── RIGHT: Live CSV Viewer ─────────────────────────────────────
with right:
    st.subheader("📄 Live Student Records")
    df = read_csv()
    st.dataframe(df, use_container_width=True, height=400)

    # quick stats
    if not df.empty:
        st.markdown("### 📊 Quick Stats")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Students", len(df))
        c2.metric("Average Marks",  round(df['marks'].mean(), 1))
        c3.metric("Highest Marks",  df['marks'].max())
        c4.metric("Lowest Marks",   df['marks'].min())

# ── LEFT: Controls ─────────────────────────────────────────────
with left:
    st.subheader("⚙️ Actions")
    menu = st.selectbox("Select Action", [
        "➕ Add Student",
        "🗑️ Delete Student",
        "🔍 Search Student",
        "🔄 Update Grades",
        "🏆 Top Student"
    ])

    st.markdown("---")

    # ── Add Student ───────────────────────────────────────────
    if menu == "➕ Add Student":
        st.markdown("### ➕ Add New Student")
        student_id = st.text_input("Student ID")
        name       = st.text_input("Name")
        age        = st.number_input("Age", min_value=10, max_value=25, value=16)
        marks      = st.number_input("Marks", min_value=0, max_value=100, value=75)
        if st.button("Add Student"):
            success, msg = add_student(student_id, name, int(age), int(marks))
            if success:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    # ── Delete Student ────────────────────────────────────────
    elif menu == "🗑️ Delete Student":
        st.markdown("### 🗑️ Delete Student")
        student_id = st.text_input("Enter Student ID to delete")
        if st.button("Delete Student"):
            success, msg = delete_student(student_id)
            if success:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    # ── Search Student ────────────────────────────────────────
    elif menu == "🔍 Search Student":
        st.markdown("### 🔍 Search Student")
        search_by = st.radio("Search by", ["ID", "Name", "Grade"])
        value     = st.text_input(f"Enter {search_by}")
        if st.button("Search"):
            result = search_student(search_by, value)
            if result.empty:
                st.error("No students found!")
            else:
                st.success(f"Found {len(result)} student(s)!")
                st.dataframe(result, use_container_width=True)

    # ── Update Grades ─────────────────────────────────────────
    elif menu == "🔄 Update Grades":
        st.markdown("### 🔄 Update All Grades")
        st.info("This will recalculate grades for all students based on their marks.")
        if st.button("Update Grades"):
            update_grades()
            st.success("All grades updated successfully!")
            st.rerun()

    # ── Top Student ───────────────────────────────────────────
    elif menu == "🏆 Top Student":
        st.markdown("### 🏆 Top Student")
        by = st.radio("Find topper by", ["Marks", "Grade"])
        if st.button("Find Topper"):
            result = top_student(by)
            if result.empty:
                st.error("No data found!")
            else:
                st.success(f"🏆 Topper by {by}!")
                st.dataframe(result, use_container_width=True)