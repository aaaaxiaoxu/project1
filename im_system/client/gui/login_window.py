import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.client import IMClient
from config import SERVER_HOST, SERVER_PORT

class LoginWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('即时通讯系统 - 登录')
        self.root.geometry('400x350')
        self.root.resizable(False, False)
        
        self.client = None
        self.login_success = False
        
        self._create_widgets()
        self._center_window()
    
    def _center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_widgets(self):
        title_frame = tk.Frame(self.root, pady=20)
        title_frame.pack()
        
        tk.Label(title_frame, text='即时通讯系统', font=('微软雅黑', 20, 'bold')).pack()
        tk.Label(title_frame, text='Lightweight IM System', font=('Arial', 10)).pack()
        
        input_frame = tk.Frame(self.root, pady=10)
        input_frame.pack()
        
        tk.Label(input_frame, text='用户名:', font=('微软雅黑', 10)).grid(row=0, column=0, padx=10, pady=10, sticky='e')
        self.username_entry = tk.Entry(input_frame, width=25, font=('微软雅黑', 10))
        self.username_entry.grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(input_frame, text='密码:', font=('微软雅黑', 10)).grid(row=1, column=0, padx=10, pady=10, sticky='e')
        self.password_entry = tk.Entry(input_frame, width=25, show='*', font=('微软雅黑', 10))
        self.password_entry.grid(row=1, column=1, padx=10, pady=10)
        
        btn_frame = tk.Frame(self.root, pady=20)
        btn_frame.pack()
        
        login_btn = tk.Button(btn_frame, text='登录', width=12, font=('微软雅黑', 10),
                              command=self._on_login, bg='#4CAF50', fg='white')
        login_btn.grid(row=0, column=0, padx=10)
        
        register_btn = tk.Button(btn_frame, text='注册', width=12, font=('微软雅黑', 10),
                                 command=self._on_register, bg='#2196F3', fg='white')
        register_btn.grid(row=0, column=1, padx=10)
        
        self.status_label = tk.Label(self.root, text='', font=('微软雅黑', 9), fg='gray')
        self.status_label.pack()
        
        self.username_entry.bind('<Return>', lambda e: self.password_entry.focus())
        self.password_entry.bind('<Return>', lambda e: self._on_login())
    
    def _connect_server(self):
        if self.client is None:
            self.client = IMClient(SERVER_HOST, SERVER_PORT)
        
        if not self.client.connected:
            if not self.client.connect():
                messagebox.showerror('错误', '无法连接到服务器')
                return False
        
        return True
    
    def _on_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showwarning('提示', '请输入用户名和密码')
            return
        
        if not self._connect_server():
            return
        
        self.status_label.config(text='正在登录...')
        self.root.update()
        
        success, data = self.client.login(username, password)
        
        if success:
            self.login_success = True
            self.root.destroy()
        else:
            error_msg = data.get('error_msg', '登录失败')
            messagebox.showerror('登录失败', error_msg)
            self.status_label.config(text='')
    
    def _on_register(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showwarning('提示', '请输入用户名和密码')
            return
        
        if len(username) < 3:
            messagebox.showwarning('提示', '用户名至少3个字符')
            return
        
        if len(password) < 6:
            messagebox.showwarning('提示', '密码至少6个字符')
            return
        
        if not self._connect_server():
            return
        
        self.status_label.config(text='正在注册...')
        self.root.update()
        
        success, data = self.client.register(username, password, username)
        
        if success:
            messagebox.showinfo('注册成功', f'用户 {username} 注册成功！\n请登录')
            self.status_label.config(text='注册成功，请登录')
        else:
            error_msg = data.get('error_msg', '注册失败')
            messagebox.showerror('注册失败', error_msg)
            self.status_label.config(text='')
    
    def show(self):
        self.root.mainloop()
        return self.client if self.login_success else None
