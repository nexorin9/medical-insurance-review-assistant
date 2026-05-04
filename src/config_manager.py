"""配置文件管理模块：管理 .env 配置和字段映射"""
import json
import logging
import os
from pathlib import Path
from typing import Optional

from src.models import LLMConfig

logger = logging.getLogger(__name__)

# 配置文件路径
DEFAULT_ENV_FILE = "config/.env"
DEFAULT_FIELD_MAPPING_FILE = "config/field_mapping.json"


class ConfigManager:
    """配置管理器"""

    def __init__(
        self,
        env_file: Optional[str] = None,
        field_mapping_file: Optional[str] = None,
    ):
        """
        初始化配置管理器

        Args:
            env_file: .env 文件路径
            field_mapping_file: 字段映射 JSON 文件路径
        """
        self.env_file = env_file or DEFAULT_ENV_FILE
        self.field_mapping_file = field_mapping_file or DEFAULT_FIELD_MAPPING_FILE
        self._env_vars: dict[str, str] = {}
        self._field_mapping: dict[str, str] = {}
        self._load_config()

    def _load_config(self):
        """加载配置文件"""
        self._load_env()
        self._load_field_mapping()

    def _load_env(self):
        """加载 .env 文件"""
        if not os.path.exists(self.env_file):
            logger.warning(f".env 文件不存在: {self.env_file}，使用默认配置")
            self._env_vars = {}
            return

        try:
            with open(self.env_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, value = line.split("=", 1)
                        self._env_vars[key.strip()] = value.strip()
            logger.debug(f"已加载 .env 配置: {self._env_vars}")
        except IOError as e:
            logger.error(f"读取 .env 文件失败: {e}")
            self._env_vars = {}

    def _load_field_mapping(self):
        """加载字段映射文件"""
        if not os.path.exists(self.field_mapping_file):
            logger.warning(f"字段映射文件不存在: {self.field_mapping_file}，使用默认映射")
            self._field_mapping = {}
            return

        try:
            with open(self.field_mapping_file, "r", encoding="utf-8") as f:
                self._field_mapping = json.load(f)
            logger.debug(f"已加载字段映射: {self._field_mapping}")
        except json.JSONDecodeError as e:
            logger.error(f"字段映射 JSON 解析失败: {e}")
            self._field_mapping = {}

    @property
    def llm_config(self) -> LLMConfig:
        """获取 LLM 配置"""
        return LLMConfig(
            api_key=self._env_vars.get("OPENAI_API_KEY", ""),
            model=self._env_vars.get("OPENAI_MODEL", "gpt-4o-mini"),
            base_url=self._env_vars.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        )

    @property
    def field_mapping(self) -> dict[str, str]:
        """获取字段映射"""
        return self._field_mapping.copy()

    @property
    def auto_save_interval(self) -> int:
        """获取自动保存间隔"""
        interval = self._env_vars.get("AUTO_SAVE_INTERVAL", "10")
        try:
            return int(interval)
        except ValueError:
            return 10

    @property
    def output_dir(self) -> str:
        """获取输出目录"""
        return self._env_vars.get("OUTPUT_DIR", "data/output")

    def check_config(self) -> tuple[bool, str]:
        """
        检查配置是否完整

        Returns:
            (是否通过, 错误信息)
        """
        api_key = self._env_vars.get("OPENAI_API_KEY", "")
        if not api_key or not api_key.strip():
            return False, "API key 未配置，请编辑 config/.env 文件设置 OPENAI_API_KEY"

        return True, "配置检查通过"

    def is_llm_configured(self) -> bool:
        """检查 LLM 是否已配置"""
        api_key = self._env_vars.get("OPENAI_API_KEY", "")
        return bool(api_key and api_key.strip())


# 模块级便捷函数
_default_config_manager: Optional[ConfigManager] = None


def get_config_manager() -> ConfigManager:
    """获取默认配置管理器（单例）"""
    global _default_config_manager
    if _default_config_manager is None:
        _default_config_manager = ConfigManager()
    return _default_config_manager


def check_config() -> tuple[bool, str]:
    """便捷函数：检查配置"""
    return get_config_manager().check_config()
