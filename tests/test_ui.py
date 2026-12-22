import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 no está instalado")
class InterfaceTests(unittest.TestCase):
    def test_create_window_and_settings(self):
        from ui.main_window import MainWindow
        from ui.theme import light_palette
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        app.setStyle("Fusion")
        app.setPalette(light_palette())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch("config.CONFIG_FILE", str(root / "config.json")), \
                 patch("ui.main_window.default_paths", return_value=(str(root / "db"), str(root / "PDFs"))):
                window = MainWindow()
                try:
                    self.assertEqual(window.settings_view.regenerate.text(), "Regenerar todos los PDF")
                    self.assertEqual(window.presupuestos_view.fecha_edit.displayFormat(), "dd/MM/yyyy")
                    window.show_view(3)
                    self.assertEqual(window.stacked_widget.currentWidget(), window.settings_view)
                finally:
                    window.close()


    def test_edit_invoice_and_preserve_originals(self):
        from PyQt6.QtCore import QDate
        from PyQt6.QtWidgets import QMessageBox
        from ui.main_window import MainWindow
        from pdf.regeneration import document_filename
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch("config.CONFIG_FILE", str(root / "config.json")), \
                 patch("ui.main_window.default_paths", return_value=(str(root / "db"), str(root / "PDFs"))):
                window = MainWindow()
                try:
                    db = window.db
                    db.insert_cliente("Cliente", "TEST", "Calle", "", "")
                    cl = db.get_clientes()[0][0]
                    line = dict(descripcion="Servicio", cantidad=1, precio_unitario=10.505, importe=10.50)
                    doc = db.insert_documento("FACTURA", "F1", "01/01/2026", cl, 10.50, 21, 12.70,
                                              [line], estado="Resuelto")
                    name = document_filename("FACTURA", "F1", "CLIENTE", doc)
                    path = root / "PDFs" / name
                    path.write_bytes(b"previous")
                    view = window.facturas_view
                    view.cargar_datos()
                    view.table.selectRow(0)
                    self.assertTrue(view.btn_editar.isEnabled())
                    view.btn_editar.click()
                    self.assertTrue(view.entry_doc.isReadOnly())
                    self.assertEqual(view.fecha_edit.date(), QDate(2026, 1, 1))
                    view.fecha_edit.setDate(QDate(2026, 2, 3))
                    view.lines_table.cellWidget(0, 0).setPlainText("Servicio actualizado")
                    with patch("ui.facturas_view.QMessageBox.question", return_value=QMessageBox.StandardButton.No):
                        view.ejecutar_guardado()
                    self.assertEqual(db.get_presupuesto_completo(doc)[0][3], "01/01/2026")
                    with patch("ui.facturas_view.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes), \
                         patch.object(window, "abrir_archivo_pdf"):
                        view.ejecutar_guardado()
                    header, lines, _ = db.get_presupuesto_completo(doc)
                    self.assertEqual((header[2], header[3], header[7], header[8]), ("F1", "03/02/2026", 12.70, "Resuelto"))
                    self.assertEqual((lines[0][2], lines[0][4], lines[0][5]), ("Servicio actualizado", 10.505, 10.50))
                    self.assertTrue(path.read_bytes().startswith(b"%PDF"))
                    copies = list((root / "PDFs" / "PDFs_anteriores").glob("*/*.pdf"))
                    self.assertEqual([p.read_bytes() for p in copies], [b"previous"])
                    self.assertTrue(list(db.backup_dir.glob("*.db")))
                    view.mostrar_editor()
                    self.assertFalse(view.entry_doc.isReadOnly())
                    self.assertEqual(view.fecha_edit.date(), QDate.currentDate())
                finally:
                    window.close()


    def test_number_suggestions_and_expanded_descriptions(self):
        from PyQt6.QtWidgets import QDialog, QLineEdit
        from ui.description_editor import DescriptionDialog
        from ui.main_window import MainWindow
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch("config.CONFIG_FILE", str(root / "config.json")), \
                 patch("ui.main_window.default_paths", return_value=(str(root / "db"), str(root / "PDFs"))):
                window = MainWindow()
                try:
                    db = window.db
                    db.insert_cliente("Cliente", "TEST", "Calle", "", "")
                    client = db.get_clientes()[0][0]
                    line = dict(descripcion="Servicio", cantidad=1, precio_unitario=100, importe=100)
                    db.insert_documento("FACTURA", "F-004", "01/01/2026", client, 100, 21, 121, [line])
                    db.insert_documento("PRESUPUESTO", "P-009", "01/01/2026", client, 100, 21, 121, [line])
                    for view, open_editor, expected in (
                        (window.facturas_view, window.facturas_view.mostrar_editor, "F-005"),
                        (window.presupuestos_view, window.presupuestos_view.mostrar_editor_nuevo, "P-010"),
                    ):
                        open_editor()
                        self.assertEqual(view.entry_doc.text(), expected)
                        self.assertFalse(view.entry_doc.isReadOnly())
                        description = view.lines_table.cellWidget(0, 0)
                        description.setPlainText("Primera línea")
                        self.assertGreater(view.lines_table.rowHeight(0), 70)

                        def accept(dialog):
                            self.assertEqual(dialog.editor.toPlainText(), "Primera línea")
                            dialog.editor.setPlainText("Primera línea\nSegunda línea")
                            return QDialog.DialogCode.Accepted

                        with patch.object(DescriptionDialog, "exec", accept):
                            description.expand_button.click()
                        self.assertEqual(description.toPlainText(), "Primera línea\nSegunda línea")

                        def reject(dialog):
                            dialog.editor.setPlainText("Cambios descartados")
                            return QDialog.DialogCode.Rejected

                        with patch.object(DescriptionDialog, "exec", reject):
                            description.expand_button.click()
                        self.assertEqual(description.toPlainText(), "Primera línea\nSegunda línea")
                    budget_view = window.presupuestos_view
                    budget_view.mostrar_listado()
                    budget_view.table.selectRow(0)
                    def inspect_conversion(dialog):
                        self.assertEqual(dialog.findChild(QLineEdit).text(), "F-005")
                        return QDialog.DialogCode.Rejected
                    with patch.object(QDialog, "exec", inspect_conversion):
                        budget_view.convertir_ui()
                finally:
                    window.close()
