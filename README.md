# PhishHunter - Cyber Security Honours Project

A web-based interactive educational simulator designed to improve user awareness of phishing attacks. Developed as a final-year Honours project for UWS (COMP10034).

## Project Features

- **Rule-Based Detection Engine:** A custom heuristic engine evaluating emails against 8 distinct threat patterns (mapped to MITRE ATT&CK concepts).
- **Dual-Track Learning:** Features a supportive 'Training Mode' with a Copilot Hint, and a strict 'Challenge Mode'.
- **Safe Sandbox Environment:** Stripped HTML rendering ensures players can evaluate real-world phishing tactics without executing malicious scripts.
- **Administrative Console:** A password-protected dashboard for educators to review sessions and export synthetic data via CSV for offline analysis.

## Tech Stack

- **Backend:** Python 3, Flask
- **Database:** SQLite3 (Raw SQL, No ORM)
- **Frontend:** HTML5, CSS3, JavaScript
- **Testing:** Pytest

## How to Run the Project

1. **Clone the repository:**
   `git clone https://github.com/Silva823241/PhishHunter.git`
   `cd PHISHHUNTER`

2. **Create and activate a virtual environment:**
   `python -m venv venv`
   `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux)

3. **Install dependencies:**
   `pip install -r requirements.txt`

4. **Environment Setup:**
   Copy `.env.example` to a new file named `.env` and set your own `SECRET_KEY` and `ADMIN_PASSWORD`.

5. **Initialize the Database:**
   Run the setup script to create a fresh `database.db` and load the email data:
   `python init_db.py`

6. **Run the Application:**
   `flask run`

## Academic Disclaimer

This software is developed strictly for educational and academic research purposes. It uses simulated data and heuristic rules to train lateral thinking skills.
