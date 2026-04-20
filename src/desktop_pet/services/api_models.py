"""
大模型 API 封装类
处理与豆包 Doubao 的文本和图片网络请求
支持多线程非阻塞调用
兼容 OpenAI 格式（豆包、智谱等）
"""

import json
import requests
from typing import Optional, Callable, Dict, Any
from PySide6.QtCore import QThread, Signal, QObject
import base64
from desktop_pet.core import config


class ModelAPIWorker(QThread):
    """API 请求工作线程"""
    
    # 信号：请求完成时发送结果
    finished = Signal(dict)
    # 信号：请求出错时发送错误信息
    error = Signal(str)
    
    def __init__(self, api_key: str, base_url: str, model_name: str, 
                 messages: list, images: Optional[list] = None,
                 web_search: bool = False):
        super().__init__()
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.messages = messages
        self.images = images or []
        self.web_search = web_search
    
    def run(self):
        """在线程中执行 API 请求"""
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # ===== 图文双通道智能路由逻辑 =====
            if self.images:
                # 通道 B: 包含图片，均走 Responses API 
                endpoint_url = self.base_url
                target_model = getattr(config, "VISION_MODEL_NAME", self.model_name)
                
                chat_messages = []
                for idx, msg in enumerate(self.messages):
                    # 只有最后一条用户消息才附加本次上传的图片
                    if idx == len(self.messages) - 1 and msg["role"] == "user":
                        content_list = []
                        # 转换并添加图片
                        for img_path in self.images:
                            try:
                                if img_path.startswith("http://") or img_path.startswith("https://"):
                                    content_list.append({"type": "input_image", "image_url": img_path})
                                else:
                                    with open(img_path, "rb") as img_file:
                                        img_base64 = base64.b64encode(img_file.read()).decode('utf-8')
                                        ext = img_path.split('.')[-1].lower()
                                        mime = "image/png" if ext == 'png' else ("image/jpeg" if ext in ['jpg', 'jpeg'] else f"image/{ext}")
                                        content_list.append({"type": "input_image", "image_url": f"data:{mime};base64,{img_base64}"})
                            except Exception as e:
                                print(f"读取图片失败: {e}")
                        
                        # 再添加原文本 (API强制要求图文模型必须有文本)
                        text_content = msg.get("content", "")
                        if isinstance(text_content, list):
                            for item in text_content:
                                if isinstance(item, dict) and item.get("type") in ["text", "input_text"]:
                                    content_list.append({"type": "input_text", "text": item.get("text", "")})
                                elif isinstance(item, str):
                                    content_list.append({"type": "input_text", "text": item})
                            if not any(item.get("type") == "input_text" for item in content_list):
                                content_list.append({"type": "input_text", "text": "请分析图片"})
                        else:
                            text_str = str(text_content).strip()
                            if not text_str:
                                text_str = "请分析图片"
                            content_list.append({"type": "input_text", "text": text_str})
                            
                        chat_messages.append({"role": msg["role"], "content": content_list})
                    else:
                        # 历史消息：如果原本是列表，将其转换为符合 input_text 的格式
                        # 如果原本是字符串，直接包装为 input_text
                        content_val = msg.get("content", "")
                        fmt_content = []
                        if isinstance(content_val, list):
                            for item in content_val:
                                if isinstance(item, dict) and item.get("type") in ["text", "input_text"]:
                                    fmt_content.append({"type": "input_text", "text": item.get("text", "")})
                                # omit old historical images for simplicity, or handle them if needed
                        else:
                            text_str = str(content_val).strip()
                            if not text_str:
                                text_str = "[图片]"
                            fmt_content = [{"type": "input_text", "text": text_str}]
                            
                        if not fmt_content:
                            fmt_content = [{"type": "input_text", "text": "[图片]"}]
                            
                        chat_messages.append({"role": msg["role"], "content": fmt_content})
                
                payload = {
                    "model": target_model,
                    "input": chat_messages
                    # 视觉功能不传 tools
                }
            else:
                # 通道 A: 纯文本，走 Responses API + 搜索插件基础模型
                endpoint_url = self.base_url
                target_model = self.model_name
                
                formatted_messages = []
                for msg in self.messages:
                    fmt_msg = {"role": msg["role"]}
                    content = msg.get("content", "")
                    
                    if not str(content).strip():
                        content = "[图片]"
                        
                    if isinstance(content, str):
                        fmt_msg["content"] = [{"type": "input_text", "text": content}]
                    elif isinstance(content, list):
                        fmt_content = []
                        for item in content:
                            if isinstance(item, dict):
                                if item.get("type") in ["text", "input_text"]:
                                    text_val = item.get("text", "")
                                    if not text_val.strip():
                                        text_val = "[图片]"
                                    fmt_content.append({"type": "input_text", "text": text_val})
                                else:
                                    fmt_content.append(item)
                        fmt_msg["content"] = fmt_content
                    else:
                        fmt_msg["content"] = [{"type": "input_text", "text": str(content)}]
                    formatted_messages.append(fmt_msg)
                
                payload = {
                    "model": target_model,
                    "input": formatted_messages,
                }
                if self.web_search:
                    payload["tools"] = [{"type": "web_search"}]

            # 发送请求（增加重试机制，解决偶发的 SSLEOFError/网络中断问题）
            import time
            max_retries = 3
            response = None
            last_error = None
            
            for attempt in range(max_retries):
                try:
                    response = requests.post(
                        endpoint_url,
                        headers=headers,
                        json=payload,
                        timeout=30
                    )
                    break  # 请求成功，跳出循环
                except requests.exceptions.RequestException as e:
                    last_error = e
                    print(f"[API] 请求发生异常 (尝试 {attempt + 1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(1)  # 等待 1 秒后重试
                    else:
                        raise e  # 最后一次仍然失败，则抛出异常
            
            if response and response.status_code == 200:
                result = response.json()
                self.finished.emit(result)
            elif response:
                error_msg = f"API 请求失败: {response.status_code} - {response.text}"
                self.error.emit(error_msg)
                
        except Exception as e:
            self.error.emit(f"请求异常: {str(e)}")


class ModelAPI(QObject):
    """大模型 API 封装类，提供非阻塞调用接口"""
    
    def __init__(self, api_key: str, base_url: str, model_name: str):
        super().__init__()
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.workers = set()  # 使用集合管理所有活跃的 worker
    
    def chat(self, messages: list, images: Optional[list] = None,
             on_success: Optional[Callable[[dict], None]] = None,
             on_error: Optional[Callable[[str], None]] = None,
             web_search: bool = False):
        """
        发送聊天请求（非阻塞）
        
        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}, ...]
            images: 图片路径列表（可选）
            on_success: 成功回调函数，接收响应结果
            on_error: 错误回调函数，接收错误信息
            web_search: 是否启用联网搜索
        """
        # 创建新的工作线程
        worker = ModelAPIWorker(
            self.api_key,
            self.base_url,
            self.model_name,
            messages,
            images,
            web_search=web_search
        )
        
        # 将 worker 加入集合
        self.workers.add(worker)

        # 定义清理函数（闭包）
        def cleanup():
            if worker in self.workers:
                self.workers.remove(worker)
            worker.deleteLater()

        # 连接信号
        if on_success:
            worker.finished.connect(on_success)
        if on_error:
            worker.error.connect(on_error)
        
        # 无论成功或失败，都要清理 worker
        worker.finished.connect(cleanup)
        worker.error.connect(lambda _: cleanup())

        # 启动线程
        worker.start()
    
    def get_response_text(self, response: dict) -> str:
        """
        从 API 响应中提取文本内容（针对 Responses API 的格式）
        """
        try:
            # 兼容普通 Chat Completions API 的返回结果
            if "choices" in response and len(response["choices"]) > 0:
                final_msg = response["choices"][0].get("message", {})
                return final_msg.get("content", "无法解析响应内容(未找到内容)")
                
            if "output" not in response or not response["output"]:
                return "无法解析响应内容"
            
            # Responses API 的 output 是一个列表，可能包含 reasoning 和 message
            # 找到 type 为 'message' 的输出项
            message_outputs = [out for out in response["output"] if out.get("type") == "message"]
            if not message_outputs:
                return "无法解析响应内容(未找到message)"
                
            # 获取最后一条消息（通常是最终回复）
            final_message = message_outputs[-1]
            content = final_message.get("content", [])
            
            # content 也是一个列表，找到 type 为 'output_text' 的内容
            text_parts = []
            for item in content:
                if isinstance(item, dict) and item.get("type") == "output_text":
                    text_parts.append(item.get("text", ""))
                    
            if text_parts:
                return " ".join(text_parts)
                
            return "无法解析响应内容(未找到output_text)"
        except Exception as e:
            return f"解析响应时出错: {str(e)}"
