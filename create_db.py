import sqlite3
import os

db_name="database.db"

if os.path.exists(db_name):
    os.remove(db_name)
    print("旧数据库已成功删除")

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

#emails题目本身
cursor.execute('''
CREATE TABLE emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT,
    subject TEXT,
    body TEXT,
    url TEXT,
    is_fake INTEGER,
    explanation TEXT
)
''')

#结果
cursor.execute('''
CREATE TABLE results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    choice TEXT,
    is_correct INTEGER
)
''')

#示例测试数据
cursor.execute('''
INSERT INTO emails (sender, subject, body, url, is_fake, explanation)
VALUES (?, ?, ?, ?, ?, ?)
''',
('a', 'b', 'c', 'd', 0, 'e'))

conn.commit()
conn.close()

print("成功生成数据库V1.1")