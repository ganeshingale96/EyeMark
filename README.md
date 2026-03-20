EyeMark: The Anti-Proxy Attendance System 👁️🚫

"In my college, 'proxy attendance' wasn't just a loophole—it was a tradition. One student could mark five others present without them ever stepping into the room. I built EyeMark to ensure that being 'present' actually means being physically there."

EyeMark is a high-integrity attendance solution that leverages Computer Vision and Deep Learning to eliminate manual fraud. By using facial embeddings and database-level constraints, it creates a system where identity is verified, not just declared.

🛠️ The Technical Core
Real-Time Biometrics: Uses OpenCV and face_recognition to generate 128D facial embeddings.

Relational Integrity: Backed by SQLite. I implemented a UNIQUE(roll_no, date) constraint—the system physically rejects a second entry for the same person on the same day.

Automated Reporting: Uses Pandas and Openpyxl to generate daily Excel logs (attendance_YYYY-MM-DD.xlsx) with millisecond-accurate timestamps.

Edge Case Tuning: * Lighting: Adjusted tolerance thresholds to handle varying classroom conditions.

Identical Twins: Differentiates based on high-precision facial encoding distances.

Persistence: Attendance is stored in a structured DB, not just a temporary CSV.

🚀 Usage
Register: Capture a student's face and roll number into the database.

Attendance Mode: Run the live feed. Press 'S' to submit. The system verifies the face and checks the DB for existing entries.

Export: View the automatically generated Excel sheet for the day.

📈 Roadmap
[v1] Core recognition and DB integration (Current).

[v2] Liveness Detection: Implementing eye-blink or head-movement detection to prevent "photo-spoofing."

[v3] Web Dashboard: Moving from a CLI-based system to a centralized teacher's portal.
