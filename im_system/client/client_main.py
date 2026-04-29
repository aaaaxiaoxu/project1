import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.login_window import LoginWindow
from gui.main_window import MainWindow

def main():
    print('=' * 50)
    print('     轻量级即时通讯系统 - 客户端')
    print('=' * 50)
    
    login_window = LoginWindow()
    client = login_window.show()
    
    if client and client.login_success:
        main_window = MainWindow(client)
        main_window.show()

if __name__ == '__main__':
    main()
