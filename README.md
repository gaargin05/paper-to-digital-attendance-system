# Paper-to-Digital Attendance Entry System

This project is a Generative AI-based Attendance Management System that converts handwritten attendance sheets into structured digital records automatically.

It eliminates manual typing by allowing faculty to upload a photo of the attendance register, which is then processed using Google Gemini (Multimodal LLM).

---

##  Project Overview

The system reads handwritten attendance sheets containing roll numbers, dates, and P/A status and converts them into structured JSON data. The extracted data is validated and stored in a SQLite database and displayed in a digital attendance matrix.

---

##  Features

- Upload handwritten attendance sheet image
- AI-based extraction of roll numbers, dates, and attendance status
- Automatic database insertion with duplicate checking
- Student management module
- Digital attendance matrix visualization
- JSON structured data processing

---

##  Tech Stack

- **Backend:** Python, FastAPI
- **AI Model:** Google Gemini (Multimodal LLM)
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript, Bootstrap
- **Server:** Uvicorn

---

##  How It Works

1. Teacher uploads handwritten attendance image.
2. Image is sent to Gemini AI for extraction.
3. Model returns structured JSON output.
4. Data is validated and stored in SQLite.
5. Attendance matrix is displayed in web interface.

---

##  Database Structure

- students (roll_number, name, department)
- courses (course_code, course_name)
- attendance_logs (student_roll, course_code, date, status)

---

## ▶ How to Run

1. Clone the repository:
   git clone https://github.com/gaargin05/paper-to-digital-attendance-system.git

2. Install dependencies:
   pip install -r requirements.txt

3. Run the server:
   uvicorn app:app --reload

4. Open browser:
   http://127.0.0.1:8000

