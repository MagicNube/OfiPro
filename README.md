# OfiFactura

Aplicación de escritorio para gestionar clientes, presupuestos y facturas en PDF.
Funciona localmente con Python, PyQt6, SQLite y ReportLab.

## Instalación (Windows, Python 3.11+)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

En el primer arranque se seleccionan las carpetas para la base de datos
(`facturacion.db`) y para los PDF. La configuración se guarda en
`%APPDATA%\OfiFactura\config.json`.

## Copias de seguridad

Antes de actualizar, copia la base de datos y la carpeta de PDF a otro disco.
La aplicación crea una copia consistente de SQLite al primer arranque de cada
día en la carpeta `backups` junto a la base de datos. También permite crear
una copia manual desde el menú lateral. Las copias automáticas no incluyen los
PDF y no se eliminan automáticamente. Conserva copias fuera del portátil.
Para restaurar, cierra la aplicación y sustituye `facturacion.db` por una copia.

Se conserva el esquema anterior y no se recalculan documentos existentes.
Los PDF nuevos y regenerados incluyen el ID interno en el nombre para evitar
colisiones; Abrir PDF sigue buscando también el nombre antiguo.
Si falla la exportación, el registro permanece guardado y se puede regenerar.

## Pruebas

```powershell
python -m unittest discover -s tests -v
```

## Empaquetar en Windows

```powershell
python -m pip install pyinstaller
pyinstaller --clean OfiFactura.spec
```

Distribuye toda la carpeta `dist/OfiFactura` (no solo el EXE). El modo
onedir evita extraer las bibliotecas a una carpeta temporal en cada arranque.
El anterior ejecutable no contiene estos cambios: debe recompilarse.
