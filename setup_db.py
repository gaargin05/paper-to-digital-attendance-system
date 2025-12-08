import sqlite3

DB_NAME = "college_sis.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_number TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        department TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_code TEXT UNIQUE NOT NULL,
        course_name TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_roll TEXT NOT NULL,
        course_code TEXT NOT NULL,
        date TEXT NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (student_roll) REFERENCES students (roll_number),
        FOREIGN KEY (course_code) REFERENCES courses (course_code)
    )
    """)

    # Dummy Data
    students = [
        ('101', 'Rahul Kumar', 'CS'),
        ('102', 'Priya Sharma', 'CS'),
        ('103', 'Amit Singh', 'IT'),
        ('104', 'Sneha Patel', 'ECE'),
        ('105', 'Vikram Reddy', 'CS')
    ]
    
    courses = [
        ('CS101', 'Intro to Python'),
        ('CS102', 'Data Structures')
    ]

    cursor.executemany("INSERT OR IGNORE INTO students (roll_number, name, department) VALUES (?, ?, ?)", students)
    cursor.executemany("INSERT OR IGNORE INTO courses (course_code, course_name) VALUES (?, ?)", courses)

    conn.commit()
    conn.close()
    print(f"Database '{DB_NAME}' initialized successfully.")

if __name__ == "__main__":
    init_db()