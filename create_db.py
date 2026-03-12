import sqlite3
import os

database="database.db"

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

#testing插入示例测试数据
print("正在插入数据...")
emails_data = [
    (   0,
        'no-reply@accounts.google.com',
        'https://myaccount.google.com/notifications',
        'Security alert',
        "We noticed a new sign-in to your Google Account. If this was you, you don't need to do anything. If not, we'll help you secure your account.",
        "LEGITIMATE. This is safe. Look at the link: it starts with 'myaccount.google.com'. Because the end of the domain is exactly 'google.com', you can trust it. Always check the very end of the website address (Root Domain) before clicking.",
        'category_0'
    ),
    (   1,
        'no-reply@accounts.google.com',
        'https://myaccount.google.com.security-alert.xyz/notifications',
        'Security alert',
        "We noticed a new sign-in to your Google Account. If this was you, you don't need to do anything. If not, we'll help you secure your account.",
        "PHISHING. Don't be fooled by the first part! The URL is '...google.com.security-alert.xyz'. Attackers put 'google' at the front to trick you, but the real site is at the end: 'security-alert.xyz'.",
        'category_1'
    ),
    (   1,
        'service@paypa1.co.uk',
        'http://192.168.1.50/uk/resolution-centre',
        'Receipt for your payment to Netflix',
        'Hello. You sent a payment of £15.99 GBP to Netflix. It may take a few moments for this transaction to appear in your account. If you did not authorize this, verify your details immediately to cancel the payment: http://192.168.1.50/uk/resolution-centre',
        "PHISHING. First, the sender says 'paypa1' instead of 'paypal'. Second, the link uses a raw IP address (192.168.1.50) instead of a secure domain name. Official companies never use raw numbers like this.",
        'category_2'
    ),
    (   1,
        'microsoft-support-team',
        'one.microsoft.com-update/storage',
        'Action Required: Update details for your OneDrive account',
        'Your cloud storage is almost full. You have used 92% of your 100 GB. To keep your service active, please update details for your subscription.',
        "PHISHING. First, check the sender: 'microsoft-support-team', it has no '@domain.com' part! Real emails must have a domain (like @microsoft.com). Second, the URL attempts to mimic Microsoft using hyphens, but it is not hosted on the official 'microsoft.com'.",
        'category_4'
    ),
    (   1,
        'account-security@amazon.com',
        'https://www.amazon.com@security-check.top/login',
        'Security Alert: Your Amazon account is locked',
        'We have detected unusual activity. To prevent a permanent account lock, please sign in at the link below to verify your identity.', 
        "PHISHING. See the '@' symbol in the link? Browsers ignore everything before the '@'. So while you see 'amazon.com', the browser actually takes you to the hacker's site: 'security-check.top'.",
        'category_5'
    )
]

cursor.executemany('''
INSERT INTO emails (is_phishing, sender, url, subject, body, explanation, category)
VALUES (?, ?, ?, ?, ?, ?, ?)
''', emails_data)

conn.commit()
conn.close()

print("成功生成数据库V1.7.5")