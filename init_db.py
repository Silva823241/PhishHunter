import sqlite3
import os
import csv

database="database.db"
csv_file = "emails.csv"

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
print("正在从 CSV 加载数据...")
with open('emails.csv', 'r', encoding='utf-8') as file:
    reader = csv.DictReader(file) 
    
    for row in reader:
        cursor.execute('''
            INSERT INTO emails (is_phishing, sender, url, subject, body, explanation, category)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['is_phishing'], 
            row['sender'], 
            row['url'], 
            row['subject'], 
            row['body'], 
            row['explanation'], 
            row['category']
        ))

conn.commit()
conn.close()
print("数据库初始化完成。")