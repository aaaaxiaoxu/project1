from flask import Flask, render_template, request, jsonify, session
from flask_sock import Sock
import socket
import json
import threading
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.config import MESSAGE_TYPES, SERVER_HOST, SERVER_PORT, BUFFER_SIZE
from server.database.db_manager import DatabaseManager

app = Flask(__name__)
app.secret_key = 'im_system_secret_key_2024'
sock = Sock(app)

db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'server', 'data', 'im_server.db')
db = DatabaseManager(db_path)

ws_clients = {}

def get_real_online_status(user_id):
    if user_id in ws_clients:
        return 1
    user = db.get_user_by_id(user_id)
    return user['status'] if user else 0

def create_message(msg_type, data=None):
    return json.dumps({
        'type': msg_type,
        'data': data or {},
        'timestamp': int(__import__('time').time() * 1000)
    }, ensure_ascii=False)

@app.route('/')
def index():
    if 'user_id' in session:
        return render_template('chat.html')
    return render_template('login.html')

@app.route('/chat')
def chat():
    if 'user_id' not in session:
        return render_template('login.html')
    return render_template('chat.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    nickname = data.get('nickname', '').strip() or username
    
    if len(username) < 3:
        return jsonify({'success': False, 'error': '用户名至少3个字符'})
    
    if len(password) < 6:
        return jsonify({'success': False, 'error': '密码至少6个字符'})
    
    existing = db.get_user_by_username(username)
    if existing:
        return jsonify({'success': False, 'error': '用户名已存在'})
    
    user_id = db.create_user(username, password, nickname)
    if user_id:
        return jsonify({'success': True, 'user_id': user_id})
    
    return jsonify({'success': False, 'error': '注册失败'})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    user = db.verify_user(username, password)
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['nickname'] = user['nickname']
        
        db.update_user_status(user['id'], 1)
        
        return jsonify({
            'success': True,
            'user_id': user['id'],
            'username': user['username'],
            'nickname': user['nickname']
        })
    
    return jsonify({'success': False, 'error': '用户名或密码错误'})

@app.route('/api/logout', methods=['POST'])
def logout():
    user_id = session.get('user_id')
    if user_id:
        db.update_user_status(user_id, 0)
        
        if user_id in ws_clients:
            del ws_clients[user_id]
    
    session.clear()
    return jsonify({'success': True})

@app.route('/api/user/info')
def user_info():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'})
    
    return jsonify({
        'user_id': session.get('user_id'),
        'username': session.get('username'),
        'nickname': session.get('nickname')
    })

@app.route('/api/friends')
def get_friends():
    if 'user_id' not in session:
        return jsonify({'friends': []})
    
    user_id = session['user_id']
    friends = db.get_friends(user_id)
    
    for friend in friends:
        friend['status'] = 1 if friend['id'] in ws_clients else 0
    
    return jsonify({'friends': friends})

@app.route('/api/friend/add', methods=['POST'])
def add_friend():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': '未登录'})
    
    data = request.json
    friend_username = data.get('username', '').strip()
    
    if not friend_username:
        return jsonify({'success': False, 'error': '请输入用户名'})
    
    friend = db.get_user_by_username(friend_username)
    if not friend:
        return jsonify({'success': False, 'error': '用户不存在'})
    
    if friend['id'] == session['user_id']:
        return jsonify({'success': False, 'error': '不能添加自己为好友'})
    
    if db.is_friend(session['user_id'], friend['id']):
        return jsonify({'success': False, 'error': '已经是好友'})
    
    db.add_friend_request(session['user_id'], friend['id'])
    
    if friend['id'] in ws_clients:
        ws = ws_clients[friend['id']]
        user = db.get_user_by_id(session['user_id'])
        ws.send(json.dumps({
            'type': 'friend_request',
            'from_id': session['user_id'],
            'from_name': user['nickname'] if user else ''
        }))
    
    return jsonify({'success': True})

@app.route('/api/friend/requests')
def friend_requests():
    if 'user_id' not in session:
        return jsonify({'requests': []})

    requests = db.get_pending_friend_requests(session['user_id'])
    return jsonify({'requests': requests})

@app.route('/api/friend/accept', methods=['POST'])
def accept_friend():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': '未登录'})
    
    data = request.json
    friend_id = data.get('friend_id')
    
    if db.accept_friend(session['user_id'], friend_id):
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': '接受失败'})

@app.route('/api/message/send', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': '未登录'})
    
    data = request.json
    to_id = data.get('to_id')
    content = data.get('content', '').strip()
    
    if not to_id or not content:
        return jsonify({'success': False, 'error': '参数错误'})
    
    msg_id = db.save_message(session['user_id'], to_id, content)
    
    if to_id in ws_clients:
        ws = ws_clients[to_id]
        ws.send(json.dumps({
            'type': 'message',
            'from_id': session['user_id'],
            'from_name': session.get('nickname', ''),
            'content': content,
            'time': __import__('time').time() * 1000
        }))
    
    return jsonify({'success': True, 'msg_id': msg_id})

@app.route('/api/messages/<int:friend_id>')
def get_messages(friend_id):
    if 'user_id' not in session:
        return jsonify({'messages': []})
    
    messages = db.get_messages(session['user_id'], friend_id, 100)
    return jsonify({'messages': messages})

@app.route('/api/status')
def status():
    return jsonify({'connected': True})

@app.route('/api/friends/status')
def friends_status():
    if 'user_id' not in session:
        return jsonify({'friends': []})
    
    user_id = session['user_id']
    friends = db.get_friends(user_id)
    
    result = []
    for friend in friends:
        result.append({
            'id': friend['id'],
            'status': 1 if friend['id'] in ws_clients else 0
        })
    
    return jsonify({'friends': result})

@sock.route('/ws')
def websocket(ws):
    user_id = session.get('user_id')
    if not user_id:
        return
    
    ws_clients[user_id] = ws
    
    db.update_user_status(user_id, 1)
    
    friends = db.get_friends(user_id)
    for friend in friends:
        if friend['id'] in ws_clients:
            try:
                ws_clients[friend['id']].send(json.dumps({
                    'type': 'status',
                    'user_id': user_id,
                    'status': 1
                }))
            except:
                pass
    
    try:
        while True:
            data = ws.receive()
            if data is None:
                break
            
            msg = json.loads(data)
            if msg.get('type') == 'heartbeat':
                ws.send(json.dumps({'type': 'heartbeat_ack'}))
                
    except Exception as e:
        print(f'WebSocket error: {e}')
    finally:
        if user_id in ws_clients:
            del ws_clients[user_id]
        
        db.update_user_status(user_id, 0)
        
        friends = db.get_friends(user_id)
        for friend in friends:
            if friend['id'] in ws_clients:
                try:
                    ws_clients[friend['id']].send(json.dumps({
                        'type': 'status',
                        'user_id': user_id,
                        'status': 0
                    }))
                except:
                    pass

if __name__ == '__main__':
    print('=' * 50)
    print('     即时通讯系统 - Web服务器')
    print('=' * 50)
    print('访问地址: http://127.0.0.1:5000')
    print('=' * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)
