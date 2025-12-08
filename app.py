import uvicorn
import sqlite3
import json
import re
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import google.generativeai as genai
from datetime import datetime


GEMINI_API_KEY = "AIzaSyD7tJQ9xqtZ6ORNOhBwuRKcU5Dq6N7YuD8" 
DB_NAME = "college_sis.db"

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('models/gemini-2.5-flash') 

app = FastAPI()

class Student(BaseModel):
    roll_number: str
    name: str
    department: str

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row 
    return conn

def clean_ai_response(text):
    match = re.search(r'\[.*\]', text, re.DOTALL)
    if match:
        return match.group(0)
    return text.strip().replace("```json", "").replace("```", "")

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Error: index.html not found.</h1>")

# --- STUDENT MANAGEMENT ---
@app.get("/api/students")
def get_students():
    conn = get_db_connection()
    students = conn.execute("SELECT * FROM students ORDER BY roll_number").fetchall()
    conn.close()
    return [dict(s) for s in students]

@app.post("/api/students")
def add_student(student: Student):
    try:
        conn = get_db_connection()
        conn.execute("INSERT INTO students (roll_number, name, department) VALUES (?, ?, ?)", 
                     (student.roll_number, student.name, student.department))
        conn.commit()
        conn.close()
        return {"message": "Student added successfully"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Roll Number already exists.")

@app.delete("/api/students/{roll_number}")
def delete_student(roll_number: str):
    conn = get_db_connection()
    conn.execute("DELETE FROM students WHERE roll_number = ?", (roll_number,))
    conn.commit()
    conn.close()
    return {"message": "Student deleted"}

@app.get("/api/courses")
def get_courses():
    conn = get_db_connection()
    courses = conn.execute("SELECT * FROM courses").fetchall()
    conn.close()
    return [dict(c) for c in courses]

# --- NEW: VIEW ATTENDANCE REPORT ---
@app.get("/api/attendance-logs")
def get_attendance_logs():
    conn = get_db_connection()
    # Join with students table to get names, order by most recent date
    query = """
    SELECT a.id, a.date, a.course_code, a.student_roll, s.name, a.status 
    FROM attendance_logs a
    LEFT JOIN students s ON a.student_roll = s.roll_number
    ORDER BY a.date DESC, a.course_code ASC, a.student_roll ASC
    """
    logs = conn.execute(query).fetchall()
    conn.close()
    return [dict(row) for row in logs]

# --- AI PROCESSING ---
@app.post("/upload-attendance")
async def process_attendance(
    course_code: str = Form(...),
    # date: str = Form(...), <--- REMOVE THIS LINE. We don't need user input for date anymore.
    file: UploadFile = File(...)
):
    print(f"Processing Grid Upload for Course: {course_code}") 

    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type")

    image_data = await file.read()
    image_part = {"mime_type": file.content_type, "data": image_data}

    # --- UPDATED PROMPT FOR GRID READING ---
    prompt = """
    Analyze this handwritten attendance GRID.
    1. The TOP ROW contains DATES (likely in DD/MM/YY format).
    2. The LEFT COLUMN contains ROLL NUMBERS.
    3. The grid cells contain 'P' (Present) or 'A' (Absent).
    
    TASK:
    Iterate through every cell in the grid.
    Return a JSON LIST of objects.
    Format: [{"date": "25/11/25", "roll_number": "1MS22CS001", "status": "P"}, ...]
    
    IMPORTANT:
    - Capture EVERY date column found.
    - Capture EVERY student row found.
    - If a cell is empty or unclear, mark status as "A".
    - Return ONLY the JSON.
    """

    try:
        response = model.generate_content([prompt, image_part])
        json_data = clean_ai_response(response.text)
        attendance_list = json.loads(json_data)

        conn = get_db_connection()
        updated_count = 0
        unknown_students = []

        for record in attendance_list:
            # 1. Clean Roll Number
            raw_roll = str(record.get('roll_number', ''))
            roll = raw_roll.upper().replace(" ", "")
            if roll.startswith("IM"): roll = "1" + roll[1:] # Common OCR fix

            # 2. Clean Status
            status = record.get('status', 'A').upper()
            if status not in ['P', 'A']: status = 'A'

            # 3. Clean & Format Date (Handle DD/MM/YY -> YYYY-MM-DD)
            raw_date = record.get('date', '')
            formatted_date = raw_date
            try:
                # Try parsing "25/11/25" or "25/11/2025"
                # Adjust format codes if your handwriting is different
                dt_obj = datetime.strptime(raw_date, "%d/%m/%y") 
                formatted_date = dt_obj.strftime("%Y-%m-%d")
            except ValueError:
                pass # Keep original if parsing fails

            # 4. Check if Student Exists
            exists = conn.execute("SELECT 1 FROM students WHERE UPPER(roll_number) = ?", (roll,)).fetchone()
            
            if exists:
                # 5. CHECK DUPLICATE: Only insert if this specific date+student doesn't exist yet
                # This fulfills your request to "update non-updated ones"
                existing_log = conn.execute(
                    "SELECT 1 FROM attendance_logs WHERE student_roll=? AND course_code=? AND date=?",
                    (roll, course_code, formatted_date)
                ).fetchone()

                if not existing_log:
                    conn.execute(
                        "INSERT INTO attendance_logs (student_roll, course_code, date, status) VALUES (?, ?, ?, ?)",
                        (roll, course_code, formatted_date, status)
                    )
                    updated_count += 1
            else:
                if roll not in unknown_students:
                    unknown_students.append(roll)

        conn.commit()
        conn.close()

        return {
            "status": "success",
            "course": course_code,
            "type": "grid_upload",
            "db_updated_count": updated_count,
            "unknown_roll_numbers": unknown_students,
            "sample_data": attendance_list[:3] # Show first 3 for debugging
        }

    except Exception as e:
        print(f"ERROR OCCURRED: {e}")
        raise HTTPException(status_code=500, detail=str(e))
# --- NEW: ATTENDANCE MATRIX ENDPOINT ---
@app.get("/api/attendance-matrix/{course_code}")
def get_attendance_matrix(course_code: str):
    conn = get_db_connection()
    
    # 1. Get dates
    dates_query = "SELECT DISTINCT date FROM attendance_logs WHERE course_code = ? ORDER BY date"
    dates = [row['date'] for row in conn.execute(dates_query, (course_code,)).fetchall()]
    
    # 2. Get students
    students = conn.execute("SELECT roll_number, name FROM students ORDER BY roll_number").fetchall()
    
    # 3. Get logs
    logs_query = "SELECT student_roll, date, status FROM attendance_logs WHERE course_code = ?"
    logs = conn.execute(logs_query, (course_code,)).fetchall()
    conn.close()

    # --- THE FIX IS HERE ---
    # 4. Build Map (Normalize Keys to Lowercase)
    attendance_map = {}
    for log in logs:
        # Strip spaces and convert to lowercase
        r_key = log['student_roll'].strip().lower() 
        
        if r_key not in attendance_map:
            attendance_map[r_key] = {}
        attendance_map[r_key][log['date']] = log['status']

    # 5. Format Response
    matrix_rows = []
    for student in students:
        roll = student['roll_number']
        # Normalize the student roll to lowercase for lookup
        lookup_key = roll.strip().lower() 
        
        row_data = {
            "roll_number": roll, # Display the original format
            "name": student['name'],
            "attendance": {}
        }
        
        for date in dates:
            # Use the lowercase key to find the record
            status = attendance_map.get(lookup_key, {}).get(date, "-")
            row_data["attendance"][date] = status
        
        matrix_rows.append(row_data)

    return {
        "dates": dates,
        "students": matrix_rows
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)