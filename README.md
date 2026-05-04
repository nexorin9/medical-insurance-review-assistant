# 医保办门特/慢病处方申诉批次审核 TUI 工具

本地运行的 TUI 工具，用于批量处理医保门特/慢病处方申诉，支持键盘快捷键流式分类、LLM 实时生成说明草稿。

## 功能特点

- **键盘快捷键流式处理**：1=优先、2=次要、3=存疑、4=跳过
- **LLM 实时辅助**：侧边栏显示审核说明草稿（辅助参考）
- **进度持久化**：每处理 10 条自动保存，中断后可恢复
- **支持国产模型**：可配置 base_url 使用国产 LLM
- **大屏显示**：批次进度和剩余时间一目了然
- **离线降级**：LLM 不可用时自动切换到规则模板

## 环境要求

- Python 3.10+
- Windows/Linux/macOS

## 依赖安装

```bash
pip install -r requirements.txt
```

## 配置文件

复制 `config/.env.example` 为 `config/.env`，填入 API key：

```
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=https://api.deepseek.com/v1  # 国产模型请设置此项
```

### 国产模型配置示例

支持 DeepSeek、硅基流动等国产模型：

```bash
# DeepSeek
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_MODEL=deepseek-chat

# 硅基流动
OPENAI_BASE_URL=https://api.siliconflow.cn/v1
OPENAI_MODEL=Qwen/Qwen2.5-7B-Instruct
```

## 使用方法

```bash
# 基本用法
python main.py --file data/mock_appeals.csv

# 从上次进度继续
python main.py --file data/mock_appeals.csv --resume

# 不使用 LLM（纯规则模式）
python main.py --file data/mock_appeals.csv --no-llm

# 指定模型
python main.py --file data/mock_appeals.csv --model gpt-4o --api-key sk-xxx
```

### CSV 文件格式

```csv
case_id,patient_name,drug_name,dosage,department,appeal_reason
MR001,张三,二甲双胍,0.5g,内分泌科,超剂量用药
MR002,李四,阿卡波糖,50mg,内分泌科,适应证不符
```

## 快捷键

| 按键 | 功能 |
|------|------|
| ↑/↓ | 上/下导航切换申诉记录 |
| 1 | 标记为优先处理 |
| 2 | 标记为次要 |
| 3 | 标记为存疑 |
| 4 | 跳过当前记录 |
| R | 重置当前批次（所有记录恢复待处理） |
| Q | 保存进度并退出 |

## 效率对比

| 操作 | 本工具 | Web 系统 |
|------|--------|----------|
| 30 条申诉处理 | 约 3-5 分钟 | 约 15-25 分钟 |
| 平均每条 | 约 6-10 秒 | 约 30-50 秒 |
| 优势场景 | 批次处理、快捷键操作、无需网络 | 多用户协作（但本工具离线可用） |

**测试环境**：30 条申诉记录，ThinkPad X1 Carbon，Python 3.10

## 常见问题

### Q: 提示 "API key 未配置"
A: 请编辑 `config/.env` 文件，设置 `OPENAI_API_KEY=your_key`

### Q: LLM 调用失败
A: 工具会自动降级到规则模板生成审核说明，无需人工干预。如需使用 LLM，请检查网络连接和 API key 是否正确。

### Q: CSV 文件编码报错
A: 工具支持 UTF-8（带/不带 BOM）、GBK、GB2312 编码。如仍有问题，可用记事本另存为 UTF-8 格式。

### Q: CSV 字段名不匹配
A: 复制 `config/field_mapping.json` 并修改字段映射，或确保 CSV 表头包含标准字段：`case_id, patient_name, drug_name, dosage, department, appeal_reason`

### Q: 如何生成测试数据？
A: 运行 `python scripts/generate_mock_data.py` 生成 30 条模拟申诉数据到 `data/mock_appeals.csv`

## 项目结构

```
medical-insurance-review-assistant/
├── src/                   # 源代码
│   ├── models.py          # 数据模型
│   ├── csv_parser.py      # CSV 解析
│   ├── tui_app.py         # TUI 主界面
│   ├── llm_client.py      # LLM 接口封装
│   ├── llm_review.py      # LLM 审核生成
│   ├── rule_based.py      # 规则模板生成
│   ├── async_llm.py       # 异步 LLM 调用
│   ├── progress.py        # 进度持久化
│   ├── exporter.py        # 导出功能
│   ├── report.py          # 报告生成
│   └── config_manager.py  # 配置管理
├── tests/                 # 测试
├── scripts/               # 辅助脚本
│   └── generate_mock_data.py  # 生成测试数据
├── config/                # 配置文件
│   ├── .env.example
│   └── field_mapping.json
├── data/                  # 数据目录
├── requirements.txt
├── README.md
└── buymeacoffee.png
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |