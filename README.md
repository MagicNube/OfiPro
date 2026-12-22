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

El primer arranque abre directamente el listado de clientes. Por defecto, la
base de datos se guarda en `Documentos/OfiFactura/facturacion.db` y los PDF
en `Documentos/OfiFactura/PDFs`. Las rutas de versiones anteriores se respetan.
En **Configuración** puedes cambiar las carpetas y abrirlas desde la aplicación.
Si eliges una carpeta de base de datos vacía, se copia la base actual; si ya
contiene una base de OfiFactura, se confirma su apertura y se selecciona una
carpeta PDF distinta. Al cambiar únicamente la ubicación de los documentos
se copian los PDF con nombres Factura_ y Presupuesto_, sin sobrescribir
archivos distintos. Los originales se conservan; las copias de seguridad
anteriores permanecen en la carpeta antigua. Si falta la base configurada,
la aplicación pide localizarla y no crea otra vacía.
La configuración se guarda en
`%APPDATA%\OfiFactura\config.json`.

## Copias de seguridad

Antes de actualizar, copia la base de datos y la carpeta de PDF a otro disco.
La aplicación crea una copia consistente de SQLite al primer arranque de cada
día en la carpeta `backups` junto a la base de datos. También permite crear
una copia manual desde Configuración, donde también se puede abrir la carpeta de copias. Las copias automáticas no incluyen los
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
