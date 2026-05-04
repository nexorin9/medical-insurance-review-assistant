"""医保办门特/慢病处方申诉批次审核 TUI 主界面"""
import npyscreen
from typing import Optional

from src.models import AppealCase, CaseStatus


class ClaimDetailBox(npyscreen.TextBox):
    """右侧详情面板"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.editable = False

    def update_content(self, case: Optional[AppealCase]):
        """更新显示内容"""
        if case is None:
            self.value = "请选择一条申诉记录"
            return

        # 脱敏患者姓名：只显示姓氏 + *
        name_mask = case.patient_name[0] + "*" if case.patient_name else "未知"

        lines = [
            "【申诉详情】",
            "",
            f"病历号: {case.case_id}",
            f"患者姓名: {name_mask}",
            f"药品: {case.drug_name}",
            f"剂量: {case.dosage}",
            f"科室: {case.department}",
            "",
            "申诉理由:",
            case.appeal_reason,
            "",
            "【LLM 审核说明】",
        ]

        if case.llm_note:
            lines.append(case.llm_note)
        else:
            lines.append("[等待生成...]")

        self.value = "\n".join(lines)
        self.display()


class AppealList(npyscreen.MultiLineAction):
    """申诉列表组件"""

    def __init__(self, *args, **keywords):
        super().__init__(*args, **keywords)
        self.values = []
        self.row_color = {
            CaseStatus.PENDING: "STANDOUT",
            CaseStatus.PRIORITY: "DANGER",
            CaseStatus.MINOR: "WARNING",
            CaseStatus.UNCERTAIN: "COMMAND",
            CaseStatus.SKIPPED: "NO_EDIT",
        }

    def display_value(self, vl):
        """显示格式：case_id | drug_name | dept | reason_摘要"""
        if isinstance(vl, AppealCase):
            reason = vl.appeal_reason[:20] + "..." if len(vl.appeal_reason) > 20 else vl.appeal_reason
            status_icon = {
                CaseStatus.PENDING: "[ ]",
                CaseStatus.PRIORITY: "[P]",
                CaseStatus.MINOR: "[M]",
                CaseStatus.UNCERTAIN: "[?]",
                CaseStatus.SKIPPED: "[S]",
            }.get(vl.status, "[?]")
            return f"{status_icon} {vl.case_id} | {vl.drug_name} | {vl.department} | {reason}"
        return str(vl)

    def actionHighlighted(self, selected_case, key_press):
        """当用户在某行按下快捷键时触发"""
        pass  # 快捷键在 App 层处理


class ProgressBar(npyscreen.TitleText):
    """进度条组件"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.editable = False

    def update_progress(self, processed: int, total: int):
        """更新进度条显示"""
        if total == 0:
            pct = 0
        else:
            pct = int(processed / total * 100)

        filled = int(pct / 5)
        bar = "=" * filled + "-" * (20 - filled)
        self.value = f"[{bar}] {processed}/{total} ({pct}%)"
        self.display()


class StatusLine(npyscreen.FixedText):
    """底部状态栏"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.editable = False


class MainScreen(npyscreen.Form):
    """主界面"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.current_index = 0
        self.appeals: list[AppealCase] = []
        self.app_ref = None  # 引用 App 实例

    def create(self):
        """初始化界面组件"""
        # 顶部标题
        self.title = self.add(
            npyscreen.TitleText,
            name="标题",
            value="医保办门特/慢病处方申诉审核系统",
            editable=False,
            rely=0,
        )

        # 左侧：申诉列表
        self.list_label = self.add(
            npyscreen.FixedText,
            name="列表标签",
            value="申诉列表 (↑↓导航 | 1=优先 2=次要 3=存疑 4=跳过)",
            editable=False,
            rely=2,
        )

        self.appeal_list = self.add(
            AppealList,
            rely=3,
            max_height=12,
            width=60,
            name="申诉列表",
        )

        # 右侧：详情面板
        self.detail_label = self.add(
            npyscreen.FixedText,
            name="详情标签",
            value="申诉详情",
            editable=False,
            relx=62,
            rely=0,
        )

        self.detail_box = self.add(
            ClaimDetailBox,
            relx=62,
            rely=1,
            max_width=58,
            max_height=14,
            name="详情",
        )

        # 中部：进度条
        self.progress_label = self.add(
            npyscreen.FixedText,
            name="进度标签",
            value="处理进度",
            editable=False,
            rely=15,
        )

        self.progress_bar = self.add(
            ProgressBar,
            name="进度",
            rely=16,
            editable=False,
        )

        # 底部：快捷键提示
        self.shortcuts = self.add(
            npyscreen.FixedText,
            name="快捷键",
            value="1=优先 | 2=次要 | 3=存疑 | 4=跳过 | R=重置 | Q=保存退出",
            editable=False,
            rely=18,
        )

        # 统计信息
        self.stats = self.add(
            npyscreen.FixedText,
            name="统计",
            value="优先:0 | 次要:0 | 存疑:0 | 跳过:0",
            editable=False,
            rely=19,
        )

        # LLM 状态
        self.llm_status = self.add(
            npyscreen.FixedText,
            name="LLM状态",
            value="[就绪]",
            editable=False,
            rely=20,
        )

    def set_appeals(self, appeals: list[AppealCase]):
        """设置申诉列表数据"""
        self.appeals = appeals
        self.appeal_list.values = appeals
        self.update_progress(0, len(appeals))
        if appeals:
            self.update_selection(0)

    def update_selection(self, index: int):
        """更新当前选中项"""
        self.current_index = index
        if 0 <= index < len(self.appeals):
            self.appeal_list.value = index
            self.detail_box.update_content(self.appeals[index])
        else:
            self.detail_box.update_content(None)

    def update_progress(self, processed: int, total: int):
        """更新进度条"""
        self.progress_bar.update_progress(processed, total)

    def update_stats(self, priority: int, minor: int, uncertain: int, skipped: int):
        """更新统计信息"""
        self.stats.value = f"优先:{priority} | 次要:{minor} | 存疑:{uncertain} | 跳过:{skipped}"
        self.stats.display()

    def update_llm_status(self, status: str):
        """更新LLM状态"""
        self.llm_status.value = status
        self.llm_status.display()

    def refresh_list(self):
        """刷新列表显示"""
        self.appeal_list.values = self.appeals
        self.appeal_list.display()

    def _get_current_case(self) -> Optional[AppealCase]:
        """获取当前选中的申诉"""
        if 0 <= self.current_index < len(self.appeals):
            return self.appeals[self.current_index]
        return None

    def _move_to_next(self):
        """移动到下一条"""
        if self.appeals and self.current_index < len(self.appeals) - 1:
            self.update_selection(self.current_index + 1)

    def _move_to_prev(self):
        """移动到上一条"""
        if self.appeals and self.current_index > 0:
            self.update_selection(self.current_index - 1)

    def key_1_priority(self):
        """标记当前行为优先处理"""
        case = self._get_current_case()
        if case:
            case.mark_priority()
            processed = self._count_processed()
            self.update_progress(processed, len(self.appeals))
            self.update_stats(
                sum(1 for c in self.appeals if c.status == CaseStatus.PRIORITY),
                sum(1 for c in self.appeals if c.status == CaseStatus.MINOR),
                sum(1 for c in self.appeals if c.status == CaseStatus.UNCERTAIN),
                sum(1 for c in self.appeals if c.status == CaseStatus.SKIPPED),
            )
            self.refresh_list()
            if self.app_ref and hasattr(self.app_ref, "on_case_marked"):
                self.app_ref.on_case_marked(case)

    def key_2_minor(self):
        """标记当前行为次要"""
        case = self._get_current_case()
        if case:
            case.mark_minor()
            processed = self._count_processed()
            self.update_progress(processed, len(self.appeals))
            self.update_stats(
                sum(1 for c in self.appeals if c.status == CaseStatus.PRIORITY),
                sum(1 for c in self.appeals if c.status == CaseStatus.MINOR),
                sum(1 for c in self.appeals if c.status == CaseStatus.UNCERTAIN),
                sum(1 for c in self.appeals if c.status == CaseStatus.SKIPPED),
            )
            self.refresh_list()
            if self.app_ref and hasattr(self.app_ref, "on_case_marked"):
                self.app_ref.on_case_marked(case)

    def key_3_uncertain(self):
        """标记当前行为存疑"""
        case = self._get_current_case()
        if case:
            case.mark_uncertain()
            processed = self._count_processed()
            self.update_progress(processed, len(self.appeals))
            self.update_stats(
                sum(1 for c in self.appeals if c.status == CaseStatus.PRIORITY),
                sum(1 for c in self.appeals if c.status == CaseStatus.MINOR),
                sum(1 for c in self.appeals if c.status == CaseStatus.UNCERTAIN),
                sum(1 for c in self.appeals if c.status == CaseStatus.SKIPPED),
            )
            self.refresh_list()
            if self.app_ref and hasattr(self.app_ref, "on_case_marked"):
                self.app_ref.on_case_marked(case)

    def key_4_skip(self):
        """跳过当前行"""
        case = self._get_current_case()
        if case:
            case.mark_skipped()
            processed = self._count_processed()
            self.update_progress(processed, len(self.appeals))
            self.update_stats(
                sum(1 for c in self.appeals if c.status == CaseStatus.PRIORITY),
                sum(1 for c in self.appeals if c.status == CaseStatus.MINOR),
                sum(1 for c in self.appeals if c.status == CaseStatus.UNCERTAIN),
                sum(1 for c in self.appeals if c.status == CaseStatus.SKIPPED),
            )
            self.refresh_list()
            # 自动移动到下一条
            self._move_to_next()

    def key_r_reset(self):
        """重置当前批次状态为pending"""
        for case in self.appeals:
            case.reset()
        self.update_progress(0, len(self.appeals))
        self.update_stats(0, 0, 0, 0)
        self.refresh_list()
        if self.appeals:
            self.update_selection(0)

    def key_q_save_quit(self):
        """保存进度并退出"""
        if self.app_ref and hasattr(self.app_ref, "save_and_quit"):
            self.app_ref.save_and_quit()

    def _count_processed(self) -> int:
        """计算已处理的申诉数量"""
        return sum(
            1 for c in self.appeals
            if c.status != CaseStatus.PENDING
        )

    # 上下导航键
    def key_up(self):
        """上一条"""
        self._move_to_prev()

    def key_down(self):
        """下一条"""
        self._move_to_next()


class App(npyscreen.NPSAppManaged):
    """TUI 应用主类"""

    def __init__(self, appeals: list[AppealCase] = None):
        super().__init__()
        self.appeals = appeals or []
        self.save_callback = None

    def set_save_callback(self, callback):
        """设置保存回调"""
        self.save_callback = callback

    def onCaseMarked(self, case: AppealCase):
        """申诉被标记后的回调"""
        pass  # 由主循环处理 LLM 调用等

    def on_case_marked(self, case: AppealCase):
        """申诉被标记后的回调（与 MainScreen 约定一致）"""
        self.onCaseMarked(case)

    def save_and_quit(self):
        """保存并退出"""
        if self.save_callback:
            self.save_callback()
        self.save_and_exit()

    def save_and_exit(self):
        """安全退出（如果没设置保存回调则直接退出）"""
        if self.save_callback:
            self.save_callback()
        self.switchForm(None)

    def read_and_process_input(self):
        """读取并处理用户输入（驱动主循环）"""
        pass

    def run(self, fullscreen=True):
        """重写 run 方法以支持直接传入 appeals 数据"""
        super().run(fullscreen=fullscreen)