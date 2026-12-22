import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from ui.main_window import MainWindow
from ui.theme import light_palette

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(light_palette())
    try:
        window = MainWindow()
    except Exception as e:
        QMessageBox.critical(None, "No se pudo iniciar OfiFactura", str(e))
        sys.exit(1)
    window.showMaximized()
    sys.exit(app.exec())
