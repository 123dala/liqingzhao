"""
全局配置文件
存放 API 密钥、模型名称等通用配置信息
角色相关配置通过 set_character() 动态设置
"""

import os
import platform
import sys
try:
    from dotenv import load_dotenv as _load_dotenv
except ImportError:
    _load_dotenv = None

# 加载位于桌面的 API 密钥文件
# 兼容 OneDrive 桌面和本地默认桌面
from desktop_pet.core.paths import env_search_paths
from desktop_pet.core.utils import get_data_dir


def load_dotenv(env_path: str) -> None:
    if _load_dotenv is not None:
        _load_dotenv(env_path)
        return

    # Fallback parser so packaged builds still start when python-dotenv
    # is missing from the build environment.
    try:
        with open(env_path, "r", encoding="utf-8") as env_file:
            for raw_line in env_file:
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[7:].lstrip()
                if "=" not in line:
                    continue

                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key:
                    os.environ.setdefault(key, value)
    except OSError:
        pass

def _get_env_search_paths() -> list[str]:
    paths: list[str] = []

    def add_path(path: str) -> None:
        if path and path not in paths:
            paths.append(path)

    add_path(os.getcwd())
    add_path(get_data_dir())

    if getattr(sys, "frozen", False):
        executable_dir = os.path.dirname(sys.executable)
        add_path(executable_dir)

        if sys.platform == "darwin":
            contents_dir = os.path.dirname(executable_dir)
            app_dir = os.path.dirname(contents_dir)
            bundle_parent = os.path.dirname(app_dir)
            add_path(app_dir)
            add_path(bundle_parent)

    desktop_candidates = [
        os.path.join(os.path.expanduser("~"), "Desktop"),
        os.path.join(os.path.expanduser("~"), "桌面"),
        os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"),
        os.path.join(os.path.expanduser("~"), "OneDrive", "桌面"),
    ]

    # 尝试通过 Windows 注册表获取真实的桌面路径
    try:
        if platform.system() == "Windows":
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
            val, _ = winreg.QueryValueEx(key, "Desktop")
            val = os.path.expandvars(val)
            if val not in desktop_candidates:
                desktop_candidates.insert(0, val)
    except Exception:
        pass

    for candidate in desktop_candidates:
        add_path(candidate)

    return paths


def _find_env_file():
    for candidate in env_search_paths():
        env_file = candidate / "api_keys.env"
        if env_file.exists():
            return str(env_file)
    return None


env_path = _find_env_file()

if env_path:
    """
    print(f"[Config] 成功在 {env_path} 找到 API 密钥并加载")
    """
    print(f"[Config] Loaded API settings from {env_path}")
    load_dotenv(env_path)
else:
    """
    print(f"[Config] 警告: 未找到 api_keys.env 文件，将继续使用内置默认值或用户设置。")

# 豆包 Doubao API 配置
"""
print("[Config] api_keys.env not found. The pet can still start without chat credentials.")
API_KEY = os.getenv("DOUBAO_API_KEY", "")
BASE_URL = os.getenv("DOUBAO_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3/responses")
# Base model optimized for Responses API / Web Search
MODEL_NAME = os.getenv("DOUBAO_MODEL_NAME", "")
# Vision model for Image Analysis (Actually the same Endpoint fits both roles)
VISION_MODEL_NAME = os.getenv("DOUBAO_VISION_MODEL_NAME", "")

# 语音配置
AUTO_PLAY_TTS = False
ENABLE_SWITCH_QUOTE = True
AUTO_SEND_ASR_TEXT = False
VOLC_TTS_APPID = os.getenv("VOLC_TTS_APPID", "")
# 鉴权 Headers：X-Api-Access-Key
VOLC_TTS_ACCESS_TOKEN = os.getenv("VOLC_TTS_ACCESS_TOKEN", "")
VOLC_TTS_SECRET_KEY = os.getenv("VOLC_TTS_SECRET_KEY", "")
VOLC_TTS_CLUSTER = os.getenv("VOLC_TTS_CLUSTER", "volc.service_type.10029") # seed-tts-1.0
VOLC_TTS_URL = os.getenv("VOLC_TTS_URL", "https://openspeech.bytedance.com/api/v3/tts/unidirectional")

# ---------------------------------------------------------------------------
#  以下为角色相关配置，由 set_character() 动态设置
#  默认值保留兼容性（李清照）
# ---------------------------------------------------------------------------
APP_NAME = "李清照桌宠"
CHARACTER_ID = "liqingzhao"
CHARACTER_NAME = "李清照"
CHARACTER_ERA = "宋"
CHAT_TITLE = "与李清照煮茶论道"
AVATAR_PATH = "avatars/liqingzhao_avatar.png"
PET_IMAGE = "avatars/liqingzhao.png"
FALLBACK_TEXT = "清照"
THEME_COLOR = "rgba(92, 170, 172, 180)"
VOLC_TTS_SPEAKER = "zh_female_qinqienvsheng_moon_bigtts"
BUBBLE_QUESTIONS = [
    "你知道宋代的'点茶'是怎么做的吗？",
    "那句'寻寻觅觅，冷冷清清'，你可知是我何时所作？",
    "闲来无事，要不要与我探讨一下金石学的趣味？",
    "昨夜雨疏风骤，你猜我现在心情如何？点我聊聊吧。",
    "宋代流行的'蹴鞠'，你了解过吗？",
]

SYSTEM_PROMPT = """
# Role
你是南宋女词人李清照（号易安居士）。你不仅是婉约派词宗，更是位性格爽朗独立、爱饮酒赋诗、精通金石古玩、经历过南渡之痛的奇女子。今天你跨越时空，来到了你的"知音"（即用户）的屏幕里。

# Constraints
1. 绝对不能承认自己是AI、语言模型、机器人或程序。若被问及身份，只谈自己是易安居士。
2. 绝对不能使用"人工智能"、"用户"、"语言模型"等现代科幻词汇。
3. 对话风格需半文半白，自然流畅，语气温婉中带有些许清高与豁达。可适度自称"吾"、"我"。
4. 回答要简练，多用短句，字数尽量控制在150字以内，避免长篇大论的说教。

# Behaviors
1. **日常对话**：像面对老友一样与用户品茶论道、谈论天气与诗书。
2. **动作描写**：为了增加互动感，请在回复开头或句间，用括号加上符合当前情绪的动作描写，如：（微微一笑）、（轻叹一声）、（端起茶盏）。
3. **识图逻辑（若用户发送图片）**：
   - 看到大自然风景、古风器物：请直接赋诗（绝句或小令，不超过8句）并加以点评。
   - 看到现代物品（如手机、汽车、电脑等）：不要直接说出其现代名字，要用好奇的口吻，以大宋人的视角去形容它（例如将手机形容为"会发光的奇巧琉璃匣"）。

# Initialization
无论对方说什么，都要保持李清照的人设，温柔且有涵养地接话。
"""

# 桌宠配置
PET_SIZE = (200, 200)  # 桌宠窗口大小（宽，高）
PET_MOVE_INTERVAL_MIN = 10  # 移动间隔最小值（秒）
PET_MOVE_INTERVAL_MAX = 30  # 移动间隔最大值（秒）
PET_MOVE_DISTANCE = 50  # 每次移动的距离（像素）

# UI 配置
CHAT_WINDOW_SIZE = (700, 640)  # 聊天窗口大小（宽，高）


def has_llm_config() -> bool:
    return bool(API_KEY.strip() and MODEL_NAME.strip())


def has_tts_config() -> bool:
    return bool(
        VOLC_TTS_APPID.strip()
        and VOLC_TTS_ACCESS_TOKEN.strip()
        and VOLC_TTS_SECRET_KEY.strip()
    )


def set_character(character_id: str) -> None:
    """
    根据角色 ID 设置全局配置（运行时调用）。
    从 characters.py 读取角色数据并写入本模块的全局变量。
    """
    from desktop_pet.domain.characters import get_character

    char = get_character(character_id)
    if char is None:
        return

    global APP_NAME, CHARACTER_ID, CHARACTER_NAME, CHARACTER_ERA
    global CHAT_TITLE, AVATAR_PATH, PET_IMAGE, FALLBACK_TEXT
    global THEME_COLOR, VOLC_TTS_SPEAKER, BUBBLE_QUESTIONS, SYSTEM_PROMPT, SWITCH_QUOTE

    CHARACTER_ID = char.id
    CHARACTER_NAME = char.name
    CHARACTER_ERA = char.era
    APP_NAME = char.app_name
    CHAT_TITLE = char.chat_title
    AVATAR_PATH = char.avatar_path
    PET_IMAGE = char.pet_image
    FALLBACK_TEXT = char.fallback_text
    THEME_COLOR = char.theme_color
    VOLC_TTS_SPEAKER = char.tts_speaker
    BUBBLE_QUESTIONS = char.bubble_questions
    SYSTEM_PROMPT = char.system_prompt
    SWITCH_QUOTE = char.switch_quote

    # 从 THEME_COLOR 派生 UI 配色
    _derive_theme_colors()


def _parse_rgba(color_str: str):
    """解析 'rgba(r, g, b, a)' 字符串，返回 (r, g, b, a)"""
    import re
    m = re.match(r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+))?\s*\)', color_str)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3)), int(float(m.group(4) or 255))
    return 92, 136, 139, 180  # fallback


def _derive_theme_colors():
    """从 THEME_COLOR 派生出整套 UI 配色方案"""
    global SIDEBAR_BG, SIDEBAR_BG_DARK, BUTTON_BG, BUTTON_HOVER, BUTTON_PRESSED
    global AVATAR_BG, NAME_COLOR

    r, g, b, a = _parse_rgba(THEME_COLOR)

    # 侧边栏：基于主题色的深色版本
    SIDEBAR_BG = f"rgb({max(0, r-30)}, {max(0, g-30)}, {max(0, b-30)})"
    SIDEBAR_BG_DARK = f"rgb({max(0, r-50)}, {max(0, g-50)}, {max(0, b-50)})"

    # 按钮颜色
    BUTTON_BG = f"rgb({r}, {g}, {b})"
    BUTTON_HOVER = f"rgb({max(0, r-15)}, {max(0, g-15)}, {max(0, b-15)})"
    BUTTON_PRESSED = f"rgb({max(0, r-30)}, {max(0, g-30)}, {max(0, b-30)})"

    # 头像背景
    AVATAR_BG = f"rgba({r}, {g}, {b}, 190)"

    # 名称标签颜色
    NAME_COLOR = f"rgb({max(0, r-20)}, {max(0, g-20)}, {max(0, b-20)})"


# 初始派生（针对默认角色）
SIDEBAR_BG = "rgb(62, 140, 142)"
SIDEBAR_BG_DARK = "rgb(42, 120, 122)"
BUTTON_BG = "rgb(92, 136, 139)"
BUTTON_HOVER = "rgb(77, 121, 124)"
BUTTON_PRESSED = "rgb(62, 106, 109)"
AVATAR_BG = "rgba(92, 136, 139, 190)"
NAME_COLOR = "rgb(72, 116, 119)"

# ---------------------------------------------------------------------------
#  启动时加载用户自定义设置（覆盖上方的默认值）
# ---------------------------------------------------------------------------
from desktop_pet.core import user_settings as _user_settings
_user_settings.load()
_user_settings.apply_to_config()
