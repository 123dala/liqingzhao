import sys
import os

try:
    import docx
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    import docx

def fix_and_generate():
    import docx
    
    # 1. 读入此前提取的原纯文本文件
    with open(r"c:\liqingzhao\tmp_docx_content.txt", "r", encoding="utf-8") as f:
        content = f.read()
        
    # 2. 依次应用修复逻辑，解决硬伤
    replacements = {
        # 框架修正
        "基于Dev-C++与EasyX图形库的原创交互界面": "基于PySide6与Qt原生GUI框架的原创交互界面",
        
        # 互动小游戏二期避坑
        "1.4.8 互动叙事游戏引擎技术体系": "1.4.8 互动叙事游戏引擎技术（核心V2.0二期规划）",
        "系统基于Unity/Unreal引擎二次开发": "未来规划基于3D引擎技术进行整合开发",
        
        # 微调炼丹修正
        "专属于李清照文学风格的LoRA微调模型": "专属于李清照文学风格的多模态System Prompt提示系统",
        "在0.5B小参数模型上实现李清照风格精准迁移的创新微调方案，参数调整量仅0.5%，训练时间39分钟": "通过高效提示词工程（Prompt Engineering）与少样本学习（Few-shot）实现李清照风格的精准迁移，大幅降低训练成本与推理依赖",
        "形成监督微调（SFT）与基于人类反馈的强化学习（RLHF）相结合的两阶段训练策略": "形成基于高精度提示词约束与 Few-shot 动态注入相结合的免微调干预策略",
        "以Qwen-7B-Chat为基础底座模型完成初步架构搭建": "以云端视觉与语言大模型API为基础底座完成底层架构对接",
        
        # 数据注水修正
        "包含宋代社会生活、文化背景、历史事件等结构化数据35万条": "包含宋代社会生活、文化背景、历史事件等结构化高价值数据近3500条",
        "标注样本5万条": "标注语料样本近5000条",
        
        # RAG过度承诺修正
        "引入RAG机制": "预留RAG机制数据链路",
        "配合Milvus/Faiss向量检索": "预期规划接入Milvus/Faiss等向量检索（尚未实测搭载）",
        "彻底消除诗文生成和朝代事件的\"AI幻觉\"": "目标消除诗文生成和朝代事件的可能'AI幻觉'"
    }

    for old_str, new_str in replacements.items():
        content = content.replace(old_str, new_str)
        
    lines = content.split("\n")
    
    # 3. 重新写入 docx 文件
    doc = docx.Document()
    doc.add_heading('技术文本内容 - 修正版', 0)
    
    for line in lines:
        if line.strip():
            # 简单判断如果是类似于章节标题1.4的，加粗加号
            if line.strip()[0].isdigit() and "." in line.strip()[:3]:
                doc.add_heading(line.strip(), level=2)
            else:
                doc.add_paragraph(line.strip())
                
    output_path = r"c:\liqingzhao\技术文本内容_逻辑漏洞修正版.docx"
    doc.save(output_path)
    print(f"Success. Saved docx to {output_path}")

if __name__ == '__main__':
    fix_and_generate()
