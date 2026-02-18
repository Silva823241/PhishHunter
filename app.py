import sqlite3
from flask import Flask, render_template, request
import re
import tldextract
import validators
from difflib import SequenceMatcher

app = Flask(__name__)
DATABASE = 'database.db'
#业务逻辑函数
def calculate_score(sender, url, subject, body):
    score = 0
    detection_logs = []
    target_brands = [
                "paypal", "google", "microsoft", "amazon", 
                "apple", "facebook", "netflix", "bankofamerica"
            ]

    #sender
    if sender:
        #基础格式
        if not validators.email(sender):
            score += 30
            detection_logs.append("Sender email format is invalid.")
        #域名仿冒检测
        else:
            sender_extracted = tldextract.extract(sender)
            sender_root = sender_extracted.domain.lower()
            
            if sender_root in target_brands:
                pass
            else:
                for brand in target_brands:
                    similarity = SequenceMatcher(None, sender_root, brand).ratio()
                    if similarity >= 0.85:
                        score += 45
                        detection_logs.append(
                            f"Sender domain '{sender_root}' impersonates '{brand}'"
                        )
                        break
    #url
    if url:
        #基础格式
        if not validators.url(url):
            score += 10
            detection_logs.append("URL format is invalid.")
        #域名欺诈与混淆检测
        url_extracted = tldextract.extract(url)
        #子域名品牌仿冒检测
        for brand in target_brands:
            if brand in url_extracted.subdomain:
                if url_extracted.domain != brand:
                    score += 45
                    detection_logs.append(f"Suspicious subdomain contains '{brand}' but root domain is '{url_extracted.domain}'")
                    break

        #是否有IP地址
        if validators.ipv4(url_extracted.domain):
            score += 50
            detection_logs.append("URL uses an IP address instead of a domain name.")
        #链接加入@符号进行混淆
        if "@" in url:
            score += 30
            detection_logs.append("URL contains '@' symbol, possibly to hide the true destination.")
        #检查可疑的顶级域名
        suspicious_tlds = ['xyz', 'top', 'club', 'info', 'shop']
        if url_extracted.suffix in suspicious_tlds:
            score += 10
            detection_logs.append(f"URL uses a Top-Level Domain: .{url_extracted.suffix}")
    #subject and body
    text = (subject or "") + " " + (body or "")

    urgent_patterns = [
        r"\b(urgent|immediately|suspend|restrict|verify)\b",
        r"\b(account.*lock|lock.*account)\b",
        r"\b(password|credential|bank|update details)\b"
    ]
    
    for pattern in urgent_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            score += 15
            detection_logs.append(f"Detected urgency language pattern: '{match.group()}'")
            break
    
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