"""CSV 申诉表解析模块"""
import csv
import json
import logging
from pathlib import Path
from typing import Optional

from src.models import AppealCase

logger = logging.getLogger(__name__)


class CSVParseError(Exception):
    """CSV 解析错误"""
    pass


class FieldMapping:
    """字段映射管理器"""

    def __init__(self, mapping_path: Optional[str] = None):
        self.mapping: dict[str, str] = {}
        if mapping_path:
            self.load(mapping_path)

    def load(self, path: str) -> None:
        """从 JSON 文件加载字段映射"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                self.mapping = json.load(f)
        except FileNotFoundError:
            logger.warning(f"字段映射文件不存在: {path}，使用默认映射")
            self.mapping = {}
        except json.JSONDecodeError as e:
            logger.warning(f"字段映射文件 JSON 解析失败: {e}，使用默认映射")
            self.mapping = {}

    def get_target_field(self, source_field: str) -> Optional[str]:
        """获取源字段对应的目标字段"""
        return self.mapping.get(source_field)

    @property
    def standard_fields(self) -> set[str]:
        """标准字段列表"""
        return {"case_id", "patient_name", "drug_name", "dosage", "department", "appeal_reason"}


def _detect_encoding(file_path: str) -> str:
    """检测文件编码，优先 UTF-8-SIG（带 BOM）"""
    encodings = ["utf-8-sig", "utf-8", "gbk", "gb2312", "gb18030"]
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                f.read()
            return enc
        except UnicodeDecodeError:
            continue
    return "utf-8"


def _normalize_fieldname(name: str) -> str:
    """标准化字段名：去除空白、转为小写"""
    return name.strip().lower()


def _try_parse_csv_row(row: dict, field_mapping: FieldMapping) -> Optional[AppealCase]:
    """尝试将一行 CSV 数据解析为 AppealCase"""
    # 建立字段映射
    mapped_row = {}
    for source_key, value in row.items():
        norm_key = _normalize_fieldname(source_key)
        target_field = field_mapping.get_target_field(norm_key)
        if target_field is None:
            # 尝试直接匹配标准字段
            if norm_key in field_mapping.standard_fields:
                target_field = norm_key
        if target_field:
            mapped_row[target_field] = value.strip() if value else ""

    # 检查必需字段
    case_id = mapped_row.get("case_id", "")
    drug_name = mapped_row.get("drug_name", "")
    appeal_reason = mapped_row.get("appeal_reason", "")

    # 构造 AppealCase（字段校验在 __post_init__ 中）
    try:
        return AppealCase(
            case_id=case_id,
            patient_name=mapped_row.get("patient_name", ""),
            drug_name=drug_name,
            dosage=mapped_row.get("dosage", ""),
            department=mapped_row.get("department", ""),
            appeal_reason=appeal_reason,
        )
    except ValueError:
        # 字段校验失败，返回 None
        return None


def read_appeals_from_csv(
    filepath: str,
    field_mapping_path: Optional[str] = None,
) -> list[AppealCase]:
    """
    从 CSV 文件读取申诉表数据，转换为 AppealCase 列表。

    Args:
        filepath: CSV 文件路径
        field_mapping_path: 字段映射 JSON 文件路径（可选）

    Returns:
        AppealCase 列表

    Raises:
        CSVParseError: 文件不存在或格式错误
    """
    path = Path(filepath)

    if not path.exists():
        raise CSVParseError(f"CSV 文件不存在: {filepath}")

    # 检测编码
    encoding = _detect_encoding(str(path))
    logger.info(f"检测到文件编码: {encoding}")

    # 加载字段映射
    field_mapping = FieldMapping(field_mapping_path)

    appeals: list[AppealCase] = []
    errors: list[str] = []

    with open(str(path), "r", encoding=encoding, newline="") as f:
        # 跳过 BOM 和空白行
        reader = csv.DictReader(f)

        if reader.fieldnames is None:
            raise CSVParseError(f"CSV 文件为空或格式错误: {filepath}")

        logger.info(f"CSV 列名: {reader.fieldnames}")

        for line_num, row in enumerate(reader, start=2):  # 从 2 开始（跳过表头）
            # 跳过空行
            if not row or all(not v.strip() for v in row.values()):
                continue

            appeal = _try_parse_csv_row(row, field_mapping)
            if appeal is None:
                case_id = row.get("case_id", row.get("病历号", ""))
                errors.append(f"第 {line_num} 行解析失败（case_id={case_id}）")
            else:
                appeals.append(appeal)

    if errors:
        logger.warning(f"解析过程中有 {len(errors)} 行失败:\n" + "\n".join(errors[:10]))
        if len(errors) > 10:
            logger.warning(f"... 还有 {len(errors) - 10} 行失败未显示")

    if not appeals:
        raise CSVParseError("CSV 文件中未能解析出任何有效申诉记录，请检查文件格式和字段名")

    logger.info(f"成功解析 {len(appeals)} 条申诉记录")
    return appeals


def validate_csv_format(filepath: str) -> tuple[bool, str]:
    """
    校验 CSV 文件格式是否正确。

    Returns:
        (是否通过, 错误信息)
    """
    path = Path(filepath)

    if not path.exists():
        return False, f"文件不存在: {filepath}"

    try:
        encoding = _detect_encoding(str(path))
        with open(str(path), "r", encoding=encoding, newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames

            if not fieldnames:
                return False, "CSV 文件为空"

            # 检查必需字段
            standard_fields = {"case_id", "patient_name", "drug_name", "dosage", "department", "appeal_reason"}
            norm_fields = {_normalize_fieldname(f) for f in fieldnames}
            missing = standard_fields - norm_fields

            if missing:
                # 检查映射文件中是否有映射
                mapping = FieldMapping()
                if field_mapping_path := "config/field_mapping.json":
                    mapping.load(field_mapping_path)

                still_missing = set()
                for f in missing:
                    mapped = mapping.get_target_field(f)
                    if mapped is None or mapped not in norm_fields:
                        still_missing.add(f)

                if still_missing:
                    return False, f"缺少必需字段: {', '.join(still_missing)}"

            return True, "格式校验通过"

    except csv.Error as e:
        return False, f"CSV 格式错误: {e}"
    except Exception as e:
        return False, f"校验失败: {e}"