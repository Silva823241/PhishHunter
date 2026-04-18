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

#Get absolute path and load environment variables
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, 'database.db')
load_dotenv(os.path.join(BASE_DIR, '.env'))

#Initialize Flask application
app = Flask(__name__)

#Core security configurations
app.secret_key = os.environ.get('SECRET_KEY', 'secret123')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'hunter123')

#The Detection Engine
def calculate_score(sender, url, subject, body):
    """
    Calculate the phishing risk score
    based on 8 heuristic detection rules.
    """
    score = 0
    triggered_rules = []

    content = (str(subject) + " " + str(body)).lower()
    
    #Extract root domains safely using the tldextract library
    sender_ext = tldextract.extract(str(sender))
    sender_domain = f"{sender_ext.domain}.{sender_ext.suffix}" if sender_ext.domain else ""
    
    url_domain = ""
    if url and str(url).strip():
        url_ext = tldextract.extract(str(url))
        url_domain = f"{url_ext.domain}.{url_ext.suffix}" if url_ext.domain else ""

    #Rule 1：Free Email Providers
    free_providers = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com', '126.com', '163.com']
    if sender_domain in free_providers:
        score += 15
        triggered_rules.append("[Sender Anomaly] Originates from a free public email provider.")

    #Rule 2：Generic Greetings
    if re.search(r'\b(dear customer|dear client|dear user|dear member|dear account holder)\b', content):
        score += 15
        triggered_rules.append("[Social Engineering] Generic greeting detected (e.g., 'Dear Customer').")

    #Rule 3：Urgency & Threat
    urgency_keywords = [r'urgent', r'immediately', r'within \d+ hours', r'suspended', r'locked', r'action required', r'permanently cancelled']
    if any(re.search(kw, content) for kw in urgency_keywords):
        score += 20
        triggered_rules.append("[Threat Indicator] High urgency or account suspension threats found in context.")

    #Rule 4：Financial/Sensitive Request
    financial_keywords = [r'wire transfer', r'invoice', r'payment details', r'bank details', r'refund', r'gift card', r'credit card']
    if any(re.search(kw, content) for kw in financial_keywords):
        score += 15
        triggered_rules.append("[Financial Risk] Contains requests for payment, wire transfer, or sensitive billing info.")

    #Rule 5: Suspicious Hyphenated Domains
    suspicious_domain_words = ['secure', 'update', 'verify', 'auth', 'alert', 'support', 'refund', 'prize']
    if sender_domain and '-' in sender_domain and any(word in sender_domain for word in suspicious_domain_words):
        score += 20
        triggered_rules.append("[Domain Anomaly] Sender domain contains high-risk hyphenated keywords typical of spoofing.")
        
    if url_domain and '-' in url_domain and any(word in url_domain for word in suspicious_domain_words):
        score += 20
        triggered_rules.append("[Domain Anomaly] Destination URL contains high-risk hyphenated keywords typical of phishing links.")

    #Rule 6: URL Shorteners
    shorteners = ['bit.ly', 'tinyurl.com', 't.co', 'ow.ly', 'is.gd']
    if url_domain in shorteners:
        score += 25
        triggered_rules.append("[Obfuscation] URL shortener detected. Often used to mask malicious destinations.")

    #Rule 7：Domain Mismatch
    if url_domain and sender_domain and sender_domain not in free_providers:
        if sender_domain != url_domain and url_domain not in shorteners:
            score += 25
            triggered_rules.append("[CRITICAL: Domain Mismatch] The destination URL does not match the sender's corporate domain.")

    #Rule 8：BEC / CEO Fraud
    if not url_domain and re.search(r'wire transfer|bank details|routing number', content) and re.search(r'urgent|today|immediately', content):
        score += 35
        triggered_rules.append("[CRITICAL: BEC Alert] Urgent wire transfer request detected without any external links. High risk of CEO Fraud.")

    score = min(score, 100)

    return {
        'score': score,
        'rules': triggered_rules
    }

#Helper Function
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

#Home Page & Mode Selection
@app.route("/", methods=['GET', 'POST'])
def home():
    #Handle form submission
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
    #Render default home page
    return render_template("home.html")

#Game Core Interface & Dealing Logic
@app.route("/play")
def play():
    if 'email_queue' not in session:
        return redirect(url_for('home'))
    if len(session['email_queue']) == 0:
        return redirect(url_for('summarize'))
    
    current_email_id = session['email_queue'][0]
    current_email_number = session['email_count'] - len(session['email_queue']) + 1
    #Enable Copilot Hint if training mode is selected
    show_hint = False
    if session.get('game_mode') == 'training':
        show_hint = True

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM emails WHERE id = ?', (current_email_id,))
    email = cursor.fetchone()
    conn.close()

    #Run detection engine to generate system logs for the hint panel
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

#Answer Submission & Validation Engine
@app.route("/submit", methods=['POST'])
def submit():
    #Retrieve submitted form data
    email_id = request.form.get('email_id')
    player_choice = request.form.get('player_choice')

    #Remove the completed email from the session queue
    if 'email_queue' in session and len(session['email_queue']) > 0:
        #Convert variables to strings for safe ID comparison
        if str(session['email_queue'][0]) == str(email_id):
            email_queue = session['email_queue']
            email_queue.pop(0)
            session['email_queue'] = email_queue
            session.modified = True

    #Fetch original email data from the database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT is_phishing, explanation, body, url, sender, subject FROM emails WHERE id = ?', (email_id,))
    email_data =cursor.fetchone()

    #Basic error handling mechanism
    if not email_data:
        conn.close()
        return "Error: Email not found", 404

    #Retrieve ground truth and expert explanation
    engine_result = calculate_score(
        sender = email_data['sender'],
        url = email_data['url'],
        subject = email_data['subject'],
        body = email_data['body']
    )
    #Generate analysis data via the detection engine
    explanation_text = email_data['explanation']
    actual_status = email_data['is_phishing']

    system_score = engine_result['score']
    system_logs = engine_result['rules']
    #Compare player choice with the ground truth
    #Strict boolean logic evaluation
    player_guessed_phish = (player_choice == 'phish')
    actually_is_phish = (actual_status == 1)

    judgment_is_correct = (player_guessed_phish == actually_is_phish)
    #Generate frontend feedback message
    if judgment_is_correct:
        feedback_message = "The judgement was correct."
    else:
        feedback_message = "The judgement was incorrect."

    #Save interaction data into session audit logs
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

#Mission Summary & Statistical Report
@app.route("/summarize")
def summarize():
    #Extract player session records
    audit_logs = session.get('audit_logs', [])
    sample_size = len(audit_logs)

    if sample_size == 0:
        return redirect(url_for('home'))

    #Initialize metric counters
    correct_count = 0
    false_positives = 0
    false_negatives = 0

    #Categorise player decisions into distinct outcomes
    for record in audit_logs:
        if record['is_correct']:
            correct_count += 1
        else:
            if record['player_choice'] == 'phish':
                #False Positive (FP): Player guessed phish, but the email is legit
                false_positives += 1
            elif record['player_choice'] == 'legit':
                #False Negative (FN): Player guessed legit, but the email is a threat
                false_negatives += 1

    #Calculate final performance percentages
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

#Admin Authentication & Session Management
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('is_admin'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

#Admin Login Route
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

#Admin Logout Route
@app.route("/admin/logout")
def logout():
    session.pop('is_admin', None)
    return redirect(url_for('home'))

#Admin Dashboard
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

#Admin Data Export
@app.route("/admin/export")
@admin_required
def export_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    #Query raw data required for the confusion matrix evaluation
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

    #Create an in-memory string buffer
    output = io.StringIO()
    #Initialize the CSV writer
    csv_exporter = csv.writer(output)

    #Write the CSV header row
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

    #Iterate through database results and write data rows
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

    #Package the buffer content into an HTTP response
    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers["Content-Disposition"] = "attachment; filename=player_data.csv"

    return response

if __name__ == "__main__":
    app.run(debug=True)