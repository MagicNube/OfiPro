import sqlite3
from contextlib import closing
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from database.db_manager import DatabaseManager
from money import decimal_value, line_amount, totals, stored_tax
from pdf.pdf_generator import PDFGenerator


class MoneyTests(unittest.TestCase):
    def test_spanish_amount_and_rounding(self):
        self.assertEqual(decimal_value("1.234,56"), Decimal("1234.56"))
        self.assertEqual(line_amount(Decimal("1"), Decimal("2.675"), Decimal(0)), Decimal("2.68"))
        self.assertEqual(totals(Decimal("10.50"), Decimal(21)), (Decimal("2.21"), Decimal("12.71")))

    def test_discount_and_invalid_input(self):
        self.assertEqual(line_amount(Decimal(2), Decimal(100), Decimal(10)), Decimal("180.00"))
        for value in ("NaN", "inf", "letras", ""):
            with self.assertRaises(ValueError):
                decimal_value(value)
        for discount in (-1, 101):
            with self.assertRaises(ValueError):
                line_amount(Decimal(1), Decimal(10), Decimal(discount))

    def test_regeneration_preserves_historical_total(self):
        self.assertEqual(stored_tax(10.5, 12.7), Decimal("2.2"))


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = self.temp.name
        with patch("config.get_db_path", return_value=self.path):
            self.db = DatabaseManager()
        self.db.insert_cliente("Cliente", "TEST", "Calle", "", "")
        self.client = self.db.get_clientes()[0][0]
        self.line = dict(descripcion="Servicio", cantidad=1, precio_unitario=100, importe=100)

    def budget(self):
        return self.db.insert_documento("PRESUPUESTO", "P1", "01/01/2026",
                                        self.client, 100, 21, 121, [self.line])

    def test_update_preserves_identity_and_date(self):
        doc = self.budget()
        self.db.actualizar_presupuesto(doc, self.client, 200, 21, 242,
                                      [dict(self.line, importe=200)], "Pendiente")
        header, lines, _ = self.db.get_presupuesto_completo(doc)
        self.assertEqual((header[0], header[3], header[7]), (doc, "01/01/2026", 242))
        self.assertEqual(lines[0][5], 200)

    def test_update_budget_date(self):
        doc = self.budget()
        self.db.actualizar_presupuesto(doc, self.client, 100, 21, 121,
                                       [self.line], "Pendiente", fecha="15/12/2026")
        header, _, _ = self.db.get_presupuesto_completo(doc)
        self.assertEqual((header[0], header[3]), (doc, "15/12/2026"))
        self.assertEqual(self.db.get_documentos_lista("PRESUPUESTO")[0][3], "15/12/2026")
        with self.assertRaises(ValueError):
            self.db.actualizar_presupuesto(doc, self.client, 100, 21, 121,
                                           [self.line], "Pendiente", fecha="31/02/2026")
        self.assertEqual(self.db.get_presupuesto_completo(doc)[0][3], "15/12/2026")

    def test_failed_edit_rolls_back(self):
        doc = self.budget()
        invalid = dict(self.line, descripcion=None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.actualizar_presupuesto(doc, self.client, 200, 21, 242, [invalid], "Aceptado", fecha="15/12/2026")
        header, lines, _ = self.db.get_presupuesto_completo(doc)
        self.assertEqual(header[7], 121)
        self.assertEqual(header[3], "01/01/2026")
        self.assertEqual(lines[0][2], "Servicio")

    def test_duplicate_and_conversion(self):
        doc = self.budget()
        with self.assertRaises(sqlite3.IntegrityError):
            self.budget()
        invoice = self.db.convertir_presupuesto_a_factura(doc, "F1", "02/01/2026", [self.line])
        self.assertEqual(self.db.get_presupuesto_completo(invoice)[0][7], 121)
        with self.assertRaises(ValueError):
            self.db.convertir_presupuesto_a_factura(doc, "F2", "02/01/2026", [self.line])
        with self.assertRaises(ValueError):
            self.db.actualizar_presupuesto(doc, self.client, 200, 21, 242, [self.line], "Pendiente")
        self.assertFalse(self.db.delete_cliente(self.client))

    def test_failed_conversion_keeps_budget(self):
        doc = self.budget()
        self.db.insert_documento("FACTURA", "F1", "01/01/2026", self.client, 100, 21, 121, [self.line])
        with self.assertRaises(ValueError):
            self.db.convertir_presupuesto_a_factura(doc, "F1", "02/01/2026", [self.line])
        self.assertIsNone(self.db.get_presupuesto_completo(doc)[0][9])
        self.assertEqual(len(self.db.get_documentos_lista("FACTURA")), 1)

    def test_invoice_update_keeps_number_state_and_budget_link(self):
        budget = self.budget()
        invoice = self.db.convertir_presupuesto_a_factura(budget, "F1", "02/01/2026", [self.line])
        self.db.actualizar_estado_general(invoice, "Resuelto")
        self.db.insert_cliente("Otro cliente", "OTHER", "Calle", "", "")
        other = next(c[0] for c in self.db.get_clientes() if c[1] == "Otro cliente")
        original_link = self.db.get_presupuesto_completo(budget)[0][9]
        line = dict(self.line, descripcion="Nuevo servicio", cantidad=2, importe=200)
        self.db.actualizar_factura(invoice, other, 200, 10, 220, [line], "03/02/2026")
        header, lines, client = self.db.get_presupuesto_completo(invoice)
        self.assertEqual(header[:9], (invoice, "FACTURA", "F1", "03/02/2026", other, 200, 10, 220, "Resuelto"))
        self.assertEqual(lines[0][2], "Nuevo servicio")
        self.assertEqual(client[0], other)
        self.assertEqual(self.db.get_presupuesto_completo(budget)[0][9], original_link)

    def test_invoice_update_rolls_back_and_rejects_budgets(self):
        invoice = self.db.insert_documento("FACTURA", "F1", "01/01/2026", self.client, 100, 21, 121, [self.line])
        before = self.db.get_presupuesto_completo(invoice)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.actualizar_factura(invoice, self.client, 200, 21, 242,
                                       [dict(self.line, descripcion=None)], "03/02/2026")
        self.assertEqual(self.db.get_presupuesto_completo(invoice), before)
        with self.assertRaises(ValueError):
            self.db.actualizar_factura(invoice, self.client, 100, 21, 121, [self.line], "31/02/2026")
        with self.assertRaises(ValueError):
            self.db.actualizar_factura(self.budget(), self.client, 100, 21, 121, [self.line], "03/02/2026")

    def test_numbering_uses_independent_series_and_remembers_deleted_numbers(self):
        self.assertEqual(self.db.siguiente_numero("FACTURA"), "1")
        self.assertEqual(self.db.siguiente_numero("PRESUPUESTO"), "1")
        for number in ("F-2026-009", "F-2026-007"):
            invoice = self.db.insert_documento("FACTURA", number, "01/01/2026",
                                               self.client, 100, 21, 121, [self.line])
        self.assertEqual(self.db.siguiente_numero("FACTURA"), "F-2026-010")
        budget = self.db.insert_documento("PRESUPUESTO", "P-0004", "01/01/2026",
                                         self.client, 100, 21, 121, [self.line])
        self.assertEqual(self.db.siguiente_numero("PRESUPUESTO"), "P-0005")
        converted = self.db.convertir_presupuesto_a_factura(budget, "F-2026-010", "02/01/2026", [self.line])
        self.db.eliminar_documento(converted)
        self.assertEqual(self.db.siguiente_numero("FACTURA"), "F-2026-011")
        self.assertEqual(DatabaseManager(self.path).siguiente_numero("FACTURA"), "F-2026-011")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.insert_documento("FACTURA", "F-2026-011", "01/01/2026",
                                     self.client, 100, 21, 121, [dict(self.line, descripcion=None)])
        self.assertEqual(self.db.siguiente_numero("FACTURA"), "F-2026-011")

    def test_numbering_migrates_existing_database_without_changing_documents(self):
        invoice = self.db.insert_documento("FACTURA", "0042/2026", "01/01/2026",
                                           self.client, 100, 21, 121, [self.line])
        before = self.db.get_presupuesto_completo(invoice)
        with closing(self.db.get_connection()) as conn, conn:
            conn.execute("DROP TRIGGER recordar_numero_documento")
            conn.execute("DROP TABLE Documentos_Numeracion")
        migrated = DatabaseManager(self.path)
        self.assertEqual(migrated.get_presupuesto_completo(invoice), before)
        self.assertEqual(migrated.siguiente_numero("FACTURA"), "0043/2026")

    def test_backup(self):
        self.budget()
        backup = self.db.backup()
        with closing(sqlite3.connect(backup)) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM Documentos_Cabecera").fetchone()[0], 1)
        with patch("config.get_db_path", return_value=self.path):
            DatabaseManager()
        self.assertEqual(len(list((Path(self.path) / "backups").glob("*.db"))), 2)


class PDFTests(unittest.TestCase):
    def test_missing_configured_pdf_folder_is_not_recreated(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing"
            with patch("pdf.pdf_generator.get_pdf_path", return_value=str(missing)):
                with self.assertRaises(FileNotFoundError):
                    PDFGenerator("test.pdf")
            self.assertFalse(missing.exists())


    def test_company_details_and_budget_date_in_pdf_header(self):
        with tempfile.TemporaryDirectory() as folder, patch("pdf.pdf_generator.get_pdf_path", return_value=folder):
            generator = PDFGenerator("presupuesto.pdf")
            with patch.object(generator.c, "drawString", wraps=generator.c.drawString) as left, \
                 patch.object(generator.c, "drawRightString", wraps=generator.c.drawRightString) as right:
                generator.draw_header("PRESUPUESTO", "P1", "15/12/2026",
                                      {"id": 1, "nombre": "Cliente", "nif": "TEST", "direccion": "Calle"})
                text = [args[2] for args, _ in left.call_args_list + right.call_args_list]
                self.assertIn("DOANA LANDS PROPERTIES", text)
                self.assertIn("NIF B88694021", text)
                self.assertIn("Fecha: 15/12/2026", text)
                self.assertNotIn("NIF B42582775", text)

    def test_generation_and_failed_replace_preserves_previous(self):
        with tempfile.TemporaryDirectory() as folder, patch("pdf.pdf_generator.get_pdf_path", return_value=folder):
            path = Path(folder) / "test.pdf"
            client = {"id": 1, "nombre": "Cliente", "nif": "TEST", "direccion": "Calle"}
            items = [{"descripcion": "Servicio " * 300, "cantidad": "1", "precio": "100", "importe": "100"}]
            args = ("FACTURA", "F1", "01/01/2026", client, items, 100, 21, 21, 121)
            PDFGenerator(path.name).generate(*args)
            original = path.read_bytes()
            self.assertTrue(original.startswith(b"%PDF"))
            with patch("pdf.pdf_generator.os.replace", side_effect=PermissionError("Bloqueado")):
                with self.assertRaises(PermissionError):
                    PDFGenerator(path.name).generate(*args)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(folder).iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
