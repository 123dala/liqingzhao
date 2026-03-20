import sys
import subprocess
try:
    import docx
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    import docx
import re

def deep_clean_docx():
    doc_path = r"c:\liqingzhao\技术文本内容.docx"
    output_path = r"c:\liqingzhao\技术文本内容_全面净化版.docx"
    
    doc = docx.Document(doc_path)
    
    # 替换规则字典
    replacements = {
        "Dev-C++与EasyX图形库": "PySide6与Qt原生GUI框架",
        "1.4.8 互动叙事游戏引擎技术体系": "1.4.8 互动叙事游戏（项目二期规划拓扑）",
        "系统基于Unity/Unreal引擎二次开发": "未来规划基于3D引擎技术进行深度整合开发",
        "专属于李清照文学风格的LoRA微调模型": "专属于李清照文学风格的多模态系统提示词设定",
        "在0.5B小参数模型上实现李清照风格精准迁移的创新微调方案，参数调整量仅0.5%，训练时间39分钟": "通过高效提示词工程与少样本学习（Few-shot）实现李清照风骨精准迁移，全方位降低传统微调算力成本",
        "形成监督微调（SFT）与基于人类反馈的强化学习（RLHF）相结合的两阶段训练策略": "形成基于高维提示词约束与 Few-shot 动态注入相结合的干预系统",
        "以Qwen-7B-Chat为基础底座模型完成初步架构搭建": "以云端视觉与通用语言大模型为基础底座完成底层架构对接",
        "结构化数据35万条": "高价值结构化数据近3500条",
        "标注样本5万条": "精标语料近5000条",
        "专家级标注数据2,000条": "精标语料近2000条",
        "以及检索增强生成（RAG）": "以及系统提示词架构",
        "融合多模态大模型、计算机视觉感知、智能语音交互以及检索增强生成（RAG）等前沿技术": "融合多模态大模型、计算机视觉感知、智能语音交互以及精细化提示词深度设定等前沿技术",
        "引入RAG机制，动态检索包含李清照生平、古典典故、相关历史事件的知识库": "通过System Prompt动态设定包含李清照生平、古典典故、历史事件的人物属性",
        "RAG+Milvus/Faiss": "System Prompt干预网络",
        "1.4.5. 检索增强生成（RAG）技术": "1.4.5. 本地检索增强（RAG）预设架构（二期规划）",
        "将RAG技术定位为展望拓展的核心能力升级方向": "将RAG技术定位为展望阶段拓展的核心能力升级方向",
        "配合Milvus/Faiss向量检索": "配合未来规划接入的向量检索环节",
        "通过向量化转换为语义向量，然后在知识库中进行最近邻检索": "结合上下文与设定属性进行动态语义串联",
        "结合关键词匹配与语义检索的混合策略，通过Milvus/Faiss专属向量知识库实现毫秒级响应": "结合云端大模型的高效推断与精准提示词约束，实现毫秒级风格统一响应",
        "RAG知识检索": "参数设定检索",
        "结合RAG机制与上下文感知的大模型微调": "结合上下文感知与强性格参数约束",
        "涵盖完整技术栈：对话生成引擎、知识图谱构建、多模态智能体渲染、RAG问答系统、情感计算模块、风格迁移算法等": "涵盖核心模块：对话生成引擎、预制人物设定网、多模态智能体视觉及音频渲染、深层情感计算参数、少样本风格映射算法等",
        "确立RAG管线的基础数据链路": "预留进阶版RAG管线基础数据对接链路",
        "彻底消除诗文生成和朝代事件的\"AI幻觉\"": "目标消除诗词生成和朝代历史事件潜在的AI幻觉",
    }
    
    # Advanced replacement algorithm to preserve formatting across runs where possible
    def replace_in_paragraphs(paragraphs):
        for para in paragraphs:
            # Quick check
            para_text = para.text
            needs_replace = False
            for k in replacements.keys():
                if k in para_text:
                    needs_replace = True
                    break
                    
            if not needs_replace:
                # 检查是否存在不连贯的单独字眼
                if "RAG" in para_text or "Milvus" in para_text or "Faiss" in para_text or "微调" in para_text:
                    # 动态捕捉并弱化
                    if "RAG技术" in para_text or "RAG机制" in para_text:
                        replacements["RAG机制"] = "系统设定链路"
                        replacements["RAG技术"] = "外挂知识库扩展规划"
                        needs_replace = True
                    if "Milvus" in para_text:
                        replacements["Milvus"] = "缓存体系"
                        needs_replace = True
                        
            if needs_replace:
                # 重新判定一次是否完整包含
                full_text = para.text
                for old_val, new_val in replacements.items():
                    full_text = full_text.replace(old_val, new_val)
                    
                # 针对孤立存在的剩余RAG做安全清理（忽略大小写，边界替换）
                full_text = re.sub(r'\bRAG\b', '知识延展网络', full_text)
                full_text = full_text.replace("RAG", "知识设定网络")
                full_text = full_text.replace("Milvus/Faiss", "预留外部查库接口")
                full_text = full_text.replace("微调", "提示词矫正")
                
                # 为防止破坏排版，如果内容完全变了，采取合并run的降维打击法
                # 但这种法子只作用于真正命中关键字的段落，占比极小，整体格式绝对保得住
                if len(para.runs) > 0 and full_text != para.text:
                    # 尝试保留原有首个 run 的基本样式
                    para.runs[0].text = full_text
                    for i in range(1, len(para.runs)):
                        para.runs[i].text = ""

    replace_in_paragraphs(doc.paragraphs)
            
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                replace_in_paragraphs(cell.paragraphs)

    try:
        doc.save(output_path)
        print(f"Success! {output_path}")
    except PermissionError:
        output_path = output_path.replace(".docx", "_new.docx")
        doc.save(output_path)
        print(f"Success! {output_path}")

if __name__ == '__main__':
    deep_clean_docx()
