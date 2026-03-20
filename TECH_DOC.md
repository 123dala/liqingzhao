# 李清照多模态桌宠 - 技术架构与流程说明文档

本项目（李清照多模态桌面桌宠）是一个基于 **100% 纯 Python** 开发的集成桌面渲染、音频处理、计算机视觉处理与大语言模型 API 整合的综合性多模态桌面应用。为了保证 UI 的流畅性与交互的实时性，项目采用了严密的分层架构与**多线程并发模型**。


## 一、 技术栈概览

### 1. 核心框架与渲染
- **PySide6 (Qt for Python)**：用于构建和渲染所有的用户界面（UI）。
  - 使用了无边框窗口 (`Qt.WindowType.FramelessWindowHint`)、顶层置顶 (`Qt.WindowType.WindowStaysOnTopHint`) 和透明背景 (`Qt.WidgetAttribute.WA_TranslucentBackground`) 技术实现桌宠和聊天浮窗。
- **自定义事件拦截 (Event Filters)**：实现无边框UI的全局拖拽（通过重载 `eventFilter` 捕获鼠标事件）。

### 2. 人工智能与大语言模型 (LLM)
- **豆包大模型 API**：主要驱动后端文字和视觉理解交互。采用标准的 `/v3/responses` RESTFul 接口，传输 JSON 数据，支持流式或非流式对话。
- **多模态能力**：通过 Base64 编码方式，在对话请求中加入本地图片的 Base64 数据，使大模型具备看图赋诗等能力。

### 3. 音频处理 (多模态之耳与口)
- **SenseVoiceSmall (FunASR 驱动)**：完全离线化、轻量级的中文语音识别（ASR）模型。通过 `iic/SenseVoiceSmall` 实现快速音频转写。
- **SpeechRecognition & PyAudio**：用于麦克风音频流捕获、环境底噪校准（`adjust_for_ambient_noise`）与 VAD（静音截断 / Voice Activity Detection）支持。
- **火山引擎流式 TTS (Volcengine TTS)**：字节跳动提供的高质量文本转语音引擎，用于将 LLM 下发的文字转录成对应角色的流式自然语音并用 PyAudio 秒播。
- **Pygame Mixer**：用作音频文件（mp3）的异步播放器，提供非阻塞播放、队列处理以及中断播放等机制。

### 4. 视觉处理 (视频通话支持)
- **OpenCV (cv2)**：负责调用本地摄像头。通过读取并压缩实时帧到 RGB 格式，转交 Qt 渲染并在用户发言时临时落盘发出。
- **QImage / QPixmap**：用于 OpenCV 图像与 Qt 图形界面组件之间的类型桥接映射。

---

## 二、 核心模块及项目结构

系统被横向与纵向拆分成多个模块，互相解耦（分离 UI 展现和底层逻辑）：

1. **`main.py`**：应用启动入口。处理 `multiprocessing.freeze_support()` 兼容性，初始化全局的 Qt Application 和桌宠的实例。
2. **`ui_pet.py`**：桌宠主体控制类。管理定时器（每隔 10~30s 随机移动一次）、气泡文本的主动弹出（随机时间线），和双击/点击呼出全尺寸 `ui_chat.py` 聊天窗口的路由。
3. **`ui_chat.py` (Main Controller)**：整个对话窗的**控制枢纽**。负责拼装侧边栏、对话流展示、输入框、图片预览以及视频流预览。向下调度 `api_models`, `audio_recorder`, `video_capture` 等子模块。
4. **`components.py`**：细粒度前端组件的封装。包括聊天气泡 `ChatBubbleItem`、侧边栏 `SidebarWidget`、底部工具栏 `InputBarWidget` 等，解决过去 God Class 维度过大的问题。
5. **`session_manager.py`**：数据持久层。管理基于 UUID 的多会话系统，负责把聊天 JSON 分离保存和读写（文件名为 `chat_history_<uuid>.json`），并负责防碰撞。
6. **`audio_recorder.py`**：提供 `AudioRecorderWorker` 和 `ContinuousAudioWorker`，封装了从录音到转写回返文本信号（Signal）的过程。
7. **`video_capture.py`**：封装 `VideoCaptureWorker`，通过 `cv2.VideoCapture(0)` 读取图像流并在后台转化为 `QImage` 通知给 UI。
8. **`api_models.py`**：网络层模块。封装了网络通信协议头（Requests），同时采用 Qt 的 `QThread` 使得 LLM 的较长等待过程（网络 I/O）**绝对异步**，永远不会引起主 UI 线程无响应（ANR）。
9. **`audio_player.py`**：多线程语音播报队列处理器。生成音频文件后推送到内部队列逐步播放。

---

## 三、 核心业务流程 (Workflow)

整个项目最复杂的地方在于**基于多线程的事件驱动异步流**（Signal/Slot 机制）。以下是几个关键功能的流程链：

### 1. 文本/图片常规发送流程
```mermaid
sequenceDiagram
    participant User as 用户
    participant InputBar as ui_chat (UI)
    participant Session as session_manager
    participant ModelAPI as api_models (QThread)
    participant LLM as 豆包 API Server

    User->>InputBar: 键入文字 / 上传图片并发送
    InputBar->>InputBar: UI渲染用户气泡
    InputBar->>Session: 持久化保存 User 记录
    InputBar->>ModelAPI: request_chat(文字, [图片路径])
    ModelAPI->>LLM: HTTP JSON 异步请求 (Base64图片)
    Note over ModelAPI, LLM: 网络 I/O 时 UI 依然可点击
    LLM-->>ModelAPI: 返回 AI 生成内容
    ModelAPI-->>InputBar: 触发 on_success 信号
    InputBar->>InputBar: UI消除Loading气泡，渲染 Assistant 气泡
    InputBar->>Session: 持久化保存 Assistant 记录
```

### 2. 单次语音识别交互 (ASR)
1. 点击话筒 -> 启动 `AudioRecorderWorker` 线程。
2. 线程内通过 `speech_recognition` 检测环境底噪并挂断等待用户说话 -> 进入等待或收集音频数据。
3. 一旦发音完成（经过短暂静音），拿到 `.wav` 二进制内存数据（16kHz）。
4. 交给缓存在全局的 `funasr.AutoModel(SenseVoiceSmall)` 提取拼音/文字（开启 `use_itn` 文本正则）。
5. 通过 Qt `Signal` 抛出 `(text)` 路由回 `InputBarWidget` 文本框。

### 3. 沉浸式视频通话模式 (VAD + 视觉切片提取)
当用户点击「视频通话：开」时：
1. **启动两大核心子线程**：
   - 启动摄像头采集线程 `VideoCaptureWorker`（每隔几毫秒抛出一帧画面回调到 UI `VideoChatWidget` 上绘图）。
   - 启动麦克风常开监听流 `ContinuousAudioWorker`。
2. **多模态流收集与抓帧**：
   - `ContinuousAudioWorker` 检测到用户说话时，首先会让 `audio_player` 中断桌宠当前可能的喋喋不休（也就是“打断”功能）。
   - 当捕获完一句完整的 VAD 断句时，抛出 `finished_sentence` 信号给主控制器。
   - `ui_chat` 拿到文本的**同一毫秒**，去内存里克隆一张当前摄像头最新的那帧 `QImage`，并作为临时 JPG 文件落盘。
3. **合成发送**：系统将刚才听到的那句话，以及那一瞬间截取的 JPG 文件，打包当做正常的带有图像的 Chat API 请求发送给 LLM。这就实现了 "我看不到你一直动，但我能准确看到你说话那一刻你在干什么" 的近似视觉通话系统。
