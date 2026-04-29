import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MESSAGE_TYPES, ERROR_CODES
from utils.protocol import create_message

class MessageHandler:
    def __init__(self, db, conn_manager, logger):
        self.db = db
        self.conn_manager = conn_manager
        self.logger = logger
    
    def handle_send_message(self, data, sender_id):
        if not sender_id:
            return {
                'type': MESSAGE_TYPES['MESSAGE_ACK'],
                'data': {'error_code': 1007, 'error_msg': ERROR_CODES[1007]}
            }
        
        receiver_id = data.get('to_id')
        content = data.get('content')
        msg_type = data.get('type', 1)
        
        if not receiver_id or not content:
            return {
                'type': MESSAGE_TYPES['MESSAGE_ACK'],
                'data': {'error_code': 1006, 'error_msg': '接收者和内容不能为空'}
            }
        
        receiver = self.db.get_user_by_id(receiver_id)
        if not receiver:
            return {
                'type': MESSAGE_TYPES['MESSAGE_ACK'],
                'data': {'error_code': 1003, 'error_msg': ERROR_CODES[1003]}
            }
        
        msg_id = self.db.save_message(sender_id, receiver_id, content, msg_type)
        
        sender = self.db.get_user_by_id(sender_id)
        
        receiver_conn = self.conn_manager.get_connection(receiver_id)
        if receiver_conn:
            try:
                msg_data = {
                    'msg_id': msg_id,
                    'from_id': sender_id,
                    'from_name': sender['nickname'] if sender else '',
                    'to_id': receiver_id,
                    'content': content,
                    'type': msg_type
                }
                receiver_conn.sendall(
                    (create_message(MESSAGE_TYPES['RECEIVE_MESSAGE'], msg_data) + '\n').encode('utf-8')
                )
                self.logger.debug(f'消息已转发: {sender_id} -> {receiver_id}')
            except Exception as e:
                self.logger.error(f'转发消息失败: {e}')
        
        self.logger.info(f'消息保存成功: {sender_id} -> {receiver_id}, msg_id: {msg_id}')
        
        return {
            'type': MESSAGE_TYPES['MESSAGE_ACK'],
            'data': {'msg_id': msg_id, 'status': 1}
        }
    
    def handle_get_history(self, data, user_id):
        if not user_id:
            return {
                'type': MESSAGE_TYPES['HISTORY_MESSAGES'],
                'data': {'messages': []}
            }
        
        friend_id = data.get('friend_id')
        limit = data.get('limit', 50)
        
        if not friend_id:
            return {
                'type': MESSAGE_TYPES['HISTORY_MESSAGES'],
                'data': {'messages': []}
            }
        
        messages = self.db.get_messages(user_id, friend_id, limit)
        
        msg_list = [
            {
                'msg_id': m['id'],
                'from_id': m['sender_id'],
                'to_id': m['receiver_id'],
                'content': m['content'],
                'type': m['type'],
                'time': m['created_at']
            }
            for m in messages
        ]
        
        return {
            'type': MESSAGE_TYPES['HISTORY_MESSAGES'],
            'data': {'messages': msg_list}
        }
