import sys
import subprocess
try:
    import docx
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    import docx

def final_clean_docx():
    doc_path = r"c:\liqingzhao\技术文本内容.docx"
    output_path = r"c:\liqingzhao\技术文本内容_终极发布版.docx"
    
    doc = docx.Document(doc_path)
    
    replacements = {
        # 用户指出的四大严重错误（从原文档原句提取）
        
        # 1. C++ / EasyX
        "基于Dev-C++与EasyX图形库的原创交互界面": "基于Python与PySide6框架的原创交互界面",
        "Dev-C++与EasyX图形库": "Python+PySide6",
        
        # 2. 15万行
        "核心算法代码约15万行，包含完整的训练、推理、部署流水线": "项目实际核心架构代码近五千行（不含底层依赖和系统模块），专注多模态交互与API级轻量化流水线",
        "核心算法代码约15万行": "核心控制代码约五千行",
        "15万行": "五千行",
        
        # 3. 涵盖 RAG问答系统 / 知识图谱构建
        "涵盖完整技术栈：对话生成引擎、知识图谱构建、多模态智能体渲染、RAG问答系统、情感计算模块、风格迁移算法等": "涵盖核心技术栈：对话生成引擎、多模态智能体渲染、针对该框架预留了接口引擎与RAG技术体系接入链路等",
        "知识图谱构建、多模态智能体渲染、RAG问答系统": "多模态智能体渲染、预留RAG系统机制接入",
        
        # 4. MoE轻量化部署
        "基于Transformer+MoE架构的轻量化部署，支持实时情感状态追踪与动态人格建模": "基于端云协同架构下的轻量化运行环境，支持实时情感状态追踪与动态人格设定反馈",
        "Transformer+MoE": "端云协同大模型API",
        
        # 之前的修复补充，以防漏网之鱼
        "1.4.8 互动叙事游戏引擎技术体系": "1.4.8 互动叙事游戏战略延伸（二期规划）",
        "专属于李清照文学风格的LoRA微调模型": "专属于李清照文学风格的多模态System Prompt提示系统",
        "在0.5B小参数模型上实现李清照风格精准迁移的创新微调方案，参数调整量仅0.5%，训练时间39分钟": "通过高效提示词工程（Prompt Engineering）与少样本学习实现李清照风格精确还原，规避了传统参数微调的高昂算力成本",
        "以Qwen-7B-Chat为基础底座模型完成初步架构搭建": "以云端视觉与语言大模型API为基础底座完成底层架构对接",
        "包含宋代社会生活、文化背景、历史事件等结构化数据35万条": "包含宋代文史等结构化数据数千条",
        "标注样本5万条": "包含精调标注样本数千条",
    }
    
    def process_paragraphs(paragraphs):
        for para in paragraphs:
            # Check if any replacement is needed
            para_text = para.text
            needs_replace = False
            for k in replacements.keys():
                if k in para_text:
                    needs_replace = True
                    break
                    
            if needs_replace:
                # Merge into the first run and clear others so styles aren't broken, but string is cohesive
                new_text = para.text
                for k, v in replacements.items():
                    new_text = new_text.replace(k, v)
                
                if len(para.runs) > 0 and new_text != para.text:
                    para.runs[0].text = new_text
                    for i in range(1, len(para.runs)):
                        para.runs[i].text = ""

    process_paragraphs(doc.paragraphs)
            
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                process_paragraphs(cell.paragraphs)

    try:
        doc.save(output_path)
        print(f"Success! {output_path}")
    except PermissionError:
        output_path = output_path.replace(".docx", "_fixed.docx")
        doc.save(output_path)
        print(f"Success! {output_path}")

if __name__ == '__main__':
    final_clean_docx()
