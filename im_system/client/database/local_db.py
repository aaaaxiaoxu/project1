import sqlite3
import os
from datetime import datetime

class LocalDB:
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
            CREATE TABLE IF NOT EXISTS local_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                msg_id INTEGER,
                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                type INTEGER DEFAULT 1,
                status INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS local_friends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                friend_id INTEGER NOT NULL UNIQUE,
                username VARCHAR(50),
                nickname VARCHAR(50),
                status INTEGER DEFAULT 0,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def save_message(self, msg_id, sender_id, receiver_id, content, msg_type=1):
        cursor = self.conn.cursor()
        cursor.execute(
            'INSERT INTO local_messages (msg_id, sender_id, receiver_id, content, type) VALUES (?, ?, ?, ?, ?)',
            (msg_id, sender_id, receiver_id, content, msg_type)
        )
        self.conn.commit()
        return cursor.lastrowid
    
    def get_messages(self, user_id, friend_id, limit=100):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM local_messages 
            WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
            ORDER BY created_at DESC LIMIT ?
        ''', (user_id, friend_id, friend_id, user_id, limit))
        messages = [dict(row) for row in cursor.fetchall()]
        messages.reverse()
        return messages
    
    def update_friend(self, friend_id, username, nickname, status):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO local_friends (friend_id, username, nickname, status, updated_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (friend_id, username, nickname, status, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        self.conn.commit()
    
    def get_friends(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM local_friends')
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_friend(self, friend_id):
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM local_friends WHERE friend_id = ?', (friend_id,))
        self.conn.commit()
    
    def clear_friends(self):
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM local_friends')
        self.conn.commit()
