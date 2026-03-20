import zipfile
import xml.etree.ElementTree as ET
import sys

def read_docx(file_path):
    try:
        with zipfile.ZipFile(file_path) as docx:
            xml_content = docx.read('word/document.xml')
            
        tree = ET.fromstring(xml_content)
        
        # The w namespace
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        
        texts = []
        for p in tree.iterfind('.//w:p', ns):
            p_text = ""
            for t in p.iterfind('.//w:t', ns):
                if t.text:
                    p_text += t.text
            if p_text:
                texts.append(p_text)
                
        with open('tmp_docx_content.txt', 'w', encoding='utf-8') as f:
            f.write("\n".join(texts))
            
        print("Success")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    read_docx(r"c:\liqingzhao\技术文本内容.docx")
