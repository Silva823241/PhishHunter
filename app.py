import sqlite3
import os
from flask import Flask, render_template, request, session, redirect, url_for
from dotenv import load_dotenv
import re
import tldextract
import validators
from difflib import SequenceMatcher
import random

app = Flask(__name__)
app.secret_key = 'dev-secret'

#获取当前app.py所在的绝对路径
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
#将绝对路径与database.db拼接
DATABASE = os.path.join(BASE_DIR, 'database.db')
#强制读取绝对路径下的.env文件
load_dotenv(os.path.join(BASE_DIR, '.env'))

#检测引擎the detection engine
def calculate_score(sender, url, subject, body):
    risk_score = 0
    detection_logs = []
    target_brands = [
                "paypal", "google", "microsoft", "amazon", 
                "apple", "facebook", "netflix", "bankofamerica"
            ]

    #sender
    if sender:
        #基础格式syntax validation
        if not validators.email(sender):
            risk_score += 30
            detection_logs.append("Sender email format is invalid.")
        #域名仿冒检测domain impersonation detection
        else:
            sender_extracted = tldextract.extract(sender)
            #二级域名常代表品牌名Second-Level Domain represents the brand name
            sender_root = sender_extracted.domain.lower()
            
            if sender_root in target_brands:
                pass
            else:
                for brand in target_brands:
                    #同形异义词攻击homographic attacks
                    similarity = SequenceMatcher(None, sender_root, brand).ratio()
                    if similarity >= 0.80:
                        risk_score += 45
                        detection_logs.append(
                            f"Sender domain '{sender_root}' impersonates '{brand}'"
                        )
                        break
    #url
    if url:
        #基础格式syntax validation
        if not validators.url(url):
            risk_score += 10
            detection_logs.append("URL format is invalid.")

        url_extracted = tldextract.extract(url)
        #子域名混淆subdomain obfuscation
        for brand in target_brands:
            if brand in url_extracted.subdomain:
                if url_extracted.domain != brand:
                    risk_score += 45
                    detection_logs.append(f"Suspicious subdomain contains '{brand}' but root domain is '{url_extracted.domain}'")
                    break
        #IP地址ip address
        if validators.ipv4(url_extracted.domain):
            risk_score += 50
            detection_logs.append("URL uses an IP address instead of a domain name.")

        if "@" in url:
            risk_score += 30
            detection_logs.append("URL contains '@' symbol, possibly to hide the true destination.")
        #可疑的顶级域名suspicious Top-Level Domains
        suspicious_tlds = ['xyz', 'top', 'club', 'info', 'shop']
        if url_extracted.suffix in suspicious_tlds:
            risk_score += 10
            detection_logs.append(f"URL uses a Top-Level Domain: .{url_extracted.suffix}")
    #subject and body
    text = (subject or "") + " " + (body or "")

    urgent_patterns = [
        r"\b(urgent|immediately|suspend|restrict|verify)\b",
        r"\b(account.*lock|lock.*account)\b",
        r"\b(password|credential|bank|update details)\b"
    ]
    #正则匹配regular expression match
    for pattern in urgent_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            risk_score += 15
            detection_logs.append(f"Detected urgency language pattern: '{match.group()}'")
            break
    
    final_score = min(risk_score, 100)
    return final_score, detection_logs
 

#辅助函数helper function
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

#Home Page & Mode Selection 首页与模式选择
@app.route("/", methods=['GET', 'POST'])
def home():
    #POST请求
    if request.method == 'POST':
        player_name = request.form.get('player_name')
        raw_mode = request.form.get('game_mode')
        game_mode = 'training' if raw_mode == 'training' else 'challenge'

        session.clear()
        session['player_name'] = player_name
        session['game_mode'] = game_mode
        session['player_score'] = 0
        session['audit_logs'] = []

        conn = get_db_connection()
        cursor = conn.cursor()
        #随机抽取题目1为钓鱼邮件0为正常邮件
        cursor.execute('SELECT id FROM emails WHERE is_phishing = 1 ORDER BY RANDOM() LIMIT 4')
        phish_ids = [row['id'] for row in cursor.fetchall()]
        cursor.execute('SELECT id FROM emails WHERE is_phishing = 0 ORDER BY RANDOM() LIMIT 1')
        legit_ids = [row['id'] for row in cursor.fetchall()]
        conn.close()

        deck = phish_ids + legit_ids
        random.shuffle(deck)

        session['email_queue'] = deck
        session['email_count'] = len(deck)

        return redirect(url_for('play'))
    #GET请求
    return render_template("home.html")

#Game Core Interface & Dealing Logic 游戏核心界面与发牌逻辑
@app.route("/play")
def play():
    if 'email_queue' not in session:
        return redirect(url_for('home'))
    if len(session['email_queue']) == 0:
        return redirect(url_for('summarize'))
    
    current_email_id = session['email_queue'][0]
    current_email_number = session['email_count'] - len(session['email_queue']) + 1
    #有无提示模式
    show_hint = False
    if session.get('game_mode') == 'training':
        show_hint = True

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM emails WHERE id = ?', (current_email_id,))
    email = cursor.fetchone()
    conn.close()

    #获取系统的风险分析，将其作为Hint模式的提示
    system_score, system_logs = calculate_score(
        sender=email['sender'],
        url=email['url'],
        subject=email['subject'],
        body=email['body']
    )

    return render_template("game.html", 
                           email=email, 
                           show_hint=show_hint,
                           logs=system_logs,
                           step=current_email_number,
                           total=session['email_count'])

#Answer Submission & Validation Engine 答案提交与判题引擎
@app.route("/submit", methods=['POST'])
def submit():
    #获取数据
    email_id = request.form.get('email_id')
    player_choice = request.form.get('player_choice')

    #从Session队列中移除当前题目
    if 'email_queue' in session and len(session['email_queue']) > 0:
        #转成字符串进行比较
        if str(session['email_queue'][0]) == str(email_id):
            email_queue = session['email_queue']
            email_queue.pop(0)
            session['email_queue'] = email_queue
            session.modified = True

    #从数据库获取邮件数据
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT is_phishing, explanation, body, url, sender, subject FROM emails WHERE id = ?', (email_id,))
    email_data =cursor.fetchone()

    #错误处理机制error handling mechanism
    if not email_data:
        conn.close()
        return "Error: Email not found", 404

    #调用检测引擎生成分析数据
    system_score, system_logs = calculate_score(
        sender = email_data['sender'],
        url = email_data['url'],
        subject = email_data['subject'],
        body = email_data['body']
    )
    #调用户数据生成基本数据
    explanation_text = email_data['explanation']
    actual_status = email_data['is_phishing']

    #判断玩家对错compare user's judgment and truth
    #布尔逻辑比较boolean logic comparison
    player_guessed_phish = (player_choice == 'phish')
    actually_is_phish = (actual_status == 1)

    judgment_is_correct = (player_guessed_phish == actually_is_phish)
    #生成反馈文本
    if judgment_is_correct:
        feedback_message = "The judgement was correct."
    else:
        feedback_message = "The judgement was incorrect."

    #游戏日志，记录每一题的得分情况
    audit_logs = session.get('audit_logs', [])
    audit_logs.append({
        'id': email_id,
        'is_correct': judgment_is_correct,
        'player_choice': player_choice,
        'risk_score': system_score
    })
    session['audit_logs'] = audit_logs

    player_name = session.get('player_name', 'Unknown Agent')
    game_mode = session.get('game_mode', 'unknown')
    
    cursor.execute('''
        INSERT INTO results (email_id, player_name, player_choice, is_correct, game_mode)
        VALUES (?, ?, ?, ?, ?)
    ''', (email_id, player_name, player_choice, 1 if judgment_is_correct else 0, game_mode))
    conn.commit()
    conn.close()

    return render_template("result.html",
                           feedback=feedback_message,
                           explanation=explanation_text,
                           score=system_score,
                           logs=system_logs,
                           email=email_data)

#Mission Summary & Statistical Report 任务结算与统计报告
@app.route("/summarize")
def summarize():
    #从Session中提取用户的操作记录
    audit_logs = session.get('audit_logs', [])
    sample_size = len(audit_logs)

    if sample_size == 0:
        return redirect(url_for('home'))

    #初始化计数器
    correct_count = 0
    false_positives = 0
    false_negatives = 0

    #检查用户的每次选择，分成三种情况
    for record in audit_logs:
        if record['is_correct']:
            correct_count += 1
        else:
            if record['player_choice'] == 'phish':
                #玩家选Phish，但结果错误，说明真相是Legit，误报 (FP)
                false_positives += 1
            elif record['player_choice'] == 'legit':
                #玩家选Legit，但结果错误，说明真相是Phish，漏报 (FN)
                false_negatives += 1

    #计算百分比
    accuracy = round((correct_count / sample_size) * 100, 1)
    fp_rate = round((false_positives / sample_size) * 100, 1)
    fn_rate = round((false_negatives / sample_size) * 100, 1)

    return render_template("report.html", 
                           sample_size=sample_size,
                           correct_count=correct_count,
                           accuracy=accuracy,
                           fp_rate=fp_rate,
                           fn_rate=fn_rate,
                           audit_logs=audit_logs)

#Admin Dashboard & Data Export 管理员控制台与数据导出
@app.route("/admin")
def admin():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            results.id,
            results.created_at,
            results.player_name,
            results.game_mode,
            emails.category,
            emails.subject,
            emails.is_phishing,
            results.player_choice,
            results.is_correct
        FROM results
        JOIN emails ON results.email_id = emails.id
        ORDER BY results.created_at DESC
    ''')
    all_records = cursor.fetchall()
    conn.close()

    return render_template("admin.html", records=all_records)

if __name__ == "__main__":
    app.run(debug=True)