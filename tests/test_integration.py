"""集成测试：端到端测试 CSV 导入 → 处理 → 导出"""
import csv
import os
import tempfile
import pytest

from src.models import AppealCase, CaseStatus
from src.csv_parser import read_appeals_from_csv
from src.progress import save_progress, load_progress
from src.exporter import export_to_csv, export_to_markdown
from src.report import generate_batch_summary, is_batch_complete


class TestIntegration:
    """集成测试"""

    def _create_mock_csv(self) -> str:
        """创建临时 CSV 文件"""
        fd, path = tempfile.mkstemp(suffix=".csv")
        content = (
            "case_id,patient_name,drug_name,dosage,department,appeal_reason\n"
            "MR001,张三,二甲双胍,0.5g,内分泌科,超剂量\n"
            "MR002,李四,阿卡波糖,50mg,内分泌科,适应证不符\n"
            "MR003,王五,格列美脲,2mg,内分泌科,跨院重复\n"
            "MR004,赵六,缬沙坦,80mg,心内科,频次调整\n"
            "MR005,孙七,氨氯地平,5mg,心内科,目录外\n"
        )
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
            f.write(content)
        return path

    def test_full_workflow(self):
        """测试完整工作流"""
        # 1. 创建临时 CSV
        csv_path = self._create_mock_csv()

        try:
            # 2. 读取 CSV
            appeals = read_appeals_from_csv(csv_path)
            assert len(appeals) == 5

            # 3. 模拟处理
            appeals[0].mark_priority()
            appeals[1].mark_minor()
            appeals[2].mark_uncertain()
            appeals[3].mark_skipped()
            # appeals[4] 保持 pending

            # 4. 保存进度
            fd, progress_path = tempfile.mkstemp(suffix=".json")
            os.unlink(progress_path)
            try:
                save_progress(appeals, progress_path)

                # 5. 加载进度
                loaded = load_progress(progress_path)
                assert len(loaded) == 5
                assert loaded[0].status == CaseStatus.PRIORITY
                assert loaded[1].status == CaseStatus.MINOR
                assert loaded[2].status == CaseStatus.UNCERTAIN
                assert loaded[3].status == CaseStatus.SKIPPED
                assert loaded[4].status == CaseStatus.PENDING
            finally:
                if os.path.exists(progress_path):
                    os.unlink(progress_path)

            # 6. 导出 CSV
            fd, csv_out = tempfile.mkstemp(suffix=".csv")
            os.unlink(csv_out)
            try:
                export_to_csv(appeals, csv_out)
                assert os.path.exists(csv_out)

                # 验证导出内容
                with open(csv_out, "r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    rows = list(reader)
                    assert len(rows) == 5
            finally:
                if os.path.exists(csv_out):
                    os.unlink(csv_out)

            # 7. 导出 Markdown
            fd, md_out = tempfile.mkstemp(suffix=".md")
            os.unlink(md_out)
            try:
                export_to_markdown(appeals, md_out)
                assert os.path.exists(md_out)

                with open(md_out, "r", encoding="utf-8") as f:
                    content = f.read()
                    assert "优先处理" in content
                    assert "次要" in content
                    assert "存疑" in content
            finally:
                if os.path.exists(md_out):
                    os.unlink(md_out)

            # 8. 生成报告
            report = generate_batch_summary(appeals)
            assert "优先处理" in report
            assert "总申诉数: 5" in report

            # 9. 检查批次完成状态
            assert is_batch_complete(appeals) is False  # 还有 1 条 pending

            # 标记最后一条为完成
            appeals[4].mark_priority()
            assert is_batch_complete(appeals) is True

        finally:
            os.unlink(csv_path)

    def test_progress_with_llm_notes(self):
        """测试带 LLM 笔记的进度保存"""
        cases = [
            AppealCase(
                case_id=f"MR{i:03d}",
                patient_name=f"患者{i}",
                drug_name="二甲双胍",
                dosage="0.5g",
                department="内分泌科",
                appeal_reason="测试",
            )
            for i in range(3)
        ]
        cases[0].mark_priority()
        cases[0].llm_note = "这是 LLM 生成的审核说明"
        cases[1].mark_minor()

        fd, progress_path = tempfile.mkstemp(suffix=".json")
        os.unlink(progress_path)

        try:
            save_progress(cases, progress_path)
            loaded = load_progress(progress_path)

            assert loaded[0].llm_note == "这是 LLM 生成的审核说明"
            assert loaded[1].llm_note is None
        finally:
            if os.path.exists(progress_path):
                os.unlink(progress_path)

    def test_export_preserves_status(self):
        """测试导出保留状态信息"""
        cases = [
            AppealCase(
                case_id="MR001",
                patient_name="张三",
                drug_name="二甲双胍",
                dosage="0.5g",
                department="内分泌科",
                appeal_reason="超剂量",
            )
        ]
        cases[0].mark_priority()

        fd, csv_out = tempfile.mkstemp(suffix=".csv")
        os.unlink(csv_out)

        try:
            export_to_csv(cases, csv_out)

            with open(csv_out, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                assert rows[0]["status"] == "priority"
        finally:
            if os.path.exists(csv_out):
                os.unlink(csv_out)
