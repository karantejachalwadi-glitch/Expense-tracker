import sqlite3
import pandas as pd
from datetime import datetime
import os
import hashlib
import binascii

DB_NAME = "expenses.db"

def get_connection():
    """Create and return a database connection."""
    # Ensure database is created in the same directory as this file
    db_path = os.path.join(os.path.dirname(__file__), DB_NAME)
    return sqlite3.connect(db_path)

def init_db():
    """Initialize the database with the required tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    ''')
    
    # Create expenses table if not exists
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT
        )
    ''')
    
    # Check if user_id column exists in expenses, if not, add it
    cursor.execute("PRAGMA table_info(expenses)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'user_id' not in columns:
        cursor.execute('ALTER TABLE expenses ADD COLUMN user_id INTEGER REFERENCES users(id)')
    
    conn.commit()
    conn.close()

def hash_password(password, salt=None):
    """Hash a password with a salt."""
    if salt is None:
        salt = hashlib.sha256(os.urandom(60)).hexdigest().encode('ascii')
    pwdhash = hashlib.pbkdf2_hmac('sha512', password.encode('utf-8'), 
                                salt, 100000)
    pwdhash = binascii.hexlify(pwdhash)
    return (salt.decode('ascii'), pwdhash.decode('ascii'))

def create_user(username, password):
    """Create a new user."""
    conn = get_connection()
    cursor = conn.cursor()
    salt, pwdhash = hash_password(password)
    try:
        cursor.execute('INSERT INTO users (username, password, salt) VALUES (?, ?, ?)',
                     (username, pwdhash, salt))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def verify_user(username, password):
    """Verify a user's credentials."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT password, salt, id FROM users WHERE username = ?', (username,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        stored_password, salt, user_id = result
        _, pwdhash = hash_password(password, salt.encode('ascii'))
        if pwdhash == stored_password:
            return user_id
    return None

def add_expense(date, amount, category, description="", user_id=None):
    """Add a new expense to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO expenses (date, amount, category, description, user_id)
        VALUES (?, ?, ?, ?, ?)
    ''', (date, amount, category, description, user_id))
    
    conn.commit()
    conn.close()
    return True

def get_all_expenses(user_id=None):
    """Retrieve all expenses for a user as a pandas DataFrame."""
    conn = get_connection()
    if user_id is not None:
        query = "SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC"
        df = pd.read_sql_query(query, conn, params=(user_id,))
    else:
        query = "SELECT * FROM expenses ORDER BY date DESC"
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def get_expenses_by_date_range(start_date, end_date, user_id=None):
    """Retrieve expenses within a specific date range for a user."""
    conn = get_connection()
    if user_id is not None:
        query = "SELECT * FROM expenses WHERE date >= ? AND date <= ? AND user_id = ? ORDER BY date DESC"
        df = pd.read_sql_query(query, conn, params=(start_date, end_date, user_id))
    else:
        query = "SELECT * FROM expenses WHERE date >= ? AND date <= ? ORDER BY date DESC"
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
    conn.close()
    return df

def delete_expense(expense_id):
    """Delete an expense by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    return True

# Initialize database on import
init_db()
