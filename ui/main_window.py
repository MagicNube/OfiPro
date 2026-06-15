import customtkinter as ctk
import tkinter.ttk as ttk
import os
import platform
import re
from tkinter import messagebox
from database.db_manager import DatabaseManager
from ui.clientes_view import ClientesView
from ui.presupuestos_view import PresupuestosView
from ui.facturas_view import FacturasView

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("Light")
        self.db = DatabaseManager()
        self.title("OfiFactura - Lands & Properties Doana")
        
        try:
            if platform.system() == "Windows":
                self.state('zoomed')
            else:
                self.attributes('-fullscreen', True)
        except:
            self.geometry("1366x768")
            
        self.configure(fg_color="#F3F4F6")
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        self.ribbon_container = ctk.CTkFrame(self, height=75, corner_radius=0, fg_color="#D9E8F5", border_color="#AEC9E4", border_width=1)
        self.ribbon_container.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.ribbon_container.grid_propagate(False)
        
        self.btn_toggle = ctk.CTkButton(self.ribbon_container, text="☰", width=40, height=40, fg_color="transparent", text_color="#1E3F66", hover_color="#CBE3F8", font=("Segoe UI", 20), command=self.toggle_sidebar)
        self.btn_toggle.pack(side="left", padx=15)
        
        self.ribbon_frame = ctk.CTkFrame(self.ribbon_container, fg_color="transparent")
        self.ribbon_frame.pack(side="left", fill="both", expand=True)
        
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color="#FFFFFF", border_color="#D1D5DB", border_width=1)
        self.sidebar.grid(row=1, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)
        
        btn_kws = {"fg_color": "transparent", "text_color": "#1E3F66", "hover_color": "#E3EDF7", "font": ("Segoe UI", 14, "bold"), "anchor": "w", "height": 45}
        
        ctk.CTkFrame(self.sidebar, fg_color="transparent", height=15).pack(pady=5)
        
        self.btn_cl = ctk.CTkButton(self.sidebar, text="  Clientes", command=lambda: self.show_view("clientes"), **btn_kws)
        self.btn_cl.pack(fill="x", padx=10, pady=5)
        self.btn_pr = ctk.CTkButton(self.sidebar, text="  Presupuestos", command=lambda: self.show_view("presupuestos"), **btn_kws)
        self.btn_pr.pack(fill="x", padx=10, pady=5)
        self.btn_fc = ctk.CTkButton(self.sidebar, text="  Facturas", command=lambda: self.show_view("facturas"), **btn_kws)
        self.btn_fc.pack(fill="x", padx=10, pady=5)
        
        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="#F3F4F6")
        self.main_container.grid(row=1, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)
        
        self.setup_ttk_style()
        
        self.views = {
            "clientes": ClientesView(self.main_container, self),
            "presupuestos": PresupuestosView(self.main_container, self),
            "facturas": FacturasView(self.main_container, self)
        }
        
        self.show_view("clientes")

    def toggle_sidebar(self):
        if self.sidebar.winfo_viewable():
            self.sidebar.grid_remove()
        else:
            self.sidebar.grid()

    def setup_ttk_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#FFFFFF", fieldbackground="#FFFFFF", foreground="#111827", rowheight=30, font=("Segoe UI", 10), bordercolor="#AEC9E4", borderwidth=1)
        style.configure("Treeview.Heading", background="#D2E1F0", foreground="#1E3F66", font=("Segoe UI", 10, "bold"), bordercolor="#AEC9E4", relief="solid", borderwidth=1)
        style.map("Treeview.Heading", background=[('active', '#CBE3F8')])
        style.map("Treeview", background=[('selected', '#29629E')], foreground=[('selected', '#FFFFFF')])

    def create_ribbon_button(self, parent, text, command, fg_color="#FFFFFF", text_color="#1E3F66"):
        return ctk.CTkButton(parent, text=text, command=command, fg_color=fg_color, text_color=text_color, hover_color="#F3F4F6", border_color="#AEC9E4", border_width=1, corner_radius=2, font=("Segoe UI", 12, "bold"), height=36)

    def show_view(self, view_name):
        self.btn_cl.configure(fg_color="#D9E8F5" if view_name == "clientes" else "transparent")
        self.btn_pr.configure(fg_color="#D9E8F5" if view_name == "presupuestos" else "transparent")
        self.btn_fc.configure(fg_color="#D9E8F5" if view_name == "facturas" else "transparent")
        
        for view in self.views.values():
            view.grid_remove()
            
        for widget in self.ribbon_frame.winfo_children():
            widget.destroy()
        
        target = self.views[view_name]
        target.grid(row=0, column=0, sticky="nsew")
        target.build_ribbon()
        if hasattr(target, "cargar_datos"):
            target.cargar_datos()

    def sort_column(self, tree, col, reverse, col_text):
        for cid in tree['columns']:
            current_text = tree.heading(cid)['text']
            clean_text = current_text.replace(" ▲", "").replace(" ▼", "")
            tree.heading(cid, text=clean_text)

        l = [(tree.set(k, col), k) for k in tree.get_children('')]
        try:
            l.sort(key=lambda t: float(t[0].replace(' €', '').replace('.', '').replace(',', '.')), reverse=reverse)
        except ValueError:
            l.sort(key=lambda t: t[0].lower(), reverse=reverse)
            
        for index, (val, k) in enumerate(l):
            tree.move(k, '', index)
            
        self.aplicar_estilo_rayado(tree)

        arrow = " ▼" if reverse else " ▲"
        tree.heading(col, text=col_text + arrow, command=lambda: self.sort_column(tree, col, not reverse, col_text))

    def aplicar_estilo_rayado(self, tree):
        tree.tag_configure('oddrow', background='#F8FAFC')
        tree.tag_configure('evenrow', background='#FFFFFF')
        for index, item in enumerate(tree.get_children()):
            tag = 'evenrow' if index % 2 == 0 else 'oddrow'
            tree.item(item, tags=(tag,))

    def abrir_archivo_pdf(self, ruta):
        try:
            if platform.system() == "Windows":
                os.startfile(ruta)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el archivo:\n{e}")

    def nombre_archivo_documento(self, tipo_doc, num_doc, nombre_cliente):
        prefijo = "Presupuesto" if tipo_doc == "PRESUPUESTO" else "Factura"
        numero_limpio = re.sub(r'[<>:"/\\|?*]', "_", num_doc).strip()
        cliente_limpio = re.sub(r'[<>:"/\\|?* ]', "_", nombre_cliente).strip()
        return f"documentos/{prefijo}_{numero_limpio}_{cliente_limpio}.pdf"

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