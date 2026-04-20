"""
用户自定义设置管理模块
将用户配置持久化到 user_settings.json，与 exe 同目录
"""

import os
import json

from desktop_pet.core.utils import get_data_dir

# 设置文件路径：保存到用户数据目录
_SETTINGS_DIR = get_data_dir()
_SETTINGS_FILE = os.path.join(_SETTINGS_DIR, "user_settings.json")

# 内存缓存
_settings: dict = {}

# 支持的配置项 key -> config.py 中对应的全局变量名
_KEY_MAP = {
    "api_key":          "API_KEY",
    "base_url":         "BASE_URL",
    "model_name":       "MODEL_NAME",
    "tts_appid":        "VOLC_TTS_APPID",
    "tts_access_token": "VOLC_TTS_ACCESS_TOKEN",
    "tts_secret_key":   "VOLC_TTS_SECRET_KEY",
    "auto_play_tts":    "AUTO_PLAY_TTS",
    "enable_switch_quote": "ENABLE_SWITCH_QUOTE",
    "auto_send_asr_text": "AUTO_SEND_ASR_TEXT",
}


def load() -> dict:
    """从 JSON 文件加载用户设置到内存缓存，若文件不存在则返回空 dict"""
    global _settings
    if os.path.exists(_SETTINGS_FILE):
        try:
            with open(_SETTINGS_FILE, "r", encoding="utf-8") as f:
                _settings = json.load(f)
        except (json.JSONDecodeError, OSError):
            _settings = {}
    else:
        _settings = {}
    return _settings


def save(data: dict) -> None:
    """将设置写入 JSON 文件并更新内存缓存"""
    global _settings
    _settings = data
    try:
        with open(_SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as e:
        print(f"[user_settings] 保存设置失败: {e}")


def get(key: str, default=None):
    """获取某个设置项"""
    return _settings.get(key, default)


def set_value(key: str, value) -> None:
    """设置某个配置项并立刻持久化"""
    _settings[key] = value
    save(_settings)


def apply_to_config() -> None:
    """
    将用户设置覆盖到 config 模块的全局变量上。
    只覆盖用户确实填写了（非空字符串）的字段。
    """
    from desktop_pet.core import config

    for settings_key, config_attr in _KEY_MAP.items():
        value = _settings.get(settings_key)
        if value is None:
            continue
        # 对于字符串类型的 key，只有非空才覆盖
        if isinstance(value, str) and not value.strip():
            continue
        setattr(config, config_attr, value)


def get_all() -> dict:
    """返回当前内存中所有设置的副本"""
    return dict(_settings)
