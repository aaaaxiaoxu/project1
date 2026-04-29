import socket
import threading
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import *
from utils.protocol import create_message, parse_message
from utils.logger import Logger
from database.local_db import LocalDB

class IMClient:
    def __init__(self, host=SERVER_HOST, port=SERVER_PORT):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
        self.user_id = None
        self.username = None
        self.nickname = None
        self.friends = []
        
        self.local_db = LocalDB(DATABASE_PATH)
        self.logger = Logger('IMClient', LOG_PATH)
        
        self.receiver_thread = None
        self.running = False
        
        self.message_callback = None
        self.status_callback = None
        self.friend_callback = None
    
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            self.running = True
            
            self.receiver_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receiver_thread.start()
            
            heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
            heartbeat_thread.start()
            
            self.logger.info(f'连接服务器成功: {self.host}:{self.port}')
            return True
            
        except Exception as e:
            self.logger.error(f'连接服务器失败: {e}')
            self.connected = False
            return False
    
    def disconnect(self):
        self.running = False
        self.connected = False
        
        if self.socket:
            try:
                self.logout()
                self.socket.close()
            except:
                pass
        
        self.logger.info('已断开连接')
    
    def _receive_loop(self):
        buffer = ''
        
        while self.running and self.connected:
            try:
                self.socket.settimeout(1.0)
                try:
                    data = self.socket.recv(BUFFER_SIZE)
                except socket.timeout:
                    continue
                
                if not data:
                    self.logger.warning('服务器断开连接')
                    self.connected = False
                    break
                
                buffer += data.decode('utf-8')
                
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line.strip():
                        self._handle_message(line.strip())
                        
            except ConnectionResetError:
                self.logger.warning('连接被重置')
                self.connected = False
                break
            except Exception as e:
                if self.running:
                    self.logger.error(f'接收消息时出错: {e}')
    
    def _handle_message(self, msg_str):
        msg_type, data, _ = parse_message(msg_str)
        
        if msg_type is None:
            return
        
        if msg_type == MESSAGE_TYPES['RECEIVE_MESSAGE']:
            self.local_db.save_message(
                data.get('msg_id'),
                data.get('from_id'),
                data.get('to_id'),
                data.get('content'),
                data.get('type', 1)
            )
            if self.message_callback:
                self.message_callback(data)
        
        elif msg_type == MESSAGE_TYPES['STATUS_UPDATE']:
            if self.status_callback:
                self.status_callback(data)
        
        elif msg_type == MESSAGE_TYPES['FRIEND_REQUEST']:
            if self.friend_callback:
                self.friend_callback('request', data)
        
        elif msg_type == MESSAGE_TYPES['FRIEND_ACCEPTED']:
            self.friend_callback('accepted', data)
        
        elif msg_type == MESSAGE_TYPES['FRIEND_LIST']:
            self.friends = data.get('friends', [])
            self.local_db.clear_friends()
            for friend in self.friends:
                self.local_db.update_friend(
                    friend['id'],
                    friend['username'],
                    friend['nickname'],
                    friend['status']
                )
    
    def _heartbeat_loop(self):
        while self.running and self.connected:
            time.sleep(30)
            if self.connected:
                self._send(MESSAGE_TYPES['HEARTBEAT'], {})
    
    def _send(self, msg_type, data):
        if not self.connected:
            return None
        
        try:
            msg = create_message(msg_type, data) + '\n'
            self.socket.sendall(msg.encode('utf-8'))
            
            if msg_type not in [MESSAGE_TYPES['HEARTBEAT'], MESSAGE_TYPES['SEND_MESSAGE']]:
                return self._wait_response(msg_type)
            
            return True
            
        except Exception as e:
            self.logger.error(f'发送消息失败: {e}')
            self.connected = False
            return None
    
    def _wait_response(self, expected_type, timeout=10):
        return True
    
    def register(self, username, password, nickname=None):
        data = {
            'username': username,
            'password': password,
            'nickname': nickname or username
        }
        
        try:
            msg = create_message(MESSAGE_TYPES['REGISTER'], data) + '\n'
            self.socket.sendall(msg.encode('utf-8'))
            
            response = self.socket.recv(BUFFER_SIZE).decode('utf-8').strip()
            msg_type, resp_data, _ = parse_message(response)
            
            if msg_type == MESSAGE_TYPES['REGISTER_SUCCESS']:
                self.logger.info(f'注册成功: {username}')
                return True, resp_data
            else:
                return False, resp_data
                
        except Exception as e:
            self.logger.error(f'注册失败: {e}')
            return False, {'error_msg': str(e)}
    
    def login(self, username, password):
        data = {
            'username': username,
            'password': password
        }
        
        try:
            msg = create_message(MESSAGE_TYPES['LOGIN'], data) + '\n'
            self.socket.sendall(msg.encode('utf-8'))
            
            response = self.socket.recv(BUFFER_SIZE).decode('utf-8').strip()
            msg_type, resp_data, _ = parse_message(response)
            
            if msg_type == MESSAGE_TYPES['LOGIN_SUCCESS']:
                self.user_id = resp_data.get('user_id')
                self.username = resp_data.get('username')
                self.nickname = resp_data.get('nickname')
                self.friends = resp_data.get('friends', [])
                
                self.local_db.clear_friends()
                for friend in self.friends:
                    self.local_db.update_friend(
                        friend['id'],
                        friend['username'],
                        friend['nickname'],
                        friend['status']
                    )
                
                self.logger.info(f'登录成功: {username}')
                return True, resp_data
            else:
                return False, resp_data
                
        except Exception as e:
            self.logger.error(f'登录失败: {e}')
            return False, {'error_msg': str(e)}
    
    def logout(self):
        if self.user_id:
            data = {'user_id': self.user_id}
            self._send(MESSAGE_TYPES['LOGOUT'], data)
            self.user_id = None
            self.username = None
            self.nickname = None
    
    def send_message(self, to_id, content):
        data = {
            'to_id': to_id,
            'content': content,
            'type': 1
        }
        
        try:
            msg = create_message(MESSAGE_TYPES['SEND_MESSAGE'], data) + '\n'
            self.socket.sendall(msg.encode('utf-8'))
            
            self.local_db.save_message(None, self.user_id, to_id, content, 1)
            
            return True
            
        except Exception as e:
            self.logger.error(f'发送消息失败: {e}')
            return False
    
    def add_friend(self, username):
        data = {'username': username}
        return self._send(MESSAGE_TYPES['ADD_FRIEND'], data)
    
    def accept_friend(self, friend_id):
        data = {'friend_id': friend_id}
        return self._send(MESSAGE_TYPES['ACCEPT_FRIEND'], data)
    
    def delete_friend(self, friend_id):
        data = {'friend_id': friend_id}
        return self._send(MESSAGE_TYPES['DELETE_FRIEND'], data)
    
    def get_friends(self):
        return self._send(MESSAGE_TYPES['GET_FRIENDS'], {})
    
    def get_history(self, friend_id, limit=50):
        data = {'friend_id': friend_id, 'limit': limit}
        return self._send(MESSAGE_TYPES['GET_HISTORY'], data)
    
    def set_message_callback(self, callback):
        self.message_callback = callback
    
    def set_status_callback(self, callback):
        self.status_callback = callback
    
    def set_friend_callback(self, callback):
        self.friend_callback = callback
