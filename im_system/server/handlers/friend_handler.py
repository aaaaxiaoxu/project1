import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MESSAGE_TYPES, ERROR_CODES
from utils.protocol import create_message

class FriendHandler:
    def __init__(self, db, conn_manager, logger):
        self.db = db
        self.conn_manager = conn_manager
        self.logger = logger
    
    def handle_add_friend(self, data, user_id):
        if not user_id:
            return {
                'type': MESSAGE_TYPES['ADD_FRIEND'],
                'data': {'success': False, 'error_msg': ERROR_CODES[1007]}
            }
        
        friend_username = data.get('username')
        if not friend_username:
            return {
                'type': MESSAGE_TYPES['ADD_FRIEND'],
                'data': {'success': False, 'error_msg': '请输入好友用户名'}
            }
        
        friend = self.db.get_user_by_username(friend_username)
        if not friend:
            return {
                'type': MESSAGE_TYPES['ADD_FRIEND'],
                'data': {'success': False, 'error_msg': ERROR_CODES[1003]}
            }
        
        if friend['id'] == user_id:
            return {
                'type': MESSAGE_TYPES['ADD_FRIEND'],
                'data': {'success': False, 'error_msg': '不能添加自己为好友'}
            }
        
        if self.db.is_friend(user_id, friend['id']):
            return {
                'type': MESSAGE_TYPES['ADD_FRIEND'],
                'data': {'success': False, 'error_msg': ERROR_CODES[1004]}
            }
        
        self.db.add_friend_request(user_id, friend['id'])
        
        friend_conn = self.conn_manager.get_connection(friend['id'])
        if friend_conn:
            try:
                user = self.db.get_user_by_id(user_id)
                notify_data = {
                    'from_id': user_id,
                    'from_name': user['nickname'] if user else ''
                }
                friend_conn.sendall(
                    (create_message(MESSAGE_TYPES['FRIEND_REQUEST'], notify_data) + '\n').encode('utf-8')
                )
            except Exception as e:
                self.logger.error(f'发送好友请求通知失败: {e}')
        
        self.logger.info(f'好友请求已发送: {user_id} -> {friend["id"]}')
        
        return {
            'type': MESSAGE_TYPES['ADD_FRIEND'],
            'data': {'success': True, 'friend_id': friend['id']}
        }
    
    def handle_accept_friend(self, data, user_id):
        if not user_id:
            return {
                'type': MESSAGE_TYPES['ACCEPT_FRIEND'],
                'data': {'success': False, 'error_msg': ERROR_CODES[1007]}
            }
        
        friend_id = data.get('friend_id')
        if not friend_id:
            return {
                'type': MESSAGE_TYPES['ACCEPT_FRIEND'],
                'data': {'success': False, 'error_msg': '缺少好友ID'}
            }
        
        if self.db.accept_friend(user_id, friend_id):
            friend = self.db.get_user_by_id(friend_id)
            friend_conn = self.conn_manager.get_connection(friend_id)
            if friend_conn:
                try:
                    user = self.db.get_user_by_id(user_id)
                    notify_data = {
                        'friend_id': user_id,
                        'friend_name': user['nickname'] if user else ''
                    }
                    friend_conn.sendall(
                        (create_message(MESSAGE_TYPES['FRIEND_ACCEPTED'], notify_data) + '\n').encode('utf-8')
                    )
                except Exception as e:
                    self.logger.error(f'发送好友接受通知失败: {e}')
            
            self.logger.info(f'好友请求已接受: {user_id} <-> {friend_id}')
            
            return {
                'type': MESSAGE_TYPES['ACCEPT_FRIEND'],
                'data': {
                    'success': True,
                    'friend': {
                        'id': friend['id'],
                        'username': friend['username'],
                        'nickname': friend['nickname'],
                        'status': friend['status']
                    }
                }
            }
        
        return {
            'type': MESSAGE_TYPES['ACCEPT_FRIEND'],
            'data': {'success': False, 'error_msg': ERROR_CODES[1005]}
        }
    
    def handle_delete_friend(self, data, user_id):
        if not user_id:
            return {
                'type': MESSAGE_TYPES['DELETE_FRIEND'],
                'data': {'success': False, 'error_msg': ERROR_CODES[1007]}
            }
        
        friend_id = data.get('friend_id')
        if not friend_id:
            return {
                'type': MESSAGE_TYPES['DELETE_FRIEND'],
                'data': {'success': False, 'error_msg': '缺少好友ID'}
            }
        
        if self.db.delete_friend(user_id, friend_id):
            self.logger.info(f'好友关系已删除: {user_id} <-> {friend_id}')
            return {
                'type': MESSAGE_TYPES['DELETE_FRIEND'],
                'data': {'success': True}
            }
        
        return {
            'type': MESSAGE_TYPES['DELETE_FRIEND'],
            'data': {'success': False, 'error_msg': '删除失败'}
        }
    
    def handle_get_friends(self, user_id):
        if not user_id:
            return {
                'type': MESSAGE_TYPES['FRIEND_LIST'],
                'data': {'friends': []}
            }
        
        friends = self.db.get_friends(user_id)
        friend_list = [
            {
                'id': f['id'],
                'username': f['username'],
                'nickname': f['nickname'],
                'status': f['status']
            }
            for f in friends
        ]
        
        return {
            'type': MESSAGE_TYPES['FRIEND_LIST'],
            'data': {'friends': friend_list}
        }
