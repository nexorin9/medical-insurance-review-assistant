# Medical Insurance Special/Chronic Disease Prescription Appeal Batch Review TUI Tool

A locally-run TUI tool for batch processing medical insurance special/chronic disease prescription appeals, featuring keyboard shortcut streaming classification and real-time LLM-generated explanation drafts.

## Features

- **Keyboard shortcut streaming processing**: 1=Priority, 2=Secondary, 3=Doubtful, 4=Skip
- **Real-time LLM assistance**: Sidebar displays audit explanation drafts (for reference)
- **Progress persistence**: Auto-save every 10 records, resumable after interruption
- **Domestic model support**: Configure base_url to use domestic LLMs
- **Large screen display**: Batch progress and remaining time at a glance
- **Offline degradation**: Automatically switches to rule templates when LLM is unavailable

## Requirements

- Python 3.10+
- Windows/Linux/macOS

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Copy `config/.env.example` to `config/.env` and fill in the API key:

```
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=https://api.deepseek.com/v1  # Set this for domestic models
```

### Domestic Model Configuration Examples

Supports DeepSeek, Silicon Flow, and other domestic models:

```bash
# DeepSeek
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_MODEL=deepseek-chat

# Silicon Flow
OPENAI_BASE_URL=https://api.siliconflow.cn/v1
OPENAI_MODEL=Qwen/Qwen2.5-7B-Instruct
```

## Usage

```bash
# Basic usage
python main.py --file data/mock_appeals.csv

# Resume from last progress
python main.py --file data/mock_appeals.csv --resume

# Without LLM (pure rule mode)
python main.py --file data/mock_appeals.csv --no-llm

# Specify model
python main.py --file data/mock_appeals.csv --model gpt-4o --api-key sk-xxx
```

### CSV File Format

```csv
case_id,patient_name,drug_name,dosage,department,appeal_reason
MR001,张三,二甲双胍,0.5g,内分泌科,超剂量用药
MR002,李四,阿卡波糖,50mg,内分泌科,适应证不符
```

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| ↑/↓ | Navigate up/down through appeal records |
| 1 | Mark as priority |
| 2 | Mark as secondary |
| 3 | Mark as doubtful |
| 4 | Skip current record |
| R | Reset batch (all records back to pending) |
| Q | Save progress and exit |

## Efficiency Comparison

| Operation | This Tool | Web System |
|-----------|-----------|------------|
| 30 appeals processing | ~3-5 minutes | ~15-25 minutes |
| Average per record | ~6-10 seconds | ~30-50 seconds |
| Advantage scenarios | Batch processing, keyboard shortcuts, no network required | Multi-user collaboration (but this tool works offline) |

**Test environment**: 30 appeal records, ThinkPad X1 Carbon, Python 3.10

## FAQ

### Q: Shows "API key not configured"
A: Please edit `config/.env` and set `OPENAI_API_KEY=your_key`

### Q: LLM call fails
A: The tool automatically degrades to rule templates for generating audit explanations without manual intervention. If you need to use LLM, check network connection and API key correctness.

### Q: CSV encoding error
A: The tool supports UTF-8 (with/without BOM), GBK, GB2312 encodings. If issues persist, use Notepad to save as UTF-8.

### Q: CSV field names don't match
A: Copy `config/field_mapping.json` and modify field mappings, or ensure CSV headers contain standard fields: `case_id, patient_name, drug_name, dosage, department, appeal_reason`

### Q: How to generate test data?
A: Run `python scripts/generate_mock_data.py` to generate 30 mock appeal records to `data/mock_appeals.csv`

## Project Structure

```
medical-insurance-review-assistant/
├── src/                   # Source code
│   ├── models.py          # Data models
│   ├── csv_parser.py      # CSV parser
│   ├── tui_app.py         # TUI main interface
│   ├── llm_client.py      # LLM interface wrapper
│   ├── llm_review.py      # LLM review generation
│   ├── rule_based.py      # Rule template generation
│   ├── async_llm.py       # Async LLM calls
│   ├── progress.py        # Progress persistence
│   ├── exporter.py        # Export functionality
│   ├── report.py          # Report generation
│   └── config_manager.py  # Configuration management
├── tests/                 # Tests
├── scripts/               # Helper scripts
│   └── generate_mock_data.py  # Generate test data
├── config/                # Config files
│   ├── .env.example
│   └── field_mapping.json
├── data/                  # Data directory
├── requirements.txt
├── README.md
└── buymeacoffee.png
```