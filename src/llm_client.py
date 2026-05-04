"""LLM 接口封装模块：封装 OpenAI API 调用，支持自定义 base_url（兼容国产模型）"""
import json
import logging
import time
import urllib.error
import urllib.request
from typing import Optional

logger = logging.getLogger(__name__)


class LLMCallError(Exception):
    """LLM 调用错误基类"""
    pass


class LLMConnectionError(LLMCallError):
    """网络连接错误"""
    pass


class LLMRateLimitError(LLMCallError):
    """请求频率超限"""
    pass


class LLMAuthError(LLMCallError):
    """认证错误（API Key 无效）"""
    pass


class LLMClient:
    """LLM API 客户端"""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        初始化 LLM 客户端

        Args:
            api_key: API 密钥
            model: 模型名称
            base_url: API 基础 URL（支持国产模型代理）
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

    def is_available(self) -> bool:
        """检查 API key 是否已配置"""
        return bool(self.api_key and self.api_key.strip())

    def _build_url(self) -> str:
        """构建完整的 API URL"""
        return f"{self.base_url}/chat/completions"

    def _call_with_retry(self, payload: dict) -> dict:
        """带重试的 HTTP 调用"""
        url = self._build_url()
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        last_error = None
        for attempt in range(self.max_retries):
            try:
                req = urllib.request.Request(
                    url,
                    data=data,
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    result = json.loads(response.read().decode("utf-8"))
                    if "error" in result:
                        error = result["error"]
                        error_type = error.get("type", "")
                        if error_type == "authentication_error":
                            raise LLMAuthError(f"认证失败: {error.get('message', '')}")
                        elif error_type == "rate_limit_exceeded":
                            raise LLMRateLimitError(f"请求频率超限: {error.get('message', '')}")
                        else:
                            raise LLMCallError(f"API 错误: {error.get('message', '')}")
                    return result
            except urllib.error.HTTPError as e:
                last_error = e
                if e.code == 401:
                    raise LLMAuthError(f"认证失败 (HTTP {e.code}): {e.reason}")
                elif e.code == 429:
                    # 速率限制，等待后重试
                    wait_time = (attempt + 1) * 2
                    logger.warning(f"请求频率超限，等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                    continue
                else:
                    raise LLMConnectionError(f"HTTP {e.code}: {e.reason}")
            except urllib.error.URLError as e:
                last_error = e
                logger.warning(f"网络错误 (尝试 {attempt + 1}/{self.max_retries}): {e.reason}")
                if attempt < self.max_retries - 1:
                    time.sleep(1)
                    continue
                raise LLMConnectionError(f"网络连接失败: {e.reason}")
            except LLMCallError:
                raise
            except Exception as e:
                last_error = e
                raise LLMConnectionError(f"未知错误: {str(e)}")

        raise LLMConnectionError(f"重试 {self.max_retries} 次后仍失败: {last_error}")

    def call_llm(self, prompt: str) -> str:
        """
        调用 LLM 生成文本

        Args:
            prompt: 输入提示词

        Returns:
            LLM 生成的文本内容

        Raises:
            LLMAuthError: API 认证失败
            LLMRateLimitError: 请求频率超限
            LLMConnectionError: 网络连接失败
            LLMCallError: 其他调用错误
        """
        if not self.is_available():
            raise LLMCallError("API key 未配置")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 500,
        }

        logger.debug(f"调用 LLM: model={self.model}, prompt长度={len(prompt)}")

        result = self._call_with_retry(payload)

        try:
            content = result["choices"][0]["message"]["content"]
            logger.debug(f"LLM 响应长度: {len(content)}")
            return content
        except (KeyError, IndexError) as e:
            raise LLMCallError(f"解析响应失败: {str(e)}, result={result}")
