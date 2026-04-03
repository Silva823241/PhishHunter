import sqlite3
import os
from flask import Flask, render_template, request, session, redirect, url_for, flash
from dotenv import load_dotenv
import re
import tldextract
import random
import csv
import io
from flask import Response
from functools import wraps

#获取当前绝对路径并强制加载.env文件
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, 'database.db')
load_dotenv(os.path.join(BASE_DIR, '.env'))

#初始化Flask应用
app = Flask(__name__)

#核心安全配置
app.secret_key = os.environ.get('SECRET_KEY', 'secret123')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'hunter123')

#The Detection Engine 检测引擎
def calculate_score(sender, url, subject, body):
    """
    基于8项核心检测规则
    计算邮件的钓鱼风险分数
    """
    score = 0
    triggered_rules = []

    content = (str(subject) + " " + str(body)).lower()
    
    #用tldextract精准提取发件人和URL的根域名
    sender_ext = tldextract.extract(str(sender))
    sender_domain = f"{sender_ext.domain}.{sender_ext.suffix}" if sender_ext.domain else ""
    
    url_domain = ""
    if url and str(url).strip():
        url_ext = tldextract.extract(str(url))
        url_domain = f"{url_ext.domain}.{url_ext.suffix}" if url_ext.domain else ""

    #Rule 1：Free Email Providers 免费公共邮箱检测
    free_providers = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com', '126.com', '163.com']
    if sender_domain in free_providers:
        score += 15
        triggered_rules.append("[Sender Anomaly] Originates from a free public email provider.")

    #Rule 2：Generic Greetings 泛化称呼检测
    if re.search(r'\b(dear customer|dear client|dear user|dear member|dear account holder)\b', content):
        score += 15
        triggered_rules.append("[Social Engineering] Generic greeting detected (e.g., 'Dear Customer').")

    #Rule 3：Urgency & Threat 紧迫感与威胁
    urgency_keywords = [r'urgent', r'immediately', r'within \d+ hours', r'suspended', r'locked', r'action required', r'permanently cancelled']
    if any(re.search(kw, content) for kw in urgency_keywords):
        score += 20
        triggered_rules.append("[Threat Indicator] High urgency or account suspension threats found in context.")

    #Rule 4：Financial/Sensitive Request 财务与敏感信息索要
    financial_keywords = [r'wire transfer', r'invoice', r'payment details', r'bank details', r'refund', r'gift card', r'credit card']
    if any(re.search(kw, content) for kw in financial_keywords):
        score += 15
        triggered_rules.append("[Financial Risk] Contains requests for payment, wire transfer, or sensitive billing info.")

    #Rule 5: Suspicious Hyphenated Domains 高危组合域名检测
    suspicious_domain_words = ['secure', 'update', 'verify', 'auth', 'alert', 'support', 'refund', 'prize']
    if sender_domain and '-' in sender_domain and any(word in sender_domain for word in suspicious_domain_words):
        score += 20
        triggered_rules.append("[Domain Anomaly] Sender domain contains high-risk hyphenated keywords typical of spoofing.")
        
    if url_domain and '-' in url_domain and any(word in url_domain for word in suspicious_domain_words):
        score += 20
        triggered_rules.append("[Domain Anomaly] Destination URL contains high-risk hyphenated keywords typical of phishing links.")

    #Rule 6: URL Shorteners 短链接滥用
    shorteners = ['bit.ly', 'tinyurl.com', 't.co', 'ow.ly', 'is.gd']
    if url_domain in shorteners:
        score += 25
        triggered_rules.append("[Obfuscation] URL shortener detected. Often used to mask malicious destinations.")

    #Rule 7：Domain Mismatch 域名不匹配
    if url_domain and sender_domain and sender_domain not in free_providers:
        if sender_domain != url_domain and url_domain not in shorteners:
            score += 25
            triggered_rules.append("[CRITICAL: Domain Mismatch] The destination URL does not match the sender's corporate domain.")

    #Rule 8：BEC / CEO Fraud 商业电子邮件妥协/CEO欺诈
    if not url_domain and re.search(r'wire transfer|bank details|routing number', content) and re.search(r'urgent|today|immediately', content):
        score += 35
        triggered_rules.append("[CRITICAL: BEC Alert] Urgent wire transfer request detected without any external links. High risk of CEO Fraud.")

    score = min(score, 100)

    return {
        'score': score,
        'rules': triggered_rules
    }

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
        cursor.execute('SELECT id FROM emails WHERE is_phishing = 1 ORDER BY RANDOM() LIMIT 7')
        phish_ids = [row['id'] for row in cursor.fetchall()]
        cursor.execute('SELECT id FROM emails WHERE is_phishing = 0 ORDER BY RANDOM() LIMIT 3')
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
    engine_result = calculate_score(
        sender=email['sender'],
        url=email['url'],
        subject=email['subject'],
        body=email['body']
    )
    system_logs = engine_result['rules']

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
    engine_result = calculate_score(
        sender = email_data['sender'],
        url = email_data['url'],
        subject = email_data['subject'],
        body = email_data['body']
    )
    #调用户数据生成基本数据
    explanation_text = email_data['explanation']
    actual_status = email_data['is_phishing']

    system_score = engine_result['score']
    system_logs = engine_result['rules']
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

#Admin Authentication & Session Management 管理员身份验证与会话管理
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('is_admin'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

#登陆路由
@app.route("/admin/login", methods=['GET', 'POST'])
def login():
    error_message = None
    if request.method == 'POST':
        password_attempt = request.form.get('password')

        if password_attempt == ADMIN_PASSWORD:
            session['is_admin'] = True
            return redirect(url_for('admin'))
        else:
            error_message = "Invalid credentials. Intrusion attempt logged."

    return render_template("login.html", error=error_message)

#登出路由
@app.route("/admin/logout")
def logout():
    session.pop('is_admin', None)
    return redirect(url_for('home'))

#Admin Dashboard & Data Export 管理员控制台与数据导出
@app.route("/admin")
@admin_required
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

#Admin Data Export 管理员面板导出CSV报告
@app.route("/admin/export")
@admin_required
def export_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 提取用来评估Confusion Matrix的数据
    cursor.execute('''
        SELECT 
            results.id,
            results.created_at,
            results.player_name,
            results.game_mode,
            emails.category,
            emails.is_phishing,
            results.player_choice,
            results.is_correct
        FROM results
        JOIN emails ON results.email_id = emails.id
        ORDER BY results.created_at DESC
    ''')
    records = cursor.fetchall()
    conn.close()

    #在内存中创建一个字符串缓冲区
    output = io.StringIO()
    #创建一个CSV写入器
    csv_exporter = csv.writer(output)

    #写入表头
    csv_exporter.writerow([
        'Record ID',
        'Timestamp',
        'Agent Name',
        'Game Mode',
        'Email Category',
        'Is Phishing',
        'Player Choice',
        'Is Correct'
    ])

    #遍历数据库结果，逐行写入数据
    for row in records:
        csv_exporter.writerow([
            row['id'],
            row['created_at'],
            row['player_name'],
            row['game_mode'],
            row['category'],
            row['is_phishing'],
            row['player_choice'],
            row['is_correct']
        ])

    #组装HTTP响应，提取缓冲区的内容
    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers["Content-Disposition"] = "attachment; filename=player_data.csv"

    return response

if __name__ == "__main__":
    app.run(debug=True)