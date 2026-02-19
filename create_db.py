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
    is_fake INTEGER NOT NULL,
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
    choice TEXT NOT NULL,
    is_correct INTEGER NOT NULL,
               
    FOREIGN KEY (email_id) REFERENCES emails (id)
)
''')

#testing插入示例测试数据
print("正在插入数据...")
emails_data = [
    (   0,
        'no-reply@accounts.google.com',
        'https://myaccount.google.com/notifications',
        'Security alert',
        "We noticed a new sign-in to your Google Account. If this was you, you don't need to do anything. If not, we'll help you secure your account.",
        'explanation_0',
        'category_0'
    ),
    (   1,
        'no-reply@accounts.google.com',
        'https://myaccount.google.com.security-alert.xyz/notifications',
        'Security alert',
        "We noticed a new sign-in to your Google Account. If this was you, you don't need to do anything. If not, we'll help you secure your account.",
        'explanation_1',
        'category_1'
    ),
    (   1,
        'service@paypa1.co.uk',
        'http://192.168.1.50/uk/resolution-centre',
        'Receipt for your payment to Netflix',
        'Hello. You sent a payment of £15.99 GBP to Netflix. It may take a few moments for this transaction to appear in your account. If you did not authorize this, verify your details immediately to cancel the payment: http://192.168.1.50/uk/resolution-centre',
        'explanation_2',
        'category_2'
    ),
    (   1,
        'microsoft-support-team',
        'one.microsoft.com-update/storage',
        'Action Required: Update details for your OneDrive account',
        'Your cloud storage is almost full. You have used 92% of your 100 GB. To keep your service active, please update details for your subscription.',
        'explanation_4',
        'category_4'
    ),
    (   1,
        'account-security@amazon.com',
        'https://www.amazon.com@security-check.top/login',
        'Security Alert: Your Amazon account is locked',
        'We have detected unusual activity. To prevent a permanent account lock, please sign in at the link below to verify your identity.', 
        'explanation_5', 
        'category_5'
    )
]

cursor.executemany('''
INSERT INTO emails (is_fake, sender, url, subject, body, explanation, category)
VALUES (?, ?, ?, ?, ?, ?, ?)
''', emails_data)

conn.commit()
conn.close()

print("成功生成数据库V1.6.3")