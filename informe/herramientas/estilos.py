"""Ajusta estilos del documento de referencia (antes de pandoc) y da formato final (después)."""
import sys
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

AZUL = RGBColor(0x14, 0x21, 0x3D)
FUENTE = "Arial"


def fuente(style, size=None, bold=None, color=None, name=FUENTE):
    f = style.font
    f.name = name
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if color is not None: f.color.rgb = color


def estilo(doc, nombre, base="Normal"):
    try:
        return doc.styles[nombre]
    except KeyError:
        s = doc.styles.add_style(nombre, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = doc.styles[base]
        return s


def referencia(ruta):
    doc = Document(ruta)
    for n in ("Normal", "Body Text", "First Paragraph", "Compact"):
        s = estilo(doc, n)
        fuente(s, 11, color=RGBColor(0, 0, 0))
        pf = s.paragraph_format
        pf.line_spacing = 1.1 if n == "Compact" else 1.2
        pf.space_after = Pt(2 if n == "Compact" else 6)
        pf.space_before = Pt(0)
        if n in ("Body Text", "First Paragraph"):
            pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for n, size, before in (("Heading 1", 16, 18), ("Heading 2", 13, 12), ("Heading 3", 11.5, 10)):
        s = estilo(doc, n)
        fuente(s, size, True, AZUL)
        s.font.italic = False
        s.paragraph_format.space_before = Pt(before)
        s.paragraph_format.space_after = Pt(6)
        s.paragraph_format.keep_with_next = True
    for n in ("Image Caption", "Table Caption", "Caption"):
        s = estilo(doc, n)
        fuente(s, 9.5, color=RGBColor(0x4A, 0x55, 0x68))
        s.font.italic = True
        s.paragraph_format.space_after = Pt(10)
    estilo(doc, "Table Caption").paragraph_format.keep_with_next = True
    s = estilo(doc, "Captioned Figure"); s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s.paragraph_format.keep_with_next = True
    s = estilo(doc, "Portada"); fuente(s, 13)
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER; s.paragraph_format.space_after = Pt(10)
    s = estilo(doc, "PortadaTitulo"); fuente(s, 24, True, AZUL)
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s.paragraph_format.space_before = Pt(60); s.paragraph_format.space_after = Pt(30)
    s = estilo(doc, "TituloIndice"); fuente(s, 16, True, AZUL)
    s.paragraph_format.space_after = Pt(12)
    for i in (1, 2):
        s = estilo(doc, f"TOC {i}" if f"TOC {i}" in [x.name for x in doc.styles] else f"toc {i}")
        fuente(s, 11, i == 1)
    doc.save(ruta)


def bordes(tabla):
    tblPr = tabla._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "A0A8B6")
        b.append(e)
    tblPr.append(b)


def sombrear(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def numero_pagina(seccion):
    p = seccion.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for tipo, texto in (("begin", None), (None, " PAGE "), ("end", None)):
        r = p.add_run()
        if tipo:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tipo); r._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = texto; r._r.append(it)
        r.font.size = Pt(9)


def final(ruta):
    doc = Document(ruta)
    for s in doc.sections:
        s.page_width, s.page_height = Cm(21.59), Cm(27.94)
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2.54)
        s.different_first_page_header_footer = True
        numero_pagina(s)
    ancho = 16.5  # cm útiles
    for t in doc.tables:
        bordes(t)
        tblPr = t._tbl.tblPr
        for e in tblPr.findall(qn("w:tblW")):
            tblPr.remove(e)
        tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), "5000"); tw.set(qn("w:type"), "pct"); tblPr.append(tw)
        # anchos de columna proporcionales al texto (raíz para equilibrar)
        n = len(t.columns)
        largos = [0.0] * n
        for fila in t.rows:
            for j, c in enumerate(fila.cells[:n]):
                largos[j] = max(largos[j], len(c.text) ** 0.6, 5.2 if fila is t.rows[0] else 3)
        tot = sum(largos)
        cms = [ancho * l / tot for l in largos]
        grid = t._tbl.tblGrid
        for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(int(cms[j] * 567)))
        for fila in t.rows:
            for j, c in enumerate(fila.cells[:n]):
                c.width = Cm(cms[j])
        for i, fila in enumerate(t.rows):
            if i == 0:
                trPr = fila._tr.get_or_add_trPr()
                h = OxmlElement("w:tblHeader"); trPr.append(h)
            for c in fila.cells:
                if i == 0:
                    sombrear(c, "14213D")
                for p in c.paragraphs:
                    p.paragraph_format.space_after = Pt(1)
                    p.paragraph_format.line_spacing = 1.05
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for r in p.runs:
                        r.font.size = Pt(8.5)
                        if i == 0:
                            r.font.bold = True; r.font.color.rgb = RGBColor(255, 255, 255)
    doc.save(ruta)


if __name__ == "__main__":
    {"referencia": referencia, "final": final}[sys.argv[1]](sys.argv[2])
