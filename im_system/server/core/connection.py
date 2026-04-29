import threading
import time

class ConnectionManager:
    def __init__(self):
        self._connections = {}
        self._lock = threading.Lock()
        self._last_heartbeat = {}
    
    def add_connection(self, user_id, conn, addr):
        with self._lock:
            self._connections[user_id] = {
                'conn': conn,
                'addr': addr,
                'connected_at': time.time()
            }
            self._last_heartbeat[user_id] = time.time()
    
    def remove_connection(self, user_id):
        with self._lock:
            if user_id in self._connections:
                del self._connections[user_id]
            if user_id in self._last_heartbeat:
                del self._last_heartbeat[user_id]
    
    def get_connection(self, user_id):
        with self._lock:
            conn_info = self._connections.get(user_id)
            return conn_info['conn'] if conn_info else None
    
    def get_all_connections(self):
        with self._lock:
            return {uid: info['conn'] for uid, info in self._connections.items()}
    
    def get_online_users(self):
        with self._lock:
            return list(self._connections.keys())
    
    def is_online(self, user_id):
        with self._lock:
            return user_id in self._connections
    
    def update_heartbeat(self, user_id):
        with self._lock:
            if user_id in self._last_heartbeat:
                self._last_heartbeat[user_id] = time.time()
    
    def check_timeout(self, timeout_seconds):
        current_time = time.time()
        timeout_users = []
        with self._lock:
            for user_id, last_time in self._last_heartbeat.items():
                if current_time - last_time > timeout_seconds:
                    timeout_users.append(user_id)
        return timeout_users
    
    def get_connection_count(self):
        with self._lock:
            return len(self._connections)
