import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MESSAGE_TYPES
from utils.protocol import create_message

class StatusHandler:
    def __init__(self, db, conn_manager, logger):
        self.db = db
        self.conn_manager = conn_manager
        self.logger = logger
    
    def broadcast_status(self, user_id, status):
        friends = self.db.get_friends(user_id)
        
        for friend in friends:
            friend_conn = self.conn_manager.get_connection(friend['id'])
            if friend_conn:
                try:
                    status_data = {
                        'user_id': user_id,
                        'status': status
                    }
                    friend_conn.sendall(
                        (create_message(MESSAGE_TYPES['STATUS_UPDATE'], status_data) + '\n').encode('utf-8')
                    )
                except Exception as e:
                    self.logger.error(f'广播状态更新失败: {e}')
        
        status_str = '上线' if status == 1 else '下线'
        self.logger.debug(f'广播用户状态: {user_id} {status_str}')
