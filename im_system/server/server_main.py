import sys
import os
import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.server import IMServer
from config import SERVER_HOST, SERVER_PORT

def signal_handler(sig, frame):
    print('\n正在停止服务器...')
    if hasattr(signal_handler, 'server'):
        signal_handler.server.stop()
    sys.exit(0)

def main():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print('=' * 50)
    print('     轻量级即时通讯系统 - 服务端')
    print('=' * 50)
    print(f'监听地址: {SERVER_HOST}:{SERVER_PORT}')
    print('按 Ctrl+C 停止服务器')
    print('=' * 50)
    
    server = IMServer(SERVER_HOST, SERVER_PORT)
    signal_handler.server = server
    server.start()

if __name__ == '__main__':
    main()
