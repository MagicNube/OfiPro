import sys
import os
import platform
import re
from PyQt6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QStackedWidget, QLabel, QMessageBox, QButtonGroup, QFileDialog
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt
from database.db_manager import DatabaseManager
from ui.clientes_view import ClientesView
from ui.presupuestos_view import PresupuestosView
from ui.facturas_view import FacturasView
from ui.settings_view import SettingsView
from storage import DB_NAME, validate_database
from config import default_paths, get_paths, set_paths, get_pdf_path, get_backup_path
from pdf.pdf_generator import PDFGenerator

def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        db_path, pdf_path = get_paths()
        defaults = default_paths()
        if db_path and not os.path.isfile(os.path.join(db_path, DB_NAME)):
            QMessageBox.warning(self, "Base de datos no encontrada",
                "La base de datos configurada no está disponible. Conecta el disco "
                "o selecciona la carpeta que contiene facturacion.db. No se creará "
                "una base vacía en su lugar.")
            while True:
                db_path = QFileDialog.getExistingDirectory(self, "Localizar facturacion.db", db_path)
                if not db_path:
                    sys.exit(0)
                try:
                    validate_database(os.path.join(db_path, DB_NAME))
                    break
                except (ValueError, OSError) as exc:
                    QMessageBox.warning(self, "Carpeta no válida", str(exc))
        db_path = db_path or defaults[0]
        pdf_path = pdf_path or defaults[1]
        backup_path = get_backup_path(db_path)
        missing_pdf = bool(get_paths()[1]) and not os.path.isdir(pdf_path)
        missing_backup = bool(get_paths()[0]) and not os.path.isdir(backup_path)
        self.db = DatabaseManager(db_path, backup_directory=backup_path)
        self.db.backup_dir.mkdir(parents=True, exist_ok=True)
        # Create the default PDF folder only when it was not configured before.
        if not get_paths()[1]:
            os.makedirs(pdf_path, exist_ok=True)
        if get_paths() != (db_path, pdf_path):
            set_paths(db_path, pdf_path, backup_path)

        self.setWindowTitle("OfiFactura")
        
        icono_path = get_resource_path(os.path.join("assets", "icono.png"))
        if os.path.exists(icono_path):
            self.setWindowIcon(QIcon(icono_path))
            
        self.setMinimumSize(960, 600)

        self.setStyleSheet("""
            QMainWindow, QWidget#mainContent, QStackedWidget#mainStack { background-color: #F1F5F9; }
            QWidget { font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; color: #0F172A; }
            
            QWidget#sidebar { background-color: #1E293B; border-right: 1px solid #0F172A; }
            QPushButton.nav_button {
                background-color: transparent;
                color: #CBD5E1;
                text-align: left;
                padding: 15px 20px;
                font-size: 14px;
                font-weight: 600;
                border: none;
            }
            QPushButton.nav_button:hover { background-color: #334155; color: #F8FAFC; }
            QPushButton.nav_button:checked { 
                background-color: #0F172A; 
                color: #38BDF8; 
                border-left: 4px solid #38BDF8; 
            }

            QPushButton {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: 600;
                color: #334155;
            }
            QPushButton:hover { background-color: #F8FAFC; border-color: #94A3B8; }
            QPushButton:pressed { background-color: #E2E8F0; }
            QPushButton:disabled { background-color: #F1F5F9; color: #526277; border-color: #CBD5E1; }
            
            QPushButton.primary { background-color: #2563EB; color: white; border: none; }
            QPushButton.primary:hover { background-color: #1D4ED8; }
            QPushButton.primary:disabled { background-color: #E2E8F0; color: #475569; border: 1px solid #CBD5E1; }
            
            QPushButton.danger { color: #DC2626; background-color: #FFFFFF; border: 1px solid #CBD5E1; }
            QPushButton.danger:hover { background-color: #FEF2F2; border-color: #FCA5A5; color: #B91C1C; }
            QPushButton.danger:disabled { background-color: #F1F5F9; color: #64748B; border-color: #CBD5E1; }

            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F8FAFC;
                gridline-color: #E2E8F0;
                selection-background-color: #E0F2FE;
                selection-color: #0369A1;
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                outline: none;
            }
            QHeaderView::section {
                background-color: #F1F5F9;
                border: none;
                border-right: 1px solid #E2E8F0;
                border-bottom: 2px solid #CBD5E1;
                padding: 6px;
                font-weight: bold;
                color: #475569;
            }
            QHeaderView::section:last { border-right: none; }

            QLineEdit, QTextEdit {
                padding: 4px 8px;
                min-height: 22px;
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                background-color: #FFFFFF;
                color: #0F172A;
            }
            QLineEdit:focus, QTextEdit:focus { 
                border: 1px solid #38BDF8; 
                background-color: #F0F9FF;
            }

            QComboBox, QDateEdit {
                padding: 4px 8px;
                min-height: 22px;
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                background-color: #FFFFFF;
                color: #0F172A;
            }
            QComboBox:focus, QDateEdit:focus {
                border: 1px solid #38BDF8; 
                background-color: #F0F9FF;
            }
            
            QComboBox QAbstractItemView {
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                selection-background-color: #E0F2FE;
                selection-color: #0369A1;
                outline: none;
            }
            
            QDialog, QMessageBox { background-color: #FFFFFF; }
            QDialog QLabel { color: #334155; font-weight: 600; }
        """)

        main_widget = QWidget()
        main_widget.setObjectName("mainContent")
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = QWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(170)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        sidebar_layout.setSpacing(0)

        self.btn_group = QButtonGroup(self)
        self.btn_cl = QPushButton("Clientes")
        self.btn_pr = QPushButton("Presupuestos")
        self.btn_fc = QPushButton("Facturas")

        for i, btn in enumerate([self.btn_cl, self.btn_pr, self.btn_fc]):
            btn.setCheckable(True)
            btn.setProperty("class", "nav_button")
            self.btn_group.addButton(btn, i)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()
        self.btn_settings = QPushButton("Configuración")
        self.btn_settings.setCheckable(True)
        self.btn_settings.setProperty("class", "nav_button")
        self.btn_group.addButton(self.btn_settings, 3)
        sidebar_layout.addWidget(self.btn_settings)
        main_layout.addWidget(self.sidebar)

        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setObjectName("mainStack")
        main_layout.addWidget(self.stacked_widget, 1)

        self.clientes_view = ClientesView(self)
        self.presupuestos_view = PresupuestosView(self)
        self.facturas_view = FacturasView(self)

        self.stacked_widget.addWidget(self.clientes_view)
        self.stacked_widget.addWidget(self.presupuestos_view)
        self.stacked_widget.addWidget(self.facturas_view)
        self.settings_view = SettingsView(self)
        self.stacked_widget.addWidget(self.settings_view)

        self.btn_group.idClicked.connect(self.show_view)
        if missing_pdf or missing_backup:
            self.btn_settings.setChecked(True)
            self.show_view(3)
            missing = []
            if missing_pdf:
                missing.append("documentos PDF")
            if missing_backup:
                missing.append("copias de seguridad")
            QMessageBox.warning(self, "Comprueba las carpetas",
                "No se encontró la ubicación anterior de " + " y ".join(missing) +
                ". Si las has trasladado, selecciona las carpetas nuevas en Configuración.")
        else:
            self.btn_cl.setChecked(True)
            self.show_view(0)

    def show_view(self, index):
        self.stacked_widget.setCurrentIndex(index)
        current_view = self.stacked_widget.currentWidget()
        if hasattr(current_view, 'cargar_datos'):
            current_view.cargar_datos()

    def replace_database(self, db):
        self.db = db
        for view in (self.clientes_view, self.presupuestos_view, self.facturas_view):
            view.db = db
        self.clientes_view.cargar_datos()
        self.presupuestos_view.mostrar_listado()
        self.facturas_view.mostrar_listado()

    def exportar_pdf(self, tipo, num, fecha, cliente, items, base, iva, cuota, total, doc_id):
        archivo = self.nombre_archivo_documento(tipo, num, cliente["nombre"], doc_id)
        try:
            PDFGenerator(archivo).generate(tipo, num, fecha, cliente, items, base, iva, cuota, total)
        except Exception as e:
            QMessageBox.warning(self, "PDF no generado",
                f"El documento está guardado en la base de datos, pero el PDF no se pudo "
                f"generar. Puedes usar Regenerar PDF desde el listado.\n{e}")
            return
        self.abrir_archivo_pdf(archivo)

    def abrir_pdf_documento(self, tipo, num, cliente, doc_id):
        archivo = self.nombre_archivo_documento(tipo, num, cliente, doc_id)
        folder = get_pdf_path()
        if folder and not os.path.isfile(os.path.join(folder, archivo)):
            archivo = self.nombre_archivo_documento(tipo, num, cliente)
        self.abrir_archivo_pdf(archivo)

    def abrir_archivo_pdf(self, ruta):
        try:
            pdf_folder = get_pdf_path()
            if pdf_folder:
                ruta_completa = os.path.join(pdf_folder, os.path.basename(ruta))
                if not os.path.isfile(ruta_completa):
                    raise FileNotFoundError("El PDF no se encuentra en la carpeta configurada. "
                                            "Revisa Configuración o selecciona Regenerar PDF.")
                if platform.system() == "Windows":
                    os.startfile(ruta_completa)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo abrir el archivo:\n{e}")

    def nombre_archivo_documento(self, tipo_doc, num_doc, nombre_cliente, doc_id=None):
        prefijo = "Presupuesto" if tipo_doc == "PRESUPUESTO" else "Factura"
        numero_limpio = re.sub(r'[<>:"/\\|?*]', "_", str(num_doc)).strip()
        cliente_limpio = re.sub(r'[<>:"/\\|?* ]', "_", str(nombre_cliente)).strip()
        if doc_id is not None:
            return f"{prefijo}_{numero_limpio[:80]}_ID{doc_id}.pdf"
        return f"{prefijo}_{numero_limpio}_{cliente_limpio}.pdf"

    def get_formato_clientes_combo(self):
        clientes = self.db.get_clientes()
        if not clientes: return ["No hay clientes"], {}
        lista, dic = [], {}
        for c in sorted(clientes, key=lambda x: x[1].lower()):
            display = f"[{c[0]}] {c[1].upper()} - {c[2]}"
            lista.append(display)
            dic[display] = {
                "id": c[0], "nombre": c[1].upper(), "nif": c[2], "direccion": c[3], 
                "email": c[4] if len(c)>4 else "", "telefono": c[5] if len(c)>5 else ""
            }
        return lista, dic