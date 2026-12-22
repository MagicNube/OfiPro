import os
import tempfile
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth
from config import get_pdf_path

class PDFGenerator:
    def __init__(self, filename, output_directory=None):
        base_path = output_directory if output_directory is not None else get_pdf_path()
        if base_path and not os.path.isdir(base_path):
            raise FileNotFoundError("La carpeta PDF configurada no está disponible. "
                                    "Selecciona su nueva ubicación en Configuración.")
        if not base_path:
            base_path = os.path.join(os.path.expanduser("~"), "Documents", "OfiFactura_PDFs")
            os.makedirs(base_path, exist_ok=True)
        
        self.filepath = os.path.join(base_path, os.path.basename(filename))
        
        self.buffer = BytesIO()
        self.c = canvas.Canvas(self.buffer, pagesize=A4)
        self.width, self.height = A4

    def format_money(self, value):
        return f"{value:,.2f} EUR".replace(",", "X").replace(".", ",").replace("X", ".")

    def split_text(self, text, max_width, font_name="Helvetica", font_size=9):
        text = str(text or "")
        lines = []
        for raw_line in text.split('\n'):
            if not raw_line.strip():
                lines.append("")
                continue
            words = raw_line.split()
            current = ""
            for word in words:
                candidate = f"{current} {word}".strip()
                if stringWidth(candidate, font_name, font_size) <= max_width:
                    current = candidate
                else:
                    if current:
                        lines.append(current)
                    current = word
                    while stringWidth(current, font_name, font_size) > max_width and len(current) > 1:
                        cut = len(current)
                        while cut > 1 and stringWidth(current[:cut], font_name, font_size) > max_width:
                            cut -= 1
                        lines.append(current[:cut])
                        current = current[cut:]
            if current:
                lines.append(current)
        return lines or [""]

    def draw_wrapped_text(self, x, y, text, max_width, font_name="Helvetica", font_size=9, leading=12):
        self.c.setFont(font_name, font_size)
        for line in self.split_text(text, max_width, font_name, font_size):
            self.c.drawString(x, y, line)
            y -= leading
        return y

    def draw_header(self, tipo_doc, num_doc, fecha, cliente_datos):
        logo_path = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "assets", "logo.png"))
        text_x = 50
        if os.path.exists(logo_path):
            self.c.drawImage(logo_path, 50, self.height - 110, width=130, height=60, preserveAspectRatio=True, mask='auto')
            text_x = 195 
        self.c.setFillColor(colors.HexColor("#1A365D"))
        self.c.setFont("Helvetica-Bold", 14)
        self.c.drawString(text_x, self.height - 50, "DOANA LANDS PROPERTIES")
        self.c.setFillColor(colors.black)
        self.c.setFont("Helvetica", 9)
        self.c.drawString(text_x, self.height - 65, "NIF B88694021")
        self.c.drawString(text_x, self.height - 78, "Calle Lluc N.º 10")
        self.c.drawString(text_x, self.height - 91, "03700 Dénia, Alicante, España")
        self.c.setFont("Helvetica-Bold", 16)
        self.c.drawRightString(545, self.height - 50, tipo_doc.upper())
        self.c.setFont("Helvetica", 10)
        self.c.drawRightString(545, self.height - 70, f"Nº Documento: {num_doc}")
        self.c.drawRightString(545, self.height - 85, f"Fecha: {fecha}")
        self.c.drawRightString(545, self.height - 100, f"Cód. Cliente: {cliente_datos.get('id')}")
        self.c.setStrokeColor(colors.HexColor("#2E865F"))
        self.c.setLineWidth(2)
        self.c.line(50, self.height - 125, 550, self.height - 125)
        self.c.setFillColor(colors.HexColor("#1A365D"))
        self.c.setFont("Helvetica-Bold", 10)
        self.c.drawString(50, self.height - 145, "DATOS DEL CLIENTE")
        self.c.setFillColor(colors.black)
        self.c.setFont("Helvetica", 10)
        y_cliente = self.height - 160
        y_cliente = self.draw_wrapped_text(50, y_cliente, cliente_datos.get('nombre', ''), 300, "Helvetica", 10, 14)
        self.c.drawString(50, y_cliente, f"NIF/CIF: {cliente_datos.get('nif', '')}")
        y_cliente -= 15
        y_cliente = self.draw_wrapped_text(50, y_cliente, cliente_datos.get('direccion', ''), 300, "Helvetica", 10, 14)
        y_contacto = y_cliente
        if cliente_datos.get('telefono'):
            self.c.drawString(50, y_contacto, f"Tel: {cliente_datos.get('telefono')}")
            y_contacto -= 15
        if cliente_datos.get('email'):
            self.c.drawString(50, y_contacto, f"Email: {cliente_datos.get('email')}")

    def draw_table_headers(self, y):
        self.c.setFillColor(colors.HexColor("#1A365D"))
        self.c.rect(50, y, 500, 20, fill=1, stroke=0)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 9)
        self.c.drawString(55, y + 6, "Referencia")
        self.c.drawString(120, y + 6, "Descripción")
        self.c.drawString(340, y + 6, "Cantidad")
        self.c.drawString(390, y + 6, "Precio U.")
        self.c.drawString(450, y + 6, "% Dto.")
        self.c.drawString(500, y + 6, "Importe")
        self.c.setFillColor(colors.black)
        return y - 20

    def draw_items(self, items):
        self.c.setFont("Helvetica", 9)
        y = self.height - 280
        
        for item in items:
            descripcion_lineas = self.split_text(item.get('descripcion', ''), 210)
            
            if y < 210:
                self.draw_footer()
                self.c.showPage()
                self.c.setFont("Helvetica-Bold", 12)
                self.c.setFillColor(colors.HexColor("#1A365D"))
                self.c.drawString(50, self.height - 50, "Continuación")
                y = self.draw_table_headers(self.height - 80)
                self.c.setFont("Helvetica", 9)
                self.c.setFillColor(colors.black)

            self.c.drawString(55, y, str(item.get('referencia', '')))
            self.c.drawString(340, y, str(item.get('cantidad', '')))
            self.c.drawString(390, y, str(item.get('precio', '')))
            self.c.drawString(450, y, str(item.get('dto', '')))
            self.c.drawString(500, y, str(item.get('importe', '')))
            
            desc_y = y
            for linea in descripcion_lineas:
                if desc_y < 180:
                    self.c.setStrokeColor(colors.HexColor("#E2E8F0"))
                    self.c.setLineWidth(0.5)
                    self.c.line(50, desc_y, 550, desc_y)
                    
                    self.draw_footer()
                    self.c.showPage()
                    self.c.setFont("Helvetica-Bold", 12)
                    self.c.setFillColor(colors.HexColor("#1A365D"))
                    self.c.drawString(50, self.height - 50, "Continuación")
                    y = self.draw_table_headers(self.height - 80)
                    desc_y = y
                    self.c.setFont("Helvetica", 9)
                    self.c.setFillColor(colors.black)
                    
                self.c.drawString(120, desc_y, linea)
                desc_y -= 13
                
            line_y = min(y - 20, desc_y + 3)
            
            self.c.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.c.setLineWidth(0.5)
            self.c.line(50, line_y, 550, line_y)
            
            y = line_y - 20
            
        return y

    def draw_totals(self, base, iva_pct, cuota_iva, total, forma_pago):
        if self.c.getPageNumber() > 1:
            y_line, y_header, y_values = 190, 175, 155
        else:
            y_line, y_header, y_values = 160, 145, 125
        self.c.setStrokeColor(colors.HexColor("#2E865F"))
        self.c.setLineWidth(2)
        self.c.line(50, y_line, 550, y_line)
        self.c.setFillColor(colors.HexColor("#1A365D"))
        self.c.setFont("Helvetica-Bold", 9)
        self.c.drawString(50, y_header, "Forma de pago")
        self.c.drawString(200, y_header, "Base Imponible")
        self.c.drawString(300, y_header, "% IVA")
        self.c.drawString(360, y_header, "Cuota IVA")
        self.c.drawString(450, y_header, "TOTAL")
        self.c.setFillColor(colors.black)
        self.c.setFont("Helvetica", 9)
        self.c.drawString(50, y_values, forma_pago)
        self.c.drawString(200, y_values, self.format_money(base))
        self.c.drawString(300, y_values, f"{iva_pct}%")
        self.c.drawString(360, y_values, self.format_money(cuota_iva))
        self.c.setFillColor(colors.HexColor("#2E865F"))
        self.c.setFont("Helvetica-Bold", 12)
        self.c.drawString(450, y_values, self.format_money(total))

    def draw_footer(self):
        self.c.setFillColor(colors.HexColor("#718096"))
        self.c.setFont("Helvetica", 6)
        t1 = "AVISO DE CONFIDENCIALIDAD según lo dispuesto en la legislación en materia de protección de datos y por el Reglamento UE 2016/679 de la LSSI (34/2002),"
        t2 = "garantizamos la confidencialidad de sus datos los cuales serán incluidos en un fichero de nuestra propiedad."
        self.c.drawString(50, 40, t1)
        self.c.drawString(50, 32, t2)

    def generate(self, tipo_doc, num_doc, fecha, cliente_datos, items, base, iva_pct, cuota_iva, total, forma_pago="CONTADO"):
        self.draw_header(tipo_doc, num_doc, fecha, cliente_datos)
        self.draw_table_headers(self.height - 260)
        last_y = self.draw_items(items)
        if last_y < 210:
            self.draw_footer()
            self.c.showPage()
        self.draw_totals(base, iva_pct, cuota_iva, total, forma_pago)
        self.draw_footer()
        self.c.save()
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=os.path.dirname(self.filepath), delete=False) as f:
                temp = f.name
                f.write(self.buffer.getvalue())
            os.replace(temp, self.filepath)
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)