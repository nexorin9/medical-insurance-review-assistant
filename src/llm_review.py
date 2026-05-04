"""LLM 审核说明草稿生成模块"""
import logging
from typing import Optional

from src.models import AppealCase
from src.llm_client import LLMClient, LLMCallError

logger = logging.getLogger(__name__)

# 系统提示词
SYSTEM_PROMPT = """你是一名资深的医保审核人员，擅长分析医院处方申诉的合规性。
你的职责是：
1. 分析申诉理由是否合理
2. 指出可能涉及的医保规则
3. 给出初步审核关注点
4. 提供辅助参考意见（不做判责决定）

注意：
- 输出格式为结构化中文段落
- 语言专业但易懂，避免使用"判决"、"定罪"等法律/审判用语
- 使用"建议关注"、"注意核对"、"可进一步核实"等中性表达
- 重点关注药品用法用量、适应证、医保目录限定等关键点"""


class ReviewNoteGenerator:
    """审核说明草稿生成器"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        """
        初始化生成器

        Args:
            llm_client: LLM 客户端实例，如果为 None 则无法使用 LLM 生成
        """
        self.llm_client = llm_client

    def generate_review_note(self, appeal: AppealCase) -> str:
        """
        为申诉生成审核说明草稿

        Args:
            appeal: 申诉记录

        Returns:
            审核说明文本
        """
        if self.llm_client and self.llm_client.is_available():
            return self._generate_with_llm(appeal)
        else:
            return self._generate_fallback(appeal)

    def _generate_with_llm(self, appeal: AppealCase) -> str:
        """使用 LLM 生成审核说明"""
        prompt = self._build_prompt(appeal)

        try:
            response = self.llm_client.call_llm(prompt)
            return response.strip()
        except LLMCallError as e:
            logger.warning(f"LLM 调用失败，使用规则模板兜底: {e}")
            return self._generate_fallback(appeal)

    def _build_prompt(self, appeal: AppealCase) -> str:
        """构建提示词"""
        prompt_parts = [
            "请分析以下医保处方申诉，生成审核说明草稿：",
            "",
            f"【申诉基本信息】",
            f"- 病历号: {appeal.case_id}",
            f"- 科室: {appeal.department}",
            f"- 药品: {appeal.drug_name}",
            f"- 剂量: {appeal.dosage}",
            f"- 患者: {appeal.patient_name}",
            "",
            f"【申诉理由】",
            appeal.appeal_reason,
            "",
            "请按以下格式输出：",
            "1. 申诉理由分析：...",
            "2. 涉及的医保规则要点：...",
            "3. 建议审核关注点：...",
            "4. 辅助参考意见：...",
        ]
        return "\n".join(prompt_parts)

    def _generate_fallback(self, appeal: AppealCase) -> str:
        """使用规则模板生成兜底说明"""
        # 这里只是简单返回提示信息，实际的规则模板在 task 10 中实现
        reason_lower = appeal.appeal_reason.lower()

        # 简单关键词匹配
        if any(kw in reason_lower for kw in ["超剂量", "剂量过大", "超说明书剂量"]):
            return "【建议关注】注意核对药品用法用量是否符合医保目录规定，如有超剂量情况需提供充分理由。"
        elif any(kw in reason_lower for kw in ["适应证", "适应症", "超出适应"]):
            return "【建议关注】注意核对适应证是否在医保报销范围内，如适应证不匹配需提供用药依据。"
        elif any(kw in reason_lower for kw in ["跨院", "重复", "多处"]):
            return "【建议关注】注意是否存在跨院重复用药情况，建议核实患者用药历史。"
        elif any(kw in reason_lower for kw in ["自费", "自付", "不在目录"]):
            return "【建议关注】注意核对药品是否在医保目录范围内，如为目录外药品需说明原因。"
        else:
            return "【建议关注】请人工审核此申诉，核对相关医保规则和处方依据。"


def generate_review_note(appeal: AppealCase, llm_client: Optional[LLMClient] = None) -> str:
    """
    便捷函数：为申诉生成审核说明草稿

    Args:
        appeal: 申诉记录
        llm_client: LLM 客户端实例

    Returns:
        审核说明文本
    """
    generator = ReviewNoteGenerator(llm_client)
    return generator.generate_review_note(appeal)
