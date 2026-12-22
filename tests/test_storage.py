import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
from database.db_manager import DatabaseManager
from storage import copy_database, copy_pdfs, copy_backups, validate_database


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.old = self.root / "old"
        self.new = self.root / "new"

    def test_default_and_config(self):
        file = self.root / "config" / "config.json"
        with patch.object(config, "CONFIG_FILE", str(file)):
            self.assertEqual(config.get_paths(), (None, None))
            db, pdf = config.default_paths()
            self.assertTrue(db)
            self.assertTrue(pdf)
            config.set_paths(self.old, self.new)
            self.assertEqual(config.get_paths(), (str(self.old), str(self.new)))

    def test_config_preserves_previous_on_failure(self):
        file = self.root / "config.json"
        with patch.object(config, "CONFIG_FILE", str(file)):
            config.set_paths(self.old, self.new)
            with patch("config.os.replace", side_effect=PermissionError("blocked")):
                with self.assertRaises(PermissionError):
                    config.set_paths(self.new, self.old)
            self.assertEqual(config.get_paths(), (str(self.old), str(self.new)))

    def test_database_copy_preserves_data_and_source(self):
        db = DatabaseManager(self.old)
        db.insert_cliente("Ana", "TEST", "Calle", "", "")
        dest = self.new / "facturacion.db"
        copy_database(db.db_path, dest)
        self.assertEqual(DatabaseManager(self.new).get_clientes(), db.get_clientes())
        self.assertTrue(Path(db.db_path).exists())
        with self.assertRaises(FileExistsError):
            copy_database(db.db_path, dest)
        self.assertEqual(DatabaseManager(self.new).get_clientes(), db.get_clientes())

    def test_reject_unrelated_database(self):
        path = self.root / "other.db"
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("CREATE TABLE unrelated (id INTEGER)")
        with self.assertRaises(ValueError):
            validate_database(path)

    def test_pdf_copy_does_not_move_or_copy_unrelated(self):
        self.old.mkdir()
        (self.old / "Factura_1.pdf").write_bytes(b"invoice")
        (self.old / "Presupuesto_1.pdf").write_bytes(b"quote")
        (self.old / "otro.pdf").write_bytes(b"other")
        self.assertEqual(copy_pdfs(self.old, self.new), 2)
        self.assertEqual(copy_pdfs(self.old, self.new), 0)
        self.assertEqual((self.new / "Factura_1.pdf").read_bytes(), b"invoice")
        self.assertTrue((self.old / "Factura_1.pdf").exists())
        self.assertFalse((self.new / "otro.pdf").exists())

    def test_pdf_conflict_never_overwrites(self):
        self.old.mkdir()
        self.new.mkdir()
        (self.old / "Factura_1.pdf").write_bytes(b"old")
        (self.new / "Factura_1.pdf").write_bytes(b"new")
        with self.assertRaises(ValueError):
            copy_pdfs(self.old, self.new)
        self.assertEqual((self.new / "Factura_1.pdf").read_bytes(), b"new")

    def test_backup_location_and_reconnect(self):
        path = self.root / "config.json"
        with patch.object(config, "CONFIG_FILE", str(path)):
            config.set_paths(self.old, self.new, self.root / "copies")
            self.assertEqual(config.get_backup_path(), str(self.root / "copies"))
            db = DatabaseManager(self.old, backup_directory=config.get_backup_path())
            db.insert_cliente("Ana", "TEST", "Calle", "", "")
            created = Path(db.backup())
            moved = self.root / "moved"
            created.parent.rename(moved)
            # Selecting the relocated directory keeps the original backup accessible.
            config.set_paths(self.old, self.new, moved)
            db.backup_dir = Path(config.get_backup_path())
            self.assertTrue((moved / created.name).exists())
            self.assertEqual(Path(db.backup()).parent, moved)

    def test_copy_backups_keeps_both_conflicting_files(self):
        self.old.mkdir()
        self.new.mkdir()
        (self.old / "facturacion_2026-01-01.db").write_bytes(b"old")
        (self.new / "facturacion_2026-01-01.db").write_bytes(b"new")
        self.assertEqual(copy_backups(self.old, self.new), 1)
        self.assertEqual(copy_backups(self.old, self.new), 0)
        self.assertEqual((self.new / "facturacion_2026-01-01.db").read_bytes(), b"new")
        self.assertEqual((self.new / "facturacion_2026-01-01_copia_2.db").read_bytes(), b"old")
