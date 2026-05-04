"""测试 CSV 解析模块"""
import csv
import os
import tempfile
import pytest

from src.csv_parser import (
    read_appeals_from_csv,
    validate_csv_format,
    CSVParseError,
)


class TestCSVParser:
    """CSV 解析器测试"""

    def _create_csv_file(self, content: str, encoding: str = "utf-8") -> str:
        """创建临时 CSV 文件"""
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "w", encoding=encoding, newline="") as f:
            f.write(content)
        return path

    def test_normal_csv_parsing(self):
        """测试正常 CSV 解析"""
        content = (
            "case_id,patient_name,drug_name,dosage,department,appeal_reason\n"
            "MR001,张三,二甲双胍,0.5g,内分泌科,超剂量用药\n"
            "MR002,李四,阿卡波糖,50mg,内分泌科,适应证不符\n"
        )
        path = self._create_csv_file(content)

        try:
            appeals = read_appeals_from_csv(path)
            assert len(appeals) == 2
            assert appeals[0].case_id == "MR001"
            assert appeals[0].drug_name == "二甲双胍"
            assert appeals[1].status.value == "pending"
        finally:
            os.unlink(path)

    def test_utf8_bom(self):
        """测试 UTF-8 BOM 处理"""
        content = (
            "case_id,patient_name,drug_name,dosage,department,appeal_reason\n"
            "MR001,张三,二甲双胍,0.5g,内分泌科,超剂量\n"
        )
        # Write with BOM
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "wb") as f:
            f.write(b'\xef\xbb\xbf')
            f.write(content.encode("utf-8"))

        try:
            appeals = read_appeals_from_csv(path)
            assert len(appeals) == 1
            assert appeals[0].case_id == "MR001"
        finally:
            os.unlink(path)

    def test_gbk_encoding(self):
        """测试 GBK 编码"""
        content = (
            "case_id,patient_name,drug_name,dosage,department,appeal_reason\n"
            "MR001,张三,二甲双胍,0.5g,内分泌科,超剂量\n"
        )
        path = self._create_csv_file(content, encoding="gbk")

        try:
            appeals = read_appeals_from_csv(path)
            assert len(appeals) == 1
        finally:
            os.unlink(path)

    def test_field_missing_error(self):
        """测试字段缺失时的友好错误"""
        content = (
            "case_id,drug_name,appeal_reason\n"
            "MR001,二甲双胍\n"
        )
        path = self._create_csv_file(content)

        try:
            appeals = read_appeals_from_csv(path)
            # 缺少必需字段的记录应被跳过，但不应崩溃
            assert len(appeals) == 0
        finally:
            os.unlink(path)

    def test_empty_csv(self):
        """测试空 CSV 文件"""
        content = ""
        path = self._create_csv_file(content)

        try:
            with pytest.raises(CSVParseError):
                read_appeals_from_csv(path)
        finally:
            os.unlink(path)

    def test_validate_csv_format(self):
        """测试 CSV 格式校验"""
        content = (
            "case_id,patient_name,drug_name,dosage,department,appeal_reason\n"
            "MR001,张三,二甲双胍,0.5g,内分泌科,超剂量\n"
        )
        path = self._create_csv_file(content)

        try:
            is_valid, msg = validate_csv_format(path)
            assert is_valid is True
            assert "通过" in msg
        finally:
            os.unlink(path)

    def test_validate_missing_field(self):
        """测试校验缺少字段"""
        content = (
            "case_id,drug_name\n"
            "MR001,二甲双胍\n"
        )
        path = self._create_csv_file(content)

        try:
            is_valid, msg = validate_csv_format(path)
            assert is_valid is False
            assert "缺少" in msg
        finally:
            os.unlink(path)
