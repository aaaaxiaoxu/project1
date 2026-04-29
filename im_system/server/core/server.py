import socket
import threading
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import *
from utils.protocol import create_message, parse_message
from utils.logger import Logger
from database.db_manager import DatabaseManager
from handlers.auth_handler import AuthHandler
from handlers.message_handler import MessageHandler
from handlers.friend_handler import FriendHandler
from handlers.status_handler import StatusHandler
from .connection import ConnectionManager

class IMServer:
    def __init__(self, host=SERVER_HOST, port=SERVER_PORT):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.db = DatabaseManager(DATABASE_PATH)
        self.conn_manager = ConnectionManager()
        self.logger = Logger('IMServer', LOG_PATH)
        
        self.auth_handler = AuthHandler(self.db, self.conn_manager, self.logger)
        self.message_handler = MessageHandler(self.db, self.conn_manager, self.logger)
        self.friend_handler = FriendHandler(self.db, self.conn_manager, self.logger)
        self.status_handler = StatusHandler(self.db, self.conn_manager, self.logger)
    
    def start(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.listen(MAX_CONNECTIONS)
            self.running = True
            
            self.logger.info(f'服务器启动成功，监听 {self.host}:{self.port}')
            
            heartbeat_thread = threading.Thread(target=self._heartbeat_check, daemon=True)
            heartbeat_thread.start()
            
            self._accept_loop()
            
        except Exception as e:
            self.logger.error(f'服务器启动失败: {e}')
            self.stop()
    
    def stop(self):
        self.running = False
        if self.socket:
            self.socket.close()
        self.db.close()
        self.logger.info('服务器已停止')
    
    def _accept_loop(self):
        while self.running:
            try:
                self.socket.settimeout(1.0)
                try:
                    conn, addr = self.socket.accept()
                except socket.timeout:
                    continue
                
                self.logger.info(f'新连接来自: {addr}')
                
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(conn, addr),
                    daemon=True
                )
                client_thread.start()
                
            except Exception as e:
                if self.running:
                    self.logger.error(f'接受连接时出错: {e}')
    
    def _handle_client(self, conn, addr):
        user_id = None
        buffer = ''
        
        try:
            while self.running:
                try:
                    conn.settimeout(HEARTBEAT_TIMEOUT)
                    data = conn.recv(BUFFER_SIZE)
                    
                    if not data:
                        self.logger.info(f'客户端断开连接: {addr}')
                        break
                    
                    buffer += data.decode('utf-8')
                    
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        if line.strip():
                            msg_type, msg_data, timestamp = parse_message(line.strip())
                            
                            if msg_type is None:
                                continue
                            
                            response = self._process_message(msg_type, msg_data, conn, user_id)
                            
                            if response:
                                if 'user_id' in response.get('data', {}):
                                    user_id = response['data']['user_id']
                                
                                conn.sendall((create_message(response['type'], response['data']) + '\n').encode('utf-8'))
                
                except socket.timeout:
                    self.logger.warning(f'客户端超时断开: {addr}')
                    break
                except ConnectionResetError:
                    self.logger.info(f'客户端强制断开: {addr}')
                    break
                    
        except Exception as e:
            self.logger.error(f'处理客户端时出错: {e}')
        
        finally:
            if user_id:
                self.conn_manager.remove_connection(user_id)
                self.db.update_user_status(user_id, 0)
                self.status_handler.broadcast_status(user_id, 0)
                self.logger.info(f'用户 {user_id} 下线')
            
            try:
                conn.close()
            except:
                pass
    
    def _process_message(self, msg_type, data, conn, user_id):
        if msg_type == MESSAGE_TYPES['REGISTER']:
            return self.auth_handler.handle_register(data, conn)
        
        elif msg_type == MESSAGE_TYPES['LOGIN']:
            result = self.auth_handler.handle_login(data, conn)
            if result['type'] == MESSAGE_TYPES['LOGIN_SUCCESS']:
                self.status_handler.broadcast_status(result['data']['user_id'], 1)
            return result
        
        elif msg_type == MESSAGE_TYPES['LOGOUT']:
            if user_id:
                self.conn_manager.remove_connection(user_id)
                self.db.update_user_status(user_id, 0)
                self.status_handler.broadcast_status(user_id, 0)
            return {'type': MESSAGE_TYPES['LOGOUT'], 'data': {}}
        
        elif msg_type == MESSAGE_TYPES['SEND_MESSAGE']:
            return self.message_handler.handle_send_message(data, user_id)
        
        elif msg_type == MESSAGE_TYPES['ADD_FRIEND']:
            return self.friend_handler.handle_add_friend(data, user_id)
        
        elif msg_type == MESSAGE_TYPES['ACCEPT_FRIEND']:
            return self.friend_handler.handle_accept_friend(data, user_id)
        
        elif msg_type == MESSAGE_TYPES['DELETE_FRIEND']:
            return self.friend_handler.handle_delete_friend(data, user_id)
        
        elif msg_type == MESSAGE_TYPES['GET_FRIENDS']:
            return self.friend_handler.handle_get_friends(user_id)
        
        elif msg_type == MESSAGE_TYPES['GET_HISTORY']:
            return self.message_handler.handle_get_history(data, user_id)
        
        elif msg_type == MESSAGE_TYPES['HEARTBEAT']:
            if user_id:
                self.conn_manager.update_heartbeat(user_id)
            return {'type': MESSAGE_TYPES['HEARTBEAT_ACK'], 'data': {}}
        
        return None
    
    def _heartbeat_check(self):
        while self.running:
            time.sleep(HEARTBEAT_INTERVAL)
            timeout_users = self.conn_manager.check_timeout(HEARTBEAT_TIMEOUT)
            
            for user_id in timeout_users:
                self.logger.warning(f'用户 {user_id} 心跳超时')
                self.conn_manager.remove_connection(user_id)
                self.db.update_user_status(user_id, 0)
                self.status_handler.broadcast_status(user_id, 0)
