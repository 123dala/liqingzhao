import sys
import subprocess
import os

def install_and_import():
    try:
        import docx
    except ImportError:
        print("python-docx not found, installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
        print("Installed python-docx")

install_and_import()

import docx
from docx.shared import Inches

def create_word():
    doc = docx.Document()
    doc.add_heading('技术文本图表设计方案', 0)
    
    doc.add_paragraph('根据《技术文本内容.docx》的内容，以下为您提取并设计的专业技术图与对比表格。您可以直接在排版时使用这些表格，或使用对应的生成代码渲染出高质量的技术架构图。')
    
    # 图表 1
    doc.add_heading('图表 1：多模态李清照智能体五层技术架构图（对应1.4节）', level=2)
    doc.add_paragraph('图表类型：Mermaid 架构图 (技术演进与分层逻辑设计)')
    doc.add_paragraph('设计思路：清晰展示“从数据输入到界面呈现”的硬核技术分层逻辑，凸显系统高度解耦的并发设计。')
    doc.add_paragraph('''UI作图/排版提示词（Prompt）：\n绘制一张纵向的5层技术架构图。配色采用冷色的“科技蓝”与“雅致灰”。自下而上分别为：输入捕获层、信号处理层、模型通信层、知识检索与生成层、顶层UI展示层。各层之间用虚线箭头连接，以表现数据流向上层传递与反馈的逻辑过程，体现出模块化解耦与并发处理的专业感。''')
    doc.add_paragraph('附 Mermaid 代码参考：')
    doc.add_paragraph('''graph TD
    subgraph 顶层 UI 展示层
        UI1[PySide6无边框透明渲染]
        UI2[沉浸式桌面展示系统]
    end
    subgraph 知识检索与生成层
        Gen1[System Prompt全景干预]
        Gen2[RAG知识架构预设(V2.0)]
        Gen3[Milvus/Faiss拓展节点]
    end
    subgraph 模型通信层
        Mod1[商用/开源通用大模型基座]
        Mod2[云端视觉与语言大模型]
        Mod3[时序网络集群通信]
    end
    subgraph 信号处理层
        Sig1[SenseVoice+VAD离线语音识别]
        Sig2[历史图片/关键帧Base64编码]
        Sig3[跨模态时域对齐机制]
    end
    subgraph 输入捕获层
        Cap1[高频麦克风音频采集 16kHz]
        Cap2[即时摄像头帧画面获取]
        Cap3[键鼠物理外部行为]
    end
    Cap1 --> Sig1
    Cap2 --> Sig2
    Cap3 --> Sig3
    Sig1 --> Mod3
    Sig2 --> Mod3
    Sig3 --> Mod3
    Mod3 --> Mod1
    Mod1 --> Gen1
    Mod1 --> Gen2
    Gen2 --> Gen3
    Gen1 --> UI1
    Gen3 --> UI2''')

    # 图表 2
    doc.add_heading('图表 2：跨模态时域对齐交互时序图（对应1.4.6节）', level=2)
    doc.add_paragraph('图表类型：Mermaid 时序图 (算法推导与通信过程)')
    doc.add_paragraph('设计思路：将“三层递进式交互流程”转化为严谨的计算机时序通信图，体现从用户触发到系统输出的毫秒级时序逻辑。')
    doc.add_paragraph('''附 Mermaid 代码参考：
sequenceDiagram
    participant User as 用户环境
    participant IOD as 硬件侦测层(VAD/摄像头)
    participant Engine as 时域对齐合并引擎
    participant LLM as VLM多模态大模型
    participant Render as 桌面渲染与TTS

    User->>Render: 被动接触 (主动搭讪/文化漫步)
    User->>IOD: 发起语音对话 / 开启摄像头
    IOD->>Engine: 捕获16kHz音频流 + 触发检测
    IOD->>Engine: 同步抓取最新内存缓存视频帧
    Note over Engine: 执行毫秒级“声画时间戳合并”
    Engine->>LLM: 封装Payload (Base64图文合并文本)
    LLM->>LLM: System Prompt注入与古典风格约束
    LLM->>LLM: RAG预留接口 (规划拓展知识比对)
    LLM-->>Engine: 返回古典风格流式生成结果
    Engine->>Render: 异步触发 Pygame Mixer 语音合成
    Render-->>User: 桌面UI同步口型渲染与动作执行''')

    # 图表 3
    doc.add_heading('图表 3：多模态文学生成底层技术与手段对比分析矩阵（对应1.4.4节）', level=2)
    table3 = doc.add_table(rows=5, cols=4)
    table3.style = 'Table Grid'
    hdr_cells = table3.rows[0].cells
    hdr_cells[0].text = '技术模块'
    hdr_cells[1].text = '核心算法与应用方法'
    hdr_cells[2].text = '核心功能与效用描述'
    hdr_cells[3].text = '评估/收益指标'
    
    data3 = [
        ['全景约束系统', '角色系统级 Prompt Engineering', '彻底剥离现代词汇与AI身份，实现极具真实感的李清照文风与身份认知降维塑造', '风格还原度提升'],
        ['跨域意象转译', 'Few-shot 上下文自适应学习', '动态注入古典意象样例，引导核心模型自动将“手机”等现代词汇转译为“发光的琉璃匣”', '解决穿越感与语境撕裂'],
        ['知识架构预设', 'RAG引擎预留数据链路', '规划于V2.0挂载宋代生平等资料库进行特征重排，阻断长文生成的“AI幻觉”', '彻底规避学术认知差错(规划中)'],
        ['多维感官映射', '情感参数化化控制与层级分析', '注入用户自定义情感并配合分层语义构建，动态附带(微表情、微动作)舞台暗示性文本', '提升立体感与数字人拟真度']
    ]
    for i, row in enumerate(data3):
        row_cells = table3.rows[i+1].cells
        for j, text in enumerate(row):
            row_cells[j].text = text

    # 图表 4
    doc.add_heading('图表 4：系统功能与应用层面对标分析表（对应2.1.1、2.1.2节）', level=2)
    table4 = doc.add_table(rows=5, cols=4)
    table4.style = 'Table Grid'
    hdr_cells = table4.rows[0].cells
    hdr_cells[0].text = '评估维度'
    hdr_cells[1].text = '国外先进解决方案 (例:GPT-4o)'
    hdr_cells[2].text = '国内通用/泛文娱模型 (例:虚拟主播)'
    hdr_cells[3].text = '李清照多模态桌面智能体 (本项目)'
    
    data4 = [
        ['跨模态推理', '强（原生多模态融合、极强泛化能力）', '较弱（多采用缝合架构、缺少模态对齐）', '中强（听觉视觉时域对齐，专注人物场景）'],
        ['文化语义理解', '弱（缺乏中华深层历史文化、诗词及吟唱理解）', '较强（拥有基础中文语境，但常发生人格漂移）', '极强（专属高质量宋代数据集，学术级背书）'],
        ['交互产品形态', 'Web端为主，通用任务驱动', 'APP端、直播展示为主，功能单一且缺乏陪伴', '桌面常驻无边框挂载，超低资源占用'],
        ['情感与人设深度', '人格宽泛，易回归AI助手本位', '偏重形象表现，缺乏学术内涵和深层交互', '基于动态叙事与RLHF的强角色一致性控制']
    ]
    for i, row in enumerate(data4):
        row_cells = table4.rows[i+1].cells
        for j, text in enumerate(row):
            row_cells[j].text = text

    # 图表 5
    doc.add_heading('图表 5：自主知识产权与技术护城河三年演进图（对应1.5节）', level=2)
    doc.add_paragraph('图表类型：Mermaid 路线图 (Roadmap / Gantt)')
    doc.add_paragraph('设计思路：将1.5节晦涩的专利数据与战略抽象为阶梯式增长的商业路线图。')
    doc.add_paragraph('''附 Mermaid 代码参考：
gantt
    title 李清照多模态项目：知识产权与技术护城河三年演进图
    dateFormat  YYYY-MM-DD
    section 第一年 (2025) 核心技术期
    核心技术专利密集申请        :a1, 2025-01-01, 360d
    四维人格编码与古典文学复现方法  :active, a2, 2025-03-01, 150d
    桌面双模态无缝交互系统专利    :active, a3, 2025-06-01, 180d
    section 第二年 (2026) 平台拓展期
    商业模式与平台化技术专利布局  :b1, 2026-01-01, 360d
    多人物IP智能切换通讯系统     :b2, 2026-02-01, 180d
    跨模态文化沉浸式生成引擎专利  :b3, 2026-06-01, 150d
    section 第三年 (2027) 国际生态期
    全产业链与国际生态标准构建    :c1, 2027-01-01, 360d
    Cross-cultural AI 生成专利 :c2, 2027-02-01, 200d
    文化AI内容确权与分发系统标准  :c3, 2027-06-01, 150d''')

    # 图表 6
    doc.add_heading('图表 6：项目全生命周期风险管理与应对矩阵（对应第八部分）', level=2)
    table6 = doc.add_table(rows=6, cols=4)
    table6.style = 'Table Grid'
    hdr_cells = table6.rows[0].cells
    hdr_cells[0].text = '潜在风险域'
    hdr_cells[1].text = '核心威胁触发点'
    hdr_cells[2].text = '影响定级'
    hdr_cells[3].text = '系统性控制与闭环应对措施'
    
    data6 = [
        ['大模型技术研发', 'AI技术快速迭代导致产品落后，核心算法与数据防外泄能力薄弱', '极高', '引入MVP验证模型；与算力中心建立加密合作架构，实施严格权限切割；持续导入RLHF微调保持参数优势。'],
        ['人才与团队管理', '高校项目的薪酬局限致人才被虹吸流失；带走核心资产', '高', '建立股权激励通道与合理的竞业限制协议；研发管线模块化隔离，防范单点泄露。'],
        ['市场与同态竞争', '头部科技或教育企业入场发力古典IP，同质化应用红海爆发', '中-高', '深挖“学术权威加持”与“超沉浸多模态挂载”双差异化壁垒，形成难复制的数据护城河。'],
        ['文化版权与学术', '大模型生成内容违背历史学理；虚拟形象引发公版与再创作确权争议', '极高', '启动V2版本RAG史实比对开发计划；设立专家多维标注把关机制。完成模型全链路的软著与IP专属化登记。'],
        ['项目运营与合规', '算力成本飙升导致资金压力；教育与文创相关政策转向', '中', '引入量化与蒸馏技术降低单次并发Token运行成本；构筑灵活轻量化部署与严密财务预警防线。']
    ]
    for i, row in enumerate(data6):
        row_cells = table6.rows[i+1].cells
        for j, text in enumerate(row):
            row_cells[j].text = text

    output_path = r"c:\liqingzhao\技术图表设计方案_V2修正版.docx"
    doc.save(output_path)
    print(f"Docx saved to {output_path}")

create_word()
