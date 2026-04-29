let currentFriend = null;
let ws = null;
let reconnectTimer = null;
let statusRefreshTimer = null;

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast show ' + type;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const isToday = date.toDateString() === now.toDateString();
    
    const hours = date.getHours().toString().padStart(2, '0');
    const minutes = date.getMinutes().toString().padStart(2, '0');
    
    if (isToday) {
        return `${hours}:${minutes}`;
    } else {
        const month = (date.getMonth() + 1).toString().padStart(2, '0');
        const day = date.getDate().toString().padStart(2, '0');
        return `${month}-${day} ${hours}:${minutes}`;
    }
}

function addMessage(msg, isSent = false) {
    const container = document.getElementById('chat-messages');
    
    if (container.querySelector('.empty-chat')) {
        container.innerHTML = '';
    }
    
    const div = document.createElement('div');
    div.className = `message ${isSent ? 'sent' : 'received'}`;
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = msg.content;
    
    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = formatTime(msg.time || new Date());
    
    div.appendChild(bubble);
    div.appendChild(time);
    container.appendChild(div);
    
    container.scrollTop = container.scrollHeight;
}

function loadChatHistory(friendId) {
    fetch(`/api/messages/${friendId}`)
        .then(res => res.json())
        .then(data => {
            const container = document.getElementById('chat-messages');
            container.innerHTML = '';
            
            if (data.messages && data.messages.length > 0) {
                data.messages.forEach(msg => {
                    const isSent = msg.sender_id === parseInt(localStorage.getItem('userId'));
                    addMessage({ content: msg.content, time: msg.created_at }, isSent);
                });
            } else {
                container.innerHTML = `
                    <div class="empty-chat">
                        <div class="empty-icon">💬</div>
                        <p>暂无聊天记录</p>
                    </div>
                `;
            }
        });
}

function renderFriendList(friends) {
    const container = document.getElementById('friend-list');
    
    if (!friends || friends.length === 0) {
        container.innerHTML = '<div class="loading">暂无好友</div>';
        return;
    }
    
    container.innerHTML = '';
    
    friends.forEach(friend => {
        const div = document.createElement('div');
        div.className = 'friend-item';
        div.dataset.id = friend.id;
        
        const initial = (friend.nickname || friend.username).charAt(0).toUpperCase();
        
        div.innerHTML = `
            <div class="friend-avatar">${initial}</div>
            <div class="friend-info">
                <div class="friend-name">${friend.nickname || friend.username}</div>
                <div class="friend-status">${friend.status === 1 ? '在线' : '离线'}</div>
            </div>
            <div class="${friend.status === 1 ? 'online-badge' : 'offline-badge'}"></div>
        `;
        
        div.addEventListener('click', () => selectFriend(friend));
        container.appendChild(div);
    });
}

function selectFriend(friend) {
    currentFriend = friend;
    
    document.querySelectorAll('.friend-item').forEach(item => {
        item.classList.remove('active');
        if (parseInt(item.dataset.id) === friend.id) {
            item.classList.add('active');
        }
    });
    
    document.getElementById('chat-header').innerHTML = `
        <span class="chat-title">${friend.nickname || friend.username}</span>
        <span class="chat-status">${friend.status === 1 ? '🟢 在线' : '⚫ 离线'}</span>
    `;
    
    document.getElementById('message-input').disabled = false;
    document.getElementById('btn-send').disabled = false;
    
    loadChatHistory(friend.id);
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${window.location.host}/ws`);
    
    ws.onopen = function() {
        console.log('WebSocket connected');
        if (reconnectTimer) {
            clearTimeout(reconnectTimer);
            reconnectTimer = null;
        }
        startHeartbeat();
    };
    
    ws.onmessage = function(event) {
        const data = JSON.parse(event.data);
        console.log('WebSocket message:', data);
        
        switch(data.type) {
            case 'message':
                if (currentFriend && data.from_id === currentFriend.id) {
                    addMessage({ content: data.content, time: data.time });
                } else {
                    showToast(`收到来自 ${data.from_name} 的新消息`, 'info');
                }
                break;
            case 'status':
                updateFriendStatus(data.user_id, data.status);
                break;
            case 'friend_request':
                showFriendRequest(data);
                break;
            case 'friend_accepted':
                showToast(`${data.friend_name} 接受了您的好友请求`, 'success');
                loadFriends();
                break;
            case 'heartbeat_ack':
                break;
        }
    };
    
    ws.onclose = function() {
        console.log('WebSocket closed');
        stopHeartbeat();
        if (!reconnectTimer) {
            reconnectTimer = setTimeout(() => {
                connectWebSocket();
            }, 5000);
        }
    };
    
    ws.onerror = function(error) {
        console.error('WebSocket error:', error);
    };
}

let heartbeatTimer = null;

function startHeartbeat() {
    stopHeartbeat();
    heartbeatTimer = setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'heartbeat' }));
        }
    }, 30000);
}

function stopHeartbeat() {
    if (heartbeatTimer) {
        clearInterval(heartbeatTimer);
        heartbeatTimer = null;
    }
}

function updateFriendStatus(userId, status) {
    const items = document.querySelectorAll('.friend-item');
    items.forEach(item => {
        if (parseInt(item.dataset.id) === userId) {
            const badge = item.querySelector('.online-badge, .offline-badge');
            badge.className = status === 1 ? 'online-badge' : 'offline-badge';
            
            const statusText = item.querySelector('.friend-status');
            statusText.textContent = status === 1 ? '在线' : '离线';
            
            if (currentFriend && currentFriend.id === userId) {
                document.getElementById('chat-status').textContent = 
                    status === 1 ? '🟢 在线' : '⚫ 离线';
                currentFriend.status = status;
            }
        }
    });
}

function refreshFriendsStatus() {
    fetch('/api/friends/status')
        .then(res => res.json())
        .then(data => {
            if (data.friends) {
                data.friends.forEach(friend => {
                    updateFriendStatus(friend.id, friend.status);
                });
            }
        })
        .catch(err => console.error('Failed to refresh status:', err));
}

function startStatusRefresh() {
    stopStatusRefresh();
    statusRefreshTimer = setInterval(refreshFriendsStatus, 10000);
}

function stopStatusRefresh() {
    if (statusRefreshTimer) {
        clearInterval(statusRefreshTimer);
        statusRefreshTimer = null;
    }
}

function showFriendRequest(data) {
    renderPendingRequest({
        id: data.from_id,
        nickname: data.from_name,
        username: data.from_name
    });
}

function renderPendingRequest(request) {
    const section = document.getElementById('pending-section');
    const list = document.getElementById('pending-list');
    const requestId = request.id || request.from_id;
    const requestName = request.nickname || request.username || request.from_name;
    
    section.style.display = 'block';

    if (list.querySelector(`[data-id="${requestId}"]`)) {
        return;
    }
    
    const div = document.createElement('div');
    div.className = 'pending-item';
    div.dataset.id = requestId;
    div.innerHTML = `
        <div class="pending-info">${requestName} 请求添加您为好友</div>
        <div class="pending-actions">
            <button class="btn-accept" onclick="acceptFriend(${requestId}, this)">接受</button>
            <button class="btn-reject" onclick="this.closest('.pending-item').remove()">拒绝</button>
        </div>
    `;
    list.appendChild(div);
}

function loadPendingRequests() {
    fetch('/api/friend/requests')
        .then(res => res.json())
        .then(data => {
            const list = document.getElementById('pending-list');
            list.innerHTML = '';

            if (data.requests && data.requests.length > 0) {
                data.requests.forEach(renderPendingRequest);
            } else {
                document.getElementById('pending-section').style.display = 'none';
            }
        });
}

function acceptFriend(friendId, btn) {
    fetch('/api/friend/accept', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ friend_id: friendId })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            btn.closest('.pending-item').remove();
            loadPendingRequests();
            showToast('已添加好友', 'success');
            loadFriends();
        }
    });
}

function loadFriends() {
    fetch('/api/friends')
        .then(res => res.json())
        .then(data => {
            if (data.friends) {
                renderFriendList(data.friends);
            }
        });
}

document.addEventListener('DOMContentLoaded', function() {
    fetch('/api/user/info')
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                window.location.href = '/';
                return;
            }
            
            document.getElementById('current-username').textContent = data.nickname || data.username;
            localStorage.setItem('userId', data.user_id);
            
            loadFriends();
            loadPendingRequests();
            connectWebSocket();
            startStatusRefresh();
        });
    
    document.getElementById('btn-logout').addEventListener('click', function() {
        fetch('/api/logout', { method: 'POST' })
            .then(() => {
                stopHeartbeat();
                stopStatusRefresh();
                if (ws) ws.close();
                window.location.href = '/';
            });
    });
    
    document.getElementById('btn-add-friend').addEventListener('click', function() {
        document.getElementById('add-friend-modal').classList.add('show');
    });
    
    document.getElementById('modal-close').addEventListener('click', function() {
        document.getElementById('add-friend-modal').classList.remove('show');
    });
    
    document.getElementById('btn-confirm-add').addEventListener('click', function() {
        const username = document.getElementById('friend-username').value.trim();
        if (!username) {
            showToast('请输入用户名', 'error');
            return;
        }
        
        fetch('/api/friend/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username })
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showToast('好友请求已发送', 'success');
                document.getElementById('friend-username').value = '';
                document.getElementById('add-friend-modal').classList.remove('show');
            } else {
                showToast(data.error || '添加失败', 'error');
            }
        });
    });
    
    document.getElementById('btn-send').addEventListener('click', sendMessage);
    
    document.getElementById('message-input').addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 'Enter') {
            sendMessage();
        }
    });
    
    function sendMessage() {
        const input = document.getElementById('message-input');
        const content = input.value.trim();
        
        if (!content || !currentFriend) return;
        
        fetch('/api/message/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                to_id: currentFriend.id,
                content: content
            })
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                addMessage({ content: content }, true);
                input.value = '';
            } else {
                showToast('发送失败', 'error');
            }
        });
    }
    
    document.getElementById('add-friend-modal').addEventListener('click', function(e) {
        if (e.target === this) {
            this.classList.remove('show');
        }
    });
});

window.addEventListener('beforeunload', function() {
    stopHeartbeat();
    stopStatusRefresh();
});
