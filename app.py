import sqlite3
from flask import Flask, render_template

def calculate_score(email, url):#function
    score = 0
    keywords = ["verify", "immediately", "urgent"]
    for word in keywords:
        if word in email.lower():
            score += 10
    if "@" in url:
        score += 15
    return score 

app = Flask(__name__)

@app.route("/")
def home():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM emails')
    emails = cursor.fetchall()

    conn.close()

    return render_template("index.html", emails=emails)

if __name__ == "__main__":
    app.run(debug=True)
