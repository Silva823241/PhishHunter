import sqlite3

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
    type INTEGER
)
''')

#结果
cursor.execute('''
CREATE TABLE results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    choice TEXT,
    type_2 INTEGER
)
''')

#示例测试数据
cursor.execute('''
INSERT INTO emails (sender, subject, body, url, type)
VALUES (?, ?, ?, ?, ?)
''',
('a', 'b', 'c', 'd', 0))

conn.commit()
conn.close()

print("成功生成基础数据库V1.0")