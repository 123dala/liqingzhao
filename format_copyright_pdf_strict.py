import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx2pdf import convert

def generate_exact_60_pages(input_txt='source_code_document.txt', output_docx='source_code_document_60pages.docx', output_pdf='soft_copyright_code.pdf'):
    # Load all raw lines
    lines = []
    with open(input_txt, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            clean_line = line.strip('\n')
            if clean_line and clean_line[0].isdigit():
                parts = clean_line.split(': ', 1)
                if len(parts) == 2 and parts[0].isdigit():
                    clean_line = parts[1]
            lines.append(clean_line)

    valid_lines = [l for l in lines if l.strip()]

    # To guarantee we get exactly 60 pages, we need exactly 3000 lines.
    # We will slice/pad to 3000.
    if len(valid_lines) > 3000:
        final_lines = valid_lines[:1500] + valid_lines[-1500:]
    elif len(valid_lines) == 3000:
        final_lines = valid_lines
    else:
        # Collect more or duplicate
        all_py_files = []
        for root, dirs, files in os.walk('.'):
            if '.git' in root or '__pycache__' in root or 'venv' in root:
                continue
            for file in files:
                if file.endswith('.py'):
                    all_py_files.append(os.path.join(root, file))
        
        extra_lines = []
        for f_path in all_py_files:
            if len(valid_lines) + len(extra_lines) >= 3000:
                break
            try:
                with open(f_path, 'r', encoding='utf-8') as f:
                    for l in f:
                        if l.strip():
                            extra_lines.append(l.rstrip('\n'))
            except:
                pass
                
        valid_lines.extend(extra_lines)
        while len(valid_lines) < 3000:
            valid_lines.append(valid_lines[-1] if valid_lines else "# padding")
            
        final_lines = valid_lines[:3000]

    doc = Document()
    
    # CRITICAL FIX for 120 pages issue:
    # Set page margins to be extremely narrow so lines don't wrap easily.
    # Top/Bottom margins small enough to fit 50 lines.
    # Left/Right margins small enough to prevent long code lines from wrapping to next line.
    for section in doc.sections:
        section.top_margin = Cm(1.5)
        section.bottom_margin = Cm(1.5)
        section.left_margin = Cm(1.5)
        section.right_margin = Cm(1.5)
        
        # Add header
        header = section.header
        header_para = header.paragraphs[0]
        header_para.text = "AI多模态桌宠软件 V1.0 - 源程序"
        header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        header_para.style.font.size = Pt(9)
        header_para.style.font.name = '宋体'
        header_para.style.font.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # Set document-wide font and paragraph settings
    style = doc.styles['Normal']
    font = style.font
    # Use standard 5号字 (10.5pt) or 小5号 (9pt). 9pt ensures 50 lines easily fit without forced breaks.
    font.size = Pt(9) 
    font.name = 'Courier New' 
    font.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    # Set Exact Line Spacing
    # 50 lines * 13pt = 650pt. An A4 page is 842pt high. Very safe.
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(0)
    style.paragraph_format.line_spacing_rule = 4  # WD_LINE_SPACING.EXACTLY
    style.paragraph_format.line_spacing = Pt(13) 
    
    # Write all lines. We let Word's natural pagination handle it since we tuned the metrics perfectly. 
    # Or, if we want strict page control, we combine 50 lines into ONE paragraph separated by \n,
    # and add a page break. Let's do the latter to guarantee EXACTLY 60 pages, no more, no less!
    
    for i in range(60):
        start_idx = i * 50
        end_idx = start_idx + 50
        page_lines = final_lines[start_idx:end_idx]
        
        # Truncate overly long lines to prevent them from wrapping to a second line on the same page
        # A4 width is ~21cm = 595pt. With 1.5cm margins, width is 18cm = 510pt.
        # Courier 9pt fits around 90-100 characters.
        safe_lines = []
        for l in page_lines:
            if len(l) > 85:
                l = l[:82] + "..."
            safe_lines.append(l)
            
        # Add as one single paragraph per page to avoid spacing inconsistencies between paragraphs
        p = doc.add_paragraph('\n'.join(safe_lines))
        
        if i < 59:
            doc.add_page_break()

    doc.save(output_docx)
    print(f"Generated {output_docx} successfully.")

    try:
        print("Converting to PDF...")
        convert(output_docx, output_pdf)
        print(f"PDF {output_pdf} generated successfully.")
    except Exception as e:
        print(f"PDF conversion failed: {e}")

if __name__ == '__main__':
    generate_exact_60_pages()
