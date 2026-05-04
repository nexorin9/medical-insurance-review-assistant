"""进度持久化模块：保存和加载申诉处理进度"""
import json
import logging
import os
from pathlib import Path
from typing import Optional

from src.models import AppealCase, CaseStatus

logger = logging.getLogger(__name__)

# 默认进度文件路径
DEFAULT_PROGRESS_FILE = "data/progress.json"


def ensure_data_dir(data_dir: str = "data") -> Path:
    """确保 data 目录存在"""
    path = Path(data_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_progress(
    cases: list[AppealCase],
    filepath: Optional[str] = None,
    data_dir: str = "data",
) -> str:
    """
    保存申诉处理进度到文件

    Args:
        cases: 申诉列表
        filepath: 文件路径（可选，默认使用 data/progress.json）
        data_dir: 数据目录

    Returns:
        保存的文件路径
    """
    if filepath is None:
        ensure_data_dir(data_dir)
        filepath = os.path.join(data_dir, "progress.json")

    progress_data = {
        "total": len(cases),
        "cases": [case.to_dict() for case in cases],
    }

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(progress_data, f, ensure_ascii=False, indent=2)
        logger.info(f"进度已保存到: {filepath}")
        return filepath
    except IOError as e:
        logger.error(f"保存进度失败: {e}")
        raise


def load_progress(
    filepath: Optional[str] = None,
    data_dir: str = "data",
) -> list[AppealCase]:
    """
    从文件加载申诉处理进度

    Args:
        filepath: 文件路径（可选，默认使用 data/progress.json）
        data_dir: 数据目录

    Returns:
        申诉列表

    Raises:
        FileNotFoundError: 文件不存在
        json.JSONDecodeError: JSON 解析失败
    """
    if filepath is None:
        filepath = os.path.join(data_dir, "progress.json")

    if not os.path.exists(filepath):
        raise FileNotFoundError(f"进度文件不存在: {filepath}")

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            progress_data = json.load(f)

        cases = [AppealCase.from_dict(case_dict) for case_dict in progress_data["cases"]]
        logger.info(f"已从 {filepath} 加载 {len(cases)} 条申诉进度")
        return cases
    except json.JSONDecodeError as e:
        logger.error(f"进度文件 JSON 解析失败: {e}")
        raise


def clear_progress(
    filepath: Optional[str] = None,
    data_dir: str = "data",
) -> None:
    """清除进度文件"""
    if filepath is None:
        filepath = os.path.join(data_dir, "progress.json")

    if os.path.exists(filepath):
        try:
            os.remove(filepath)
            logger.info(f"已清除进度文件: {filepath}")
        except IOError as e:
            logger.warning(f"清除进度文件失败: {e}")


class ProgressManager:
    """进度管理器：支持自动保存"""

    def __init__(
        self,
        auto_save_interval: int = 10,
        data_dir: str = "data",
    ):
        """
        初始化进度管理器

        Args:
            auto_save_interval: 自动保存间隔（处理多少条后保存）
            data_dir: 数据目录
        """
        self.auto_save_interval = auto_save_interval
        self.data_dir = data_dir
        self.cases: list[AppealCase] = []
        self.processed_count = 0
        self._last_save_count = 0

    def set_cases(self, cases: list[AppealCase]):
        """设置申诉列表"""
        self.cases = cases

    def on_case_processed(self) -> bool:
        """
        当申诉被处理后调用

        Returns:
            是否触发了自动保存
        """
        self.processed_count += 1

        # 检查是否达到自动保存间隔
        if self.processed_count - self._last_save_count >= self.auto_save_interval:
            self.save()
            self._last_save_count = self.processed_count
            return True
        return False

    def save(self, filepath: Optional[str] = None) -> str:
        """保存进度"""
        return save_progress(self.cases, filepath, self.data_dir)

    def load(self, filepath: Optional[str] = None) -> list[AppealCase]:
        """加载进度"""
        self.cases = load_progress(filepath, self.data_dir)
        self.processed_count = sum(
            1 for case in self.cases
            if case.status != CaseStatus.PENDING
        )
        self._last_save_count = self.processed_count
        return self.cases

    def has_saved_progress(self, filepath: Optional[str] = None) -> bool:
        """检查是否存在已保存的进度"""
        if filepath is None:
            filepath = os.path.join(self.data_dir, "progress.json")
        return os.path.exists(filepath)
