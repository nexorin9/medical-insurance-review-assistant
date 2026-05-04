"""异步 LLM 调用模块：使用后台线程调用 LLM，不阻塞 TUI 主循环"""
import logging
import threading
from typing import Callable, Optional

from src.models import AppealCase
from src.llm_client import LLMClient, LLMCallError
from src.rule_based import RuleBasedNoteGenerator

logger = logging.getLogger(__name__)


class AsyncLLMCaller:
    """异步 LLM 调用管理器"""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        auto_trigger_count: int = 5,
        status_callback: Optional[Callable[[str], None]] = None,
        note_callback: Optional[Callable[[AppealCase, str], None]] = None,
    ):
        """
        初始化异步调用管理器

        Args:
            llm_client: LLM 客户端实例
            auto_trigger_count: 自动触发批次大小（每处理N条触发下一批 LLM 生成）
            status_callback: 状态更新回调，接收状态字符串
            note_callback: 笔记生成完成回调，接收 (AppealCase, note) 参数
        """
        self.llm_client = llm_client
        self.auto_trigger_count = auto_trigger_count
        self.status_callback = status_callback
        self.note_callback = note_callback
        self.rule_generator = RuleBasedNoteGenerator()
        self._pending_appeals: list[AppealCase] = []
        self._processing_lock = threading.Lock()
        self._is_processing = False

    def set_status(self, status: str):
        """更新状态"""
        if self.status_callback:
            self.status_callback(status)

    def trigger_for_case(self, case: AppealCase):
        """为指定申诉触发 LLM 生成"""
        with self._processing_lock:
            if self._is_processing:
                # 已经在处理中，稍后重试
                logger.debug("LLM 调用正在进行中，跳过本次触发")
                return
            self._is_processing = True

        self.set_status("[LLM生成中...]")

        def background_task():
            try:
                note = self._generate_note(case)
                case.llm_note = note
                if self.note_callback:
                    self.note_callback(case, note)
            except Exception as e:
                logger.error(f"LLM 生成失败: {e}")
                # 降级到规则模板
                note = self.rule_generator.generate_note(case)
                case.llm_note = note
                if self.note_callback:
                    self.note_callback(case, note)
            finally:
                with self._processing_lock:
                    self._is_processing = False
                self.set_status("[就绪]")

        thread = threading.Thread(target=background_task, daemon=True)
        thread.start()

    def trigger_batch(self, cases: list[AppealCase]):
        """为一批申诉触发 LLM 生成"""
        for case in cases:
            if not case.llm_note:  # 只处理还没有笔记的
                self.trigger_for_case(case)
                break  # 一次只触发一个，等待完成后再处理下一个

    def on_case_marked(self, case: AppealCase, processed_count: int):
        """
        当申诉被标记后调用，用于判断是否触发下一批 LLM 生成

        Args:
            case: 被标记的申诉
            processed_count: 已处理的申诉总数
        """
        if processed_count % self.auto_trigger_count == 0:
            # 每处理 N 条，触发下一批 LLM 生成
            self.set_status("[LLM生成中...]")

            def background_task():
                try:
                    # 找到下一个没有笔记的申诉
                    for next_case in self.llm_client._pending_appeals if hasattr(self, '_pending_appeals') else []:
                        if not next_case.llm_note:
                            note = self._generate_note(next_case)
                            next_case.llm_note = note
                            if self.note_callback:
                                self.note_callback(next_case, note)
                            break
                except Exception as e:
                    logger.error(f"批量 LLM 生成失败: {e}")
                finally:
                    self.set_status("[就绪]")

            thread = threading.Thread(target=background_task, daemon=True)
            thread.start()

    def _generate_note(self, case: AppealCase) -> str:
        """生成审核笔记"""
        if self.llm_client and self.llm_client.is_available():
            from src.llm_review import ReviewNoteGenerator
            generator = ReviewNoteGenerator(self.llm_client)
            return generator.generate_review_note(case)
        else:
            return self.rule_generator.generate_note(case)
