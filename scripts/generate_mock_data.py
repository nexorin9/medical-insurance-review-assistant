#!/usr/bin/env python3
"""生成脱敏的模拟申诉数据用于测试"""
import csv
import os
import random
from datetime import datetime, timedelta

# 确保 data 目录存在
os.makedirs("data", exist_ok=True)

# 模拟数据配置
DRUGS = [
    ("二甲双胍", "0.5g", "内分泌科"),
    ("阿卡波糖", "50mg", "内分泌科"),
    ("格列美脲", "2mg", "内分泌科"),
    ("缬沙坦", "80mg", "心内科"),
    ("氨氯地平", "5mg", "心内科"),
    ("阿托伐他汀", "20mg", "心内科"),
    ("氯吡格雷", "75mg", "心内科"),
    ("奥美拉唑", "20mg", "消化内科"),
    ("泮托拉唑", "40mg", "消化内科"),
    ("阿司匹林", "100mg", "心内科"),
    ("美托洛尔", "47.5mg", "心内科"),
    ("贝那普利", "10mg", "肾内科"),
    ("头孢克肟", "0.1g", "呼吸内科"),
    ("左氧氟沙星", "0.5g", "呼吸内科"),
    ("莫西沙星", "0.4g", "呼吸内科"),
]

DEPARTMENTS = [
    "内分泌科", "心内科", "消化内科", "呼吸内科",
    "肾内科", "神经内科", "老年病科", "急诊科",
]

APPEAL_REASONS = [
    # 超剂量
    "患者因血糖控制不佳，医生建议增加剂量至说明书最大剂量",
    "患者体型较大，按公斤体重计算需增加剂量",
    "患者服用初期耐受性差，现已逐步加量至常规剂量",
    # 适应证
    "患者有糖尿病家族史，虽未确诊但空腹血糖偏高，医生建议用药预防",
    "患者合并脂肪肝，使用该药有额外获益",
    "患者血糖偏高但未达到糖尿病诊断标准，医生建议用药干预",
    # 跨院
    "患者在两家医院同时就诊开具相同药品",
    "患者近期曾在另一家医院开具同类药品",
    "患者在专科医院和社区医院分别就诊",
    # 目录外
    "该药品为新型降糖药，尚未纳入当地医保目录",
    "患者使用的新型靶向药属于医保目录外品种",
    # 频次
    "患者因工作需要，早晚服药时间调整",
    "医生根据患者情况调整给药频次",
    # 其他
    "患者年龄较大，肝肾功能较差，需调整剂量",
    "患者同时服用多种药物，为减少相互作用调整用药方案",
]

SURNAMES = [
    "王", "张", "李", "刘", "陈", "杨", "黄", "赵", "周", "吴",
    "徐", "孙", "马", "朱", "胡", "郭", "何", "林", "高", "罗",
]

def generate_case_id(index: int) -> str:
    """生成病历号"""
    date_part = datetime.now().strftime("%Y%m%d")
    return f"MR{date_part}{index:04d}"

def generate_patient_name() -> str:
    """生成脱敏患者姓名"""
    surname = random.choice(SURNAMES)
    # 脱敏：只保留姓氏，后面用*替代
    return surname + "*"

def generate_dosage(dosage: str) -> str:
    """随机调整剂量（用于模拟超剂量场景）"""
    if random.random() < 0.3:
        # 30% 概率生成超剂量
        multipliers = [1.5, 2.0, 2.5]
        mult = random.choice(multipliers)
        try:
            num = float(dosage.rstrip("mg").rstrip("g"))
            unit = dosage.lstrip("0123456789.")
            new_num = num * mult
            return f"{new_num}{unit}"
        except ValueError:
            pass
    return dosage

def generate_records(count: int = 30) -> list[dict]:
    """生成模拟申诉记录"""
    records = []
    base_date = datetime.now() - timedelta(days=30)

    for i in range(count):
        drug, dosage, dept = random.choice(DRUGS)
        reason = random.choice(APPEAL_REASONS)

        # 30% 概率从其他科室来
        if random.random() < 0.3:
            dept = random.choice(DEPARTMENTS)

        record = {
            "case_id": generate_case_id(i + 1),
            "patient_name": generate_patient_name(),
            "drug_name": drug,
            "dosage": generate_dosage(dosage),
            "department": dept,
            "appeal_reason": reason,
        }
        records.append(record)

    return records

def save_to_csv(records: list[dict], filepath: str):
    """保存到 CSV 文件"""
    fieldnames = ["case_id", "patient_name", "drug_name", "dosage", "department", "appeal_reason"]

    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print(f"已生成 {len(records)} 条模拟申诉记录到: {filepath}")

def main():
    """主函数"""
    records = generate_records(30)
    output_path = "data/mock_appeals.csv"
    save_to_csv(records, output_path)

    # 打印统计
    dept_counts = {}
    for r in records:
        dept = r["department"]
        dept_counts[dept] = dept_counts.get(dept, 0) + 1

    print("\n各科室分布:")
    for dept, count in sorted(dept_counts.items(), key=lambda x: -x[1]):
        print(f"  {dept}: {count}")

    print("\n各药品分布:")
    drug_counts = {}
    for r in records:
        drug = r["drug_name"]
        drug_counts[drug] = drug_counts.get(drug, 0) + 1
    for drug, count in sorted(drug_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"  {drug}: {count}")

if __name__ == "__main__":
    main()
