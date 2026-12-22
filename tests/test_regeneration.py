import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database.db_manager import DatabaseManager
from pdf.regeneration import document_filename, list_documents, regenerate_all, archive_invoice_pdfs


class BatchRegenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = DatabaseManager(self.root / "database")
        self.folder = self.root / "PDFs"
        self.folder.mkdir()
        self.db.insert_cliente("Cliente", "TEST", "Calle", "", "")
        self.client = self.db.get_clientes()[0][0]
        self.line = dict(descripcion="Servicio", cantidad=1, precio_unitario=100, importe=100)
        self.invoice = self.db.insert_documento("FACTURA", "F1", "10/12/2026",
                                               self.client, 100, 21, 121, [self.line])
        self.budget = self.db.insert_documento("PRESUPUESTO", "P1", "11/12/2026",
                                              self.client, 100, 21, 121, [self.line])

    def test_existing_pdf_replaced_and_previous_preserved(self):
        legacy = document_filename("FACTURA", "F1", "CLIENTE")
        stable = document_filename("FACTURA", "F1", "CLIENTE", self.invoice)
        (self.folder / legacy).write_bytes(b"original legacy")
        (self.folder / stable).write_bytes(b"original stable")
        (self.folder / "other.pdf").write_bytes(b"unknown")
        original_header = self.db.get_presupuesto_completo(self.invoice)[0]
        result = regenerate_all(self.db, self.folder)
        self.assertEqual((result.completed, result.remaining, result.failed), (2, 0, []))
        self.assertEqual((result.archive / legacy).read_bytes(), b"original legacy")
        self.assertEqual((result.archive / stable).read_bytes(), b"original stable")
        self.assertTrue((self.folder / legacy).read_bytes().startswith(b"%PDF"))
        self.assertTrue((self.folder / stable).read_bytes().startswith(b"%PDF"))
        self.assertTrue((self.folder / document_filename("PRESUPUESTO", "P1", "CLIENTE",
                                                         self.budget)).is_file())
        self.assertEqual((self.folder / "other.pdf").read_bytes(), b"unknown")
        self.assertEqual(self.db.get_presupuesto_completo(self.invoice)[0], original_header)

    def test_failure_does_not_overwrite_original_and_other_document_continues(self):
        name = document_filename("PRESUPUESTO", "P1", "CLIENTE", self.budget)
        (self.folder / name).write_bytes(b"previous")
        from pdf.regeneration import generate_from_db
        def fail_one(db, doc_id, target, folder):
            if doc_id == self.budget:
                raise PermissionError("locked")
            return generate_from_db(db, doc_id, target, folder)
        with patch("pdf.regeneration.generate_from_db", side_effect=fail_one):
            result = regenerate_all(self.db, self.folder)
        self.assertEqual(result.completed, 1)
        self.assertEqual(len(result.failed), 1)
        self.assertEqual((self.folder / name).read_bytes(), b"previous")
        self.assertEqual((result.archive / name).read_bytes(), b"previous")

    def test_cancel_before_second_document(self):
        docs = list_documents(self.db)
        result = regenerate_all(self.db, self.folder, docs, lambda i, _: i == 0)
        self.assertEqual((result.completed, result.remaining), (1, 1))

    def test_ambiguous_legacy_filename_not_overwritten(self):
        self.db.insert_documento("FACTURA", "F/2", "10/12/2026",
                                 self.client, 100, 21, 121, [self.line])
        self.db.insert_documento("FACTURA", "F_2", "10/12/2026",
                                 self.client, 100, 21, 121, [self.line])
        path = self.folder / document_filename("FACTURA", "F/2", "CLIENTE")
        path.write_bytes(b"ambiguous")
        result = regenerate_all(self.db, self.folder)
        self.assertEqual(result.completed, 4)
        self.assertEqual(result.ambiguous, 2)
        self.assertEqual(path.read_bytes(), b"ambiguous")


    def test_archive_invoice_only_copies_identified_files(self):
        legacy = self.folder / document_filename("FACTURA", "F1", "CLIENTE")
        stable = self.folder / document_filename("FACTURA", "F1", "CLIENTE", self.invoice)
        for path in (legacy, stable, self.folder / "other.pdf"):
            path.write_bytes(path.name.encode())
        self.assertEqual(archive_invoice_pdfs(self.db, self.invoice, self.folder), legacy)
        copies = list((self.folder / "PDFs_anteriores").glob("*/*.pdf"))
        self.assertEqual({p.name for p in copies}, {legacy.name, stable.name})
        for copy in copies:
            self.assertEqual(copy.read_bytes(), (self.folder / copy.name).read_bytes())
        with self.assertRaises(FileNotFoundError):
            archive_invoice_pdfs(self.db, self.invoice, self.folder / "missing")
