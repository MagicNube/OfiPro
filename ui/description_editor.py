from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QPushButton, QTextEdit, QVBoxLayout, QWidget


class DescriptionDialog(QDialog):
    def __init__(self, text, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar descripción")
        self.setMinimumSize(400, 280)
        self.resize(700, 460)
        layout = QVBoxLayout(self)
        self.editor = QTextEdit()
        self.editor.setAcceptRichText(False)
        self.editor.setPlainText(text)
        self.editor.setAccessibleName("Descripción de la línea")
        layout.addWidget(self.editor)
        buttons = QDialogButtonBox()
        buttons.addButton("Aceptar", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.editor.setFocus()


class DescriptionCell(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        self.editor = QTextEdit()
        self.editor.setAcceptRichText(False)
        self.editor.setStyleSheet("border: none; background-color: transparent;")
        self.editor.setAccessibleName("Descripción de la línea")
        self.editor.setPlaceholderText("Escribe aquí la descripción…")
        self.setFocusProxy(self.editor)
        layout.addWidget(self.editor, 1)
        self.expand_button = QPushButton("Ampliar…")
        self.expand_button.setToolTip("Abrir un editor grande para esta descripción")
        self.expand_button.clicked.connect(self.expand)
        layout.addWidget(self.expand_button, 0, Qt.AlignmentFlag.AlignRight)

    def toPlainText(self):
        return self.editor.toPlainText()

    def setPlainText(self, text):
        self.editor.setPlainText(text)

    def expand(self):
        dialog = DescriptionDialog(self.toPlainText(), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.setPlainText(dialog.editor.toPlainText())
