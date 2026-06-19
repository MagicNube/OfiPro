from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QComboBox, QStackedWidget, QMessageBox, QDialog, QLabel, QTextEdit, QFrame
from PyQt6.QtCore import Qt
from datetime import datetime
import os
from pdf.pdf_generator import PDFGenerator

class NumericItem(QTableWidgetItem):
    def __init__(self, text, val):
        super().__init__(text)
        self.val = val

    def __lt__(self, other):
        if isinstance(other, NumericItem):
            return self.val < other.val
        return super().__lt__(other)

class PresupuestosView(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.db = app.db
        self.dict_clientes = {}
        self.id_edicion_actual = None
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.stacked = QStackedWidget()
        self.layout.addWidget(self.stacked)
        
        self.list_widget = QWidget()
        self.setup_list_frame()
        self.stacked.addWidget(self.list_widget)
        
        self.editor_widget = QWidget()
        self.setup_editor_frame()
        self.stacked.addWidget(self.editor_widget)

    def format_number(self, value):
        return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def format_currency(self, value):
        return f"{self.format_number(value)} EUR"

    def parse_float(self, val_str):
        if not val_str: return 0.0
        val_str = str(val_str).strip()
        if "," in val_str and "." in val_str:
            val_str = val_str.replace(".", "").replace(",", ".")
        elif "," in val_str:
            val_str = val_str.replace(",", ".")
        try:
            return float(val_str)
        except ValueError:
            return 0.0

    def crear_separador(self):
        sep = QFrame()
        sep.setFixedWidth(1)
        sep.setStyleSheet("background-color: #CBD5E1; margin: 4px 10px;")
        return sep

    def setup_list_frame(self):
        layout = QVBoxLayout(self.list_widget)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        ribbon = QHBoxLayout()
        self.btn_crear = QPushButton("Nuevo Presupuesto")
        self.btn_crear.setProperty("class", "primary")
        self.btn_editar = QPushButton("Editar")
        self.btn_borrar = QPushButton("Borrar")
        self.btn_pdf = QPushButton("Abrir PDF")
        self.btn_regen = QPushButton("Regenerar PDF")
        self.btn_conv = QPushButton("Convertir a Factura")
        self.btn_ver_fac = QPushButton("Ver Factura")
        
        self.search_entry = QLineEdit()
        self.search_entry.setPlaceholderText("Buscar presupuesto...")
        self.search_entry.setFixedWidth(200)
        self.combo_filtro = QComboBox()
        self.combo_filtro.addItems(["Todos", "Pendiente", "Aceptado", "Rechazado"])
        self.combo_filtro.setFixedWidth(120)
        
        ribbon.addWidget(self.btn_crear)
        ribbon.addWidget(self.btn_editar)
        ribbon.addWidget(self.btn_borrar)
        
        ribbon.addWidget(self.crear_separador())
        
        ribbon.addWidget(self.btn_pdf)
        ribbon.addWidget(self.btn_regen)
        
        ribbon.addWidget(self.crear_separador())
        
        ribbon.addWidget(self.btn_conv)
        ribbon.addWidget(self.btn_ver_fac)
        
        ribbon.addStretch()
        
        ribbon.addWidget(self.crear_separador())
        
        ribbon.addWidget(self.combo_filtro)
        ribbon.addWidget(self.search_entry)
        
        layout.addLayout(ribbon)
        
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["Código", "Nº Doc", "Cliente", "Fecha", "Total", "Estado", "Ref. Fac"])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        
        self.btn_crear.clicked.connect(self.mostrar_editor_nuevo)
        self.btn_editar.clicked.connect(self.mostrar_editor_existente)
        self.btn_borrar.clicked.connect(self.borrar_ui)
        self.btn_pdf.clicked.connect(self.abrir_pdf_ui)
        self.btn_regen.clicked.connect(self.regenerar_pdf)
        self.btn_conv.clicked.connect(self.convertir_ui)
        self.btn_ver_fac.clicked.connect(self.ver_factura)
        self.search_entry.textChanged.connect(self.cargar_datos)
        self.combo_filtro.currentTextChanged.connect(self.cargar_datos)
        self.table.itemSelectionChanged.connect(self.toggle_buttons)
        
        self.toggle_buttons()

    def toggle_buttons(self):
        has_selection = len(self.table.selectedItems()) > 0
        self.btn_editar.setEnabled(has_selection)
        self.btn_borrar.setEnabled(has_selection)
        self.btn_pdf.setEnabled(has_selection)
        self.btn_regen.setEnabled(has_selection)
        self.btn_conv.setEnabled(has_selection)
        self.btn_ver_fac.setEnabled(has_selection)

    def setup_editor_frame(self):
        layout = QVBoxLayout(self.editor_widget)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        ribbon = QHBoxLayout()
        self.btn_volver = QPushButton("Volver al Listado")
        self.btn_guardar = QPushButton("Guardar Documento")
        self.btn_guardar.setProperty("class", "primary")
        ribbon.addWidget(self.btn_volver)
        ribbon.addStretch()
        ribbon.addWidget(self.btn_guardar)
        layout.addLayout(ribbon)
        
        cabecera = QHBoxLayout()
        cabecera.setSpacing(10)
        cabecera.setContentsMargins(0, 10, 0, 10)
        
        self.combo_cl = QComboBox()
        self.combo_cl.setMinimumWidth(350)
        self.entry_doc = QLineEdit()
        self.entry_doc.setMaximumWidth(120)
        self.combo_iva = QComboBox()
        self.combo_iva.addItems(["21", "10", "4", "0"])
        self.combo_estado = QComboBox()
        self.combo_estado.addItems(["Pendiente", "Aceptado", "Rechazado"])
        
        cabecera.addWidget(QLabel("Cliente:"))
        cabecera.addWidget(self.combo_cl)
        cabecera.addSpacing(30)
        cabecera.addWidget(QLabel("Nº Doc:"))
        cabecera.addWidget(self.entry_doc)
        cabecera.addSpacing(15)
        cabecera.addWidget(QLabel("% IVA:"))
        cabecera.addWidget(self.combo_iva)
        cabecera.addSpacing(15)
        cabecera.addWidget(QLabel("Estado:"))
        cabecera.addWidget(self.combo_estado)
        cabecera.addStretch()
        layout.addLayout(cabecera)
        
        toolbar_lineas = QHBoxLayout()
        self.btn_add_linea = QPushButton("+ Añadir Línea")
        self.btn_del_linea = QPushButton("x Borrar Línea")
        self.btn_del_linea.setProperty("class", "danger")
        toolbar_lineas.addWidget(self.btn_add_linea)
        toolbar_lineas.addWidget(self.btn_del_linea)
        toolbar_lineas.addStretch()
        layout.addLayout(toolbar_lineas)
        
        self.lines_table = QTableWidget(0, 5)
        self.lines_table.setHorizontalHeaderLabels(["Descripción (Admite varios párrafos)", "Cantidad", "Precio U.", "Dto %", "Importe"])
        self.lines_table.setAlternatingRowColors(True)
        self.lines_table.verticalHeader().setVisible(False)
        self.lines_table.verticalHeader().setDefaultSectionSize(70)
        
        header = self.lines_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.lines_table.setColumnWidth(1, 100)
        self.lines_table.setColumnWidth(2, 120)
        self.lines_table.setColumnWidth(3, 100)
        self.lines_table.setColumnWidth(4, 150)
        layout.addWidget(self.lines_table)
        
        self.btn_volver.clicked.connect(self.mostrar_listado)
        self.btn_add_linea.clicked.connect(self.agregar_fila)
        self.btn_del_linea.clicked.connect(self.borrar_fila)
        self.btn_guardar.clicked.connect(self.ejecutar_guardado)

    def cargar_datos(self):
        query = self.search_entry.text()
        filtro = self.combo_filtro.currentText()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for row_idx, d in enumerate(self.db.get_documentos_lista("PRESUPUESTO", filtro, query)):
            self.table.insertRow(row_idx)
            self.table.setItem(row_idx, 0, NumericItem(str(d[0]), d[0]))
            self.table.setItem(row_idx, 1, QTableWidgetItem(str(d[1])))
            self.table.setItem(row_idx, 2, QTableWidgetItem(d[2].upper()))
            try:
                ts = datetime.strptime(d[3], "%d/%m/%Y").timestamp()
            except:
                ts = 0
            self.table.setItem(row_idx, 3, NumericItem(d[3], ts))
            self.table.setItem(row_idx, 4, NumericItem(self.format_currency(d[4]), d[4]))
            self.table.setItem(row_idx, 5, QTableWidgetItem(str(d[5])))
            self.table.setItem(row_idx, 6, QTableWidgetItem(str(d[6] if d[6] else "")))
        self.table.setSortingEnabled(True)

    def mostrar_listado(self):
        self.id_edicion_actual = None
        self.stacked.setCurrentIndex(0)
        self.cargar_datos()

    def mostrar_editor_nuevo(self):
        self.id_edicion_actual = None
        nombres_cl, self.dict_clientes = self.app.get_formato_clientes_combo()
        self.combo_cl.clear()
        self.combo_cl.addItems(nombres_cl)
        self.combo_estado.setCurrentText("Pendiente")
        self.combo_iva.setCurrentText("21")
        self.lines_table.setRowCount(0)
        self.entry_doc.clear()
        self.entry_doc.setReadOnly(False)
        self.agregar_fila()
        self.stacked.setCurrentIndex(1)

    def mostrar_editor_existente(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        
        self.id_edicion_actual = int(datos[0])
        cab, lin, c_raw = self.db.get_presupuesto_completo(self.id_edicion_actual)
        if not cab: return

        nombres_cl, self.dict_clientes = self.app.get_formato_clientes_combo()
        self.combo_cl.clear()
        self.combo_cl.addItems(nombres_cl)
        
        target_str = f"[{c_raw[0]}] {c_raw[1].upper()} - {c_raw[2]}"
        idx = self.combo_cl.findText(target_str)
        if idx >= 0: self.combo_cl.setCurrentIndex(idx)
        
        self.entry_doc.setText(cab[2])
        self.entry_doc.setReadOnly(True) 
        
        iva_str = str(int(cab[6]))
        if self.combo_iva.findText(iva_str) >= 0:
            self.combo_iva.setCurrentText(iva_str)
            
        estado_str = cab[8] if cab[8] else "Pendiente"
        if self.combo_estado.findText(estado_str) >= 0:
            self.combo_estado.setCurrentText(estado_str)
            
        self.lines_table.setRowCount(0)
        for l in lin:
            row = self.lines_table.rowCount()
            self.agregar_fila()
            desc_widget = self.lines_table.cellWidget(row, 0)
            cant_widget = self.lines_table.cellWidget(row, 1)
            prec_widget = self.lines_table.cellWidget(row, 2)
            dto_widget = self.lines_table.cellWidget(row, 3)
            
            desc_widget.setPlainText(str(l[2]))
            cant_widget.setText(f"{l[3]:g}".replace(".", ","))
            prec_widget.setText(f"{l[4]:.2f}".replace(".", ","))
            dto_widget.setText(f"{l[6]:g}".replace(".", ",") if len(l)>6 and l[6] else "")
            
        if self.lines_table.rowCount() == 0:
            self.agregar_fila()
            
        self.stacked.setCurrentIndex(1)

    def agregar_fila(self):
        row = self.lines_table.rowCount()
        self.lines_table.insertRow(row)

        desc_edit = QTextEdit()
        desc_edit.setStyleSheet("border: none; background-color: transparent;")
        self.lines_table.setCellWidget(row, 0, desc_edit)

        cant_edit = QLineEdit()
        cant_edit.setStyleSheet("border: none; background-color: transparent;")
        self.lines_table.setCellWidget(row, 1, cant_edit)

        prec_edit = QLineEdit()
        prec_edit.setStyleSheet("border: none; background-color: transparent;")
        self.lines_table.setCellWidget(row, 2, prec_edit)

        dto_edit = QLineEdit()
        dto_edit.setStyleSheet("border: none; background-color: transparent;")
        self.lines_table.setCellWidget(row, 3, dto_edit)

        imp_lbl = QLabel(self.format_currency(0.0))
        imp_lbl.setStyleSheet("font-weight: bold; padding-left: 10px;")
        self.lines_table.setCellWidget(row, 4, imp_lbl)

        def calcular():
            c = self.parse_float(cant_edit.text())
            p = self.parse_float(prec_edit.text())
            d = self.parse_float(dto_edit.text())
            tot = (c * p) * (1 - (d/100.0))
            imp_lbl.setText(self.format_currency(tot))

        cant_edit.textChanged.connect(calcular)
        prec_edit.textChanged.connect(calcular)
        dto_edit.textChanged.connect(calcular)

    def borrar_fila(self):
        row = self.lines_table.currentRow()
        if row >= 0:
            self.lines_table.removeRow(row)

    def ejecutar_guardado(self):
        # 1. Validación de cabecera
        cl_sel = self.combo_cl.currentText()
        if not cl_sel or cl_sel == "No hay clientes":
            QMessageBox.warning(self, "Atención", "Debes seleccionar un cliente.")
            return
            
        num = self.entry_doc.text().strip()
        if not num:
            QMessageBox.warning(self, "Atención", "El número de documento es obligatorio.")
            return
        
        if not self.id_edicion_actual and self.db.documento_existe("PRESUPUESTO", num):
            QMessageBox.critical(self, "Error", "Ya existe un presupuesto con ese número.")
            return
            
        c_db = self.dict_clientes[cl_sel]
        items, l_db = [], []
        subt = 0.0
        
        # 2. Validación de líneas
        hay_lineas = False
        try:
            for row in range(self.lines_table.rowCount()):
                desc_widget = self.lines_table.cellWidget(row, 0)
                cant_widget = self.lines_table.cellWidget(row, 1)
                prec_widget = self.lines_table.cellWidget(row, 2)
                
                d_str = desc_widget.toPlainText().strip()
                c = self.parse_float(cant_widget.text())
                p = self.parse_float(prec_widget.text())
                dt = self.parse_float(self.lines_table.cellWidget(row, 3).text())
                
                if not d_str and c == 0 and p == 0: continue
                
                if not d_str:
                    QMessageBox.warning(self, "Error", f"La fila {row+1} no tiene descripción.")
                    return
                if c <= 0 or p <= 0:
                    QMessageBox.warning(self, "Error", f"La fila {row+1} tiene datos económicos inválidos.")
                    return
                    
                hay_lineas = True
                imp = round((c * p) * (1 - (dt/100.0)), 2)
                subt += imp
                
                items.append({'referencia': '', 'descripcion': d_str, 'cantidad': f"{c:g}".replace(".", ","), 'precio': self.format_number(p), 'dto': f"{dt:g}".replace(".", ",") + "%" if dt>0 else "", 'importe': self.format_number(imp)})
                l_db.append({'descripcion': d_str, 'cantidad': c, 'precio_unitario': p, 'descuento': dt, 'importe': imp})
                
            if not hay_lineas:
                QMessageBox.warning(self, "Error", "El documento debe tener al menos una línea válida.")
                return
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error procesando los datos: {str(e)}")
            return
            
        # 3. Guardado
        iva = float(self.combo_iva.currentText())
        cuota = round(subt * (iva / 100), 2)
        tot = round(subt + cuota, 2)
        estado_doc = self.combo_estado.currentText()
        f_act = datetime.now().strftime("%d/%m/%Y")
        
        try:
            if self.id_edicion_actual:
                cab, _, _ = self.db.get_presupuesto_completo(self.id_edicion_actual)
                f_act = cab[3] if cab else f_act 
                self.db.eliminar_documento(self.id_edicion_actual)
                
            self.db.insert_documento("PRESUPUESTO", num, f_act, c_db["id"], subt, iva, tot, l_db)
            
            ultimo_id = None
            for d in self.db.get_documentos_lista("PRESUPUESTO", "Todos", num):
                if d[1] == num: ultimo_id = d[0]; break
            if ultimo_id: self.db.actualizar_estado_general(ultimo_id, estado_doc)
            
            archivo = self.app.nombre_archivo_documento("PRESUPUESTO", num, c_db["nombre"])
            PDFGenerator(archivo).generate("PRESUPUESTO", num, f_act, c_db, items, subt, iva, cuota, tot)
            self.app.abrir_archivo_pdf(os.path.abspath(archivo))
            QMessageBox.information(self, "Éxito", "Documento guardado correctamente.")
        except Exception as e:
            QMessageBox.critical(self, "Error de Sistema", str(e))
            return
        self.mostrar_listado()
        
    def obtener_seleccionado(self):
        sel = self.table.selectedItems()
        if not sel: return None
        return [self.table.item(sel[0].row(), i).text() for i in range(7)]

    def borrar_ui(self):
        datos = self.obtener_seleccionado()
        if datos and QMessageBox.question(self, "Confirmar", f"¿Eliminar documento {datos[1]}?") == QMessageBox.StandardButton.Yes:
            self.db.eliminar_documento(int(datos[0]))
            self.cargar_datos()

    def cambiar_estado_ui(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        dialog = QDialog(self)
        dialog.setWindowTitle("Estado")
        dialog.setFixedSize(300, 150)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        
        cb = QComboBox()
        cb.addItems(["Pendiente", "Aceptado", "Rechazado"])
        cb.setCurrentText(datos[5])
        layout.addWidget(QLabel("Nuevo estado:"))
        layout.addWidget(cb)
        layout.addStretch()
        
        btn = QPushButton("Guardar")
        btn.setProperty("class", "primary")
        btn.clicked.connect(lambda: self._guardar_estado(int(datos[0]), cb.currentText(), dialog))
        layout.addWidget(btn)
        dialog.exec()

    def _guardar_estado(self, doc_id, estado, dialog):
        self.db.actualizar_estado_general(doc_id, estado)
        dialog.accept()
        self.cargar_datos()

    def abrir_pdf_ui(self):
        datos = self.obtener_seleccionado()
        if datos: self.app.abrir_archivo_pdf(os.path.abspath(self.app.nombre_archivo_documento("PRESUPUESTO", str(datos[1]), datos[2])))

    def regenerar_pdf(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        cab, lin, c_raw = self.db.get_presupuesto_completo(int(datos[0]))
        if not c_raw: return
        cl_dict = {'id': c_raw[0], 'nombre': c_raw[1].upper(), 'nif': c_raw[2], 'direccion': c_raw[3], 'email': c_raw[4] if len(c_raw)>4 else "", 'telefono': c_raw[5] if len(c_raw)>5 else ""}
        items = [{'referencia': '', 'descripcion': l[2], 'cantidad': f"{l[3]:g}".replace(".", ","), 'precio': self.format_number(l[4]), 'dto': f"{l[6]:g}".replace(".", ",") + "%" if len(l)>6 and l[6]>0 else "", 'importe': self.format_number(l[5])} for l in lin]
        subt, iva, tot = cab[5], cab[6], cab[7]
        cuota = subt * (iva/100)
        archivo = self.app.nombre_archivo_documento("PRESUPUESTO", str(datos[1]), cl_dict["nombre"])
        PDFGenerator(archivo).generate("PRESUPUESTO", str(datos[1]), cab[3], cl_dict, items, subt, iva, cuota, tot)
        self.app.abrir_archivo_pdf(os.path.abspath(archivo))

    def convertir_ui(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        if datos[5] == "Aceptado" and datos[6]:
            QMessageBox.warning(self, "Aviso", "Presupuesto ya convertido.")
            return
            
        dialog = QDialog(self)
        dialog.setWindowTitle("Facturar")
        dialog.setFixedSize(350, 180)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        
        e_fac = QLineEdit(datos[1])
        layout.addWidget(QLabel("Número Asignado:"))
        layout.addWidget(e_fac)
        layout.addStretch()
        
        btn = QPushButton("Convertir")
        btn.setProperty("class", "primary")
        
        def ejecutar():
            num = e_fac.text().strip()
            if not num: return
            try:
                cab, lin, c_raw = self.db.get_presupuesto_completo(int(datos[0]))
                if not c_raw: raise ValueError("Cliente no localizado.")
                cl_dict = {'id': c_raw[0], 'nombre': c_raw[1].upper(), 'nif': c_raw[2], 'direccion': c_raw[3], 'email': c_raw[4] if len(c_raw)>4 else "", 'telefono': c_raw[5] if len(c_raw)>5 else ""}
                items, l_db = [], []
                for l in lin:
                    dto = l[6] if len(l)>6 and l[6] else 0.0
                    items.append({'referencia': '', 'descripcion': l[2], 'cantidad': f"{l[3]:g}".replace(".", ","), 'precio': self.format_number(l[4]), 'dto': f"{dto:g}".replace(".", ",") + "%" if dto>0 else "", 'importe': self.format_number(l[5])})
                    l_db.append({'descripcion': l[2], 'cantidad': l[3], 'precio_unitario': l[4], 'descuento': dto, 'importe': l[5]})
                subt, iva = cab[5], cab[6]
                cuota = subt * (iva/100)
                tot = subt + cuota
                f_act = datetime.now().strftime("%d/%m/%Y")
                archivo = self.app.nombre_archivo_documento("FACTURA", num, cl_dict["nombre"])
                PDFGenerator(archivo).generate("FACTURA", num, f_act, cl_dict, items, subt, iva, cuota, tot)
                self.db.convertir_presupuesto_a_factura(int(datos[0]), num, f_act, l_db)
                self.app.abrir_archivo_pdf(os.path.abspath(archivo))
                dialog.accept()
                self.cargar_datos()
            except Exception as e:
                QMessageBox.critical(dialog, "Error", str(e))
                
        btn.clicked.connect(ejecutar)
        layout.addWidget(btn)
        dialog.exec()

    def ver_factura(self):
        datos = self.obtener_seleccionado()
        if not datos or not datos[6]: return
        self.app.btn_group.button(2).setChecked(True)
        self.app.show_view(2)
        f_view = self.app.facturas_view
        f_view.search_entry.setText(datos[6])