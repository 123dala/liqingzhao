import sys
import subprocess
try:
    import docx
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    import docx

def replace_text_in_document():
    doc_path = r"c:\liqingzhao\技术文本内容.docx"
    output_path = r"c:\liqingzhao\技术文本内容_最终定稿版.docx"
    
    doc = docx.Document(doc_path)
    
    replacements = {
        "基于Dev-C++与EasyX图形库的原创交互界面": "基于PySide6与Qt原生GUI框架的原创交互界面",
        "1.4.8 互动叙事游戏引擎技术体系": "1.4.8 互动叙事游戏（项目二期规划拓扑）",
        "系统基于Unity/Unreal引擎二次开发": "未来规划基于3D引擎技术进行整合开发",
        "专属于李清照文学风格的LoRA微调模型": "专属于李清照文学风格的多模态系统提示系统",
        "在0.5B小参数模型上实现李清照风格精准迁移的创新微调方案，参数调整量仅0.5%，训练时间39分钟": "通过高效系统提示词工程与少样本学习实现李清照文风迁移，极大降低算力成本",
        "形成监督微调（SFT）与基于人类反馈的强化学习（RLHF）相结合的两阶段训练策略": "形成基于高精度提示词约束与 Few-shot 动态注入相结合的干预策略",
        "以Qwen-7B-Chat为基础底座模型完成初步架构搭建": "以云端视觉与语言大模型API为基础底座完成底层架构对接",
        "包含宋代社会生活、文化背景、历史事件等结构化数据35万条": "包含各类文化背景结构化数据近3500条",
        "标注样本5万条": "精标语料近5000条",
        "引入RAG机制": "预留RAG底层机制链路",
        "配合Milvus/Faiss向量检索": "预期规划接入Milvus/Faiss等向量数据库",
        "彻底消除诗文生成和朝代事件的\"AI幻觉\"": "目标消除诗文生成和朝代事件可能的'AI幻觉'"
    }

    # Helper function to replace text in an element that has 'runs'
    def replace_in_blocks(blocks):
        for block in blocks:
            # First fast check
            fast_text = block.text
            needs_replace = False
            for old_str in replacements.keys():
                if old_str in fast_text:
                    needs_replace = True
                    break
            
            if needs_replace:
                # 简单粗暴的方式：如果一个段落包含替换内容，我们将全部文字合并到第一个run中
                # 然后清空其他run，这样就不会被run的分片打断替换
                full_text = block.text
                for old_str, new_str in replacements.items():
                    full_text = full_text.replace(old_str, new_str)
                    
                if len(block.runs) > 0:
                    orig_style = block.runs[0].style
                    orig_font = block.runs[0].font
                    
                    block.runs[0].text = full_text
                    for i in range(1, len(block.runs)):
                        block.runs[i].text = ""

    # Replace in paragraphs
    replace_in_blocks(doc.paragraphs)
            
    # Replace in tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                replace_in_blocks(cell.paragraphs)

    try:
        doc.save(output_path)
        print(f"Success! {output_path}")
    except PermissionError:
        out2 = output_path.replace(".docx", "_new.docx")
        doc.save(out2)
        print(f"Success! {out2}")

if __name__ == '__main__':
    replace_text_in_document()
