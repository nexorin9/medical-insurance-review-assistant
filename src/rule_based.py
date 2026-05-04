"""规则模板兜底生成器：当 LLM 不可用时，使用规则模板生成审核说明草稿"""
import re
import logging
from typing import Optional

from src.models import AppealCase

logger = logging.getLogger(__name__)


class RuleBasedNoteGenerator:
    """基于规则的审核说明生成器"""

    # 关键词库：关键词 → 对应说明模板
    KEYWORD_TEMPLATES = {
        # 超剂量相关
        ("超剂量", "剂量过大", "超说明书剂量", "日剂量超限", "单次剂量过大"): (
            "【建议关注】注意核对药品用法用量是否符合医保目录规定。"
            "如存在超剂量情况，需确认是否有充分的用药依据（如病情需要、公斤体重剂量计算等），"
            "并建议提供相应说明材料。"
        ),
        # 适应证相关
        ("适应证", "适应症", "超出适应", "无适应证", "适应证不符"): (
            "【建议关注】注意核对适应证是否在医保报销范围内。"
            "如涉及超适应证用药，需确认是否有权威指南或专家共识支持，"
            "并建议提供相应循证依据。"
        ),
        # 跨院/重复用药
        ("跨院", "重复用药", "多处开药", "重复处方", "多院重复"): (
            "【建议关注】注意是否存在跨院重复用药情况。"
            "建议核实患者在多家医院的用药历史，确认是否存在重复用药问题，"
            "如涉及多种同类药品需注意相互作用风险。"
        ),
        # 目录外药品
        ("自费", "自付", "不在目录", "目录外", "丙类"): (
            "【建议关注】注意核对药品是否在医保目录范围内。"
            "如为目录外药品，需确认患者知情同意情况，"
            "并建议说明使用该药品的必要性。"
        ),
        # 频次相关
        ("频次", "次数过多", "给药频次", "用药频次"): (
            "【建议关注】注意核对给药频次是否符合药品说明书和医保规定。"
            "如涉及用法用量调整，需确认是否有医嘱变更依据。"
        ),
        # 住院/门诊相关
        ("住院", "门诊", "门特", "门慢"): (
            "【建议关注】注意核对就诊类型与处方药品的报销资格是否匹配。"
            "如涉及门特/门慢药品，需确认患者是否具有相应备案资格。"
        ),
        # 材料/项目相关
        ("材料费", "检查费", "诊疗费", "服务费"): (
            "【建议关注】注意核对相关收费项目是否符合医保诊疗目录规定。"
            "如涉及特殊材料或大型检查，需确认是否有事前审批。"
        ),
        # 中药/民族药
        ("中药", "中成药", "民族药", "藏药", "蒙药", "维药"): (
            "【建议关注】注意核对中药/民族药的医保支付限定条件。"
            "部分中成药有功能主治或病种的支付限制，需确认是否符合。"
        ),
        # 生物制剂/靶向药
        ("生物制剂", "靶向药", "单克隆抗体", "免疫治疗"): (
            "【建议关注】注意核对生物制剂/靶向药的医保支付限定条件。"
            "该类药品通常有特定的适用人群和用药时机要求，需确认是否符合医保报销条件。"
        ),
    }

    # 无匹配时的通用模板
    DEFAULT_TEMPLATE = (
        "【建议关注】请人工审核此申诉。"
        "建议核对以下要点：\n"
        "1. 药品用法用量是否符合医保目录规定\n"
        "2. 适应证是否在医保报销范围内\n"
        "3. 是否存在重复用药或跨院用药情况\n"
        "4. 就诊类型与报销资格是否匹配\n"
        "如有疑问，建议进一步调查或提交专家会审。"
    )

    def __init__(self):
        """初始化规则生成器"""
        # 编译正则表达式以提高匹配效率
        self._compiled_patterns: list[tuple[re.Pattern, str]] = []
        for keywords, template in self.KEYWORD_TEMPLATES.items():
            pattern_str = "|".join(re.escape(kw) for kw in keywords)
            pattern = re.compile(pattern_str, re.IGNORECASE)
            self._compiled_patterns.append((pattern, template))

    def generate_note(self, appeal: AppealCase) -> str:
        """
        根据申诉理由生成审核说明

        Args:
            appeal: 申诉记录

        Returns:
            审核说明文本
        """
        reason = appeal.appeal_reason or ""
        reason_lower = reason.lower()

        # 尝试匹配关键词
        for pattern, template in self._compiled_patterns:
            if pattern.search(reason):
                logger.debug(f"关键词匹配成功: pattern={pattern.pattern}")
                return self._format_note(appeal, template)

        # 无匹配，使用通用模板
        logger.debug("无关键词匹配，使用通用模板")
        return self._format_note(appeal, self.DEFAULT_TEMPLATE)

    def _format_note(self, appeal: AppealCase, template: str) -> str:
        """格式化输出"""
        # 如果模板已包含完整内容，直接返回
        if "【建议关注】" in template:
            return template
        return f"【建议关注】{template}"


# 模块级便捷函数
_generator = RuleBasedNoteGenerator()


def generate_rule_note(appeal: AppealCase) -> str:
    """
    使用规则模板生成审核说明

    Args:
        appeal: 申诉记录

    Returns:
        审核说明文本
    """
    return _generator.generate_note(appeal)
