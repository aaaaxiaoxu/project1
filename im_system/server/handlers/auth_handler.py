import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MESSAGE_TYPES, ERROR_CODES
from utils.protocol import create_message

class AuthHandler:
    def __init__(self, db, conn_manager, logger):
        self.db = db
        self.conn_manager = conn_manager
        self.logger = logger
    
    def handle_register(self, data, conn):
        username = data.get('username')
        password = data.get('password')
        nickname = data.get('nickname')
        
        if not username or not password:
            return {
                'type': MESSAGE_TYPES['REGISTER_FAIL'],
                'data': {'error_code': 1008, 'error_msg': '用户名和密码不能为空'}
            }
        
        existing_user = self.db.get_user_by_username(username)
        if existing_user:
            return {
                'type': MESSAGE_TYPES['REGISTER_FAIL'],
                'data': {'error_code': 1001, 'error_msg': ERROR_CODES[1001]}
            }
        
        user_id = self.db.create_user(username, password, nickname)
        if user_id:
            self.logger.info(f'新用户注册成功: {username} (ID: {user_id})')
            return {
                'type': MESSAGE_TYPES['REGISTER_SUCCESS'],
                'data': {'user_id': user_id, 'username': username}
            }
        else:
            return {
                'type': MESSAGE_TYPES['REGISTER_FAIL'],
                'data': {'error_code': 1008, 'error_msg': ERROR_CODES[1008]}
            }
    
    def handle_login(self, data, conn):
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return {
                'type': MESSAGE_TYPES['LOGIN_FAIL'],
                'data': {'error_code': 1008, 'error_msg': '用户名和密码不能为空'}
            }
        
        user = self.db.verify_user(username, password)
        if not user:
            return {
                'type': MESSAGE_TYPES['LOGIN_FAIL'],
                'data': {'error_code': 1002, 'error_msg': ERROR_CODES[1002]}
            }
        
        if self.conn_manager.is_online(user['id']):
            old_conn = self.conn_manager.get_connection(user['id'])
            if old_conn:
                try:
                    old_conn.close()
                except:
                    pass
            self.conn_manager.remove_connection(user['id'])
        
        self.db.update_user_status(user['id'], 1)
        self.conn_manager.add_connection(user['id'], conn, conn.getpeername())
        
        friends = self.db.get_friends(user['id'])
        friend_list = [
            {
                'id': f['id'],
                'username': f['username'],
                'nickname': f['nickname'],
                'status': f['status']
            }
            for f in friends
        ]
        
        self.logger.info(f'用户登录成功: {username} (ID: {user["id"]})')
        
        return {
            'type': MESSAGE_TYPES['LOGIN_SUCCESS'],
            'data': {
                'user_id': user['id'],
                'username': user['username'],
                'nickname': user['nickname'],
                'friends': friend_list
            }
        }
