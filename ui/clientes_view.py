import customtkinter as ctk
import tkinter.ttk as ttk
from tkinter import messagebox

class ClientesView(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.app = app
        self.db = app.db
        
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = [("id", "Código", 80), ("nombre", "Nombre Fiscal", 350), ("nif", "NIF", 150), ("direccion", "Dirección", 400), ("tel", "Teléfono", 150), ("email", "Email", 250)]
        self.tree = ttk.Treeview(self.content, columns=[c[0] for c in cols], show="headings", selectmode="browse")
        for cid, text, width in cols:
            self.tree.heading(cid, text=text, command=lambda _c=cid, _t=text: self.app.sort_column(self.tree, _c, False, _t), anchor="w")
            self.tree.column(cid, width=width, anchor="w")
            
        scroll = ttk.Scrollbar(self.content, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def build_ribbon(self):
        container = ctk.CTkFrame(self.app.ribbon_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)
        
        grp_acciones = ctk.CTkFrame(container, fg_color="transparent")
        grp_acciones.pack(side="left", padx=20, pady=25)
        self.app.create_ribbon_button(grp_acciones, "Crear", self.abrir_formulario).pack(side="left", padx=5)
        self.app.create_ribbon_button(grp_acciones, "Editar", self.editar_ui).pack(side="left", padx=5)
        self.app.create_ribbon_button(grp_acciones, "❌ Borrar", self.borrar_ui, text_color="#C43D3D").pack(side="left", padx=5)
        
        ctk.CTkFrame(container, width=1, fg_color="#AEC9E4").pack(side="left", fill="y", pady=15)
        
        grp_docs = ctk.CTkFrame(container, fg_color="transparent")
        grp_docs.pack(side="left", padx=20, pady=25)
        self.app.create_ribbon_button(grp_docs, "Crear Presupuesto", self.crear_presupuesto_desde_cliente).pack(side="left", padx=5)
        
        grp_buscar = ctk.CTkFrame(container, fg_color="transparent")
        grp_buscar.pack(side="right", padx=20, pady=25)
        self.search_entry = ctk.CTkEntry(grp_buscar, placeholder_text="Buscar cliente...", width=250, height=36, border_color="#AEC9E4", fg_color="#FFFFFF", text_color="#111827")
        self.search_entry.pack(side="right")
        self.search_entry.bind("<KeyRelease>", lambda e: self.cargar_datos(self.search_entry.get()))

    def cargar_datos(self, query=""):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for c in self.db.get_clientes(query):
            self.tree.insert("", "end", values=(c[0], c[1].upper(), c[2], c[3], c[6] if len(c)>6 else "", c[5] if len(c)>5 else ""))
        self.app.aplicar_estilo_rayado(self.tree)

    def obtener_seleccionado(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Selecciona un cliente de la tabla.")
            return None
        return self.tree.item(sel[0])['values']

    def editar_ui(self):
        datos = self.obtener_seleccionado()
        if datos: self.abrir_formulario(datos)

    def borrar_ui(self):
        datos = self.obtener_seleccionado()
        if datos:
            if messagebox.askyesno("Confirmar", f"¿Borrar al cliente {datos[1]}?"):
                if not self.db.delete_cliente(datos[0]):
                    messagebox.showerror("Error", "Este cliente tiene facturas o presupuestos. No se puede borrar por seguridad contable.")
                self.cargar_datos(getattr(self, "search_entry", ctk.CTkEntry(self)).get())

    def crear_presupuesto_desde_cliente(self):
        datos = self.obtener_seleccionado()
        if not datos: return
        self.app.show_view("presupuestos")
        p_view = self.app.views["presupuestos"]
        p_view.mostrar_editor()
        
        target_str = f"[{datos[0]}] {datos[1]} - {datos[2]}"
        if target_str in p_view.combo_cl.cget("values"):
            p_view.combo_cl.set(target_str)

    def abrir_formulario(self, datos=None):
        modal = ctk.CTkToplevel(self.app)
        modal.title("")
        modal.geometry("400x380")
        modal.transient(self.app)
        modal.grab_set()
        modal.configure(fg_color="#F0F4F9")
        
        header = ctk.CTkFrame(modal, fg_color="#1E3F66", corner_radius=0, height=40)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Ficha de Cliente" if not datos else "Editar Cliente", text_color="white", font=("Segoe UI", 14, "bold")).pack(pady=8)
        
        f = ctk.CTkFrame(modal, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=20, pady=10)
        
        def add_row(lbl, row, val=""):
            ctk.CTkLabel(f, text=lbl, text_color="#111827", font=("Segoe UI", 12, "bold")).grid(row=row, column=0, sticky="e", padx=10, pady=10)
            e = ctk.CTkEntry(f, width=220, border_color="#AEC9E4", height=32, fg_color="#FFFFFF", text_color="#111827")
            e.grid(row=row, column=1, sticky="w", pady=10, padx=5)
            if val: e.insert(0, val)
            return e
            
        e_nom = add_row("Nombre Fiscal:", 0, datos[1] if datos else "")
        e_nif = add_row("NIF / CIF:", 1, datos[2] if datos else "")
        e_dir = add_row("Dirección:", 2, datos[3] if datos else "")
        e_tel = add_row("Teléfono:", 3, datos[4] if datos else "")
        e_eml = add_row("Email:", 4, datos[5] if datos else "")
        
        def guardar():
            if not e_nom.get().strip() or not e_nif.get().strip() or not e_dir.get().strip():
                messagebox.showwarning("Incompleto", "Nombre, NIF y Dirección son obligatorios.", parent=modal)
                return
            if datos:
                self.db.update_cliente(datos[0], e_nom.get(), e_nif.get(), e_dir.get(), e_eml.get(), e_tel.get())
            else:
                self.db.insert_cliente(e_nom.get(), e_nif.get(), e_dir.get(), e_eml.get(), e_tel.get())
            modal.destroy()
            self.cargar_datos(getattr(self, "search_entry", ctk.CTkEntry(self)).get())
            
        ctk.CTkButton(modal, text="Guardar Datos", command=guardar, fg_color="#1E3F66", hover_color="#29629E", font=("Segoe UI", 12, "bold"), height=36, corner_radius=2).pack(pady=15)