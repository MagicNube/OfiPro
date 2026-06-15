# OfiFactura

Aplicación local de facturación para crear clientes, presupuestos y facturas en PDF.

## Requisitos

- Python 3.11 o superior
- Windows, para abrir automáticamente los PDF generados

## Instalación

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecución

```powershell
python main.py
```

## Notas de uso

- Los documentos se guardan en la carpeta `documentos`.
- La base de datos SQLite vive en `database/facturacion.db`.
- No se permite crear dos documentos del mismo tipo con el mismo número.
- No se pueden borrar clientes que ya tengan presupuestos o facturas asociados.
