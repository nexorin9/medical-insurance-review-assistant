"""测试规则模板生成器"""
import pytest

from src.models import AppealCase
from src.rule_based import RuleBasedNoteGenerator, generate_rule_note


class TestRuleBasedNoteGenerator:
    """规则模板生成器测试"""

    def _create_case(self, appeal_reason: str) -> AppealCase:
        """创建测试申诉"""
        return AppealCase(
            case_id="MR001",
            patient_name="张三",
            drug_name="二甲双胍",
            dosage="0.5g",
            department="内分泌科",
            appeal_reason=appeal_reason,
        )

    def test_overdose_detection(self):
        """测试超剂量检测"""
        generator = RuleBasedNoteGenerator()

        cases = [
            "患者因血糖控制不佳，需增加剂量",
            "超说明书剂量使用",
            "单次剂量过大",
        ]

        for reason in cases:
            case = self._create_case(reason)
            note = generator.generate_note(case)
            assert "剂量" in note or "用法用量" in note

    def test_indication_detection(self):
        """测试适应证检测"""
        generator = RuleBasedNoteGenerator()

        cases = [
            "患者无明确适应证",
            "适应证不符",
            "超出适应范围用药",
        ]

        for reason in cases:
            case = self._create_case(reason)
            note = generator.generate_note(case)
            assert "适应证" in note or "报销" in note

    def test_cross_hospital_detection(self):
        """测试跨院/重复用药检测"""
        generator = RuleBasedNoteGenerator()

        cases = [
            "患者在多家医院重复开药",
            "跨院重复用药",
            "存在重复处方",
        ]

        for reason in cases:
            case = self._create_case(reason)
            note = generator.generate_note(case)
            assert "重复" in note or "跨院" in note

    def test_directory_outside_detection(self):
        """测试目录外检测"""
        generator = RuleBasedNoteGenerator()

        cases = [
            "药品不在医保目录范围",
            "属于自费项目",
            "目录外药品",
        ]

        for reason in cases:
            case = self._create_case(reason)
            note = generator.generate_note(case)
            assert "目录" in note or "报销范围" in note

    def test_frequency_detection(self):
        """测试频次检测"""
        generator = RuleBasedNoteGenerator()

        cases = [
            "给药频次调整",
            "用药频次过多",
        ]

        for reason in cases:
            case = self._create_case(reason)
            note = generator.generate_note(case)
            assert "频次" in note or "给药" in note

    def test_default_template(self):
        """测试无匹配时的默认模板"""
        generator = RuleBasedNoteGenerator()

        case = self._create_case("这是一个没有任何关键词的普通申诉理由")
        note = generator.generate_note(case)

        assert "人工" in note or "审核" in note

    def test_combined_keywords(self):
        """测试组合关键词"""
        generator = RuleBasedNoteGenerator()

        case = self._create_case("患者超剂量使用，且存在跨院重复用药情况")
        note = generator.generate_note(case)

        # 应该匹配到至少一个关键词
        assert "剂量" in note or "重复" in note or "跨院" in note

    def test_case_insensitive(self):
        """测试大小写不敏感"""
        generator = RuleBasedNoteGenerator()

        case1 = self._create_case("超剂量用药")
        case2 = self._create_case("超剂量用药")
        case3 = self._create_case("超剂量用药")

        note1 = generator.generate_note(case1)
        note2 = generator.generate_note(case2)
        note3 = generator.generate_note(case3)

        # 多次调用结果应该一致
        assert note1 == note2 == note3

    def test_module_level_function(self):
        """测试模块级便捷函数"""
        case = AppealCase(
            case_id="MR001",
            patient_name="张三",
            drug_name="二甲双胍",
            dosage="0.5g",
            department="内分泌科",
            appeal_reason="超剂量用药",
        )

        note = generate_rule_note(case)
        assert note is not None
        assert len(note) > 0
