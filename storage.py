import filecmp
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

DB_NAME = "facturacion.db"


def normalized(path):
    return Path(path).expanduser().resolve()


def same_path(first, second):
    return normalized(first) == normalized(second)


def validate_database(path):
    path = normalized(path)
    if not path.is_file():
        raise ValueError(f"No se encuentra la base de datos: {path}")
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
            tables = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"Clientes", "Documentos_Cabecera", "Documentos_Lineas"} <= tables:
                raise ValueError("El archivo elegido no es una base de datos de OfiFactura.")
            if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("La base de datos no supera la comprobación de integridad.")
    except sqlite3.Error as exc:
        raise ValueError(f"No se puede leer la base de datos: {path}") from exc


def copy_database(source, destination):
    source, destination = normalized(source), normalized(destination)
    validate_database(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation: never replace an existing database, even after confirmation.
    with destination.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(destination)) as copy:
                original.backup(copy)
        validate_database(destination)
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def copy_pdfs(source, destination):
    source, destination = normalized(source), normalized(destination)
    if source == destination:
        return 0
    if not source.is_dir():
        raise ValueError(f"La carpeta PDF actual no está disponible: {source}")
    destination.mkdir(parents=True, exist_ok=True)
    candidates = [p for p in source.iterdir() if p.is_file()
                  and p.suffix.lower() == ".pdf"
                  and p.name.lower().startswith(("factura_", "presupuesto_"))]
    pending = []
    for path in candidates:
        target = destination / path.name
        if target.exists():
            if not target.is_file() or not filecmp.cmp(path, target, shallow=False):
                raise ValueError(f"Ya existe un PDF diferente con el nombre {path.name}. "
                                 "Elige otra carpeta para no sobrescribirlo.")
        else:
            pending.append((path, target))
    copied = []
    try:
        for path, target in pending:
            with target.open("xb") as out:
                copied.append(target)
                with path.open("rb") as src:
                    shutil.copyfileobj(src, out)
    except Exception:
        for target in copied:
            target.unlink(missing_ok=True)
        raise
    return len(copied)

def copy_backups(source, destination):
    source, destination = normalized(source), normalized(destination)
    if source == destination or not source.is_dir():
        return 0
    destination.mkdir(parents=True, exist_ok=True)
    copied = []
    try:
        for path in sorted(source.glob("facturacion_*.db")):
            if not path.is_file():
                continue
            target = destination / path.name
            index = 2
            while target.exists() and not (target.is_file() and filecmp.cmp(path, target, shallow=False)):
                target = destination / f"{path.stem}_copia_{index}.db"
                index += 1
            if target.exists():
                continue
            with target.open("xb") as out:
                copied.append(target)
                with path.open("rb") as src:
                    shutil.copyfileobj(src, out)
    except Exception:
        for target in copied:
            target.unlink(missing_ok=True)
        raise
    return len(copied)
