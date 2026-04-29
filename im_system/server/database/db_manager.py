import sqlite3
import hashlib
import os
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self._ensure_db_dir()
        self.conn = None
        self.connect()
        self.init_tables()
    
    def _ensure_db_dir(self):
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
    
    def connect(self):
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
    
    def close(self):
        if self.conn:
            self.conn.close()
    
    def init_tables(self):
        cursor = self.conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(64) NOT NULL,
                nickname VARCHAR(50),
                avatar VARCHAR(255),
                status INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS friends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                friend_id INTEGER NOT NULL,
                status INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (friend_id) REFERENCES users(id),
                UNIQUE(user_id, friend_id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                type INTEGER DEFAULT 1,
                status INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sender_id) REFERENCES users(id),
                FOREIGN KEY (receiver_id) REFERENCES users(id)
            )
        ''')
        
        self.conn.commit()
    
    @staticmethod
    def hash_password(password):
        return hashlib.sha256(password.encode('utf-8')).hexdigest()
    
    def create_user(self, username, password, nickname=None):
        try:
            cursor = self.conn.cursor()
            hashed_pwd = self.hash_password(password)
            cursor.execute(
                'INSERT INTO users (username, password, nickname) VALUES (?, ?, ?)',
                (username, hashed_pwd, nickname or username)
            )
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None
    
    def get_user_by_username(self, username):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_user_by_id(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def verify_user(self, username, password):
        user = self.get_user_by_username(username)
        if user and user['password'] == self.hash_password(password):
            return user
        return None
    
    def update_user_status(self, user_id, status):
        cursor = self.conn.cursor()
        cursor.execute(
            'UPDATE users SET status = ?, updated_at = ? WHERE id = ?',
            (status, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), user_id)
        )
        self.conn.commit()
    
    def add_friend(self, user_id, friend_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                'INSERT INTO friends (user_id, friend_id, status) VALUES (?, ?, 1)',
                (user_id, friend_id)
            )
            cursor.execute(
                'INSERT INTO friends (user_id, friend_id, status) VALUES (?, ?, 1)',
                (friend_id, user_id)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def add_friend_request(self, user_id, friend_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                'INSERT INTO friends (user_id, friend_id, status) VALUES (?, ?, 0)',
                (user_id, friend_id)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def accept_friend(self, user_id, friend_id):
        cursor = self.conn.cursor()
        cursor.execute(
            'UPDATE friends SET status = 1 WHERE user_id = ? AND friend_id = ?',
            (friend_id, user_id)
        )
        if cursor.rowcount > 0:
            cursor.execute(
                'INSERT OR IGNORE INTO friends (user_id, friend_id, status) VALUES (?, ?, 1)',
                (user_id, friend_id)
            )
            self.conn.commit()
            return True
        return False
    
    def delete_friend(self, user_id, friend_id):
        cursor = self.conn.cursor()
        cursor.execute(
            'DELETE FROM friends WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)',
            (user_id, friend_id, friend_id, user_id)
        )
        self.conn.commit()
        return cursor.rowcount > 0
    
    def get_friends(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT u.id, u.username, u.nickname, u.status 
            FROM friends f 
            JOIN users u ON f.friend_id = u.id 
            WHERE f.user_id = ? AND f.status = 1
        ''', (user_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    def get_pending_friend_requests(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT u.id, u.username, u.nickname 
            FROM friends f 
            JOIN users u ON f.user_id = u.id 
            WHERE f.friend_id = ? AND f.status = 0
        ''', (user_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    def is_friend(self, user_id, friend_id):
        cursor = self.conn.cursor()
        cursor.execute(
            'SELECT id FROM friends WHERE user_id = ? AND friend_id = ? AND status = 1',
            (user_id, friend_id)
        )
        return cursor.fetchone() is not None
    
    def save_message(self, sender_id, receiver_id, content, msg_type=1):
        cursor = self.conn.cursor()
        cursor.execute(
            'INSERT INTO messages (sender_id, receiver_id, content, type) VALUES (?, ?, ?, ?)',
            (sender_id, receiver_id, content, msg_type)
        )
        self.conn.commit()
        return cursor.lastrowid
    
    def get_messages(self, user_id, friend_id, limit=50):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM messages 
            WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
            ORDER BY created_at DESC LIMIT ?
        ''', (user_id, friend_id, friend_id, user_id, limit))
        messages = [dict(row) for row in cursor.fetchall()]
        messages.reverse()
        return messages
