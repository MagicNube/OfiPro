from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QComboBox, QStackedWidget, QMessageBox, QDialog, QLabel, QFrame, QDateEdit
from PyQt6.QtCore import Qt, QDate
from datetime import datetime
from decimal import Decimal
from ui.description_editor import DescriptionCell
from money import decimal_value, line_amount, totals, stored_tax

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
        
        
        ribbon.addStretch()
        
        ribbon.addWidget(self.crear_separador())
        
        filtros = QHBoxLayout()
        filtros.addWidget(self.btn_conv)
        filtros.addWidget(self.btn_ver_fac)
        filtros.addStretch()
        filtros.addWidget(self.combo_filtro)
        filtros.addWidget(self.search_entry)
        
        layout.addLayout(ribbon)
        layout.addLayout(filtros)
        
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
        self.entry_doc.setToolTip("Número sugerido automáticamente. Puedes cambiarlo al crear el documento.")
        self.entry_doc.setMaximumWidth(180)
        self.fecha_edit = QDateEdit(QDate.currentDate())
        self.fecha_edit.setDisplayFormat("dd/MM/yyyy")
        self.fecha_edit.setCalendarPopup(True)
        self.fecha_edit.setMinimumWidth(132)
        self.fecha_edit.setMaximumWidth(170)
        self.combo_iva = QComboBox()
        self.combo_iva.addItems(["21", "10", "4", "0"])
        self.combo_estado = QComboBox()
        self.combo_estado.addItems(["Pendiente", "Aceptado", "Rechazado"])
        
        cabecera.addWidget(QLabel("Cliente:"))
        cabecera.addWidget(self.combo_cl)
        cabecera.addSpacing(30)
        cabecera.addWidget(QLabel("Nº Doc:"))
        cabecera.addWidget(self.entry_doc)
        cabecera.addStretch()
        layout.addLayout(cabecera)

        datos_documento = QHBoxLayout()
        datos_documento.setSpacing(10)
        datos_documento.addWidget(QLabel("Fecha:"))
        datos_documento.addWidget(self.fecha_edit)
        datos_documento.addSpacing(20)
        datos_documento.addWidget(QLabel("% IVA:"))
        datos_documento.addWidget(self.combo_iva)
        datos_documento.addSpacing(20)
        datos_documento.addWidget(QLabel("Estado:"))
        datos_documento.addWidget(self.combo_estado)
        datos_documento.addStretch()
        layout.addLayout(datos_documento)

        toolbar_lineas = QHBoxLayout()
        self.btn_add_linea = QPushButton("+ Añadir Línea")
        self.btn_del_linea = QPushButton("x Borrar Línea")
        self.btn_del_linea.setProperty("class", "danger")
        toolbar_lineas.addWidget(self.btn_add_linea)
        toolbar_lineas.addWidget(self.btn_del_linea)
        toolbar_lineas.addStretch()
        layout.addLayout(toolbar_lineas)
        
        self.lines_table = QTableWidget(0, 5)
        self.lines_table.setHorizontalHeaderLabels(["Descripción", "Cantidad", "Precio U.", "Dto %", "Importe"])
        self.lines_table.setAlternatingRowColors(True)
        self.lines_table.verticalHeader().setVisible(False)
        self.lines_table.verticalHeader().setDefaultSectionSize(116)
        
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
        self.entry_doc.setText(self.db.siguiente_numero("PRESUPUESTO"))
        self.entry_doc.setReadOnly(False)
        self.fecha_edit.setDate(QDate.currentDate())
        self.agregar_fila()
        self.stacked.setCurrentIndex(1)

    def mostrar_editor_existente(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        
        self.id_edicion_actual = int(datos[0])
        cab, lin, c_raw = self.db.get_presupuesto_completo(self.id_edicion_actual)
        if not cab: return
        if cab[9]:
            self.id_edicion_actual = None
            QMessageBox.warning(self, "Aviso", "El presupuesto ya está facturado y no se puede editar.")
            return

        nombres_cl, self.dict_clientes = self.app.get_formato_clientes_combo()
        self.combo_cl.clear()
        self.combo_cl.addItems(nombres_cl)
        
        target_str = f"[{c_raw[0]}] {c_raw[1].upper()} - {c_raw[2]}"
        idx = self.combo_cl.findText(target_str)
        if idx >= 0: self.combo_cl.setCurrentIndex(idx)
        
        self.entry_doc.setText(cab[2])
        self.entry_doc.setReadOnly(True)
        fecha = QDate.fromString(cab[3], "dd/MM/yyyy")
        if not fecha.isValid():
            QMessageBox.warning(self, "Fecha no válida",
                                "La fecha guardada no es válida. Selecciona la fecha correcta antes de guardar.")
            fecha = QDate.currentDate()
        self.fecha_edit.setDate(fecha)
        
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

        desc_edit = DescriptionCell()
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
            try:
                c = decimal_value(cant_edit.text())
                p = decimal_value(prec_edit.text())
                d = decimal_value(dto_edit.text(), optional=True)
                imp_lbl.setText(self.format_currency(line_amount(c, p, d)))
            except (ValueError, ArithmeticError):
                imp_lbl.setText("—")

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
        subt = Decimal("0")
        
        # 2. Validación de líneas
        hay_lineas = False
        try:
            for row in range(self.lines_table.rowCount()):
                desc_widget = self.lines_table.cellWidget(row, 0)
                cant_widget = self.lines_table.cellWidget(row, 1)
                prec_widget = self.lines_table.cellWidget(row, 2)
                
                d_str = desc_widget.toPlainText().strip()
                if not any((d_str, cant_widget.text().strip(), prec_widget.text().strip(),
                            self.lines_table.cellWidget(row, 3).text().strip())):
                    continue
                if not d_str:
                    raise ValueError(f"La fila {row+1} no tiene descripción.")
                try:
                    c = decimal_value(cant_widget.text())
                    p = decimal_value(prec_widget.text())
                    dt = decimal_value(self.lines_table.cellWidget(row, 3).text(), optional=True)
                    imp = line_amount(c, p, dt)
                except (ValueError, ArithmeticError) as e:
                    raise ValueError(f"Fila {row+1}: {e}") from e
                hay_lineas = True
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
        iva = decimal_value(self.combo_iva.currentText())
        cuota, tot = totals(subt, iva)
        estado_doc = self.combo_estado.currentText()
        f_act = self.fecha_edit.date().toString("dd/MM/yyyy")
        
        try:
            if self.id_edicion_actual:
                doc_id = self.id_edicion_actual
                self.db.actualizar_presupuesto(doc_id, c_db["id"],
                                                subt, iva, tot, l_db, estado_doc, fecha=f_act)
            else:
                doc_id = self.db.insert_documento("PRESUPUESTO", num, f_act, c_db["id"],
                                         subt, iva, tot, l_db, estado_doc)
        except Exception as e:
            QMessageBox.critical(self, "Error de Sistema", str(e))
            return
        self.app.exportar_pdf("PRESUPUESTO", num, f_act, c_db, items, subt, iva, cuota, tot, doc_id)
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
        if datos: self.app.abrir_pdf_documento("PRESUPUESTO", str(datos[1]), datos[2], int(datos[0]))

    def regenerar_pdf(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        cab, lin, c_raw = self.db.get_presupuesto_completo(int(datos[0]))
        if not c_raw: return
        cl_dict = {'id': c_raw[0], 'nombre': c_raw[1].upper(), 'nif': c_raw[2], 'direccion': c_raw[3], 'email': c_raw[4] if len(c_raw)>4 else "", 'telefono': c_raw[5] if len(c_raw)>5 else ""}
        items = [{'referencia': '', 'descripcion': l[2], 'cantidad': f"{l[3]:g}".replace(".", ","), 'precio': self.format_number(l[4]), 'dto': f"{l[6]:g}".replace(".", ",") + "%" if len(l)>6 and l[6]>0 else "", 'importe': self.format_number(l[5])} for l in lin]
        subt, iva, tot = cab[5], cab[6], cab[7]
        cuota = stored_tax(subt, tot)
        self.app.exportar_pdf("PRESUPUESTO", str(datos[1]), cab[3], cl_dict, items, subt, iva, cuota, tot, int(datos[0]))

    def convertir_ui(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        if datos[6]:
            QMessageBox.warning(self, "Aviso", "Presupuesto ya convertido.")
            return
            
        dialog = QDialog(self)
        dialog.setWindowTitle("Facturar")
        dialog.setFixedSize(350, 180)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        
        e_fac = QLineEdit(self.db.siguiente_numero("FACTURA"))
        layout.addWidget(QLabel("Número de factura (sugerido):"))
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
                subt, iva, tot = cab[5], cab[6], cab[7]
                cuota = stored_tax(subt, tot)
                f_act = datetime.now().strftime("%d/%m/%Y")
                doc_id = self.db.convertir_presupuesto_a_factura(int(datos[0]), num, f_act, l_db)
                self.app.exportar_pdf("FACTURA", num, f_act, cl_dict, items, subt, iva, cuota, tot, doc_id)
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
