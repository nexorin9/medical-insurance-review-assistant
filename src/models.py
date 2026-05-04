"""数据模型定义： AppealCase、BatchProgress、LLMConfig 等核心数据结构"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class CaseStatus(Enum):
    """申诉状态枚举"""
    PENDING = "pending"       # 待处理
    PRIORITY = "priority"     # 优先处理
    MINOR = "minor"           # 次要
    UNCERTAIN = "uncertain"   # 存疑
    SKIPPED = "skipped"       # 跳过


@dataclass
class AppealCase:
    """申诉个案数据模型"""
    case_id: str
    patient_name: str
    drug_name: str
    dosage: str
    department: str
    appeal_reason: str
    status: CaseStatus = CaseStatus.PENDING
    llm_note: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def __post_init__(self):
        """字段校验"""
        if not self.case_id:
            raise ValueError("case_id 不能为空")
        if not self.drug_name:
            raise ValueError("drug_name 不能为空")
        if not self.appeal_reason:
            raise ValueError("appeal_reason 不能为空")

    def mark_priority(self):
        """标记为优先处理"""
        self.status = CaseStatus.PRIORITY
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def mark_minor(self):
        """标记为次要"""
        self.status = CaseStatus.MINOR
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def mark_uncertain(self):
        """标记为存疑"""
        self.status = CaseStatus.UNCERTAIN
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def mark_skipped(self):
        """标记为跳过"""
        self.status = CaseStatus.SKIPPED
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def reset(self):
        """重置为待处理状态"""
        self.status = CaseStatus.PENDING
        self.llm_note = None
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> dict:
        """转换为字典（用于序列化）"""
        return {
            "case_id": self.case_id,
            "patient_name": self.patient_name,
            "drug_name": self.drug_name,
            "dosage": self.dosage,
            "department": self.department,
            "appeal_reason": self.appeal_reason,
            "status": self.status.value,
            "llm_note": self.llm_note,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AppealCase":
        """从字典创建实例（用于反序列化）"""
        status = CaseStatus(data.get("status", "pending"))
        return cls(
            case_id=data["case_id"],
            patient_name=data["patient_name"],
            drug_name=data["drug_name"],
            dosage=data.get("dosage", ""),
            department=data.get("department", ""),
            appeal_reason=data["appeal_reason"],
            status=status,
            llm_note=data.get("llm_note"),
            timestamp=data.get("timestamp", ""),
        )


@dataclass
class BatchProgress:
    """批次进度数据模型"""
    total: int = 0
    processed: int = 0
    priority_count: int = 0
    minor_count: int = 0
    uncertain_count: int = 0
    skipped_count: int = 0

    @property
    def pending_count(self) -> int:
        """待处理数量"""
        return self.total - self.processed

    @property
    def progress_percent(self) -> float:
        """处理进度百分比"""
        if self.total == 0:
            return 0.0
        return (self.processed / self.total) * 100

    def mark_priority(self):
        """优先计数+1"""
        self.priority_count += 1
        self.processed += 1

    def mark_minor(self):
        """次要计数+1"""
        self.minor_count += 1
        self.processed += 1

    def mark_uncertain(self):
        """存疑计数+1"""
        self.uncertain_count += 1
        self.processed += 1

    def mark_skipped(self):
        """跳过计数+1"""
        self.skipped_count += 1
        self.processed += 1

    def reset(self):
        """重置所有计数"""
        self.processed = 0
        self.priority_count = 0
        self.minor_count = 0
        self.uncertain_count = 0
        self.skipped_count = 0

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "total": self.total,
            "processed": self.processed,
            "priority_count": self.priority_count,
            "minor_count": self.minor_count,
            "uncertain_count": self.uncertain_count,
            "skipped_count": self.skipped_count,
        }


@dataclass
class LLMConfig:
    """LLM 配置数据模型"""
    api_key: str = ""
    model: str = "gpt-4o-mini"
    base_url: str = "https://api.openai.com/v1"
    timeout: int = 30
    max_retries: int = 3

    def is_configured(self) -> bool:
        """检查 API key 是否已配置"""
        return bool(self.api_key and self.api_key.strip())

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "api_key": self.api_key,
            "model": self.model,
            "base_url": self.base_url,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LLMConfig":
        """从字典创建实例"""
        return cls(
            api_key=data.get("api_key", ""),
            model=data.get("model", "gpt-4o-mini"),
            base_url=data.get("base_url", "https://api.openai.com/v1"),
            timeout=data.get("timeout", 30),
            max_retries=data.get("max_retries", 3),
        )


@dataclass
class AppConfig:
    """应用程序配置"""
    llm: LLMConfig = field(default_factory=LLMConfig)
    csv_path: str = ""
    resume: bool = False
    auto_save_interval: int = 10  # 每处理10条自动保存
    output_dir: str = "data/output"

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "llm": self.llm.to_dict(),
            "csv_path": self.csv_path,
            "resume": self.resume,
            "auto_save_interval": self.auto_save_interval,
            "output_dir": self.output_dir,
        }