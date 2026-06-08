"""
API Key Validator Core Module
支持多种 AI 服务提供商的 API Key 验证
"""

import asyncio
import aiohttp
import json
from abc import ABC, abstractmethod
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ValidationResult:
    """验证结果数据类"""
    provider: str
    model: str
    is_valid: bool
    message: str
    response_time: float
    timestamp: str
    details: Optional[Dict] = None


class BaseValidator(ABC):
    """验证器基类"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.session = None

    async def init_session(self):
        """初始化 aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()

    async def close_session(self):
        """关闭 session"""
        if self.session and not self.session.closed:
            await self.session.close()

    @abstractmethod
    async def validate(self) -> ValidationResult:
        """验证 API Key"""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """提供商名称"""
        pass

    @property
    @abstractmethod
    def models(self) -> list:
        """支持的模型列表"""
        pass


class OpenAIValidator(BaseValidator):
    """OpenAI API Key 验证器"""

    provider_name = "OpenAI"
    models = ["gpt-4o", "gpt-4-turbo", "gpt-4", "gpt-3.5-turbo", "gpt-4o-mini"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.openai.com/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}

            # 尝试获取模型列表来验证 key
            async with self.session.get(
                f"{self.base_url}/models",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    available_models = [m["id"] for m in data.get("data", [])]

                    # 找出用户可用的模型
                    usable_models = [m for m in self.models if any(m in am for am in available_models)]

                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效，可访问 {len(usable_models)}/{len(self.models)} 个模型",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details={"available_models": usable_models}
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效或已过期",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                elif response.status == 429:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=True,
                        message="API Key 有效，但请求频率受限",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时，请检查网络连接",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class AnthropicValidator(BaseValidator):
    """Anthropic Claude API Key 验证器"""

    provider_name = "Anthropic"
    models = ["claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022", "claude-3-opus-20240229"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.anthropic.com/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }

            # 发送一个最小的测试请求
            payload = {
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 1,
                "messages": [{"role": "user", "content": "Hi"}]
            }

            async with self.session.post(
                f"{self.base_url}/messages",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="claude-3-5-sonnet-20241022",
                        is_valid=True,
                        message="API Key 有效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                elif response.status == 400:
                    error_data = await response.json()
                    error_msg = error_data.get("error", {}).get("message", "未知错误")
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"请求错误: {error_msg}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class GoogleAIValidator(BaseValidator):
    """Google AI (Gemini) API Key 验证器"""

    provider_name = "Google AI"
    models = ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-pro"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            # 获取模型列表来验证 key
            async with self.session.get(
                f"{self.base_url}/models?key={self.api_key}",
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    models = data.get("models", [])
                    gemini_models = [m["name"] for m in models if "gemini" in m.get("name", "").lower()]

                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效，可访问 {len(gemini_models)} 个 Gemini 模型",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details={"models": gemini_models}
                    )
                elif response.status == 400 or response.status == 403:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效或无权限",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class AzureOpenAIValidator(BaseValidator):
    """Azure OpenAI API Key 验证器"""

    provider_name = "Azure OpenAI"
    models = ["gpt-4", "gpt-35-turbo"]

    def __init__(self, api_key: str, endpoint: str = "", deployment: str = ""):
        super().__init__(api_key)
        self.endpoint = endpoint
        self.deployment = deployment

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        if not self.endpoint:
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="Azure OpenAI 需要提供 Endpoint",
                response_time=0,
                timestamp=datetime.now().isoformat()
            )

        try:
            headers = {
                "api-key": self.api_key,
                "Content-Type": "application/json"
            }

            # 尝试获取部署列表
            url = f"{self.endpoint}/openai/deployments?api-version=2024-02-15-preview"

            async with self.session.get(
                url,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    deployments = [d["id"] for d in data.get("data", [])]

                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效，有 {len(deployments)} 个部署",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details={"deployments": deployments}
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class HuggingFaceValidator(BaseValidator):
    """Hugging Face API Key 验证器"""

    provider_name = "Hugging Face"
    models = ["meta-llama/Llama-2-70b-chat-hf", "mistralai/Mixtral-8x7B-Instruct-v0.1"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api-inference.huggingface.co/models"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}

            # 尝试访问一个模型来验证 key
            async with self.session.post(
                f"{self.base_url}/gpt2",
                headers=headers,
                json={"inputs": "test"},
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="gpt2",
                        is_valid=True,
                        message="API Key 有效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class CohereValidator(BaseValidator):
    """Cohere API Key 验证器"""

    provider_name = "Cohere"
    models = ["command-r-plus", "command-r", "command", "command-light"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.cohere.ai/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            # 检查 API key 有效性
            async with self.session.post(
                f"{self.base_url}/check-api-key",
                headers=headers,
                json={},
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details=data
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class ReplicateValidator(BaseValidator):
    """Replicate API Key 验证器"""

    provider_name = "Replicate"
    models = ["meta/llama-2-70b-chat", "mistralai/mixtral-8x7b-instruct-v0.1"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.replicate.com/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {
                "Authorization": f"Token {self.api_key}",
                "Content-Type": "application/json"
            }

            # 获取账户信息
            async with self.session.get(
                f"{self.base_url}/account",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    username = data.get("username", "unknown")
                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效 (账户: {username})",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details={"username": username}
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class DeepSeekValidator(BaseValidator):
    """DeepSeek API Key 验证器"""

    provider_name = "DeepSeek"
    models = ["deepseek-chat", "deepseek-coder"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.deepseek.com/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}

            async with self.session.get(
                f"{self.base_url}/models",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    models = [m["id"] for m in data.get("data", [])]
                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效，可访问 {len(models)} 个模型",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details={"models": models}
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class MoonshotValidator(BaseValidator):
    """Moonshot (月之暗面) API Key 验证器"""

    provider_name = "Moonshot"
    models = ["moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.moonshot.cn/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}

            async with self.session.get(
                f"{self.base_url}/models",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    models = [m["id"] for m in data.get("data", [])]
                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message=f"API Key 有效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat(),
                        details={"models": models}
                    )
                elif response.status == 401:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class ZhipuAIValidator(BaseValidator):
    """智谱 AI (GLM) API Key 验证器"""

    provider_name = "智谱AI"
    models = ["glm-4", "glm-4-air", "glm-3-turbo"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://open.bigmodel.cn/api/paas/v4"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            payload = {
                "model": "glm-4",
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 1
            }

            async with self.session.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="glm-4",
                        is_valid=True,
                        message="API Key 有效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                elif response.status == 401 or response.status == 403:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效或无权限",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    error_text = await response.text()
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class QwenValidator(BaseValidator):
    """阿里通义千问 API Key 验证器"""

    provider_name = "通义千问"
    models = ["qwen-turbo", "qwen-plus", "qwen-max", "qwen-max-longcontext"]

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            # 调用模型列表接口
            async with self.session.get(
                f"{self.base_url}/models",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="multiple",
                        is_valid=True,
                        message="API Key 有效",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                elif response.status == 401 or response.status == 403:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message="API Key 无效或无权限",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: HTTP {response.status}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class WenxinValidator(BaseValidator):
    """百度文心一言 API Key 验证器"""

    provider_name = "文心一言"
    models = ["ERNIE-Bot-4", "ERNIE-Bot", "ERNIE-Bot-turbo"]

    def __init__(self, api_key: str, secret_key: str = ""):
        super().__init__(api_key)
        self.secret_key = secret_key

    async def validate(self) -> ValidationResult:
        await self.init_session()
        start_time = datetime.now()

        if not self.secret_key:
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="文心一言需要同时提供 API Key 和 Secret Key",
                response_time=0,
                timestamp=datetime.now().isoformat()
            )

        try:
            # 获取 access_token
            async with self.session.post(
                f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={self.api_key}&client_secret={self.secret_key}",
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                elapsed = (datetime.now() - start_time).total_seconds()

                if response.status == 200:
                    data = await response.json()
                    if "access_token" in data:
                        return ValidationResult(
                            provider=self.provider_name,
                            model="multiple",
                            is_valid=True,
                            message="API Key 有效",
                            response_time=elapsed,
                            timestamp=datetime.now().isoformat()
                        )
                    else:
                        return ValidationResult(
                            provider=self.provider_name,
                            model="",
                            is_valid=False,
                            message=f"获取 token 失败: {data.get('error_description', '未知错误')}",
                            response_time=elapsed,
                            timestamp=datetime.now().isoformat()
                        )
                else:
                    error_data = await response.json()
                    return ValidationResult(
                        provider=self.provider_name,
                        model="",
                        is_valid=False,
                        message=f"验证失败: {error_data.get('error_description', '未知错误')}",
                        response_time=elapsed,
                        timestamp=datetime.now().isoformat()
                    )
        except asyncio.TimeoutError:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="请求超时",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message=f"验证出错: {str(e)}",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


class SparkValidator(BaseValidator):
    """讯飞星火 API Key 验证器"""

    provider_name = "讯飞星火"
    models = ["Spark3.5", "Spark3.0", "Spark2.0"]

    def __init__(self, api_key: str, api_secret: str = "", app_id: str = ""):
        super().__init__(api_key)
        self.api_secret = api_secret
        self.app_id = app_id

    async def validate(self) -> ValidationResult:
        # 讯飞星火的验证需要 WebSocket 连接，这里做简单的格式检查
        start_time = datetime.now()
        elapsed = (datetime.now() - start_time).total_seconds()

        if not self.api_secret or not self.app_id:
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="讯飞星火需要提供 API Key、API Secret 和 App ID",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )

        # 简单的格式验证
        if len(self.api_key) > 0 and len(self.api_secret) > 0 and len(self.app_id) > 0:
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=True,
                message="格式验证通过（完整验证需要实际调用）",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )
        else:
            return ValidationResult(
                provider=self.provider_name,
                model="",
                is_valid=False,
                message="参数不完整",
                response_time=elapsed,
                timestamp=datetime.now().isoformat()
            )


# 验证器工厂
VALIDATORS = {
    "OpenAI": OpenAIValidator,
    "Anthropic": AnthropicValidator,
    "Google AI": GoogleAIValidator,
    "Azure OpenAI": AzureOpenAIValidator,
    "Hugging Face": HuggingFaceValidator,
    "Cohere": CohereValidator,
    "Replicate": ReplicateValidator,
    "DeepSeek": DeepSeekValidator,
    "Moonshot": MoonshotValidator,
    "智谱AI": ZhipuAIValidator,
    "通义千问": QwenValidator,
    "文心一言": WenxinValidator,
    "讯飞星火": SparkValidator,
}


def get_validator(provider: str, api_key: str, **kwargs) -> BaseValidator:
    """获取指定提供商的验证器"""
    validator_class = VALIDATORS.get(provider)
    if validator_class:
        return validator_class(api_key, **kwargs)
    raise ValueError(f"不支持的提供商: {provider}")


def get_supported_providers() -> list:
    """获取所有支持的提供商列表"""
    return list(VALIDATORS.keys())


# API Key 格式特征规则
KEY_PATTERNS = {
    "OpenAI": {
        "prefixes": ["sk-", "sk-proj-", "sk-svcacct-"],
        "description": "OpenAI Key 通常以 sk- 开头"
    },
    "Anthropic": {
        "prefixes": ["sk-ant-"],
        "description": "Anthropic Key 以 sk-ant- 开头"
    },
    "Google AI": {
        "prefixes": ["AI"],
        "length_range": (39, 40),
        "description": "Google AI Key 通常以 AI 开头，约 39-40 字符"
    },
    "Hugging Face": {
        "prefixes": ["hf_"],
        "description": "Hugging Face Key 以 hf_ 开头"
    },
    "Cohere": {
        "prefixes": [],
        "regex_pattern": r"^[a-zA-Z0-9]{40,}$",
        "description": "Cohere Key 通常是 40+ 字符的字母数字组合"
    },
    "Replicate": {
        "prefixes": ["r8_"],
        "description": "Replicate Key 以 r8_ 开头"
    },
    "DeepSeek": {
        "prefixes": ["sk-"],
        "description": "DeepSeek Key 以 sk- 开头"
    },
    "Moonshot": {
        "prefixes": ["sk-"],
        "description": "Moonshot Key 以 sk- 开头"
    },
    "智谱AI": {
        "prefixes": [],
        "regex_pattern": r"^[a-zA-Z0-9]{30,}\.[a-zA-Z0-9]{10,}$",
        "description": "智谱AI Key 包含点号分隔的长字符串"
    },
    "通义千问": {
        "prefixes": ["sk-"],
        "description": "通义千问 Key 以 sk- 开头"
    },
}


def detect_provider(api_key: str) -> tuple:
    """
    根据 API Key 格式检测可能的提供商

    Returns:
        tuple: (提供商名称, 置信度, 描述)
               置信度: "high" - 高度匹配, "medium" - 可能匹配, "low" - 猜测
    """
    import re

    if not api_key or len(api_key) < 10:
        return (None, "none", "API Key 格式无效")

    api_key = api_key.strip()

    # 按优先级检查各提供商的特征
    # 高优先级 - 有独特前缀的

    # Anthropic (最独特的 sk-ant- 前缀)
    if api_key.startswith("sk-ant-"):
        return ("Anthropic", "high", "检测到 sk-ant- 前缀，高度疑似 Anthropic Key")

    # Hugging Face (hf_ 前缀)
    if api_key.startswith("hf_"):
        return ("Hugging Face", "high", "检测到 hf_ 前缀，高度疑似 Hugging Face Key")

    # Replicate (r8_ 前缀)
    if api_key.startswith("r8_"):
        return ("Replicate", "high", "检测到 r8_ 前缀，高度疑似 Replicate Key")

    # Google AI (AI 开头 + 特定长度)
    if api_key.startswith("AI") and 35 <= len(api_key) <= 45:
        return ("Google AI", "high", "检测到 AI 开头且长度匹配，高度疑似 Google AI Key")

    # 智谱AI (包含点号的长字符串)
    if "." in api_key and re.match(r"^[a-zA-Z0-9]{20,}\.[a-zA-Z0-9]{10,}$", api_key):
        return ("智谱AI", "high", "检测到智谱AI特有的格式特征")

    # 中优先级 - sk- 开头的多个提供商
    if api_key.startswith("sk-"):
        # sk-proj- 或 sk-svcacct- 是 OpenAI 特有的
        if api_key.startswith("sk-proj-") or api_key.startswith("sk-svcacct-"):
            return ("OpenAI", "high", "检测到 OpenAI 项目/服务账户 Key 格式")

        # 普通 sk- 开头，可能是 OpenAI, DeepSeek, Moonshot, 通义千问
        candidates = []

        # 通过长度进一步判断
        if len(api_key) >= 48 and len(api_key) <= 56:
            candidates.append(("OpenAI", "medium", "长度符合 OpenAI Key 特征"))
        if len(api_key) >= 40 and len(api_key) <= 50:
            candidates.append(("DeepSeek", "medium", "长度符合 DeepSeek Key 特征"))
        if len(api_key) >= 45:
            candidates.append(("Moonshot", "low", "可能是 Moonshot Key"))
        if len(api_key) >= 40:
            candidates.append(("通义千问", "low", "可能是通义千问 Key"))

        if candidates:
            return candidates[0]  # 返回置信度最高的

        # 无法确定具体是哪个，返回可能的列表
        return ("OpenAI", "medium", "sk- 前缀，可能是 OpenAI/DeepSeek/Moonshot/通义千问")

    # Cohere (纯字母数字长字符串)
    if re.match(r"^[a-zA-Z0-9]{40,}$", api_key):
        return ("Cohere", "medium", "符合 Cohere Key 格式特征")

    # 无法识别
    return (None, "none", "无法识别 API Key 格式，请手动选择提供商")


def auto_validate(api_key: str, progress_callback=None) -> list:
    """
    自动检测并验证 API Key

    Args:
        api_key: API Key 字符串
        progress_callback: 进度回调函数，接收 (provider, status) 参数

    Returns:
        list: 验证结果列表
    """
    import asyncio

    async def validate_and_cleanup(validator):
        """验证并清理资源"""
        try:
            result = await validator.validate()
            return result
        finally:
            await validator.close_session()

    results = []
    detected_provider, confidence, description = detect_provider(api_key)

    if detected_provider and confidence == "high":
        # 高置信度，只验证这一个
        if progress_callback:
            progress_callback(detected_provider, "validating")

        validator = get_validator(detected_provider, api_key)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(validate_and_cleanup(validator))
            results.append(result)
        finally:
            loop.close()

        return results

    elif detected_provider and confidence == "medium":
        # 中置信度，验证可能的几个
        # 根据描述判断可能的提供商列表
        providers_to_try = []

        if "sk-" in api_key:
            providers_to_try = ["OpenAI", "DeepSeek", "Moonshot", "通义千问"]
        else:
            providers_to_try = [detected_provider]

        for provider in providers_to_try:
            if progress_callback:
                progress_callback(provider, "validating")

            try:
                validator = get_validator(provider, api_key)

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(validate_and_cleanup(validator))
                    results.append(result)

                    # 如果验证成功，不需要继续尝试其他的
                    if result.is_valid:
                        break
                finally:
                    loop.close()
            except Exception as e:
                results.append(ValidationResult(
                    provider=provider,
                    model="",
                    is_valid=False,
                    message=f"验证出错: {str(e)}",
                    response_time=0,
                    timestamp=datetime.now().isoformat()
                ))

        return results

    else:
        # 无法识别，尝试所有 sk- 开头的提供商
        if api_key.startswith("sk-"):
            providers_to_try = ["OpenAI", "DeepSeek", "Moonshot", "通义千问"]
        else:
            # 尝试所有不需要额外参数的提供商
            providers_to_try = [
                "OpenAI", "Anthropic", "Google AI", "Hugging Face",
                "Cohere", "Replicate", "DeepSeek", "Moonshot",
                "智谱AI", "通义千问"
            ]

        for provider in providers_to_try:
            if progress_callback:
                progress_callback(provider, "validating")

            try:
                validator = get_validator(provider, api_key)

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(validate_and_cleanup(validator))
                    results.append(result)

                    # 如果验证成功，记录但继续尝试（可能有多个有效的）
                finally:
                    loop.close()
            except Exception:
                pass

        return results
