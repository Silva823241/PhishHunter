import sqlite3
from flask import Flask, render_template, request, g

app = Flask(__name__)
DATABASE = 'database.db'
#业务逻辑函数
def calculate_score(body, url, sender, subject):
    score = 0
    #body
    keywords = ["verify", "immediately", "urgent"]
    if body:
        normalized_body = body.lower()
        for word in keywords:
            if word in normalized_body:
                score += 10
    #url
    if url and "@" in url:
        score += 15
    #sender
    if sender:
        pass
    #subject
    if subject:
        if "urgent" in subject.lower():
            score += 10
    
    return score 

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
    cursor.execute('''
        SELECT is_fake, explanation, body, url, sender, subject
        FROM emails WHERE id = ?
    ''', (email_id,))
    email_data =cursor.fetchone()

#错误处理机制error handling mechanism
    if not email_data:
        conn.close()
        return "Error: Email not found", 404

    db_flag = email_data['is_fake']
    explanation_text = email_data['explanation']
    
    risk_score = calculate_score(
        body = email_data['body'],
        url = email_data['url'],
        sender = email_data['sender'],
        subject = email_data['subject']
    )

#判断玩家对错valuate whether if the player is right or wrong
    player_thinks_phish = (user_choice == 'phish')
    truth_is_phish = (db_flag == 1)

    judgment_is_correct = (player_thinks_phish == truth_is_phish)

    if judgment_is_correct:
        feedback_message = "The judgement was correct."
    else:
        feedback_message = "The judgement was incorrect."

    cursor.execute('''
        INSERT INTO results (email_id, choice, is_correct)
        VALUES (?, ?, ?)
    ''', (email_id, user_choice, 1 if judgment_is_correct else 0))
    
    conn.commit()
    conn.close()

    return render_template("result.html",
                           feedback=feedback_message,
                           explanation=explanation_text,
                           score=risk_score,)

if __name__ == "__main__":
    app.run(debug=True)
