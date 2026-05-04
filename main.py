#!/usr/bin/env python3
"""医保办门特/慢病处方申诉批次审核系统 - 主入口"""
import argparse
import logging
import os
import sys
from datetime import datetime

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="医保办门特/慢病处方申诉批次审核系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
快捷键说明：
  1  标记为优先处理
  2  标记为次要
  3  标记为存疑
  4  跳过当前记录
  R  重置当前批次
  Q  保存并退出

使用示例：
  python main.py --file data/appeals.csv
  python main.py --file data/appeals.csv --resume
  python main.py --file data/appeals.csv --api-key sk-xxx --model gpt-4o
        """,
    )

    parser.add_argument(
        "--file", "-f",
        required=True,
        help="申诉表 CSV 文件路径（必填）",
    )

    parser.add_argument(
        "--resume", "-r",
        action="store_true",
        help="从上次进度继续（如果存在）",
    )

    parser.add_argument(
        "--model", "-m",
        help="指定 LLM 模型（覆盖配置文件）",
    )

    parser.add_argument(
        "--api-key", "-k",
        help="指定 API Key（覆盖配置文件）",
    )

    parser.add_argument(
        "--base-url",
        help="指定 API Base URL（覆盖配置文件）",
    )

    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="不使用 LLM，仅使用规则模板",
    )

    return parser.parse_args()


def main():
    """主函数"""
    args = parse_args()

    # 导入相关模块（延迟导入避免循环依赖）
    from src.csv_parser import read_appeals_from_csv
    from src.config_manager import ConfigManager
    from src.llm_client import LLMClient
    from src.progress import ProgressManager, ensure_data_dir
    from src.exporter import export_results
    from src.report import generate_batch_summary, is_batch_complete

    # 加载配置
    config = ConfigManager()
    llm_config = config.llm_config

    # 命令行参数覆盖配置
    if args.api_key:
        llm_config.api_key = args.api_key
    if args.model:
        llm_config.model = args.model
    if args.base_url:
        llm_config.base_url = args.base_url

    # 创建 LLM 客户端
    llm_client = None
    if not args.no_llm:
        llm_client = LLMClient(
            api_key=llm_config.api_key,
            model=llm_config.model,
            base_url=llm_config.base_url,
        )

    # 检查配置
    if not args.no_llm and not llm_client.is_available():
        logger.warning("LLM API key 未配置，将使用规则模板生成审核说明")

    # 确保目录存在
    ensure_data_dir("data")

    # 读取 CSV
    logger.info(f"读取申诉表: {args.file}")
    try:
        # 如果有进度文件且使用 resume，先尝试加载进度
        progress_manager = ProgressManager(auto_save_interval=config.auto_save_interval)

        if args.resume and progress_manager.has_saved_progress():
            try:
                cases = progress_manager.load()
                logger.info(f"已从进度恢复 {len(cases)} 条申诉")
            except Exception as e:
                logger.warning(f"恢复进度失败，将重新加载 CSV: {e}")
                cases = read_appeals_from_csv(args.file)
        else:
            cases = read_appeals_from_csv(args.file)

        logger.info(f"共加载 {len(cases)} 条申诉记录")

    except Exception as e:
        logger.error(f"读取 CSV 失败: {e}")
        sys.exit(1)

    # 初始化进度管理器
    progress_manager.set_cases(cases)

    # TUI 已在 Task 4-11 实现，这里启动应用
    # 由于 npyscreen 需要在有终端的环境运行，
    # 如果在 CI/无头环境，会跳过 TUI 直接导出
    try:
        # 尝试导入 npyscreen
        import npyscreen
        from src.tui_app import App

        # 创建并运行 TUI
        app = App(appeals=cases)
        app.set_save_callback(lambda: progress_manager.save())
        app.llm_client = llm_client

        # 运行 TUI
        app.run()

    except (ImportError, Exception) as e:
        # TUI 不可用，使用批处理模式
        logger.warning(f"TUI 不可用 ({e})，使用批处理模式")
        batch_process(cases, llm_client, progress_manager, config)

    # 退出时导出报告
    try:
        logger.info("导出结果...")
        export_paths = export_results(cases, output_dir=config.output_dir)
        for fmt, path in export_paths.items():
            logger.info(f"  {fmt}: {path}")

        # 生成摘要报告
        report = generate_batch_summary(cases)
        report_path = os.path.join(config.output_dir, f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
        logger.info(f"摘要报告: {report_path}")

        # 检查批次是否完成
        if is_batch_complete(cases):
            logger.info("批次处理完成")
        else:
            pending = sum(1 for c in cases if c.status.value == "pending")
            logger.info(f"批次未完成，还有 {pending} 条待处理")

    except Exception as e:
        logger.error(f"导出失败: {e}")

    logger.info("程序退出")


def batch_process(cases, llm_client, progress_manager, config):
    """批处理模式（无 TUI）"""
    from src.rule_based import RuleBasedNoteGenerator
    from src.models import CaseStatus

    generator = RuleBasedNoteGenerator()

    logger.info("使用规则模板生成审核说明...")
    for case in cases:
        if not case.llm_note:
            case.llm_note = generator.generate_note(case)
        progress_manager.on_case_processed()

    logger.info("批处理完成")


if __name__ == "__main__":
    main()
