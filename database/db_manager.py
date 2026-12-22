import sqlite3
import os
from contextlib import closing
from datetime import datetime
from pathlib import Path
from database.numbering import suggest_number

class DatabaseManager:
    def __init__(self, directory=None, backup_directory=None):
        from config import get_db_path
        path = directory or get_db_path() or os.path.join(os.path.expanduser("~"), "Documents", "OfiFactura")
        os.makedirs(path, exist_ok=True)
        self.db_path = os.path.join(path, "facturacion.db")
        self.backup_dir = Path(backup_directory) if backup_directory else Path(path) / "backups"
        if os.path.isfile(self.db_path):
            self.backup(daily=True)
        self.setup_database()

    def backup(self, daily=False):
        folder = self.backup_dir
        folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now()
        stamp = now.strftime("%Y-%m-%d" if daily else "%Y-%m-%d_%H-%M-%S-%f")
        target = folder / f"facturacion_{stamp}.db"
        if daily and target.exists():
            return str(target)
        temp = target.with_suffix(".tmp")
        try:
            with closing(self.get_connection()) as source, closing(sqlite3.connect(temp)) as dest:
                source.backup(dest)
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)
        return str(target)

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def setup_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre_fiscal TEXT NOT NULL,
                cif_nif TEXT NOT NULL,
                direccion TEXT NOT NULL,
                contacto TEXT
            )
        ''')

        cursor.execute("PRAGMA table_info(Clientes)")
        columns = [col[1] for col in cursor.fetchall()]
        if 'email' not in columns:
            cursor.execute("ALTER TABLE Clientes ADD COLUMN email TEXT")
        if 'telefono' not in columns:
            cursor.execute("ALTER TABLE Clientes ADD COLUMN telefono TEXT")

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Documentos_Cabecera (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo_documento TEXT NOT NULL,
                numero_documento TEXT NOT NULL,
                fecha TEXT NOT NULL,
                id_cliente INTEGER NOT NULL,
                subtotal REAL NOT NULL,
                porcentaje_iva REAL NOT NULL,
                total REAL NOT NULL,
                FOREIGN KEY (id_cliente) REFERENCES Clientes (id)
            )
        ''')

        cursor.execute("PRAGMA table_info(Documentos_Cabecera)")
        columns_cabecera = [col[1] for col in cursor.fetchall()]
        if 'estado' not in columns_cabecera:
            cursor.execute("ALTER TABLE Documentos_Cabecera ADD COLUMN estado TEXT DEFAULT 'Pendiente'")
        if 'ref_factura' not in columns_cabecera:
            cursor.execute("ALTER TABLE Documentos_Cabecera ADD COLUMN ref_factura TEXT")

        cursor.execute("UPDATE Documentos_Cabecera SET estado='Resuelto' WHERE estado IN ('Cobrado', 'Facturado') AND tipo_documento='FACTURA'")
        cursor.execute("UPDATE Documentos_Cabecera SET estado='Aceptado' WHERE estado IN ('Cobrado', 'Facturado', 'Resuelto') AND tipo_documento='PRESUPUESTO'")

        cursor.execute('''
            SELECT tipo_documento, numero_documento, COUNT(*)
            FROM Documentos_Cabecera
            GROUP BY tipo_documento, numero_documento
            HAVING COUNT(*) > 1
        ''')
        if not cursor.fetchall():
            cursor.execute('''
                CREATE UNIQUE INDEX IF NOT EXISTS idx_documentos_tipo_numero
                ON Documentos_Cabecera (tipo_documento, numero_documento)
            ''')

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Documentos_Numeracion (
                id INTEGER PRIMARY KEY,
                tipo_documento TEXT NOT NULL,
                numero_documento TEXT NOT NULL,
                UNIQUE (tipo_documento, numero_documento)
            )
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO Documentos_Numeracion (tipo_documento, numero_documento)
            SELECT tipo_documento, numero_documento FROM Documentos_Cabecera ORDER BY id
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS recordar_numero_documento
            AFTER INSERT ON Documentos_Cabecera
            BEGIN
                INSERT OR IGNORE INTO Documentos_Numeracion (tipo_documento, numero_documento)
                VALUES (NEW.tipo_documento, NEW.numero_documento);
            END
        """)

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Documentos_Lineas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_cabecera INTEGER NOT NULL,
                descripcion TEXT NOT NULL,
                cantidad REAL,
                precio_unitario REAL,
                importe REAL,
                FOREIGN KEY (id_cabecera) REFERENCES Documentos_Cabecera (id)
            )
        ''')

        cursor.execute("PRAGMA table_info(Documentos_Lineas)")
        columns_lineas = [col[1] for col in cursor.fetchall()]
        if 'descuento' not in columns_lineas:
            cursor.execute("ALTER TABLE Documentos_Lineas ADD COLUMN descuento REAL DEFAULT 0.0")

        conn.commit()
        conn.close()

    def insert_cliente(self, nombre_fiscal, cif_nif, direccion, email, telefono):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO Clientes (nombre_fiscal, cif_nif, direccion, email, telefono)
            VALUES (?, ?, ?, ?, ?)
        ''', (nombre_fiscal, cif_nif, direccion, email, telefono))
        conn.commit()
        conn.close()

    def update_cliente(self, id_cliente, nombre_fiscal, cif_nif, direccion, email, telefono):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE Clientes 
            SET nombre_fiscal=?, cif_nif=?, direccion=?, email=?, telefono=?
            WHERE id=?
        ''', (nombre_fiscal, cif_nif, direccion, email, telefono, id_cliente))
        conn.commit()
        conn.close()

    def delete_cliente(self, id_cliente):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM Documentos_Cabecera WHERE id_cliente=?', (id_cliente,))
        if cursor.fetchone()[0] > 0:
            conn.close()
            return False
        cursor.execute('DELETE FROM Clientes WHERE id=?', (id_cliente,))
        conn.commit()
        conn.close()
        return True

    def get_clientes(self, search_query=""):
        conn = self.get_connection()
        cursor = conn.cursor()
        if search_query:
            query = f"%{search_query}%"
            cursor.execute('''
                SELECT id, nombre_fiscal, cif_nif, direccion, email, telefono FROM Clientes 
                WHERE nombre_fiscal LIKE ?
                   OR cif_nif LIKE ?
                   OR id LIKE ?
                   OR direccion LIKE ?
                   OR email LIKE ?
                   OR telefono LIKE ?
                ORDER BY id
            ''', (query, query, query, query, query, query))
        else:
            cursor.execute('SELECT id, nombre_fiscal, cif_nif, direccion, email, telefono FROM Clientes ORDER BY id')
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_cliente_por_id(self, id_cliente):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, nombre_fiscal, cif_nif, direccion, email, telefono FROM Clientes WHERE id=?', (id_cliente,))
        row = cursor.fetchone()
        conn.close()
        return row

    @staticmethod
    def _insert_lineas(cursor, id_cabecera, lineas):
        for linea in lineas:
            cursor.execute("""
                INSERT INTO Documentos_Lineas
                    (id_cabecera, descripcion, cantidad, precio_unitario, importe, descuento)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (id_cabecera, linea['descripcion'], float(linea['cantidad']),
                  float(linea['precio_unitario']), float(linea['importe']),
                  float(linea.get('descuento', 0))))

    def insert_documento(self, tipo_documento, numero_documento, fecha, id_cliente,
                         subtotal, porcentaje_iva, total, lineas, estado="Pendiente"):
        with closing(self.get_connection()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("BEGIN IMMEDIATE")
            if cursor.execute("""
                SELECT 1 FROM Documentos_Cabecera
                WHERE tipo_documento=? AND numero_documento=?
            """, (tipo_documento, numero_documento)).fetchone():
                raise sqlite3.IntegrityError("Ya existe un documento con ese número.")
            cursor.execute("""
                INSERT INTO Documentos_Cabecera
                    (tipo_documento, numero_documento, fecha, id_cliente, subtotal,
                     porcentaje_iva, total, estado)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (tipo_documento, numero_documento, fecha, id_cliente,
                  float(subtotal), float(porcentaje_iva), float(total), estado))
            id_cabecera = cursor.lastrowid
            self._insert_lineas(cursor, id_cabecera, lineas)
            return id_cabecera

    def actualizar_presupuesto(self, id_doc, id_cliente, subtotal, porcentaje_iva,
                               total, lineas, estado, fecha=None):
        if fecha is not None:
            fecha = datetime.strptime(fecha, "%d/%m/%Y").strftime("%d/%m/%Y")
        with closing(self.get_connection()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE Documentos_Cabecera
                SET id_cliente=?, subtotal=?, porcentaje_iva=?, total=?, estado=?,
                    fecha=COALESCE(?, fecha)
                WHERE id=? AND tipo_documento='PRESUPUESTO'
                  AND COALESCE(ref_factura, '')=''
            """, (id_cliente, float(subtotal), float(porcentaje_iva), float(total),
                  estado, fecha, id_doc))
            if cursor.rowcount != 1:
                raise ValueError("El presupuesto no existe o ya ha sido facturado.")
            cursor.execute("DELETE FROM Documentos_Lineas WHERE id_cabecera=?", (id_doc,))
            self._insert_lineas(cursor, id_doc, lineas)

    def actualizar_factura(self, id_doc, id_cliente, subtotal, porcentaje_iva,
                           total, lineas, fecha):
        fecha = datetime.strptime(fecha, "%d/%m/%Y").strftime("%d/%m/%Y")
        with closing(self.get_connection()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE Documentos_Cabecera
                SET id_cliente=?, subtotal=?, porcentaje_iva=?, total=?, fecha=?
                WHERE id=? AND tipo_documento='FACTURA'
            """, (id_cliente, float(subtotal), float(porcentaje_iva),
                  float(total), fecha, id_doc))
            if cursor.rowcount != 1:
                raise ValueError("La factura no existe.")
            cursor.execute("DELETE FROM Documentos_Lineas WHERE id_cabecera=?", (id_doc,))
            self._insert_lineas(cursor, id_doc, lineas)

    def siguiente_numero(self, tipo_documento):
        with closing(self.get_connection()) as conn:
            rows = conn.execute("""
                SELECT numero_documento FROM Documentos_Numeracion
                WHERE tipo_documento=? ORDER BY id DESC
            """, (tipo_documento,)).fetchall()
        return suggest_number(row[0] for row in rows)

    def documento_existe(self, tipo_documento, numero_documento):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT 1 FROM Documentos_Cabecera
            WHERE tipo_documento=? AND numero_documento=?
            LIMIT 1
        ''', (tipo_documento, numero_documento))
        existe = cursor.fetchone() is not None
        conn.close()
        return existe

    def get_documentos_lista(self, tipo_doc, estado_filtro=None, search_query=""):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = '''
            SELECT d.id, d.numero_documento, c.nombre_fiscal, d.fecha, d.total, d.estado, d.ref_factura
            FROM Documentos_Cabecera d
            JOIN Clientes c ON d.id_cliente = c.id
            WHERE d.tipo_documento = ?
        '''
        params = [tipo_doc]
        
        if estado_filtro and estado_filtro != "Todos":
            query += " AND d.estado = ?"
            params.append(estado_filtro)
            
        if search_query:
            q = f"%{search_query}%"
            query += " AND (d.numero_documento LIKE ? OR c.nombre_fiscal LIKE ?)"
            params.extend([q, q])
            
        query += " ORDER BY d.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_presupuesto_completo(self, id_presupuesto):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, tipo_documento, numero_documento, fecha, id_cliente, subtotal, porcentaje_iva, total, estado, ref_factura FROM Documentos_Cabecera WHERE id=?", (id_presupuesto,))
        cabecera = cursor.fetchone()
        if not cabecera:
            conn.close()
            return None, [], None

        cursor.execute("SELECT id, id_cabecera, descripcion, cantidad, precio_unitario, importe, descuento FROM Documentos_Lineas WHERE id_cabecera=? ORDER BY id", (id_presupuesto,))
        lineas = cursor.fetchall()
        
        cursor.execute("SELECT id, nombre_fiscal, cif_nif, direccion, email, telefono FROM Clientes WHERE id=?", (cabecera[4],))
        cliente = cursor.fetchone()
        conn.close()
        return cabecera, lineas, cliente

    def convertir_presupuesto_a_factura(self, id_presupuesto, numero_factura, fecha_factura, lineas):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN")
            cursor.execute("SELECT id, tipo_documento, numero_documento, fecha, id_cliente, subtotal, porcentaje_iva, total, estado, ref_factura FROM Documentos_Cabecera WHERE id=?", (id_presupuesto,))
            cabecera = cursor.fetchone()
            if not cabecera or cabecera[1] != "PRESUPUESTO":
                raise ValueError("El presupuesto no existe.")
            if cabecera[9]:
                raise ValueError("Este presupuesto ya ha generado una factura.")

            cursor.execute('''
                SELECT 1 FROM Documentos_Cabecera
                WHERE tipo_documento='FACTURA' AND numero_documento=?
                LIMIT 1
            ''', (numero_factura,))
            if cursor.fetchone():
                raise ValueError("Ya existe una factura con ese número.")

            cursor.execute('''
                INSERT INTO Documentos_Cabecera
                (tipo_documento, numero_documento, fecha, id_cliente, subtotal, porcentaje_iva, total, estado)
                VALUES ('FACTURA', ?, ?, ?, ?, ?, ?, 'Pendiente')
            ''', (numero_factura, fecha_factura, cabecera[4], cabecera[5], cabecera[6], cabecera[7]))

            id_factura = cursor.lastrowid
            self._insert_lineas(cursor, id_factura, lineas)

            cursor.execute('''
                UPDATE Documentos_Cabecera
                SET estado='Aceptado', ref_factura=?
                WHERE id=?
            ''', (numero_factura, id_presupuesto))
            conn.commit()
            return id_factura
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def actualizar_estado_general(self, id_doc, nuevo_estado):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE Documentos_Cabecera SET estado=? WHERE id=?", (nuevo_estado, id_doc))
        conn.commit()
        conn.close()

    def eliminar_documento(self, id_doc):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM Documentos_Lineas WHERE id_cabecera=?', (id_doc,))
        cursor.execute('DELETE FROM Documentos_Cabecera WHERE id=?', (id_doc,))
        conn.commit()
        conn.close()