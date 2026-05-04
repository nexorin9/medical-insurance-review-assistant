"""批次完成报告生成模块"""
import logging
from datetime import datetime
from typing import Optional

from src.models import AppealCase, CaseStatus

logger = logging.getLogger(__name__)


def generate_batch_summary(
    cases: list[AppealCase],
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
) -> str:
    """
    生成批次处理摘要报告（Markdown 格式）

    Args:
        cases: 申诉列表
        start_time: 处理开始时间
        end_time: 处理结束时间

    Returns:
        Markdown 格式报告字符串
    """
    total = len(cases)
    if total == 0:
        return "# 批次处理报告\n\n无申诉记录。\n"

    # 统计各状态数量
    priority_count = sum(1 for c in cases if c.status == CaseStatus.PRIORITY)
    minor_count = sum(1 for c in cases if c.status == CaseStatus.MINOR)
    uncertain_count = sum(1 for c in cases if c.status == CaseStatus.UNCERTAIN)
    skipped_count = sum(1 for c in cases if c.status == CaseStatus.SKIPPED)
    pending_count = sum(1 for c in cases if c.status == CaseStatus.PENDING)
    processed_count = total - pending_count

    # LLM 生成成功率
    llm_generated_count = sum(1 for c in cases if c.llm_note)
    llm_success_rate = (llm_generated_count / total * 100) if total > 0 else 0

    # 计算耗时
    duration_str = ""
    if start_time and end_time:
        duration = (end_time - start_time).total_seconds()
        if duration < 60:
            duration_str = f"{duration:.1f} 秒"
        else:
            minutes = int(duration // 60)
            seconds = duration % 60
            duration_str = f"{minutes} 分 {seconds:.0f} 秒"

    # 生成 Markdown 报告
    lines = [
        "# 医保处方申诉批次审核报告",
        "",
        f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## 处理概况",
        "",
        f"- **总申诉数**: {total}",
        f"- **已处理数**: {processed_count}",
        f"- **待处理数**: {pending_count}",
    ]

    if duration_str:
        lines.append(f"- **处理耗时**: {duration_str}")

    lines.extend([
        "",
        "## 分类统计",
        "",
        "| 分类 | 数量 | 占比 |",
        "|------|------|------|",
        f"| 优先处理 | {priority_count} | {priority_count/total*100:.1f}% |",
        f"| 次要 | {minor_count} | {minor_count/total*100:.1f}% |",
        f"| 存疑 | {uncertain_count} | {uncertain_count/total*100:.1f}% |",
        f"| 跳过 | {skipped_count} | {skipped_count/total*100:.1f}% |",
        "",
        "## LLM 辅助生成",
        "",
        f"- **成功生成数**: {llm_generated_count}/{total}",
        f"- **成功率**: {llm_success_rate:.1f}%",
        "",
    ])

    # 分类详情
    if priority_count > 0:
        lines.append("## 优先处理清单")
        lines.append("")
        lines.append("| 病历号 | 科室 | 药品 | 申诉理由摘要 |")
        lines.append("|--------|------|------|-------------|")
        for case in cases:
            if case.status == CaseStatus.PRIORITY:
                reason = case.appeal_reason[:30] + "..." if len(case.appeal_reason) > 30 else case.appeal_reason
                lines.append(f"| {case.case_id} | {case.department} | {case.drug_name} | {reason} |")
        lines.append("")

    # 待处理清单
    if pending_count > 0:
        lines.append("## 待处理清单")
        lines.append("")
        lines.append("| 病历号 | 科室 | 药品 | 申诉理由摘要 |")
        lines.append("|--------|------|------|-------------|")
        for case in cases:
            if case.status == CaseStatus.PENDING:
                reason = case.appeal_reason[:30] + "..." if len(case.appeal_reason) > 30 else case.appeal_reason
                lines.append(f"| {case.case_id} | {case.department} | {case.drug_name} | {reason} |")
        lines.append("")

    lines.append("---")
    lines.append("*本报告由 医保办门特/慢病处方申诉审核系统 自动生成*")

    return "\n".join(lines)


def is_batch_complete(cases: list[AppealCase]) -> bool:
    """
    判断批次是否已完成（所有申诉都已被处理）

    Args:
        cases: 申诉列表

    Returns:
        是否全部处理完成
    """
    return all(case.status != CaseStatus.PENDING for case in cases)
