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
