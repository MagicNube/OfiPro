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
archivos distintos. Los originales se conservan. Configuración permite
seleccionar de forma independiente la carpeta de copias; al cambiarla se
copian las copias anteriores sin sobrescribir las de destino. Si falta la base configurada,
la aplicación pide localizarla y no crea otra vacía. Si has movido PDFs o
copias manualmente con la aplicación cerrada, elige sus nuevas carpetas en
Configuración. Una carpeta PDF desaparecida no se recrea al exportar. La
carpeta de copias puede recrearse al arrancar para guardar la copia diaria,
pero las copias trasladadas no aparecerán hasta seleccionar su nueva ruta.
No se buscan archivos automáticamente por todo el disco.
La configuración se guarda en
`%APPDATA%\OfiFactura\config.json`.

## Copias de seguridad

Antes de actualizar, copia la base de datos y la carpeta de PDF a otro disco.
La aplicación crea una copia consistente de SQLite al primer arranque de cada
día, por defecto en la carpeta `backups` junto a la base de datos (configurable). También permite crear
una copia manual desde Configuración, donde también se puede abrir la carpeta de copias. Las copias automáticas no incluyen los
PDF y no se eliminan automáticamente. Conserva copias fuera del portátil.
Para restaurar, cierra la aplicación y sustituye `facturacion.db` por una copia.

Se conserva el esquema anterior y no se recalculan documentos existentes.
Los PDF nuevos y regenerados incluyen el ID interno en el nombre para evitar
colisiones; Abrir PDF sigue buscando también el nombre antiguo.
Si falla la exportación, el registro permanece guardado y se puede regenerar.

## Editar facturas

Selecciona una factura y pulsa **Editar Factura**. Puedes cambiar el cliente,
la fecha, el IVA y las líneas. El número, el estado y la relación con el
presupuesto se mantienen; el estado se cambia con su botón específico.
Antes de guardar se pide confirmar que la factura no ha sido emitida.
Para facturas ya emitidas, utiliza una factura rectificativa cuando proceda
(este programa aún no dispone de ese flujo). Se crea una copia de la base
y se archivan los PDF anteriores identificados antes de guardarlos de nuevo.
Si únicamente cambian datos no económicos, se conservan los importes históricos.

## Numeración y descripciones

Al crear un presupuesto o factura (también al convertir un presupuesto),
se propone el número siguiente de su serie, a partir de los números guardados.
Se conserva el formato y los ceros iniciales (por ejemplo, F-009 → F-010).
Las dos clases de documento llevan secuencias independientes; el número
sugerido se puede cambiar antes de guardar. Para empezar una serie anual
diferente, introduce su primer número manualmente. El historial de numeración
evita sugerir automáticamente números eliminados desde esta versión.
Los documentos anteriores no se renumeran.

El campo de descripción admite varios párrafos, en filas más altas.
Pulsa **Ampliar…** para editar el texto en una ventana grande, y confirma
con Aceptar o descarta los cambios con Cancelar.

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

## Regenerar todos los PDF

En Configuración, pulsa **Regenerar todos los PDF** para reconstruir los
documentos registrados con los datos actuales de empresa y clientes, sin
cambiar fechas, números ni importes de la base de datos. Se crean también
los que falten. Los archivos anteriores se conservan en
`PDFs_anteriores` dentro de la carpeta de documentos, y los nombres
antiguos ambiguos se dejan intactos.

## Compilación automática para Windows

El flujo de GitHub Actions **Compilar OfiFactura para Windows** realiza las
pruebas y prepara dos artefactos: la distribución rápida `OfiFactura-Windows`
(en una carpeta comprimida) y `OfiFactura-EXE` (un único ejecutable que
extrae sus bibliotecas al arrancar). Se descargan desde la ejecución del
flujo en la pestaña Actions.
