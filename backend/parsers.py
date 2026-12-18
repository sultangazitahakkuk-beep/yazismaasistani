"""Bellek içi (in-memory) PDF, Word ve Excel dosya okuyucuları.

Hiçbir dosya diske yazılmaz; veri yalnızca RAM üzerinde işlenir.
"""

from io import BytesIO
from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

MAX_EXTRACTED_CHARS = 45000


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Dosya uzantısına göre metni bellekten çıkarır."""
    name = (filename or "").lower()

    if name.endswith(".pdf"):
        text = _parse_pdf(content)
    elif name.endswith(".docx"):
        text = _parse_docx(content)
    elif name.endswith((".xlsx", ".xlsm")):
        text = _parse_xlsx(content)
    elif name.endswith(".txt"):
        text = content.decode("utf-8", errors="replace")
    else:
        raise ValueError(
            "Desteklenmeyen dosya türü. Lütfen PDF, Word (.docx), Excel (.xlsx) veya TXT yükleyin."
        )

    text = text.strip()
    if not text:
        raise ValueError(
            "Dosyadan okunabilir metin çıkarılamadı (taranmış/görsel PDF olabilir)."
        )

    if len(text) > MAX_EXTRACTED_CHARS:
        text = text[:MAX_EXTRACTED_CHARS] + "\n\n[...Metin uzunluk sınırı nedeniyle kısaltıldı...]"
    return text


def _parse_pdf(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    parts = []
    for idx, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()
        if page_text:
            parts.append(f"--- Sayfa {idx} ---\n{page_text}")
    return "\n\n".join(parts)


def _parse_docx(content: bytes) -> str:
    doc = Document(BytesIO(content))
    parts = []

    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            parts.append(t)

    for table_idx, table in enumerate(doc.tables, start=1):
        rows = []
        for row in table.rows:
            cells = [c.text.replace("\n", " ").strip() for c in row.cells]
            if any(cells):
                rows.append(" | ".join(cells))
        if rows:
            parts.append(f"[Tablo {table_idx}]\n" + "\n".join(rows))

    return "\n".join(parts)


def _parse_xlsx(content: bytes) -> str:
    wb = load_workbook(BytesIO(content), data_only=True, read_only=True)
    parts = []
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = []
            for row in ws.iter_rows(values_only=True):
                cells = [str(v).strip() if v is not None else "" for v in row]
                if any(cells):
                    rows.append(" | ".join(cells))
                if len(rows) >= 200:
                    rows.append("[...ilk 200 satır alındı...]")
                    break
            if rows:
                parts.append(f"--- Sayfa: {sheet_name} ---\n" + "\n".join(rows))
    finally:
        wb.close()
    return "\n\n".join(parts)
