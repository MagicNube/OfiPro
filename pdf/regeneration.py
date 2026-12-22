import os
import re
import shutil
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from money import stored_tax
from pdf.pdf_generator import PDFGenerator


def document_filename(tipo, numero, cliente, doc_id=None):
    prefijo = "Presupuesto" if tipo == "PRESUPUESTO" else "Factura"
    numero_limpio = re.sub(r'[<>:"/\\|?*]', "_", str(numero)).strip()
    cliente_limpio = re.sub(r'[<>:"/\\|?* ]', "_", str(cliente)).strip()
    if doc_id is not None:
        return f"{prefijo}_{numero_limpio[:80]}_ID{doc_id}.pdf"
    return f"{prefijo}_{numero_limpio}_{cliente_limpio}.pdf"


def list_documents(db):
    return [(tipo, row) for tipo in ("PRESUPUESTO", "FACTURA")
            for row in db.get_documentos_lista(tipo)]


def archive_invoice_pdfs(db, doc_id, directory):
    if not directory or not Path(directory).is_dir():
        raise FileNotFoundError("La carpeta PDF configurada no está disponible.")
    folder = Path(directory)
    documents = list_documents(db)
    row = next((row for tipo, row in documents if tipo == "FACTURA" and row[0] == doc_id), None)
    if row is None:
        raise ValueError("La factura no existe.")
    canonical = folder / document_filename("FACTURA", row[1], row[2], row[0])
    legacy = folder / document_filename("FACTURA", row[1], row[2].upper())
    key = os.path.normcase(legacy.name)
    legacy_count = sum(os.path.normcase(document_filename(tipo, item[1], item[2].upper())) == key
                       for tipo, item in documents)
    stable_names = {os.path.normcase(document_filename(tipo, item[1], item[2], item[0]))
                    for tipo, item in documents}
    safe_legacy = legacy if legacy.is_file() and legacy_count == 1 and key not in stable_names else None
    originals = [path for path in (canonical, safe_legacy) if path is not None and path.is_file()]
    if originals:
        root = folder / "PDFs_anteriores"
        root.mkdir(exist_ok=True)
        archive = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y-%m-%d_%H-%M-%S_"), dir=root))
        for path in originals:
            shutil.copy2(path, archive / path.name)
    return safe_legacy


def _format_number(value):
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def generate_from_db(db, doc_id, target, folder):
    header, lines, client = db.get_presupuesto_completo(doc_id)
    if not header or not client:
        raise ValueError("No se encuentra el documento o su cliente.")
    client_data = {
        "id": client[0], "nombre": client[1].upper(), "nif": client[2],
        "direccion": client[3], "email": client[4], "telefono": client[5],
    }
    items = [
        {"referencia": "", "descripcion": line[2],
         "cantidad": f"{line[3]:g}".replace(".", ","),
         "precio": _format_number(line[4]),
         "dto": f"{line[6]:g}".replace(".", ",") + "%" if line[6] else "",
         "importe": _format_number(line[5])}
        for line in lines
    ]
    subtotal, iva, total = header[5:8]
    PDFGenerator(target, output_directory=folder).generate(
        header[1], header[2], header[3], client_data, items,
        subtotal, iva, stored_tax(subtotal, total), total,
    )


@dataclass
class BatchResult:
    total: int
    completed: int = 0
    failed: list = field(default_factory=list)
    archive: Path | None = None
    ambiguous: int = 0

    @property
    def remaining(self):
        return self.total - self.completed - len(self.failed)


def regenerate_all(db, directory, documents=None, progress=None):
    folder = Path(directory)
    if not folder.is_dir():
        raise FileNotFoundError("La carpeta PDF configurada no está disponible.")
    documents = list_documents(db) if documents is None else documents
    result = BatchResult(total=len(documents))
    legacy_names = Counter(os.path.normcase(document_filename(tipo, row[1], row[2].upper()))
                           for tipo, row in documents)
    stable_names = {os.path.normcase(document_filename(tipo, row[1], row[2], row[0]))
                    for tipo, row in documents}

    for index, (tipo, row) in enumerate(documents):
        label = f"{tipo} {row[1]}"
        if progress and not progress(index, label):
            break
        try:
            canonical = document_filename(tipo, row[1], row[2], row[0])
            legacy = document_filename(tipo, row[1], row[2].upper())
            key = os.path.normcase(legacy)
            targets = []
            if (folder / canonical).is_file():
                targets.append(canonical)
            if legacy != canonical and (folder / legacy).is_file():
                if legacy_names[key] == 1 and key not in stable_names:
                    targets.append(legacy)
                else:
                    result.ambiguous += 1
            if not targets:
                targets.append(canonical)

            # Preserve every existing file before replacing any of this document's PDFs.
            for target in targets:
                original = folder / target
                if original.is_file():
                    if result.archive is None:
                        archive_root = folder / "PDFs_anteriores"
                        archive_root.mkdir(exist_ok=True)
                        result.archive = Path(tempfile.mkdtemp(
                            prefix=datetime.now().strftime("%Y-%m-%d_%H-%M-%S_"),
                            dir=archive_root,
                        ))
                    shutil.copy2(original, result.archive / target)

            for target in targets:
                generate_from_db(db, row[0], target, folder)
            result.completed += 1
        except Exception as exc:
            result.failed.append(f"{label}: {exc}")
    return result
