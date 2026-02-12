import sqlite3
from flask import Flask, render_template, request, g

#业务逻辑函数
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

DATABASE = 'database.db'

#基础设施函数infrastructure
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

#主页homepage
@app.route("/")
def home():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM emails')
    emails = cursor.fetchall()

    conn.close()

    return render_template("index.html", emails=emails)

#提交处理submit
@app.route("/submit", methods=['POST'])
def submit():
    email_id = request.form.get('email_id')
    user_choice = request.form.get('user_choice')

    conn = get_db_connection()
    cursor = conn.cursor()
#查询多个字段并传给函数 calculate_score使用query fields to pass into the calculate_score function
    cursor.execute('SELECT is_fake, explanation FROM emails WHERE id = ?', (email_id,))
    result =cursor.fetchone()

    conn.close()

#错误处理机制error handling mechanism
    if not result:
        return "Error: Email not found", 404

    db_flag = result['is_fake']
    explanation_text = result['explanation']

#判断玩家对错valuate whether if the player is right or wrong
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
