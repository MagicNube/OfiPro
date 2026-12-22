import json
import os
import tempfile
from pathlib import Path

CONFIG_FILE = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~/.config"),
                           "OfiFactura", "config.json")


def default_paths():
    root = Path.home() / "Documents" / "OfiFactura"
    return str(root), str(root / "PDFs")


def get_paths():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, encoding="utf-8") as f:
            config = json.load(f)
        return config.get("db_path"), config.get("pdf_path")
    return None, None


def get_db_path():
    return get_paths()[0]


def get_pdf_path():
    return get_paths()[1]


def set_paths(db_path, pdf_path):
    folder = Path(CONFIG_FILE).parent
    folder.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder,
                                         delete=False) as f:
            temp = Path(f.name)
            json.dump({"db_path": str(db_path), "pdf_path": str(pdf_path)}, f,
                      ensure_ascii=False, indent=2)
        os.replace(temp, CONFIG_FILE)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
