from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
import os

def create_code_pdf(input_txt='software_copyright_code.txt', output_pdf='source_code_document.pdf'):
    # Register a font that supports Chinese characters, assuming Windows font directory
    # Often standard for code is Courier or a monospaced font, but since copyright might need
    # standard look or supports Chinese comments, we can try to load simsun or msyh.
    font_path = 'C:\\Windows\\Fonts\\simsun.ttc'
    font_name = 'SimSun'
    
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
        except Exception:
            font_name = 'Helvetica'
    else:
        font_name = 'Helvetica'
        
    c = canvas.Canvas(output_pdf, pagesize=A4)
    width, height = A4

    # Setup margins and line metrics
    margin_left = 2 * cm
    margin_top = height - 2 * cm
    margin_bottom = 2 * cm
    
    font_size = 10.5  # Standard size equivalent to 5号字体
    line_height = 14
    
    if not os.path.exists(input_txt):
        print(f"Error: {input_txt} does not exist.")
        return

    with open(input_txt, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    y_position = margin_top
    page_num = 1
    
    c.setFont(font_name, font_size)
    c.drawString(width/2 - 1*cm, margin_bottom/2, f"第 {page_num} 页")
    
    for line in lines:
        text = line.rstrip('\n')
        # Simple text wrapping could be needed if lines are too long
        # but for code, usually it's fine or gets truncated/wrapped by standard means.
        # Reportlab canvas string doesn't auto-wrap. 
        # For software copyright, simple truncation or letting it bleed is sometimes accepted, 
        # but we can try to truncate it to fit A4 width (~80 chars).
        if len(text) > 85:
            text = text[:82] + "..."
            
        c.drawString(margin_left, y_position, text)
        y_position -= line_height
        
        # Check if we need a new page
        if y_position <= margin_bottom:
            c.showPage()
            page_num += 1
            y_position = margin_top
            c.setFont(font_name, font_size)
            c.drawString(width/2 - 1*cm, margin_bottom/2, f"第 {page_num} 页")
            
    c.save()
    print(f"Successfully generated {output_pdf} with {page_num} pages.")

if __name__ == '__main__':
    create_code_pdf()
