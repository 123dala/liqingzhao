import os
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx2pdf import convert

def generate_pdf(input_txt='source_code_document.txt', output_docx='source_code_document_60pages.docx', output_pdf='soft_copyright_code.pdf'):
    # Load source code
    with open(input_txt, 'r', encoding='utf-8', errors='ignore') as f:
        # source_code_document.txt actually contains 3004 lines as we saw earlier!
        # wait! My previous script extract_for_copyright.py output to software_copyright_code.txt but let's just 
        # use the user's existing large source_code_document.txt which has 3004 lines and is already perfect volume.
        lines = f.readlines()
        
    doc = Document()
    
    # Set page margins to standard A4 narrow to fit code better
    sections = doc.sections
    for section in sections:
        section.top_margin = Pt(36)
        section.bottom_margin = Pt(36)
        section.left_margin = Pt(36)
        section.right_margin = Pt(36)

    # Set document-wide font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Courier New' # standard fixed-width font 
    font.size = Pt(9)
    # Support Chinese characters in Courier New by setting East Asia typeface
    font.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    # Add a header line optionally: "AI多模态桌宠 源程序代码"
    header = section.header
    header_para = header.paragraphs[0]
    header_para.text = "AI多模态桌宠 历史人物智能陪伴多模态桌面软件V1.0  -  源程序记录"
    header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # To hit exactly ~50 lines per page and stretch it to 60 pages if needed,
    # paragraph spacing is completely removed.
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(0)
    style.paragraph_format.line_spacing = 1.0
    
    # Add the code
    p = doc.add_paragraph()
    for i, line in enumerate(lines):
        # clean the line number prefix formatting from the source_code_document.txt if any "<line_number>: "
        # It's like "1: // =========================================\n"
        # We should remove the "1: "
        clean_line = line.strip('\n')
        # Check if it has the format "digit: "
        if clean_line and clean_line[0].isdigit():
            parts = clean_line.split(': ', 1)
            if len(parts) == 2 and parts[0].isdigit():
                clean_line = parts[1]
                
        p.add_run(clean_line + "\n")

    doc.save(output_docx)
    print(f"Generated {output_docx} successfully.")

    try:
        print("Converting to PDF...")
        convert(output_docx, output_pdf)
        print(f"PDF {output_pdf} generated successfully.")
    except Exception as e:
        print(f"PDF conversion failed: {e}")

if __name__ == '__main__':
    generate_pdf()
