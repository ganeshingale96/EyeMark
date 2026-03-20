import cv2
import face_recognition
import sqlite3
import numpy as np
import pandas as pd
import os
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

DB_NAME = "attendance.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL, roll_no TEXT UNIQUE NOT NULL, encoding BLOB NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT, name TEXT, date TEXT, time TEXT,
                UNIQUE(roll_no, date)
            )
        """)
        cursor.execute("PRAGMA table_info(attendance)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'name' not in columns:
            cursor.execute("ALTER TABLE attendance ADD COLUMN name TEXT")
        conn.commit()


def export_to_excel(roll_no, name):
    date_str = datetime.now().strftime("%Y-%m-%d")
    time_str = datetime.now().strftime("%H:%M:%S")
    daily_file_name = f"attendance_{date_str}.xlsx"
    
    new_data = pd.DataFrame([{"Roll No": roll_no, "Name": name, "Date": date_str, "Time": time_str}])
    
    try:
        if not os.path.exists(daily_file_name):
            new_data.to_excel(daily_file_name, index=False)
        else:
            with pd.ExcelWriter(daily_file_name, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
                sheet_name = writer.book.active.title
                start_row = writer.book[sheet_name].max_row
                new_data.to_excel(writer, sheet_name=sheet_name, index=False, header=False, startrow=start_row)
        return True
    except PermissionError:
        logging.error(f"CLOSE '{daily_file_name}' to save data!")
        return False


def attendance_mode():
    known_encs, known_meta = [], []
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, roll_no, encoding FROM students")
        for n, r, b in cursor.fetchall():
            known_encs.append(np.frombuffer(b, dtype=np.float64))
            known_meta.append({"name": n, "roll": r})

    if not known_encs:
        print("No students registered.")
        return

    cap = cv2.VideoCapture(0)
    print("\nAttendance Mode Active. Press 'S' to Submit, 'ESC' to Exit.")

    while True:
        ret, frame = cap.read()
        if not ret: break

        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        face_locs = face_recognition.face_locations(rgb_small)
        face_encs = face_recognition.face_encodings(rgb_small, face_locs)

        current_detected_student = None

        for (top, right, bottom, left), face_enc in zip(face_locs, face_encs):
            matches = face_recognition.compare_faces(known_encs, face_enc, tolerance=0.5)
            name, color = "Unknown", (0, 0, 255)

            if True in matches:
                idx = matches.index(True)
                name = known_meta[idx]['name']
                roll = known_meta[idx]['roll']
                color = (0, 255, 0)
                current_detected_student = (roll, name)

            cv2.rectangle(frame, (left*4, top*4), (right*4, bottom*4), color, 2)
            cv2.putText(frame, f"{name} (S to Submit)", (left*4, top*4 - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        cv2.imshow("Smart Attendance - Manual Mode", frame)
        
        key = cv2.waitKey(1)
        if key == 27: break
        elif key == ord('s') or key == ord('S'):
            if current_detected_student:
                roll, name = current_detected_student
                date_today = datetime.now().strftime("%Y-%m-%d")
                time_now = datetime.now().strftime("%H:%M:%S")
                
                
                with sqlite3.connect(DB_NAME) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT * FROM attendance WHERE roll_no = ? AND date = ?", (roll, date_today))
                    if cursor.fetchone():
                        print(f"REJECTED: {name} is already marked for today.")
                    else:
                        conn.execute("INSERT INTO attendance (roll_no, name, date, time) VALUES (?, ?, ?, ?)", 
                                     (roll, name, date_today, time_now))
                        if export_to_excel(roll, name):
                            print(f"SUCCESS: {name} logged.")
            else:
                print("No recognized student detected.")

    cap.release()
    cv2.destroyAllWindows()

def view_summary():
    date_today = datetime.now().strftime("%Y-%m-%d")
    print(f"\n--- Attendance Summary for {date_today} ---")
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, roll_no, time FROM attendance WHERE date = ?", (date_today,))
        records = cursor.fetchall()
        
        if not records:
            print("No records found for today.")
        else:
            print(f"{'Name':<20} | {'Roll No':<10} | {'Time'}")
            print("-" * 45)
            for r in records:
                print(f"{r[0]:<20} | {r[1]:<10} | {r[2]}")
            print(f"\nTotal Present: {len(records)}")


def register_mode():
    name = input("Enter Student Name: ").strip()
    roll = input("Enter Roll Number: ").strip()
    cap = cv2.VideoCapture(0)
    while True:
        ret, frame = cap.read()
        cv2.putText(frame, "Press 'C' to Capture Face", (50, 50), 1, 2, (255, 255, 0), 2)
        cv2.imshow("Registration", frame)
        if cv2.waitKey(1) & 0xFF == ord('c'):
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locs = face_recognition.face_locations(rgb)
            if locs:
                enc = face_recognition.face_encodings(rgb, locs)[0]
                with sqlite3.connect(DB_NAME) as conn:
                    try:
                        conn.execute("INSERT INTO students (name, roll_no, encoding) VALUES (?, ?, ?)",
                                     (name, roll, enc.tobytes()))
                        print(f"Registered: {name}")
                    except sqlite3.IntegrityError:
                        print("Error: Roll Number exists.")
                break
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    init_db()
    while True:
        print("\n" + "="*40)
        print("    SMART ATTENDANCE SYSTEM v3.0")
        print("="*40)
        print("1. Attendance Mode ('S' to Submit)")
        print("2. Register New Student")
        print("3. View Today's Summary")
        print("4. Exit")
        
        choice = input("\nSelect Option: ").strip()
        if choice == '1': attendance_mode()
        elif choice == '2': register_mode()
        elif choice == '3': view_summary()
        elif choice == '4': break