const API_BASE = '';

function showMessage(element, message, type) {
    const existing = element.querySelector('.error-message, .success-message');
    if (existing) existing.remove();
    
    const div = document.createElement('div');
    div.className = type === 'error' ? 'error-message' : 'success-message';
    div.textContent = message;
    element.appendChild(div);
    
    setTimeout(() => div.remove(), 3000);
}

function updateConnectionStatus(connected) {
    const dot = document.getElementById('status-dot');
    const text = document.getElementById('status-text');
    
    if (connected) {
        dot.className = 'status-dot online';
        text.textContent = '已连接';
    } else {
        dot.className = 'status-dot offline';
        text.textContent = '未连接';
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            tabBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            const tab = this.dataset.tab;
            if (tab === 'login') {
                loginForm.classList.add('active');
                registerForm.classList.remove('active');
            } else {
                loginForm.classList.remove('active');
                registerForm.classList.add('active');
            }
        });
    });
    
    loginForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const username = document.getElementById('login-username').value.trim();
        const password = document.getElementById('login-password').value;
        
        if (!username || !password) {
            showMessage(loginForm, '请输入用户名和密码', 'error');
            return;
        }
        
        try {
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            
            const data = await response.json();
            
            if (data.success) {
                showMessage(loginForm, '登录成功，正在跳转...', 'success');
                updateConnectionStatus(true);
                setTimeout(() => {
                    window.location.href = '/chat';
                }, 1000);
            } else {
                showMessage(loginForm, data.error || '登录失败', 'error');
            }
        } catch (error) {
            showMessage(loginForm, '网络错误，请检查服务器是否启动', 'error');
            updateConnectionStatus(false);
        }
    });
    
    registerForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const username = document.getElementById('reg-username').value.trim();
        const nickname = document.getElementById('reg-nickname').value.trim() || username;
        const password = document.getElementById('reg-password').value;
        const confirm = document.getElementById('reg-confirm').value;
        
        if (username.length < 3) {
            showMessage(registerForm, '用户名至少3个字符', 'error');
            return;
        }
        
        if (password.length < 6) {
            showMessage(registerForm, '密码至少6个字符', 'error');
            return;
        }
        
        if (password !== confirm) {
            showMessage(registerForm, '两次密码输入不一致', 'error');
            return;
        }
        
        try {
            const response = await fetch('/api/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password, nickname })
            });
            
            const data = await response.json();
            
            if (data.success) {
                showMessage(registerForm, '注册成功！请登录', 'success');
                document.getElementById('reg-username').value = '';
                document.getElementById('reg-nickname').value = '';
                document.getElementById('reg-password').value = '';
                document.getElementById('reg-confirm').value = '';
                
                setTimeout(() => {
                    document.querySelector('[data-tab="login"]').click();
                }, 1500);
            } else {
                showMessage(registerForm, data.error || '注册失败', 'error');
            }
        } catch (error) {
            showMessage(registerForm, '网络错误，请检查服务器是否启动', 'error');
        }
    });
    
    fetch('/api/status')
        .then(res => res.json())
        .then(data => {
            updateConnectionStatus(data.connected);
        })
        .catch(() => {
            updateConnectionStatus(false);
        });
});
