import customtkinter as ctk
import tkinter.ttk as ttk
from tkinter import messagebox
from datetime import datetime
import os
from pdf.pdf_generator import PDFGenerator

class PresupuestosView(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.app = app
        self.db = app.db
        
        self.list_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.editor_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.en_editor = False
        
        self.setup_list_frame()
        self.setup_editor_frame()
        self.mostrar_listado()

    def build_ribbon(self):
        for widget in self.app.ribbon_frame.winfo_children():
            widget.destroy()
            
        container = ctk.CTkFrame(self.app.ribbon_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)
        
        if self.en_editor:
            grp_editor = ctk.CTkFrame(container, fg_color="transparent")
            grp_editor.pack(side="left", padx=20, pady=25)
            self.app.create_ribbon_button(grp_editor, "‹ Volver al listado", self.mostrar_listado).pack(side="left")
        else:
            grp_acciones = ctk.CTkFrame(container, fg_color="transparent")
            grp_acciones.pack(side="left", padx=10, pady=25)
            self.app.create_ribbon_button(grp_acciones, "Crear", self.mostrar_editor).pack(side="left", padx=5)
            self.app.create_ribbon_button(grp_acciones, "Editar Estado", self.cambiar_estado_ui).pack(side="left", padx=5)
            self.app.create_ribbon_button(grp_acciones, "❌ Borrar", self.borrar_ui, text_color="#C43D3D").pack(side="left", padx=5)
            
            ctk.CTkFrame(container, width=1, fg_color="#AEC9E4").pack(side="left", fill="y", pady=15)
            
            grp_pdf = ctk.CTkFrame(container, fg_color="transparent")
            grp_pdf.pack(side="left", padx=10, pady=25)
            self.app.create_ribbon_button(grp_pdf, "Abrir PDF", self.abrir_pdf_ui).pack(side="left", padx=5)
            self.app.create_ribbon_button(grp_pdf, "Re-Generar PDF", self.regenerar_pdf).pack(side="left", padx=5)
            
            ctk.CTkFrame(container, width=1, fg_color="#AEC9E4").pack(side="left", fill="y", pady=15)
            
            grp_conv = ctk.CTkFrame(container, fg_color="transparent")
            grp_conv.pack(side="left", padx=10, pady=25)
            self.app.create_ribbon_button(grp_conv, "A Factura", self.convertir_ui).pack(side="left", padx=5)
            self.app.create_ribbon_button(grp_conv, "Ver Factura", self.ver_factura).pack(side="left", padx=5)
            
            grp_buscar = ctk.CTkFrame(container, fg_color="transparent")
            grp_buscar.pack(side="right", padx=20, pady=25)
            self.search_entry = ctk.CTkEntry(grp_buscar, placeholder_text="Buscar documento...", width=200, height=36, border_color="#AEC9E4", fg_color="#FFFFFF")
            self.search_entry.pack(side="right", padx=(10, 0))
            self.search_entry.bind("<KeyRelease>", lambda e: self.cargar_datos(self.search_entry.get()))
            
            self.filtro = ctk.StringVar(value="Todos")
            cb = ctk.CTkComboBox(grp_buscar, values=["Todos", "Pendiente", "Aceptado", "Rechazado"], variable=self.filtro, width=120, height=36, border_color="#AEC9E4", command=lambda _: self.cargar_datos())
            cb.pack(side="right")
            ctk.CTkLabel(grp_buscar, text="Filtro:", text_color="#1E3F66", font=("Segoe UI", 12, "bold")).pack(side="right", padx=10)

    def mostrar_listado(self):
        self.en_editor = False
        self.editor_frame.pack_forget()
        self.list_frame.pack(fill="both", expand=True)
        self.build_ribbon()
        self.cargar_datos()

    def mostrar_editor(self):
        self.en_editor = True
        nombres_cl, self.dict_clientes = self.app.get_formato_clientes_combo()
        self.combo_cl.configure(values=nombres_cl)
        self.combo_cl.set(nombres_cl[0] if nombres_cl else "")
        self.list_frame.pack_forget()
        self.editor_frame.pack(fill="both", expand=True)
        self.build_ribbon()

    def setup_list_frame(self):
        content = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = [("id", "Código", 80, "w"), ("num", "Nº Doc", 150, "w"), ("cliente", "Cliente", 350, "w"), ("fecha", "Fecha", 120, "w"), ("total", "Total", 150, "w"), ("estado", "Estado", 150, "w"), ("ref", "Ref. Fac", 150, "w")]
        self.tree = ttk.Treeview(content, columns=[c[0] for c in cols], show="headings", selectmode="browse")
        for cid, text, width, anchor in cols:
            self.tree.heading(cid, text=text, command=lambda _c=cid, _t=text: self.app.sort_column(self.tree, _c, False, _t), anchor=anchor)
            self.tree.column(cid, width=width, anchor=anchor)
            
        scroll = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def cargar_datos(self, search=""):
        if not hasattr(self, 'tree'): return
        for item in self.tree.get_children(): self.tree.delete(item)
        filtro_val = getattr(self, "filtro", ctk.StringVar(value="Todos")).get()
        for d in self.db.get_documentos_lista("PRESUPUESTO", filtro_val, search):
            self.tree.insert("", "end", values=(d[0], d[1], d[2].upper(), d[3], f"{d[4]:.2f} €", d[5], d[6] if d[6] else ""))
        self.app.aplicar_estilo_rayado(self.tree)

    def obtener_seleccionado(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Atención", "Selecciona un presupuesto de la tabla.")
        return self.tree.item(sel[0])['values'] if sel else None

    def abrir_pdf_ui(self):
        datos = self.obtener_seleccionado()
        if datos: 
            cliente_nombre = datos[2]
            self.app.abrir_archivo_pdf(os.path.abspath(self.app.nombre_archivo_documento("PRESUPUESTO", str(datos[1]), cliente_nombre)))

    def borrar_ui(self):
        datos = self.obtener_seleccionado()
        if datos and messagebox.askyesno("Confirmar", f"¿Eliminar definitivamente {datos[1]}?"):
            self.db.eliminar_documento(datos[0])
            self.cargar_datos(getattr(self, "search_entry", ctk.CTkEntry(self)).get())

    def cambiar_estado_ui(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        modal = ctk.CTkToplevel(self.app)
        modal.title("")
        modal.geometry("300x180")
        modal.transient(self.app)
        modal.grab_set()
        modal.configure(fg_color="#F0F4F9")
        
        header = ctk.CTkFrame(modal, fg_color="#1E3F66", corner_radius=0, height=40)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Estado del Presupuesto", text_color="white", font=("Segoe UI", 12, "bold")).pack(pady=8)
        
        cb = ctk.CTkComboBox(modal, values=["Pendiente", "Aceptado", "Rechazado"], width=200, border_color="#AEC9E4", height=32)
        cb.pack(pady=25)
        cb.set(datos[5] if datos[5] in ["Pendiente", "Aceptado", "Rechazado"] else "Pendiente")
        
        def guardar():
            self.db.actualizar_estado_general(datos[0], cb.get())
            modal.destroy()
            self.cargar_datos()
        ctk.CTkButton(modal, text="Guardar", command=guardar, fg_color="#1E3F66", hover_color="#29629E", font=("Segoe UI", 12, "bold"), height=32).pack()

    def regenerar_pdf(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        cab, lin, c_raw = self.db.get_presupuesto_completo(datos[0])
        if not c_raw:
            messagebox.showerror("Error", "El cliente fue eliminado. No se puede regenerar.")
            return
            
        cl_dict = {'id': c_raw[0], 'nombre': c_raw[1].upper(), 'nif': c_raw[2], 'direccion': c_raw[3], 'email': c_raw[4] if len(c_raw)>4 else "", 'telefono': c_raw[5] if len(c_raw)>5 else ""}
        items = []
        for l in lin:
            dto = l[6] if len(l)>6 and l[6] else 0.0
            items.append({'referencia': '', 'descripcion': l[2], 'cantidad': f"{l[3]:g}", 'precio': f"{l[4]:.2f}", 'dto': f"{dto:g}%" if dto>0 else "", 'importe': f"{l[5]:.2f}"})
        
        subt, iva, tot = cab[5], cab[6], cab[7]
        cuota = subt * (iva/100)
        archivo = self.app.nombre_archivo_documento("PRESUPUESTO", str(datos[1]), cl_dict["nombre"])
        
        PDFGenerator(archivo).generate("PRESUPUESTO", str(datos[1]), cab[3], cl_dict, items, subt, iva, cuota, tot)
        self.app.abrir_archivo_pdf(os.path.abspath(archivo))

    def convertir_ui(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        if datos[5] == "Aceptado" and datos[6]:
            messagebox.showwarning("Atención", "Este presupuesto ya se ha convertido a factura.")
            return

        modal = ctk.CTkToplevel(self.app)
        modal.title("")
        modal.geometry("350x200")
        modal.transient(self.app)
        modal.grab_set()
        modal.configure(fg_color="#F0F4F9")
        
        header = ctk.CTkFrame(modal, fg_color="#1E3F66", corner_radius=0, height=40)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Generar Factura", text_color="white", font=("Segoe UI", 12, "bold")).pack(pady=8)

        ctk.CTkLabel(modal, text="Nº de la nueva factura:", font=("Segoe UI", 12, "bold"), text_color="#111827").pack(pady=(20,10))
        e_fac = ctk.CTkEntry(modal, width=220, border_color="#AEC9E4", height=32)
        e_fac.pack(pady=5)
        e_fac.insert(0, str(datos[1]))

        def ejecutar():
            num = e_fac.get().strip()
            if not num: return
            try:
                cab, lin, c_raw = self.db.get_presupuesto_completo(datos[0])
                if not c_raw: raise ValueError("El cliente fue eliminado.")
                
                cl_dict = {'id': c_raw[0], 'nombre': c_raw[1].upper(), 'nif': c_raw[2], 'direccion': c_raw[3], 'email': c_raw[4] if len(c_raw)>4 else "", 'telefono': c_raw[5] if len(c_raw)>5 else ""}
                items, l_db = [], []
                for l in lin:
                    dto = l[6] if len(l)>6 and l[6] else 0.0
                    items.append({'referencia': '', 'descripcion': l[2], 'cantidad': f"{l[3]:g}", 'precio': f"{l[4]:.2f}", 'dto': f"{dto:g}%" if dto>0 else "", 'importe': f"{l[5]:.2f}"})
                    l_db.append({'descripcion': l[2], 'cantidad': l[3], 'precio_unitario': l[4], 'descuento': dto, 'importe': l[5]})
                
                subt, iva = cab[5], cab[6]
                cuota = subt * (iva/100)
                tot = subt + cuota
                f_act = datetime.now().strftime("%d/%m/%Y")
                
                archivo = self.app.nombre_archivo_documento("FACTURA", num, cl_dict["nombre"])
                PDFGenerator(archivo).generate("FACTURA", num, f_act, cl_dict, items, subt, iva, cuota, tot)
                self.db.convertir_presupuesto_a_factura(datos[0], num, f_act, l_db)
                
                self.app.abrir_archivo_pdf(os.path.abspath(archivo))
                modal.destroy()
                self.cargar_datos()
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=modal)

        ctk.CTkButton(modal, text="Convertir", command=ejecutar, fg_color="#1E3F66", hover_color="#29629E", font=("Segoe UI", 12, "bold"), height=32).pack(pady=15)

    def ver_factura(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        ref = datos[6]
        if not ref:
            messagebox.showinfo("Info", "Este presupuesto no tiene una factura asociada.")
            return
            
        self.app.show_view("facturas")
        f_view = self.app.views["facturas"]
        f_view.search_entry.delete(0, 'end')
        f_view.search_entry.insert(0, ref)
        f_view.cargar_datos(ref)

    def setup_editor_frame(self):
        form_bg = ctk.CTkFrame(self.editor_frame, fg_color="transparent")
        form_bg.pack(fill="both", expand=True, padx=20, pady=20)
        
        cabecera = ctk.CTkFrame(form_bg, fg_color="#FFFFFF", border_color="#AEC9E4", border_width=1, corner_radius=4)
        cabecera.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(cabecera, text="Cliente:", text_color="#111827", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, padx=15, pady=15)
        self.combo_cl = ctk.CTkComboBox(cabecera, values=[""], width=350, border_color="#AEC9E4", height=32)
        self.combo_cl.grid(row=0, column=1, padx=5, pady=15)
        
        ctk.CTkLabel(cabecera, text="Nº Doc:", text_color="#111827", font=("Segoe UI", 12, "bold")).grid(row=0, column=2, padx=20, pady=15)
        self.entry_doc = ctk.CTkEntry(cabecera, width=120, border_color="#AEC9E4", height=32)
        self.entry_doc.grid(row=0, column=3, padx=5, pady=15)
        
        ctk.CTkLabel(cabecera, text="% IVA:", text_color="#111827", font=("Segoe UI", 12, "bold")).grid(row=0, column=4, padx=20, pady=15)
        self.combo_iva = ctk.CTkComboBox(cabecera, values=["21", "10", "4", "0"], width=80, border_color="#AEC9E4", height=32)
        self.combo_iva.grid(row=0, column=5, padx=5, pady=15)
        
        self.lineas_container = ctk.CTkScrollableFrame(form_bg, fg_color="transparent")
        self.lineas_container.pack(fill="both", expand=True)
        
        self.widgets_lineas = []
        self.agregar_fila()

        footer = ctk.CTkFrame(self.editor_frame, fg_color="transparent")
        footer.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkButton(footer, text="Guardar PDF", fg_color="#1E3F66", hover_color="#29629E", font=("Segoe UI", 13, "bold"), height=40, width=180, corner_radius=2, command=self.ejecutar_guardado).pack(side="right")

    def agregar_fila(self):
        row = ctk.CTkFrame(self.lineas_container, fg_color="#FFFFFF", border_color="#AEC9E4", border_width=1, corner_radius=4)
        row.pack(fill="x", pady=4, padx=2)
        
        desc = ctk.CTkTextbox(row, width=400, height=60, border_color="#AEC9E4", border_width=1, font=("Segoe UI", 12))
        desc.pack(side="left", padx=10, pady=10, fill="both", expand=True)
        
        fields = ctk.CTkFrame(row, fg_color="transparent")
        fields.pack(side="left", padx=10, pady=10)
        
        ctk.CTkLabel(fields, text="Cant:", text_color="#111827", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, padx=(0,5), sticky="e")
        cant = ctk.CTkEntry(fields, width=60, border_color="#AEC9E4", height=28, font=("Segoe UI", 12))
        cant.grid(row=0, column=1)
        ctk.CTkLabel(fields, text="u.", text_color="#111827", font=("Segoe UI", 11)).grid(row=0, column=2, padx=(5,15), sticky="w")
        
        ctk.CTkLabel(fields, text="Precio:", text_color="#111827", font=("Segoe UI", 11, "bold")).grid(row=0, column=3, padx=(0,5), sticky="e")
        prec = ctk.CTkEntry(fields, width=80, border_color="#AEC9E4", height=28, font=("Segoe UI", 12))
        prec.grid(row=0, column=4)
        ctk.CTkLabel(fields, text="€", text_color="#111827", font=("Segoe UI", 11)).grid(row=0, column=5, padx=(5,15), sticky="w")
        
        ctk.CTkLabel(fields, text="Dto:", text_color="#111827", font=("Segoe UI", 11, "bold")).grid(row=0, column=6, padx=(0,5), sticky="e")
        dto = ctk.CTkEntry(fields, width=50, border_color="#AEC9E4", height=28, font=("Segoe UI", 12))
        dto.grid(row=0, column=7)
        ctk.CTkLabel(fields, text="%", text_color="#111827", font=("Segoe UI", 11)).grid(row=0, column=8, padx=(5,25), sticky="w")

        ctk.CTkLabel(fields, text="Importe:", text_color="#1E3F66", font=("Segoe UI", 12, "bold")).grid(row=0, column=9, padx=(0,5), sticky="e")
        lbl_imp = ctk.CTkLabel(fields, text="0.00 €", text_color="#1E3F66", font=("Segoe UI", 13, "bold"), width=80, anchor="w")
        lbl_imp.grid(row=0, column=10, padx=(0,10), sticky="w")
        
        tw = (desc, cant, prec, dto, lbl_imp)
        self.widgets_lineas.append(tw)

        def calcular(*args):
            try:
                c = float(cant.get().replace(",", ".")) if cant.get() else 0.0
                p = float(prec.get().replace(",", ".")) if prec.get() else 0.0
                d = float(dto.get().replace(",", ".")) if dto.get() else 0.0
                tot = (c * p) * (1 - (d/100.0))
                lbl_imp.configure(text=f"{tot:.2f} €")
            except ValueError:
                lbl_imp.configure(text="0.00 €")

        cant.bind("<KeyRelease>", calcular)
        prec.bind("<KeyRelease>", calcular)
        dto.bind("<KeyRelease>", calcular)
        
        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.pack(side="right", padx=10, pady=10)
        
        ctk.CTkButton(actions, text="➕", width=30, height=26, fg_color="#D2E1F0", text_color="#1E3F66", hover_color="#CBE3F8", font=("Segoe UI", 10), corner_radius=2, command=self.agregar_fila).pack(side="top", pady=(0,5))
        ctk.CTkButton(actions, text="❌", width=30, height=26, fg_color="#FEE2E2", text_color="#DC2626", hover_color="#FCA5A5", font=("Segoe UI", 10), corner_radius=2, command=lambda: self.borrar_fila(row, tw)).pack(side="top")

    def borrar_fila(self, row, tw):
        if len(self.widgets_lineas) > 1:
            row.destroy()
            self.widgets_lineas.remove(tw)

    def ejecutar_guardado(self):
        cl_sel = self.combo_cl.get()
        if cl_sel not in self.dict_clientes: return
        num = self.entry_doc.get().strip()
        if not num: return
        if self.db.documento_existe("PRESUPUESTO", num):
            messagebox.showerror("Error", "Ya existe un documento con ese número.")
            return
            
        c_db = self.dict_clientes[cl_sel]
        items, l_db = [], []
        subt = 0.0
        
        try:
            for w in self.widgets_lineas:
                d_str = w[0].get("1.0", "end-1c").strip()
                c_str, p_str, dt_str = w[1].get().strip(), w[2].get().strip(), w[3].get().strip()
                if not d_str and not c_str and not p_str and not dt_str: continue
                if not d_str: raise ValueError("Hay líneas con importe pero sin descripción.")
                
                c = float(c_str.replace(",", ".")) if c_str else 0.0
                p = float(p_str.replace(",", ".")) if p_str else 0.0
                dt = float(dt_str.replace(",", ".")) if dt_str else 0.0
                
                imp = round((c * p) * (1 - (dt/100.0)), 2)
                subt += imp
                
                items.append({'referencia': '', 'descripcion': d_str, 'cantidad': f"{c:g}" if c>0 else "", 'precio': f"{p:.2f}" if p>0 else "", 'dto': f"{dt:g}%" if dt>0 else "", 'importe': f"{imp:.2f}" if imp>0 else ""})
                l_db.append({'descripcion': d_str, 'cantidad': c, 'precio_unitario': p, 'descuento': dt, 'importe': imp})
            if not l_db: raise ValueError("Documento completamente vacío.")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return
            
        iva = float(self.combo_iva.get())
        cuota = round(subt * (iva / 100), 2)
        tot = round(subt + cuota, 2)
        f_act = datetime.now().strftime("%d/%m/%Y")
        archivo = self.app.nombre_archivo_documento("PRESUPUESTO", num, c_db["nombre"])
        
        try:
            PDFGenerator(archivo).generate("PRESUPUESTO", num, f_act, c_db, items, subt, iva, cuota, tot)
            self.db.insert_documento("PRESUPUESTO", num, f_act, c_db["id"], subt, iva, tot, l_db)
        except Exception as e:
            messagebox.showerror("Error de guardado", str(e))
            return

        self.app.abrir_archivo_pdf(os.path.abspath(archivo))
        self.entry_doc.delete(0, 'end')
        for w in self.widgets_lineas:
            w[0].delete("1.0", 'end'); w[1].delete(0, 'end'); w[2].delete(0, 'end'); w[3].delete(0, 'end'); w[4].configure(text="0.00 €")
        self.mostrar_listado()