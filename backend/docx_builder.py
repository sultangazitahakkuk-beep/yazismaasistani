"""Resmi Yazışma Usul ve Esasları'na uygun bellek içi Word (.docx) üreteci."""

from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


def _remove_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for border_name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{border_name}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tbl_pr.append(borders)


def _set_run_font(run, name: str = "Times New Roman", size_pt: int = 12, bold: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.get_or_add_rFonts()
    r_fonts.set(qn("w:eastAsia"), name)
    r_fonts.set(qn("w:cs"), name)


def build_official_docx(draft: dict[str, Any]) -> bytes:
    """Taslak JSON verisinden A4 formatında resmi yazı .docx byte çıktısı üretir."""
    doc = Document()

    # Sayfa düzeni: A4, 2.5 cm kenar boşluğu
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # Üst Başlık (ortalı, kalın, büyük harf)
    for key in ("ust_baslik_1", "ust_baslik_2", "ust_baslik_3"):
        val = (draft.get(key) or "").strip()
        if not val:
            continue
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.05
        _set_run_font(p.add_run(val), size_pt=12, bold=True)

    # Boşluk
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(12)

    # Sayı / Tarih satırı (kenarlıksız 2 sütun tablo)
    table = doc.add_table(rows=2, cols=2)
    table.autofit = True
    _remove_table_borders(table)

    # Satır 1: Sayı | Tarih
    c_sayi = table.cell(0, 0).paragraphs[0]
    c_sayi.paragraph_format.space_after = Pt(2)
    _set_run_font(c_sayi.add_run("Sayı	: "), bold=True)
    _set_run_font(c_sayi.add_run((draft.get("sayi") or "").strip()))

    c_tarih = table.cell(0, 1).paragraphs[0]
    c_tarih.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    c_tarih.paragraph_format.space_after = Pt(2)
    _set_run_font(c_tarih.add_run((draft.get("tarih") or "").strip()))

    # Satır 2: Konu | boş
    c_konu = table.cell(1, 0).paragraphs[0]
    c_konu.paragraph_format.space_after = Pt(6)
    _set_run_font(c_konu.add_run("Konu	: "), bold=True)
    _set_run_font(c_konu.add_run((draft.get("konu") or "").strip()))

    # Hitap
    hitap = (draft.get("hitap") or "").strip()
    if hitap:
        p_hitap = doc.add_paragraph()
        p_hitap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_hitap.paragraph_format.space_before = Pt(18)
        p_hitap.paragraph_format.space_after = Pt(12)
        _set_run_font(p_hitap.add_run(hitap), bold=True)

    # İlgi
    ilgi = (draft.get("ilgi") or "").strip()
    if ilgi:
        p_ilgi = doc.add_paragraph()
        p_ilgi.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_ilgi.paragraph_format.space_after = Pt(10)
        _set_run_font(p_ilgi.add_run("İlgi	: "), bold=True)
        _set_run_font(p_ilgi.add_run(ilgi))

    # Metin paragrafları
    paragraflar = draft.get("paragraflar") or []
    if isinstance(paragraflar, str):
        paragraflar = [line.strip() for line in paragraflar.split("\n") if line.strip()]

    for text in paragraflar:
        t = (text or "").strip()
        if not t:
            continue
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.15
        _set_run_font(p.add_run(t))

    # İmza bloğu (sağa hizalı)
    p_space = doc.add_paragraph()
    p_space.paragraph_format.space_before = Pt(24)

    imza_ad = (draft.get("imza_ad") or "").strip()
    imza_unvan = (draft.get("imza_unvan") or "").strip()

    sig_p = doc.add_paragraph()
    sig_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sig_p.paragraph_format.left_indent = Cm(8.5)
    sig_p.paragraph_format.space_after = Pt(1)
    _set_run_font(sig_p.add_run("e-imzalıdır"), size_pt=10)

    if imza_ad:
        p_ad = doc.add_paragraph()
        p_ad.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_ad.paragraph_format.left_indent = Cm(8.5)
        p_ad.paragraph_format.space_before = Pt(6)
        p_ad.paragraph_format.space_after = Pt(1)
        _set_run_font(p_ad.add_run(imza_ad), bold=True)

    if imza_unvan:
        p_unv = doc.add_paragraph()
        p_unv.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_unv.paragraph_format.left_indent = Cm(8.5)
        p_unv.paragraph_format.space_after = Pt(12)
        _set_run_font(p_unv.add_run(imza_unvan))

    # Ek / Dağıtım
    ek = (draft.get("ek") or "").strip()
    if ek:
        p_ek = doc.add_paragraph()
        p_ek.paragraph_format.space_before = Pt(18)
        p_ek.paragraph_format.space_after = Pt(4)
        _set_run_font(p_ek.add_run("Ek: "), size_pt=11, bold=True)
        _set_run_font(p_ek.add_run(ek), size_pt=11)

    dagitim = (draft.get("dagitim") or "").strip()
    if dagitim:
        p_dag = doc.add_paragraph()
        p_dag.paragraph_format.space_before = Pt(6)
        _set_run_font(p_dag.add_run("Dağıtım: "), size_pt=11, bold=True)
        _set_run_font(p_dag.add_run(dagitim), size_pt=11)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
