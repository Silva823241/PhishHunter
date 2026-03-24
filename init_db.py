import sqlite3
import os
import csv

database="database.db"
csv_file = "PhishHunter_Cleaned_40.csv"

if os.path.exists(database):
    os.remove(database)
    print("旧数据库已成功删除")

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("PRAGMA foreign_keys = ON;")

#emails题目表
print("正在创建emails表...")
cursor.execute('''
CREATE TABLE emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    is_phishing INTEGER NOT NULL,
    sender TEXT NOT NULL,
    url TEXT,
    subject TEXT NOT NULL,
    body TEXT NOT NULL, 
    explanation TEXT,
    category TEXT NOT NULL
)
''')

#results结果表
print("正在创建results表...")
cursor.execute('''
CREATE TABLE results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email_id INTEGER NOT NULL,
    player_name TEXT NOT NULL,
    player_choice TEXT NOT NULL,
    is_correct INTEGER NOT NULL,
    game_mode TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (email_id) REFERENCES emails (id)
)
''')

#读取CSV文件并导入数据
print(f"正在从 {csv_file} 读取数据...")
emails_data = []

try:
    with open(csv_file, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            sender = row['sender']
            subject = row['subject']
            body = row['body']
            url = row['urls'] if row['urls'] else ""  
            is_phishing = int(row['is_phishing'])
            category = row['category']
            explanation = row['explanation']
            
            emails_data.append((sender, subject, body, url, is_phishing, category, explanation))

    cursor.executemany('''
        INSERT INTO emails (sender, subject, body, url, is_phishing, category, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', emails_data)
    
    conn.commit()
    print(f"成功，已将 {len(emails_data)} 条邮件数据安全导入数据库。")

except FileNotFoundError:
    print(f"错误，找不到文件 '{csv_file}'，请检查文件是否在同一目录下。")
except Exception as e:
    print(f"错误，导入数据时发生：{e}")

finally:
    conn.close()