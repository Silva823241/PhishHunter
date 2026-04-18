import sqlite3
import os
import csv

#Define file paths
database="database.db"
csv_file = "emails.csv"

#SECURITY WARNING: Hard-deleting the database file poses a severe data loss risk.
#This script is strictly designed for local development and initial testing.
#Future production versions must implement a safe, non-destructive data migration mechanism.
if os.path.exists(database):
    os.remove(database)
    print("Old database deleted successfully.")

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("PRAGMA foreign_keys = ON;")

#Create the emails table to store the scenario dataset
print("Creating emails table...")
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

#Create the results table to store player interaction records
print("Creating results table...")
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

#Open the CSV dataset safely with UTF-8
print("Loading data from CSV file...")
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
print("Database initialization finished.")