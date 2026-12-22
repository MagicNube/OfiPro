import os
import json

CONFIG_FILE = os.path.join(os.getenv('APPDATA') or os.path.expanduser('~/.config'), 'OfiFactura', 'config.json')

def get_db_path():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f).get('db_path')
    return None

def get_pdf_path():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f).get('pdf_path')
    return None

def set_paths(db_path, pdf_path):
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, 'w') as f:
        json.dump({'db_path': db_path, 'pdf_path': pdf_path}, f)