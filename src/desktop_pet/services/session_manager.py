import os
import json
import uuid
import time
from typing import List, Optional, Dict, Any
from desktop_pet.core.utils import get_data_dir

class SessionManager:
    """会话数据管理器，负责本地 JSON 文件读写和当前会话数据的维护"""
    
    def __init__(self, sessions_dir: str = "sessions", character_id: str = ""):
        base = os.path.join(get_data_dir(), sessions_dir)
        if character_id:
            self._sessions_dir = os.path.join(base, character_id)
        else:
            self._sessions_dir = base
        os.makedirs(self._sessions_dir, exist_ok=True)
        
        self.current_session_file: Optional[str] = None
        self.chat_history: List[Dict[str, Any]] = []

    def get_all_sessions(self) -> List[str]:
        """返回所有会话文件路径（按时间倒序）"""
        try:
            files = [
                os.path.join(self._sessions_dir, f)
                for f in os.listdir(self._sessions_dir)
                if f.endswith(".json")
            ]
            files.sort(key=os.path.getmtime, reverse=True)
            return files
        except Exception:
            return []

    def get_session_title(self, path: str) -> str:
        """从会话文件提取标题（取第一条用户消息前20字）"""
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for msg in data:
                if msg.get("role") == "user":
                    text = str(msg.get("content", "")).strip()
                    if not text:
                        if msg.get("_image_paths"):
                            return "[图片]"
                        return "[未命名内容]"
                    
                    if len(text) > 20:
                        chars = []
                        for i, ch in enumerate(text):
                            if i >= 20:
                                break
                            chars.append(ch)
                        return "".join(chars) + "…"
                    return text
            return os.path.basename(path)
        except Exception:
            return os.path.basename(path)

    def load_session(self, path: str) -> List[Dict[str, Any]]:
        """读取会话内容并设置为当前活动会话，返回历史消息列表"""
        self.current_session_file = path
        self.chat_history.clear()
        try:
            with open(path, "r", encoding="utf-8") as f:
                self.chat_history = json.load(f)
        except Exception:
            pass
        return self.chat_history

    def new_session(self) -> None:
        """开启新会话，清空当前内存历史并解绑文件"""
        self.current_session_file = None
        self.chat_history.clear()

    def add_message(self, role: str, content: Any, image_paths: Optional[List[str]] = None) -> None:
        """将新消息追加到当前内存历史中并自动执行保存"""
        entry = {"role": role, "content": content}
        if image_paths:
            entry["_image_paths"] = image_paths
            
        self.chat_history.append(entry)
        self.save_session()
        
    def append_to_session(self, path: str, role: str, content: Any, image_paths: Optional[List[str]] = None) -> None:
        """为指定的会话文件追加记录（即使它不是当前正在显示的会话）"""
        if path == self.current_session_file:
            self.add_message(role, content, image_paths)
            return
            
        try:
            if not os.path.exists(path):
                return
            with open(path, "r", encoding="utf-8") as f:
                history = json.load(f)
                
            entry = {"role": role, "content": content}
            if image_paths:
                entry["_image_paths"] = image_paths
                
            history.append(entry)
            
            with open(path, "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def save_session(self) -> None:
        """持久化当前聊天历史到会话文件中"""
        if not self.chat_history:
            return
            
        if self.current_session_file is None:
            unique_id = str(uuid.uuid4().hex)[:8]
            self.current_session_file = os.path.join(
                self._sessions_dir, f"session_{int(time.time())}_{unique_id}.json"
            )
            
        try:
            current_file = str(self.current_session_file)
            with open(current_file, "w", encoding="utf-8") as f:
                json.dump(self.chat_history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def delete_session(self, path: str) -> bool:
        """删除指定会话文件，如果正好是当前会话则开启新会话"""
        try:
            if os.path.exists(path):
                os.remove(path)
            # 如果删除的是当前会话，清空状态
            if path == self.current_session_file:
                self.new_session()
            return True
        except Exception:
            return False
