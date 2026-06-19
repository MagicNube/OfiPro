from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QDialog, QLabel, QMessageBox, QFormLayout, QFrame
from PyQt6.QtCore import Qt

class NumericItem(QTableWidgetItem):
    def __init__(self, text, val):
        super().__init__(text)
        self.val = val

    def __lt__(self, other):
        if isinstance(other, NumericItem):
            return self.val < other.val
        return super().__lt__(other)

class ClientesView(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.db = app.db
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        ribbon = QHBoxLayout()
        self.btn_crear = QPushButton("Crear Cliente")
        self.btn_crear.setProperty("class", "primary")
        self.btn_editar = QPushButton("Editar")
        self.btn_borrar = QPushButton("Borrar")
        self.btn_presupuesto = QPushButton("Generar Presupuesto")
        
        self.search_entry = QLineEdit()
        self.search_entry.setPlaceholderText("Buscar cliente...")
        self.search_entry.setFixedWidth(300)

        ribbon.addWidget(self.btn_crear)
        ribbon.addWidget(self.btn_editar)
        ribbon.addWidget(self.btn_borrar)
        
        ribbon.addWidget(self.crear_separador())
        
        ribbon.addWidget(self.btn_presupuesto)
        
        ribbon.addStretch()
        
        ribbon.addWidget(self.crear_separador())
        ribbon.addWidget(self.search_entry)
        
        layout.addLayout(ribbon)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Código", "Nombre Fiscal", "NIF", "Dirección", "Teléfono", "Email"])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 80)
        self.table.setColumnWidth(2, 120)
        self.table.setColumnWidth(4, 120)
        self.table.setColumnWidth(5, 200)

        layout.addWidget(self.table)

        self.btn_crear.clicked.connect(self.abrir_formulario)
        self.btn_editar.clicked.connect(self.editar_ui)
        self.btn_borrar.clicked.connect(self.borrar_ui)
        self.btn_presupuesto.clicked.connect(self.crear_presupuesto)
        self.search_entry.textChanged.connect(self.cargar_datos)
        self.table.itemSelectionChanged.connect(self.toggle_buttons)
        
        self.toggle_buttons()

    def crear_separador(self):
        sep = QFrame()
        sep.setFixedWidth(1)
        sep.setStyleSheet("background-color: #CBD5E1; margin: 4px 10px;")
        return sep

    def toggle_buttons(self):
        has_selection = len(self.table.selectedItems()) > 0
        self.btn_editar.setEnabled(has_selection)
        self.btn_borrar.setEnabled(has_selection)
        self.btn_presupuesto.setEnabled(has_selection)

    def cargar_datos(self):
        query = self.search_entry.text()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for row_idx, c in enumerate(self.db.get_clientes(query)):
            self.table.insertRow(row_idx)
            self.table.setItem(row_idx, 0, NumericItem(str(c[0]), c[0]))
            self.table.setItem(row_idx, 1, QTableWidgetItem(c[1].upper()))
            self.table.setItem(row_idx, 2, QTableWidgetItem(c[2]))
            self.table.setItem(row_idx, 3, QTableWidgetItem(c[3]))
            self.table.setItem(row_idx, 4, QTableWidgetItem(c[5] if len(c)>5 else ""))
            self.table.setItem(row_idx, 5, QTableWidgetItem(c[4] if len(c)>4 else ""))
        self.table.setSortingEnabled(True)

    def obtener_seleccionado(self):
        selected = self.table.selectedItems()
        if not selected:
            return None
        row = selected[0].row()
        return [self.table.item(row, i).text() for i in range(6)]

    def editar_ui(self):
        datos = self.obtener_seleccionado()
        if datos:
            self.abrir_formulario(datos)

    def borrar_ui(self):
        datos = self.obtener_seleccionado()
        if datos:
            resp = QMessageBox.question(self, "Confirmar", f"¿Borrar al cliente {datos[1]}?")
            if resp == QMessageBox.StandardButton.Yes:
                if not self.db.delete_cliente(int(datos[0])):
                    QMessageBox.critical(self, "Error", "Este cliente tiene documentos asociados.")
                self.cargar_datos()

    def crear_presupuesto(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        self.app.btn_group.button(1).setChecked(True)
        self.app.show_view(1)
        p_view = self.app.presupuestos_view
        p_view.mostrar_editor_nuevo()
        target_str = f"[{datos[0]}] {datos[1]} - {datos[2]}"
        idx = p_view.combo_cl.findText(target_str)
        if idx >= 0:
            p_view.combo_cl.setCurrentIndex(idx)

    def abrir_formulario(self, datos=None):
        dialog = QDialog(self)
        dialog.setWindowTitle("Ficha de Cliente" if not datos else "Editar Cliente")
        dialog.setFixedSize(500, 360)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(15)
        
        e_nom = QLineEdit(datos[1] if datos else "")
        e_nif = QLineEdit(datos[2] if datos else "")
        e_dir = QLineEdit(datos[3] if datos else "")
        e_tel = QLineEdit(datos[4] if datos else "")
        e_eml = QLineEdit(datos[5] if datos else "")
        
        form_layout.addRow("Nombre Fiscal:", e_nom)
        form_layout.addRow("NIF / CIF:", e_nif)
        form_layout.addRow("Dirección:", e_dir)
        form_layout.addRow("Teléfono:", e_tel)
        form_layout.addRow("Email:", e_eml)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        btn_guardar = QPushButton("Guardar Datos")
        btn_guardar.setProperty("class", "primary")
        
        def guardar():
            if not e_nom.text().strip() or not e_nif.text().strip() or not e_dir.text().strip():
                QMessageBox.warning(dialog, "Incompleto", "Nombre, NIF y Dirección son obligatorios.")
                return
            if datos:
                self.db.update_cliente(int(datos[0]), e_nom.text(), e_nif.text(), e_dir.text(), e_eml.text(), e_tel.text())
            else:
                self.db.insert_cliente(e_nom.text(), e_nif.text(), e_dir.text(), e_eml.text(), e_tel.text())
            dialog.accept()
            self.cargar_datos()
            
        btn_guardar.clicked.connect(guardar)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(btn_guardar)
        layout.addLayout(button_layout)
        
        dialog.exec()