"""导出功能模块：将申诉结果导出为 CSV 或 Markdown 格式"""
import csv
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.models import AppealCase, CaseStatus

logger = logging.getLogger(__name__)

# 默认输出目录
DEFAULT_OUTPUT_DIR = "data/output"


def ensure_output_dir(output_dir: str = DEFAULT_OUTPUT_DIR) -> Path:
    """确保输出目录存在"""
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def generate_output_filename(prefix: str, extension: str) -> str:
    """生成带时间戳的文件名"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"


def export_to_csv(
    cases: list[AppealCase],
    filepath: Optional[str] = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
) -> str:
    """
    导出申诉结果到 CSV 文件

    Args:
        cases: 申诉列表
        filepath: 文件路径（可选，默认自动生成）
        output_dir: 输出目录

    Returns:
        保存的文件路径
    """
    if filepath is None:
        ensure_output_dir(output_dir)
        filename = generate_output_filename("review_result", "csv")
        filepath = os.path.join(output_dir, filename)

    try:
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            fieldnames = [
                "case_id", "patient_name", "drug_name", "dosage",
                "department", "appeal_reason", "status", "llm_note", "timestamp"
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for case in cases:
                writer.writerow(case.to_dict())

        logger.info(f"CSV 导出成功: {filepath}")
        return filepath
    except IOError as e:
        logger.error(f"CSV 导出失败: {e}")
        raise


def export_to_markdown(
    cases: list[AppealCase],
    filepath: Optional[str] = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
) -> str:
    """
    导出申诉结果到 Markdown 文件

    Args:
        cases: 申诉列表
        filepath: 文件路径（可选，默认自动生成）
        output_dir: 输出目录

    Returns:
        保存的文件路径
    """
    if filepath is None:
        ensure_output_dir(output_dir)
        filename = generate_output_filename("review_result", "md")
        filepath = os.path.join(output_dir, filename)

    # 分组统计
    status_groups = {
        CaseStatus.PRIORITY: [],
        CaseStatus.MINOR: [],
        CaseStatus.UNCERTAIN: [],
        CaseStatus.SKIPPED: [],
        CaseStatus.PENDING: [],
    }

    for case in cases:
        status_groups[case.status].append(case)

    lines = [
        "# 医保处方申诉审核结果",
        "",
        f"**导出时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**总记录数**: {len(cases)}",
        "",
    ]

    status_labels = {
        CaseStatus.PRIORITY: "优先处理",
        CaseStatus.MINOR: "次要",
        CaseStatus.UNCERTAIN: "存疑",
        CaseStatus.SKIPPED: "跳过",
        CaseStatus.PENDING: "待处理",
    }

    for status, label in status_labels.items():
        group_cases = status_groups[status]
        if group_cases:
            lines.append(f"## {label} ({len(group_cases)})")
            lines.append("")
            lines.append("| 病历号 | 患者 | 科室 | 药品 | 申诉理由 | LLM说明 |")
            lines.append("|--------|------|------|------|----------|---------|")
            for case in group_cases:
                reason = case.appeal_reason[:40] + "..." if len(case.appeal_reason) > 40 else case.appeal_reason
                note = (case.llm_note[:30] + "..." if case.llm_note and len(case.llm_note) > 30 else case.llm_note) if case.llm_note else "-"
                # 脱敏患者姓名
                name = case.patient_name[0] + "*" if case.patient_name else "未知"
                lines.append(f"| {case.case_id} | {name} | {case.department} | {case.drug_name} | {reason} | {note} |")
            lines.append("")

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"Markdown 导出成功: {filepath}")
        return filepath
    except IOError as e:
        logger.error(f"Markdown 导出失败: {e}")
        raise


def export_results(
    cases: list[AppealCase],
    output_dir: str = DEFAULT_OUTPUT_DIR,
    formats: tuple = ("csv", "markdown"),
) -> dict[str, str]:
    """
    批量导出结果

    Args:
        cases: 申诉列表
        output_dir: 输出目录
        formats: 导出格式元组

    Returns:
        格式到文件路径的映射
    """
    results = {}

    if "csv" in formats:
        results["csv"] = export_to_csv(cases, output_dir=output_dir)

    if "markdown" in formats:
        results["markdown"] = export_to_markdown(cases, output_dir=output_dir)

    return results
