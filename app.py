import sqlite3
from flask import Flask, render_template, request, redirect, url_for

def calculate_score(email, url):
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


@app.route("/submit", methods=['POST'])
def submit():
    email_id = request.form.get('email_id')
    user_choice = request.form.get('user_choice')
    #Testing
    print(f"The email ID is: {email_id}")
    print(f"User thinks the email is: {user_choice}")

    return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(debug=True)
