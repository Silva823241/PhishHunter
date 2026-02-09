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

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT is_fake, explanation FROM emails WHERE id = ?', (email_id,))
    result =cursor.fetchone()
    conn.close()

    db_flag = result[0]
    explanation_text = result[1]

    player_thinks_phish = (user_choice == 'phish')
    truth_is_phish = (db_flag == 1)

    judgment_is_correct = False
    feedback_message = ""

    if player_thinks_phish == truth_is_phish:
        feedback_message = "The judgement was correct."
        judgment_is_correct = True
    else:
        feedback_message = "The judgement was incorrect."
        judgment_is_correct = False

    return render_template("result.html",
                           feedback=feedback_message,
                           explanation=explanation_text,)

if __name__ == "__main__":
    app.run(debug=True)
