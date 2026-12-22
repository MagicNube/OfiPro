from pathlib import Path

from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QFrame, QFileDialog, QMessageBox, QScrollArea, QProgressDialog,
)

from config import get_paths, set_paths
from pdf.regeneration import list_documents, regenerate_all
from database.db_manager import DatabaseManager
from storage import DB_NAME, copy_database, copy_pdfs, copy_backups, normalized, same_path, validate_database


class SettingsView(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setObjectName("settingsPage")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setObjectName("settingsScroll")
        scroll.viewport().setObjectName("settingsViewport")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        content = QWidget()
        content.setObjectName("settingsContent")
        content.setAutoFillBackground(True)
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(30, 26, 30, 30)
        layout.setSpacing(18)
        title = QLabel("Configuración")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #0F172A;")
        layout.addWidget(title)
        layout.addWidget(self.muted("Elige dónde se guardan tus documentos y sus copias."))

        storage_group = QFrame()
        storage_group.setObjectName("settingsCard")
        group = QVBoxLayout(storage_group)
        group.setContentsMargins(20, 18, 20, 18)
        group.setSpacing(12)
        group.addWidget(self.heading("Almacenamiento"))
        self.db_edit = self.path_field(group, "Base de datos",
            "Clientes, presupuestos y facturas. Archivo: facturacion.db.")
        self.pdf_edit = self.path_field(group, "Documentos PDF",
            "Carpeta donde se generan y abren los presupuestos y las facturas.")
        self.notice = self.muted("Los cambios de carpeta conservan los originales.")
        self.notice.setWordWrap(True)
        group.addWidget(self.notice)
        layout.addWidget(storage_group)

        backup_group = QFrame()
        backup_group.setObjectName("settingsCard")
        group = QVBoxLayout(backup_group)
        group.setContentsMargins(20, 18, 20, 18)
        group.setSpacing(10)
        group.addWidget(self.heading("Copias de seguridad"))
        group.addWidget(self.muted("Se realiza una copia de la base de datos al primer inicio de cada día."))
        self.backup_edit = self.path_field(group, "Carpeta de copias",
            "Puedes guardarlas en una carpeta diferente a la base de datos.")
        self.backup_status = self.muted("")
        group.addWidget(self.backup_status)
        actions = QHBoxLayout()
        backup = QPushButton("Crear copia ahora")
        open_backup = QPushButton("Abrir carpeta de copias")
        backup.clicked.connect(self.backup_now)
        open_backup.clicked.connect(self.open_backups)
        actions.addWidget(backup)
        actions.addWidget(open_backup)
        actions.addStretch()
        group.addLayout(actions)
        layout.addWidget(backup_group)

        pdf_group = QFrame()
        pdf_group.setObjectName("settingsCard")
        group = QVBoxLayout(pdf_group)
        group.setContentsMargins(20, 18, 20, 18)
        group.setSpacing(10)
        group.addWidget(self.heading("Regenerar documentos PDF"))
        group.addWidget(self.muted("Actualiza todas las facturas y presupuestos registrados con los datos actuales. "
                                   "Se conserva una copia de los PDF anteriores."))
        actions = QHBoxLayout()
        self.regenerate = QPushButton("Regenerar todos los PDF")
        self.regenerate.clicked.connect(self.regenerate_pdfs)
        actions.addWidget(self.regenerate)
        actions.addStretch()
        group.addLayout(actions)
        layout.addWidget(pdf_group)
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.cancel = QPushButton("Deshacer cambios")
        self.save = QPushButton("Guardar cambios")
        self.save.setProperty("class", "primary")
        self.cancel.clicked.connect(self.cargar_datos)
        self.save.clicked.connect(self.guardar)
        buttons.addWidget(self.cancel)
        buttons.addWidget(self.save)
        layout.addLayout(buttons)
        layout.addStretch()

        self.setStyleSheet("""
            QFrame#settingsCard { background-color: white; border: 1px solid #E2E8F0;
                                  border-radius: 8px; }
            QWidget#settingsPage, QScrollArea#settingsScroll,
            QWidget#settingsViewport, QWidget#settingsContent {
                background-color: #F1F5F9;
            }
        """)
        self.cargar_datos()

    @staticmethod
    def heading(text):
        label = QLabel(text)
        label.setStyleSheet("font-size: 16px; font-weight: 700; color: #0F172A;")
        return label

    @staticmethod
    def muted(text):
        label = QLabel(text)
        label.setStyleSheet("color: #475569;")
        label.setWordWrap(True)
        return label

    def path_field(self, layout, title, description):
        label = QLabel(title)
        label.setStyleSheet("font-weight: 600;")
        layout.addWidget(label)
        row = QHBoxLayout()
        edit = QLineEdit()
        edit.setReadOnly(True)
        browse = QPushButton("Cambiar…")
        browse.clicked.connect(lambda: self.choose_folder(edit, title))
        opening = QPushButton("Abrir")
        opening.clicked.connect(lambda: self.open_folder(edit.text()))
        row.addWidget(edit, 1)
        row.addWidget(browse)
        row.addWidget(opening)
        layout.addLayout(row)
        layout.addWidget(self.muted(description))
        edit.textChanged.connect(self.update_buttons)
        return edit

    def choose_folder(self, edit, title):
        folder = QFileDialog.getExistingDirectory(self, title, edit.text())
        if folder:
            edit.setText(folder)

    def update_buttons(self):
        if not hasattr(self, "save"):
            return
        old_db, old_pdf = get_paths()
        changed = not (same_path(self.db_edit.text(), old_db)
                       and same_path(self.pdf_edit.text(), old_pdf)
                       and same_path(self.backup_edit.text(), self.app.db.backup_dir))
        self.save.setEnabled(changed)
        self.cancel.setEnabled(changed)

    def cargar_datos(self):
        db, pdf = get_paths()
        self.db_edit.setText(db)
        self.pdf_edit.setText(pdf)
        self.backup_edit.setText(str(self.app.db.backup_dir))
        self.update_buttons()
        self.refresh_backup()

    def refresh_backup(self):
        folder = self.app.db.backup_dir
        copies = list(folder.glob("facturacion_*.db"))
        latest = max(copies, key=lambda p: p.stat().st_mtime, default=None)
        self.backup_status.setText(f"Última copia: {latest.stem.removeprefix('facturacion_')}"
                                   if latest else "Todavía no hay copias de seguridad.")

    def open_folder(self, folder):
        if not Path(folder).is_dir():
            QMessageBox.warning(self, "Carpeta no disponible", folder)
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(normalized(folder)))):
            QMessageBox.warning(self, "No se pudo abrir la carpeta", folder)

    def open_backups(self):
        folder = self.app.db.backup_dir
        try:
            folder.mkdir(parents=True, exist_ok=True)
            self.open_folder(str(folder))
        except OSError as exc:
            QMessageBox.warning(self, "No se pudo abrir la carpeta", str(exc))

    def backup_now(self):
        try:
            path = self.app.db.backup()
            self.refresh_backup()
            QMessageBox.information(self, "Copia creada", f"Copia guardada en:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "No se pudo crear la copia", str(exc))

    def regenerate_pdfs(self):
        if self.save.isEnabled():
            QMessageBox.warning(self, "Guarda la configuración",
                                "Guarda o deshaz los cambios de carpetas antes de regenerar los PDF.")
            return
        _, pdf_folder = get_paths()
        if not pdf_folder or not Path(pdf_folder).is_dir():
            QMessageBox.warning(self, "Carpeta no disponible", "Selecciona la carpeta de los PDF.")
            return
        documents = list_documents(self.app.db)
        if not documents:
            QMessageBox.information(self, "Regenerar PDF", "No hay documentos registrados.")
            return
        message = (f"Se regenerarán {len(documents)} documentos, incluidos los PDF que falten. "
                   "Se usarán los datos actuales de la empresa y de los clientes, conservando "
                   "las fechas, números e importes registrados. Los PDF anteriores se guardarán "
                   "en una subcarpeta antes de sustituirlos.\n\n¿Continuar?")
        if QMessageBox.question(self, "Regenerar todos los PDF", message,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return

        progress = QProgressDialog("Preparando documentos…", "Cancelar", 0, len(documents), self)
        progress.setWindowTitle("Regenerando documentos")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        self.regenerate.setEnabled(False)

        def advance(index, label):
            progress.setLabelText(label)
            progress.setValue(index)
            return not progress.wasCanceled()

        try:
            result = regenerate_all(self.app.db, pdf_folder, documents, advance)
        except Exception as exc:
            QMessageBox.critical(self, "Regeneración fallida", str(exc))
            return
        finally:
            progress.close()
            self.regenerate.setEnabled(True)

        summary = (f"Actualizados o creados: {result.completed} de {result.total}\n"
                   f"Con errores: {len(result.failed)}\n"
                   f"Pendientes: {result.remaining}")
        if result.archive:
            summary += f"\n\nPDF anteriores guardados en:\n{result.archive}"
        if result.ambiguous:
            summary += ("\n\nSe conservaron sin cambios archivos antiguos con nombres ambiguos; "
                        "sus documentos se regeneraron con el ID interno.")
        if result.failed:
            summary += "\n\n" + "\n".join(result.failed[:8])
            if len(result.failed) > 8:
                summary += f"\n… y {len(result.failed) - 8} errores más."
            QMessageBox.warning(self, "Regeneración finalizada con errores", summary)
        else:
            QMessageBox.information(self, "Regeneración finalizada", summary)

    def guardar(self):
        old_db, old_pdf = get_paths()
        db_folder = normalized(self.db_edit.text())
        pdf_folder = normalized(self.pdf_edit.text())
        db_changed = not same_path(db_folder, old_db)
        pdf_changed = not same_path(pdf_folder, old_pdf)
        backup_folder = normalized(self.backup_edit.text())
        old_backup = self.app.db.backup_dir
        backup_changed = not same_path(backup_folder, old_backup)
        if not db_changed and not pdf_changed and not backup_changed:
            return

        target = db_folder / DB_NAME
        switch_existing = db_changed and target.exists()
        if switch_existing:
            if not pdf_changed or not backup_changed:
                QMessageBox.warning(self, "Selecciona las carpetas",
                    "Para abrir otra base de datos, selecciona también carpetas de PDF y de copias "
                    "distintas de las actuales, para evitar mezclar documentos.")
                return
            message = ("Ya existe una base de datos en la carpeta elegida. "
                       "¿Quieres abrirla en lugar de la actual? No se mezclarán las bases "
                       "de datos ni se copiarán los PDF ni copias de la anterior.")
        else:
            message = ( "Se copiarán los datos, los PDF y las copias de OfiFactura que cambien de carpeta. "
                       "Los archivos originales se conservarán.")
        pdf_missing = pdf_changed and not switch_existing and not Path(old_pdf).is_dir()
        if pdf_missing:
            message += ("\n\nLa carpeta PDF anterior no está disponible. No se copiarán sus "
                        "archivos; podrás regenerar los documentos desde la base de datos.")
        if db_changed:
            message += "\n\nLos formularios abiertos se cerrarán. Guarda antes cualquier borrador."
        if QMessageBox.question(self, "Confirmar configuración", message,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return

        copied_db = False
        self.save.setEnabled(False)
        try:
            if db_changed:
                if switch_existing:
                    validate_database(target)
                else:
                    copy_database(self.app.db.db_path, target)
                    copied_db = True
                new_db = DatabaseManager(db_folder, backup_directory=backup_folder)
            else:
                new_db = self.app.db
            pdf_folder.mkdir(parents=True, exist_ok=True)
            if pdf_changed and not switch_existing and not pdf_missing:
                copy_pdfs(old_pdf, pdf_folder)
            backup_folder.mkdir(parents=True, exist_ok=True)
            if backup_changed and not switch_existing:
                copy_backups(old_backup, backup_folder)
            set_paths(db_folder, pdf_folder, backup_folder)
        except Exception as exc:
            # Keep copies in place rather than delete any database created successfully.
            extra = "\nLa copia de la base de datos se conserva en la carpeta elegida." if copied_db else ""
            QMessageBox.critical(self, "No se guardaron los cambios", f"{exc}{extra}")
            self.update_buttons()
            return

        if db_changed:
            self.app.replace_database(new_db)
        self.app.db.backup_dir = backup_folder
        self.cargar_datos()
        QMessageBox.information(self, "Configuración guardada", "Las nuevas rutas ya están activas.")
