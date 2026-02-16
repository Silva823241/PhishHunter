import sqlite3
from flask import Flask, render_template, request
import re
import tldextract
import validators

app = Flask(__name__)
DATABASE = 'database.db'
#业务逻辑函数
def calculate_score(body, url, sender, subject):
    score = 0
    detection_logs = []

    #body subject
    urgent_patterns = [
        r"\b(urgent|immediately|suspend|restrict|verify)\b",
        r"\b(account.*lock|lock.*account)\b",
        r"\b(password|credential|bank|update details)\b"
    ]
    text = (subject or "") + " " + (body or "")

    for pattern in urgent_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            score += 20
            detection_logs.append(f"Detected urgency/threat language pattern: '{pattern.replace(r'\b', '').replace('(', '').replace(')', '')}'")
            break
    #url
    if url:
        #基础格式
        if not validators.url(url):
            score += 10
            detection_logs.append("URL format is invalid.")
        #域名欺诈与混淆检测
        extracted = tldextract.extract(url)

        #是否有IP地址
        if validators.ipv4(extracted.domain) or re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", extracted.domain):
            score += 50
            detection_logs.append("URL uses an IP address instead of a domain name.")
        #链接加入@符号进行混淆
        if "@" in url:
            score += 25
            detection_logs.append("URL contains '@' symbol, possibly to hide the true destination.")
        #检查可疑的顶级域名
        suspicious_tlds = ['xyz', 'top', 'club', 'info']
        if extracted.suffix in suspicious_tlds:
            score += 10
            detection_logs.append(f"URL uses a Top-Level Domain: .{extracted.suffix}")
    #sender
    if sender:
        if not validators.email(sender):
            score += 30
            detection_logs.append("Sender email format is invalid.")
    
    final_score = min(score, 100)
    return final_score, detection_logs
 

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
    
    email_risk_score, system_analysis_logs = calculate_score(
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
                           score=email_risk_score,
                           logs=system_analysis_logs,)

if __name__ == "__main__":
    app.run(debug=True)
