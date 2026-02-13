import sqlite3
import os

db_name="database.db"

if os.path.exists(db_name):
    os.remove(db_name)
    print("旧数据库已成功删除")

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("PRAGMA foreign_keys = ON;")

#emails题目表
print("正在创建emails表...")
cursor.execute('''
CREATE TABLE emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    url TEXT,
    is_fake INTEGER NOT NULL,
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
    choice TEXT NOT NULL,
    is_correct INTEGER NOT NULL,
               
    FOREIGN KEY (email_id) REFERENCES emails (id)
)
''')

#testing插入示例测试数据
print("正在插入数据...")
emails_data = [
    ('sender_1', 'subject_1', 'body_1','url_1', 1, 'explanation_1', 'category_1'),
    ('sender_2', 'subject_2', 'body_2', None, 0, 'explanation_2', 'category_2')
]

cursor.executemany('''
INSERT INTO emails (sender, subject, body, url, is_fake, explanation, category)
VALUES (?, ?, ?, ?, ?, ?, ?)
''', emails_data)

conn.commit()
conn.close()

print("成功生成数据库V1.4.5")