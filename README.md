# PhishHunter - Cyber Security Honours Project

A web-based interactive game designed to improve user awareness of phishing attacks, developed using Python and Flask.

## How to Run the Project

1. **Clone the repository:**
   `git clone <your-github-link>`
   `cd PHISHHUNTER`

2. **Create and activate a virtual environment:**
   `python -m venv venv`
   `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux)

3. **Install dependencies:**
   `pip install -r requirements.txt`

4. **Environment Setup:**
   Copy `.env.example` to a new file named `.env` and set your own `SECRET_KEY` and `ADMIN_PASSWORD`.

5. **Initialize the Database:**
   Run the setup script to create `database.db` and load the email data:
   `python init_db.py`

6. **Run the Application:**
   `flask run`
