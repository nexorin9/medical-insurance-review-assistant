"""测试 TUI 键盘事件处理"""
import pytest
from unittest.mock import MagicMock, patch

from src.models import AppealCase, CaseStatus


class TestTUIKeyboardEvents:
    """TUI 键盘事件测试"""

    def _create_mock_case(self, case_id: str = "MR001") -> AppealCase:
        """创建模拟申诉"""
        return AppealCase(
            case_id=case_id,
            patient_name="张三",
            drug_name="二甲双胍",
            dosage="0.5g",
            department="内分泌科",
            appeal_reason="测试申诉理由",
        )

    def _create_mock_screen(self):
        """创建模拟屏幕"""
        screen = MagicMock()
        return screen

    def test_key_1_marks_priority(self):
        """测试按 1 标记为优先"""
        case = self._create_mock_case()
        assert case.status == CaseStatus.PENDING

        case.mark_priority()
        assert case.status == CaseStatus.PRIORITY

    def test_key_2_marks_minor(self):
        """测试按 2 标记为次要"""
        case = self._create_mock_case()
        case.mark_minor()
        assert case.status == CaseStatus.MINOR

    def test_key_3_marks_uncertain(self):
        """测试按 3 标记为存疑"""
        case = self._create_mock_case()
        case.mark_uncertain()
        assert case.status == CaseStatus.UNCERTAIN

    def test_key_4_marks_skipped(self):
        """测试按 4 标记为跳过"""
        case = self._create_mock_case()
        case.mark_skipped()
        assert case.status == CaseStatus.SKIPPED

    def test_key_r_resets_status(self):
        """测试按 R 重置状态"""
        case = self._create_mock_case()
        case.mark_priority()
        assert case.status == CaseStatus.PRIORITY

        case.reset()
        assert case.status == CaseStatus.PENDING

    def test_multiple_cases_processing(self):
        """测试多个申诉的处理"""
        cases = [self._create_mock_case(f"MR{i:03d}") for i in range(10)]

        # 标记前5个
        for i in range(5):
            cases[i].mark_priority()

        # 标记后3个为次要
        for i in range(5, 8):
            cases[i].mark_minor()

        pending_count = sum(1 for c in cases if c.status == CaseStatus.PENDING)
        priority_count = sum(1 for c in cases if c.status == CaseStatus.PRIORITY)
        minor_count = sum(1 for c in cases if c.status == CaseStatus.MINOR)

        assert pending_count == 2
        assert priority_count == 5
        assert minor_count == 3

    def test_progress_calculation(self):
        """测试进度计算"""
        cases = [self._create_mock_case(f"MR{i:03d}") for i in range(10)]

        # 处理 4 条
        for i in range(4):
            cases[i].mark_priority()

        processed = sum(1 for c in cases if c.status != CaseStatus.PENDING)
        assert processed == 4

        pending = sum(1 for c in cases if c.status == CaseStatus.PENDING)
        assert pending == 6


class TestProgressPersistence:
    """进度持久化测试"""

    def test_save_and_load_progress(self):
        """测试保存和加载进度"""
        from src.progress import save_progress, load_progress, clear_progress
        import tempfile
        import os

        from src.models import AppealCase, CaseStatus

        # 创建测试数据
        cases = [
            AppealCase(
                case_id=f"MR{i:03d}",
                patient_name=f"患者{i}",
                drug_name="二甲双胍",
                dosage="0.5g",
                department="内分泌科",
                appeal_reason="测试",
            )
            for i in range(5)
        ]
        cases[0].mark_priority()
        cases[1].mark_minor()

        # 保存
        fd, path = tempfile.mkstemp(suffix=".json")
        os.unlink(path)  # save_progress 会创建文件

        try:
            saved_path = save_progress(cases, path)
            assert os.path.exists(saved_path)

            # 加载
            loaded_cases = load_progress(path)
            assert len(loaded_cases) == 5
            assert loaded_cases[0].status == CaseStatus.PRIORITY
            assert loaded_cases[1].status == CaseStatus.MINOR
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_auto_save_interval(self):
        """测试自动保存间隔"""
        from src.progress import ProgressManager

        manager = ProgressManager(auto_save_interval=3)

        # 创建 10 条申诉
        cases = [
            AppealCase(
                case_id=f"MR{i:03d}",
                patient_name=f"患者{i}",
                drug_name="二甲双胍",
                dosage="0.5g",
                department="内分泌科",
                appeal_reason="测试",
            )
            for i in range(10)
        ]
        manager.set_cases(cases)

        # 处理 3 条，应该触发保存
        for i in range(3):
            cases[i].mark_priority()
            triggered = manager.on_case_processed()

        assert triggered is True
