import json
import time
from config import MESSAGE_TYPES

def create_message(msg_type, data=None):
    return json.dumps({
        'type': msg_type,
        'data': data or {},
        'timestamp': int(time.time() * 1000)
    }, ensure_ascii=False)

def parse_message(json_str):
    try:
        msg = json.loads(json_str)
        return msg.get('type'), msg.get('data', {}), msg.get('timestamp')
    except json.JSONDecodeError:
        return None, None, None

def get_type_name(type_code):
    for name, code in MESSAGE_TYPES.items():
        if code == type_code:
            return name
    return None
