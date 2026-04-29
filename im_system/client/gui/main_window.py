import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MESSAGE_TYPES

class MainWindow:
    def __init__(self, client):
        self.client = client
        
        self.root = tk.Tk()
        self.root.title(f'即时通讯 - {client.nickname}')
        self.root.geometry('900x600')
        self.root.minsize(800, 500)
        
        self.chat_windows = {}
        self.selected_friend = None
        
        self._create_widgets()
        self._setup_callbacks()
        self._center_window()
        
        self.root.protocol('WM_DELETE_WINDOW', self._on_close)
    
    def _center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_widgets(self):
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        left_frame = ttk.Frame(main_paned, width=250)
        main_paned.add(left_frame, weight=1)
        
        user_frame = ttk.Frame(left_frame)
        user_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(user_frame, text=f'当前用户: {self.client.nickname}',
                  font=('微软雅黑', 10, 'bold')).pack(side=tk.LEFT)
        
        ttk.Button(user_frame, text='添加好友', command=self._add_friend).pack(side=tk.RIGHT)
        
        self.friend_tree = ttk.Treeview(left_frame, columns=('id', 'status'), show='headings', height=20)
        self.friend_tree.heading('#0', text='好友列表')
        self.friend_tree.column('#0', width=150)
        self.friend_tree.column('id', width=0, stretch=False)
        self.friend_tree.column('status', width=0, stretch=False)
        self.friend_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.friend_tree.bind('<Double-1>', self._on_friend_double_click)
        self.friend_tree.bind('<Button-3>', self._show_friend_menu)
        
        self._update_friend_list()
        
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=3)
        
        self.chat_display = tk.Text(right_frame, wrap=tk.WORD, state=tk.DISABLED,
                                    font=('微软雅黑', 10), padx=10, pady=10)
        self.chat_display.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(self.chat_display, command=self.chat_display.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_display.config(yscrollcommand=scrollbar.set)
        
        input_frame = ttk.Frame(right_frame)
        input_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.msg_entry = tk.Text(input_frame, height=3, font=('微软雅黑', 10))
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.msg_entry.bind('<Control-Return>', lambda e: self._send_message())
        
        send_btn = ttk.Button(input_frame, text='发送', command=self._send_message, width=10)
        send_btn.pack(side=tk.RIGHT, padx=5)
        
        self.status_bar = ttk.Label(self.root, text='就绪', relief=tk.SUNKEN)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    
    def _setup_callbacks(self):
        self.client.set_message_callback(self._on_message_received)
        self.client.set_status_callback(self._on_status_update)
        self.client.set_friend_callback(self._on_friend_event)
    
    def _update_friend_list(self):
        for item in self.friend_tree.get_children():
            self.friend_tree.delete(item)
        
        for friend in self.client.friends:
            status_text = '🟢' if friend['status'] == 1 else '⚫'
            display_name = f"{status_text} {friend['nickname']}"
            self.friend_tree.insert('', tk.END, text=display_name,
                                   values=(friend['id'], friend['status']))
    
    def _on_friend_double_click(self, event):
        selection = self.friend_tree.selection()
        if selection:
            item = selection[0]
            values = self.friend_tree.item(item, 'values')
            if values:
                friend_id = int(values[0])
                self.selected_friend = friend_id
                
                friend = next((f for f in self.client.friends if f['id'] == friend_id), None)
                if friend:
                    self.root.title(f'即时通讯 - 与 {friend["nickname"]} 聊天')
                    self._load_chat_history(friend_id)
    
    def _show_friend_menu(self, event):
        item = self.friend_tree.identify_row(event.y)
        if item:
            self.friend_tree.selection_set(item)
            
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label='发送消息', command=lambda: self._on_friend_double_click(None))
            menu.add_command(label='删除好友', command=self._delete_friend)
            menu.post(event.x_root, event.y_root)
    
    def _load_chat_history(self, friend_id):
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete(1.0, tk.END)
        
        messages = self.client.local_db.get_messages(self.client.user_id, friend_id)
        
        for msg in messages:
            sender_name = '我' if msg['sender_id'] == self.client.user_id else '对方'
            self._display_message(sender_name, msg['content'], msg['created_at'])
        
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
    
    def _display_message(self, sender, content, time_str=None):
        self.chat_display.config(state=tk.NORMAL)
        
        time_display = time_str if time_str else ''
        header = f'[{time_display}] {sender}:\n'
        
        self.chat_display.insert(tk.END, header, 'header')
        self.chat_display.insert(tk.END, f'{content}\n\n')
        
        self.chat_display.tag_config('header', foreground='gray')
        
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
    
    def _send_message(self):
        if not self.selected_friend:
            messagebox.showwarning('提示', '请先选择一个好友')
            return
        
        content = self.msg_entry.get(1.0, tk.END).strip()
        if not content:
            return
        
        if self.client.send_message(self.selected_friend, content):
            self._display_message('我', content)
            self.msg_entry.delete(1.0, tk.END)
        else:
            messagebox.showerror('错误', '消息发送失败')
    
    def _on_message_received(self, data):
        from_id = data.get('from_id')
        from_name = data.get('from_name', '未知用户')
        content = data.get('content')
        
        if self.selected_friend == from_id:
            self._display_message(from_name, content)
        else:
            self.status_bar.config(text=f'收到来自 {from_name} 的新消息')
    
    def _on_status_update(self, data):
        user_id = data.get('user_id')
        status = data.get('status')
        
        for friend in self.client.friends:
            if friend['id'] == user_id:
                friend['status'] = status
                self.client.local_db.update_friend(
                    friend['id'],
                    friend['username'],
                    friend['nickname'],
                    status
                )
                break
        
        self._update_friend_list()
        
        status_text = '上线' if status == 1 else '下线'
        friend = next((f for f in self.client.friends if f['id'] == user_id), None)
        if friend:
            self.status_bar.config(text=f'{friend["nickname"]} {status_text}')
    
    def _on_friend_event(self, event_type, data):
        if event_type == 'request':
            from_name = data.get('from_name', '未知用户')
            from_id = data.get('from_id')
            
            result = messagebox.askyesno('好友请求', f'{from_name} 请求添加您为好友\n是否接受？')
            if result:
                self.client.accept_friend(from_id)
        
        elif event_type == 'accepted':
            friend_name = data.get('friend_name')
            messagebox.showinfo('好友通知', f'{friend_name} 已接受您的好友请求')
            self.client.get_friends()
            self._update_friend_list()
    
    def _add_friend(self):
        username = simpledialog.askstring('添加好友', '请输入好友用户名:')
        if username:
            self.client.add_friend(username)
            self.status_bar.config(text=f'已发送好友请求给 {username}')
    
    def _delete_friend(self):
        selection = self.friend_tree.selection()
        if selection:
            item = selection[0]
            values = self.friend_tree.item(item, 'values')
            if values:
                friend_id = int(values[0])
                friend = next((f for f in self.client.friends if f['id'] == friend_id), None)
                
                if friend:
                    result = messagebox.askyesno('确认', f'确定要删除好友 {friend["nickname"]} 吗？')
                    if result:
                        self.client.delete_friend(friend_id)
                        self.client.friends = [f for f in self.client.friends if f['id'] != friend_id]
                        self.client.local_db.delete_friend(friend_id)
                        self._update_friend_list()
    
    def _on_close(self):
        self.client.disconnect()
        self.root.destroy()
    
    def show(self):
        self.root.mainloop()
