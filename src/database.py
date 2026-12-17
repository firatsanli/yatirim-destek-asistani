# SQLite veritabanı: kullanıcının girdiği bütçe/profil bilgileri ve sohbet kayıtları saklanır.

from datetime import datetime
from pathlib import Path
import sqlite3

DB_FILE = Path(__file__).resolve().parent.parent / "Data" / "asistan.db"


def connect():
    connection = sqlite3.connect(DB_FILE)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            income REAL, expenses REAL, debt_payment REAL, savings REAL,
            monthly_investable REAL, risk_level TEXT, loss_tolerance INTEGER
        )""")
    connection.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT, question TEXT, question_type TEXT, answer TEXT
        )""")
    return connection


def save_profile(budget, risk, loss_tolerance):
    with connect() as connection:
        connection.execute(
            "INSERT INTO profiles (created_at, income, expenses, debt_payment, savings, "
            "monthly_investable, risk_level, loss_tolerance) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"), budget["income"], budget["expenses"],
             budget["debt_payment"], budget["savings"], budget["monthly_investable"],
             risk["level"], loss_tolerance),
        )


def save_chat(result):
    with connect() as connection:
        connection.execute(
            "INSERT INTO chats (created_at, question, question_type, answer) VALUES (?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"), result["question"], result["type"], result["answer"]),
        )
