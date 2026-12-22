import json
import os
import tempfile
from pathlib import Path

CONFIG_FILE = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~/.config"),
                           "OfiFactura", "config.json")


def default_paths():
    root = Path.home() / "Documents" / "OfiFactura"
    return str(root), str(root / "PDFs")


def read_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def get_paths():
    config = read_config()
    return config.get("db_path"), config.get("pdf_path")


def get_backup_path(db_dir=None):
    config = read_config()
    return config.get("backup_path") or str(Path(db_dir or config.get("db_path")
                                                 or default_paths()[0]) / "backups")


def get_db_path():
    return get_paths()[0]


def get_pdf_path():
    return get_paths()[1]


def set_paths(db_path, pdf_path, backup_path=None):
    folder = Path(CONFIG_FILE).parent
    folder.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder,
                                         delete=False) as f:
            temp = Path(f.name)
            json.dump({"db_path": str(db_path), "pdf_path": str(pdf_path),
                       "backup_path": str(backup_path or get_backup_path(db_path))}, f,
                      ensure_ascii=False, indent=2)
        os.replace(temp, CONFIG_FILE)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
