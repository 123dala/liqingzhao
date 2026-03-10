"""Word文档生成辅助模块"""
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def setup_doc(doc):
    for s in doc.sections:
        s.top_margin = Cm(2.54)
        s.bottom_margin = Cm(2.54)
        s.left_margin = Cm(3.17)
        s.right_margin = Cm(3.17)
    st = doc.styles['Normal']
    st.font.name = 'SimSun'
    st.font.size = Pt(12)
    st._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    st.paragraph_format.line_spacing = 1.5

def add_page_number(doc):
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("第 ")
    for tag, attrs, text in [
        ('w:fldChar', {'w:fldCharType': 'begin'}, None),
        ('w:instrText', {'xml:space': 'preserve'}, 'PAGE'),
        ('w:fldChar', {'w:fldCharType': 'separate'}, None),
        ('w:fldChar', {'w:fldCharType': 'end'}, None),
    ]:
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k), v)
        if text:
            el.text = text
        r._r.append(el)
    p.add_run(" 页 / 共 ")
    r2 = p.add_run()
    for tag, attrs, text in [
        ('w:fldChar', {'w:fldCharType': 'begin'}, None),
        ('w:instrText', {'xml:space': 'preserve'}, 'NUMPAGES'),
        ('w:fldChar', {'w:fldCharType': 'separate'}, None),
        ('w:fldChar', {'w:fldCharType': 'end'}, None),
    ]:
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k), v)
        if text:
            el.text = text
        r2._r.append(el)
    p.add_run(" 页")

def h1(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run(text)
    r.font.size = Pt(22)
    r.font.bold = True
    r.font.name = 'SimHei'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')

def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run(text)
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.name = 'SimHei'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')

def h3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.name = 'SimHei'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')

def para(doc, text, indent=False, size=12, bold=False):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = 'SimSun'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    return p

def cover(doc):
    for _ in range(6): doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("AI多模态桌宠")
    r.font.size = Pt(36); r.font.bold = True
    r.font.name = 'SimHei'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run("历史人物智能陪伴多模态桌面软件V1.0")
    r2.font.size = Pt(22); r2.font.bold = True
    r2.font.name = 'SimHei'
    r2._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')
    for _ in range(3): doc.add_paragraph()
    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r3 = p3.add_run("用 户 操 作 说 明 书")
    r3.font.size = Pt(28); r3.font.bold = True
    r3.font.name = 'SimHei'
    r3._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')
    for _ in range(8): doc.add_paragraph()
    for line in ["软件版本：V1.0", "著作权人：[您的姓名/公司名称]",
                 "编写日期：2026年03月", "文档密级：公开"]:
        para(doc, line, size=14).alignment = WD_ALIGN_PARAGRAPH.CENTER
