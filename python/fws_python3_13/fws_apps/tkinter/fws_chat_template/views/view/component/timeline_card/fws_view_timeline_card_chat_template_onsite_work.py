"""
Summary:
    現地対応(作業)（T0015）タスクカードモジュール。
Description:
    作業開始（onsite_work：工程ブロック並替・Description工程取込・手動編集保護付き自動報告文・
    抜去要否連動・交換パーツ2階層リスト）および作業完了（onsite_complete：先頭追記＋末尾追記）の
    2つのチェックリスト定型セクションを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_checklist_section,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
)
#endregion

#region classes
class FwsViewTimelineCardChatTemplateOnsiteWork(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        現地対応(作業)（T0015）タスクカード本体クラス。
    Description:
        作業開始セクションの工程ブロック配列（Description工程取込対応）と、
        作業完了セクションの退局報告・先頭/末尾メモ同時追記を管理します。
    Example:
        card = FwsViewTimelineCardChatTemplateOnsiteWork(parent, state_data={}, card_context=context)
        # -> <FwsViewTimelineCardChatTemplateOnsiteWork object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        state_data: dict[str, Any],
        card_context: fws_view_timeline_card_chat_template_base.FwsTimelineCardContext,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            現地対応(作業)カードを初期化して2セクション構築と状態復元を実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            state_data: dict[str, Any] - 復元対象のカード状態辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateOnsiteWork(parent, state_data={}, card_context=context)
            # -> <FwsViewTimelineCardChatTemplateOnsiteWork object>
        """
        super().__init__(parent, state_data=state_data, card_context=card_context, **kwargs)
        self._is_externally_disabled: bool = False
        """bool - 外部全体ロック状態フラグ"""
        self._work_blocks: list[_FwsOnsiteWorkBlock] = []
        """list[_FwsOnsiteWorkBlock] - 作業工程ブロックリスト"""
        self._sec_work: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 作業開始セクション"""
        self._btn_add_work: ttk.Button
        """ttk.Button - 工程追加ボタン"""
        self._btn_import_steps: ttk.Button
        """ttk.Button - Description工程取込ボタン"""
        self._frm_work_blocks: ttk.Frame
        """ttk.Frame - 作業工程ブロック配置フレーム"""
        self._sec_complete: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 作業完了セクション"""
        self._txt_result_received: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """FwsTextScrolled - 対応結果受領内容入力欄"""
        self._ent_result_summary: ttk.Entry
        """ttk.Entry - 対応結果要約入力欄"""
        self._txt_leaving_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 退局指示報告入力欄"""

        self._create_widgets()
        self._bind_events()
        self._restore_state()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            作業開始セクションおよび作業完了セクションを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        skip_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_C0000_SKIP_CHECK_LABEL
        )

        # 1. 作業開始セクション
        self._sec_work = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=self._on_skip_change,
            on_done_change=self._on_work_done_change,
        )
        self._sec_work.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        frm_work: ttk.Frame = self._sec_work.frm_content
        frm_bar: ttk.Frame = ttk.Frame(frm_work)
        frm_bar.grid(row=0, column=0, sticky=tk.W, pady=(0, 4))
        self._btn_add_work = ttk.Button(frm_bar, text="＋工程追加")
        self._btn_add_work.grid(row=0, column=0, padx=(0, 6))
        self._btn_import_steps = ttk.Button(frm_bar, text="Description工程取込")
        self._btn_import_steps.grid(row=0, column=1)

        self._frm_work_blocks = ttk.Frame(frm_work)
        self._frm_work_blocks.columnconfigure(0, weight=1)
        self._frm_work_blocks.grid(row=1, column=0, sticky=tk.EW)

        # 2. 作業完了セクション
        self._sec_complete = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_COMPLETE_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_COMPLETE_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=self._on_skip_change,
            on_done_change=self._on_complete_done_change,
        )
        self._sec_complete.grid(row=1, column=0, sticky=tk.EW)

        frm_comp: ttk.Frame = self._sec_complete.frm_content
        frm_comp.columnconfigure(1, weight=1)
        ttk.Label(
            frm_comp,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_COMPLETE_RESULT_HEADING
            ),
        ).grid(row=0, column=0, sticky=tk.NW, padx=(0, 8), pady=(0, 4))
        self._txt_result_received = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_comp,
            undo=True,
            height=4,
            wrap=tk.WORD,
        )
        self._txt_result_received.grid(row=0, column=1, sticky=tk.EW, pady=(0, 4))

        ttk.Label(
            frm_comp,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_COMPLETE_FIELD_RESULT
            ),
        ).grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=(0, 4))
        self._ent_result_summary = ttk.Entry(frm_comp, width=1)
        self._ent_result_summary.grid(row=1, column=1, sticky=tk.EW, pady=(0, 4))

        self._txt_leaving_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            frm_comp,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_COMPLETE_LEAVING_HEADING
            ),
            height=4,
        )
        self._txt_leaving_report.grid(row=2, column=0, columnspan=2, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            ボタン・入力欄のイベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._btn_add_work.configure(command=self._on_add_work_click)
        self._btn_import_steps.configure(command=self._on_import_steps_click)
        self._txt_result_received.text_widget.bind("<FocusOut>", self._on_input_change, add="+")
        self._ent_result_summary.bind("<FocusOut>", self._on_input_change, add="+")
        self._ent_result_summary.bind("<Return>", self._on_input_change, add="+")
        self._txt_leaving_report.bind_text_change(self._on_input_change)
    #endregion

    #region Public Methods
    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            作業開始・作業完了セクションの現在状態を v1 互換辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 現地対応(作業)カードの状態辞書。
        Example:
            state = card.get_state_data()
            # -> {'onsite_work': {...}, 'onsite_complete': {...}}
        """
        return {
            "onsite_work": {
                "is_skipped": self._sec_work.is_skipped(),
                "is_all_work_done": self._sec_work.is_done(),
                "work_blocks": [block.get_data() for block in self._work_blocks],
            },
            "onsite_complete": {
                "is_skipped": self._sec_complete.is_skipped(),
                "is_leaving_report_done": self._sec_complete.is_done(),
                "result_received_text": str(self._txt_result_received.get("1.0", "end-1c")),
                "result_summary": self._ent_result_summary.get().strip(),
                "leaving_report_text": self._txt_leaving_report.get_text(),
            },
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            作業開始・作業完了セクション全体のロック状態を切り替えます。
        Args:
            is_disabled: bool - ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            card.set_disabled(True)
            # -> None
        """
        self._is_externally_disabled = bool(is_disabled)
        self._sec_work.set_section_disabled(self._is_externally_disabled)
        self._sec_complete.set_section_disabled(self._is_externally_disabled)
        if (
            not self._is_externally_disabled
            and not self._sec_work.is_skipped()
            and not self._sec_work.is_done()
        ):
            for block in self._work_blocks:
                block.sync_branch_state()

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて未ロック時の枝番詳細テキスト欄状態と配色を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            card.refresh_theme()
            # -> None
        """
        if (
            not self._is_externally_disabled
            and not self._sec_work.is_skipped()
            and not self._sec_work.is_done()
        ):
            for block in self._work_blocks:
                block.sync_branch_state()

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン予備品・R指定予備品マスタ変更時に背番号候補を最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            card.refresh_dynamic_parts()
            # -> None
        """
        rm_candidates: list[str] = self._get_rm_candidates()
        for block in self._work_blocks:
            block.refresh_rm_candidates(rm_candidates)
    #endregion

    #region Private Methods
    def _restore_state(self) -> None:
        """
        Summary:
            保存済み state_data から作業開始・作業完了セクションを復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_restoring = True
        try:
            work_raw: Any = self._state_data.get("onsite_work", {})
            work: dict[str, Any] = work_raw if isinstance(work_raw, dict) else {}
            raw_blocks: Any = work.get("work_blocks", [])
            block_list: list[dict[str, Any]] = (
                [item for item in raw_blocks if isinstance(item, dict)]
                if isinstance(raw_blocks, list)
                else []
            )
            if not block_list:
                block_list = [{}]
            for block_data in block_list:
                self._append_work_block(block_data)
            self._relayout_work_blocks()
            self._sec_work.set_skipped(bool(work.get("is_skipped", False)))
            self._sec_work.set_done(bool(work.get("is_all_work_done", False)))

            comp_raw: Any = self._state_data.get("onsite_complete", {})
            comp: dict[str, Any] = comp_raw if isinstance(comp_raw, dict) else {}
            self._txt_result_received.delete("1.0", tk.END)
            res_text: str = str(comp.get("result_received_text", ""))
            if res_text:
                self._txt_result_received.insert("1.0", res_text)
            self._ent_result_summary.delete(0, tk.END)
            self._ent_result_summary.insert(0, str(comp.get("result_summary", "")))
            leaving_text: str = (
                str(comp["leaving_report_text"])
                if "leaving_report_text" in comp
                else fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_COMPLETE_LEAVING_DEFAULT
                )
            )
            self._txt_leaving_report.set_text(leaving_text)
            self._sec_complete.set_skipped(bool(comp.get("is_skipped", False)))
            self._sec_complete.set_done(bool(comp.get("is_leaving_report_done", False)))
        finally:
            self._is_restoring = False

    def _get_rm_candidates(self) -> list[str]:
        """
        Summary:
            オンサイト予備品およびR指定予備品マスタから背番号候補一覧を重複排除して返却します。
        Args:
            なし
        Returns:
            list[str] - 出現順・重複排除済みの背番号候補リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for spare in self._card_context.providers.onsite_spare_provider():
            rm_number: str = str(spare.get("rm_number", "")).strip()
            if rm_number and rm_number not in seen:
                seen.add(rm_number)
                candidates.append(rm_number)
        for master in self._card_context.providers.r_spare_records_provider():
            rm_number = str(master.get("rm_number", "")).strip()
            if rm_number and rm_number not in seen:
                seen.add(rm_number)
                candidates.append(rm_number)
        return candidates

    def _append_work_block(self, block_data: dict[str, Any]) -> None:
        """
        Summary:
            作業工程ブロックを1件生成して末尾へ追加します。
        Args:
            block_data: dict[str, Any] - 工程ブロック初期データ辞書。
        Returns:
            None - 戻り値なし。
        """
        block = _FwsOnsiteWorkBlock(
            self._frm_work_blocks,
            block_data=block_data,
            rm_candidates_provider=self._get_rm_candidates,
            on_change=self._notify_state_change,
            on_append_memo=self._append_done_memo,
            on_move_up=self._on_move_block_up,
            on_move_down=self._on_move_block_down,
            on_delete=self._on_delete_block,
        )
        self._work_blocks.append(block)

    def _relayout_work_blocks(self) -> None:
        """
        Summary:
            作業工程ブロックの配置順と見出し連番を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, block in enumerate(self._work_blocks):
            block.set_index(idx)
            block.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 6))

    def _on_add_work_click(self) -> None:
        """
        Summary:
            空の作業工程ブロックを末尾へ追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_work_block({})
        self._relayout_work_blocks()
        fws_gui_util_style.apply_widget_theme(self._frm_work_blocks)
        self._notify_state_change()

    def _on_import_steps_click(self) -> None:
        """
        Summary:
            Description解析済み工程一覧を作業工程ブロックへ一括反映します。
        Description:
            既存ブロックがすべて未入力空状態なら置換し、入力済みが存在する場合は末尾へ追記して非破壊保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        parsed_steps: list[fws_types_chat_template.FwsDescriptionStep] = (
            self._card_context.providers.parsed_steps_provider()
        )
        if not parsed_steps:
            return

        imported_dicts: list[dict[str, Any]] = []
        for step in parsed_steps:
            sub_steps: list[fws_types_chat_template.FwsDescriptionSubStep] = step.get(
                "sub_steps", []
            )
            has_branch: bool = len(sub_steps) > 0
            branch_text: str = "\n".join(
                f"{sub.get('sub_no', '')} {sub.get('title', '')}".strip()
                for sub in sub_steps
            )
            imported_dicts.append(
                {
                    "work_content_input": str(step.get("title", "")).strip(),
                    "has_branch_no": has_branch,
                    "branch_numbers_text": branch_text,
                }
            )

        # 既存ブロックが空のみであれば置換し、入力済みがある場合は末尾追記してユーザー入力を保護する
        all_empty: bool = all(block.is_basic_input_empty() for block in self._work_blocks)
        if all_empty:
            for block in self._work_blocks:
                block.destroy()
            self._work_blocks.clear()

        for block_dict in imported_dicts:
            self._append_work_block(block_dict)
            self._work_blocks[-1].refresh_initial_reports()
        self._relayout_work_blocks()
        fws_gui_util_style.apply_widget_theme(self._frm_work_blocks)
        self._notify_state_change()

    def _on_move_block_up(self, target_block: "_FwsOnsiteWorkBlock") -> None:
        """
        Summary:
            指定工程ブロックを1つ上へ移動します。
        Args:
            target_block: _FwsOnsiteWorkBlock - 移動対象ブロック。
        Returns:
            None - 戻り値なし。
        """
        idx: int = self._work_blocks.index(target_block)
        if idx <= 0:
            return
        self._work_blocks[idx - 1], self._work_blocks[idx] = (
            self._work_blocks[idx],
            self._work_blocks[idx - 1],
        )
        self._relayout_work_blocks()
        self._notify_state_change()

    def _on_move_block_down(self, target_block: "_FwsOnsiteWorkBlock") -> None:
        """
        Summary:
            指定工程ブロックを1つ下へ移動します。
        Args:
            target_block: _FwsOnsiteWorkBlock - 移動対象ブロック。
        Returns:
            None - 戻り値なし。
        """
        idx: int = self._work_blocks.index(target_block)
        if idx >= len(self._work_blocks) - 1:
            return
        self._work_blocks[idx + 1], self._work_blocks[idx] = (
            self._work_blocks[idx],
            self._work_blocks[idx + 1],
        )
        self._relayout_work_blocks()
        self._notify_state_change()

    def _on_delete_block(self, target_block: "_FwsOnsiteWorkBlock") -> None:
        """
        Summary:
            指定工程ブロックを削除します（最後の1件は破棄せず値クリア）。
        Args:
            target_block: _FwsOnsiteWorkBlock - 削除対象ブロック。
        Returns:
            None - 戻り値なし。
        """
        if len(self._work_blocks) <= 1:
            target_block.clear_values()
        else:
            self._work_blocks.remove(target_block)
            target_block.destroy()
            self._relayout_work_blocks()
        self._notify_state_change()

    def _on_skip_change(self, skipped: bool) -> None:
        """
        Summary:
            スキップ状態切替時に枝番活性状態を同期して状態変更を通知します。
        Args:
            skipped: bool - スキップ ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not skipped and not self._sec_work.is_done():
            for block in self._work_blocks:
                block.sync_branch_state()
        self._notify_state_change()

    def _on_work_done_change(self, done: bool) -> None:
        """
        Summary:
            作業開始セクション全工程完了チェック変更時に枝番活性同期と状態通知を行います（メモ追記なし）。
        Args:
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not done and not self._sec_work.is_skipped():
            for block in self._work_blocks:
                block.sync_branch_state()
        self._notify_state_change()

    def _on_complete_done_change(self, done: bool) -> None:
        """
        Summary:
            作業完了チェック変更時に状態通知と先頭メモ追記＋末尾メモ追記を実行します。
        Args:
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
        if not done or self._is_restoring:
            return
        keys: dict[str, str] = self._card_context.providers.ticket_keys_provider()
        prepend_text: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_COMPLETE_DONE_PREPEND_MEMO
        ).format(
            ticket_number=keys.get("ticket_number", ""),
            prefecture=keys.get("prefecture", ""),
            building_name=keys.get("building_name", ""),
            result_summary=self._ent_result_summary.get().strip(),
        )
        append_text: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_COMPLETE_DONE_MEMO
        )
        self._append_done_memo(memo_text=append_text, prepend_text=prepend_text)

    def _on_input_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時にカード状態変更を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
    #endregion


class _FwsOnsiteWorkBlock(ttk.Frame):
    """
    Summary:
        現地対応(作業)の1工程ブロッククラス。
    Description:
        作業種別・最終工程チェック・作業内容・枝番・抜去開始報告3種・交換パーツ2階層リスト・
        および手動編集保護キャッシュ付きの3種報告文をカプセル化します。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        block_data: dict[str, Any],
        rm_candidates_provider: Callable[[], list[str]],
        on_change: Callable[[], None],
        on_append_memo: Callable[[str], None],
        on_move_up: Callable[["_FwsOnsiteWorkBlock"], None],
        on_move_down: Callable[["_FwsOnsiteWorkBlock"], None],
        on_delete: Callable[["_FwsOnsiteWorkBlock"], None],
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            作業工程ブロックを生成・初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            block_data: dict[str, Any] - 初期工程状態辞書。
            rm_candidates_provider: Callable[[], list[str]] - 背番号候補一覧取得関数。
            on_change: Callable[[], None] - 状態変更通知コールバック。
            on_append_memo: Callable[[str], None] - メモ末尾追記コールバック。
            on_move_up: Callable - 上移動コールバック。
            on_move_down: Callable - 下移動コールバック。
            on_delete: Callable - 削除コールバック。
            style: str - 外枠スタイル名。
            padding: Any - 内側余白。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._work_type_normal: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_TYPE_NORMAL
        )
        """str - 通常作業選択肢文字列"""
        self._work_type_extra: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_TYPE_EXTRA
        )
        """str - 工程外作業選択肢文字列"""
        self._removal_specs: tuple[tuple[str, str, str, str], ...] = (
            (
                "need_fuse",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_FUSE
                ),
                "fuse_start_report_text",
                "is_fuse_start_done",
            ),
            (
                "need_power_cable",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_POWER_CABLE
                ),
                "power_cable_start_report_text",
                "is_power_cable_start_done",
            ),
            (
                "need_comm_cable",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_COMM_CABLE
                ),
                "comm_cable_start_report_text",
                "is_comm_cable_start_done",
            ),
        )
        """tuple - 抜去要否チェック定義"""
        self._rm_candidates_provider: Callable[[], list[str]] = rm_candidates_provider
        """Callable[[], list[str]] - 背番号候補取得関数"""
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_append_memo: Callable[[str], None] = on_append_memo
        """Callable[[str], None] - メモ追記コールバック"""
        self._on_move_up: Callable[["_FwsOnsiteWorkBlock"], None] = on_move_up
        """Callable - 上移動コールバック"""
        self._on_move_down: Callable[["_FwsOnsiteWorkBlock"], None] = on_move_down
        """Callable - 下移動コールバック"""
        self._on_delete: Callable[["_FwsOnsiteWorkBlock"], None] = on_delete
        """Callable - 削除コールバック"""
        self._is_restoring: bool = False
        """bool - 復元中の通知抑止フラグ"""
        self._last_auto_confirm_report: str | None = ""
        """str | None - 前回自動生成した作業内容確認報告文（手動編集時は None）"""
        self._last_auto_start_report: str | None = ""
        """str | None - 前回自動生成した作業開始報告文（手動編集時は None）"""
        self._last_auto_end_report: str | None = ""
        """str | None - 前回自動生成した作業完了報告文（手動編集時は None）"""

        self._var_is_final_step: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 現地最終工程フラグ"""
        self._var_has_branch: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 枝番有無フラグ"""
        self._var_need_parts: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - パーツ交換要否フラグ"""
        self._var_work_confirm_done: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 作業内容確認完了フラグ"""
        self._var_work_start_done: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 作業開始報告完了フラグ"""
        self._var_work_end_done: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 作業完了報告完了フラグ"""
        self._removal_need_vars: dict[str, tk.BooleanVar] = {}
        """dict[str, tk.BooleanVar] - 抜去要否フラグ辞書"""
        self._removal_done_vars: dict[str, tk.BooleanVar] = {}
        """dict[str, tk.BooleanVar] - 抜去開始報告完了フラグ辞書"""
        self._removal_fields: dict[
            str,
            tuple[
                ttk.Frame,
                fws_view_component_chat_template_checklist_section.FwsCopyableTextField,
            ],
        ] = {}
        """dict - 抜去開始報告エリア管理辞書"""
        self._spare_blocks: list[_FwsReplaceSpareBlock] = []
        """list[_FwsReplaceSpareBlock] - 交換パーツ予備品ブロックリスト"""

        self._lbl_title: ttk.Label
        """ttk.Label - 工程ブロック見出し"""
        self._btn_up: ttk.Button
        """ttk.Button - 上移動ボタン"""
        self._btn_down: ttk.Button
        """ttk.Button - 下移動ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 削除ボタン"""
        self._cmb_work_type: ttk.Combobox
        """ttk.Combobox - 作業種別コンボボックス"""
        self._chk_final_step: ttk.Checkbutton
        """ttk.Checkbutton - 現地最終工程チェック"""
        self._ent_work_content: ttk.Entry
        """ttk.Entry - 作業内容入力欄"""
        self._chk_has_branch: ttk.Checkbutton
        """ttk.Checkbutton - 枝番有無チェック"""
        self._txt_branch: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """FwsTextScrolled - 枝番詳細入力欄"""
        self._frm_extra_confirm: ttk.Frame
        """ttk.Frame - 工程外作業時確認報告エリア"""
        self._txt_confirm_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 作業内容確認報告欄"""
        self._chk_confirm_done: ttk.Checkbutton
        """ttk.Checkbutton - 作業内容確認完了チェック"""
        self._txt_start_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 作業開始報告欄"""
        self._chk_start_done: ttk.Checkbutton
        """ttk.Checkbutton - 作業開始報告完了チェック"""
        self._frm_removal_container: ttk.Frame
        """ttk.Frame - 抜去開始報告配置フレーム"""
        self._frm_replace_area: ttk.Frame
        """ttk.Frame - 交換パーツ表示切替フレーム"""
        self._btn_add_spare: ttk.Button
        """ttk.Button - 予備品追加ボタン"""
        self._frm_replace_spares: ttk.Frame
        """ttk.Frame - 交換パーツ予備品ブロック配置フレーム"""
        self._txt_end_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 作業完了報告欄"""
        self._chk_end_done: ttk.Checkbutton
        """ttk.Checkbutton - 作業完了報告完了チェック"""
        self._chk_need_parts: ttk.Checkbutton
        """ttk.Checkbutton - パーツ交換要否チェック"""
        self._removal_need_checks: dict[str, ttk.Checkbutton] = {}
        """dict[str, ttk.Checkbutton] - 抜去要否チェックボタン辞書"""
        self._removal_done_checks: dict[str, ttk.Checkbutton] = {}
        """dict[str, ttk.Checkbutton] - 抜去完了チェックボタン辞書"""

        self._create_widgets()
        self._bind_events()
        self._set_data(block_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            作業工程ブロック内の全ウィジェットを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.columnconfigure(0, weight=1)
        frm_header.grid(row=0, column=0, columnspan=2, sticky=tk.EW, pady=(0, 3))
        prefix: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_BLOCK_TITLE_PREFIX
        )
        self._lbl_title = ttk.Label(frm_header, text=f"{prefix}1")
        self._lbl_title.grid(row=0, column=0, sticky=tk.W)
        self._btn_up = ttk.Button(frm_header, text="↑", width=3)
        self._btn_up.grid(row=0, column=1, padx=(2, 0))
        self._btn_down = ttk.Button(frm_header, text="↓", width=3)
        self._btn_down.grid(row=0, column=2, padx=(2, 0))
        self._btn_delete = ttk.Button(frm_header, text="削除", width=5)
        self._btn_delete.grid(row=0, column=3, padx=(4, 0))

        frm_type_row: ttk.Frame = ttk.Frame(self)
        frm_type_row.grid(row=1, column=0, columnspan=2, sticky=tk.EW, pady=(0, 2))
        ttk.Label(
            frm_type_row,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_WORK_TYPE
            ),
        ).grid(row=0, column=0, padx=(0, 6))
        self._cmb_work_type = ttk.Combobox(
            frm_type_row,
            values=(self._work_type_normal, self._work_type_extra),
            state="readonly",
            width=14,
        )
        self._cmb_work_type.grid(row=0, column=1, padx=(0, 12))
        self._chk_final_step = ttk.Checkbutton(
            frm_type_row,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_FINAL_STEP
            ),
            variable=self._var_is_final_step,
        )
        self._chk_final_step.grid(row=0, column=2)

        ttk.Label(
            self,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_WORK_CONTENT
            ),
        ).grid(row=2, column=0, sticky=tk.W, padx=(0, 6), pady=(0, 2))
        self._ent_work_content = ttk.Entry(self, width=1)
        self._ent_work_content.grid(row=2, column=1, sticky=tk.EW, pady=(0, 2))

        self._chk_has_branch = ttk.Checkbutton(
            self,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_HAS_BRANCH
            ),
            variable=self._var_has_branch,
        )
        self._chk_has_branch.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(0, 2))
        ttk.Label(
            self,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_BRANCH_DETAIL
            ),
        ).grid(row=4, column=0, sticky=tk.NW, padx=(0, 6), pady=(0, 2))
        self._txt_branch = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=True,
            height=2,
            wrap=tk.WORD,
        )
        self._txt_branch.grid(row=4, column=1, sticky=tk.EW, pady=(0, 2))

        # 抜去要否チェック3種＋パーツ交換要否チェック
        frm_checks: ttk.Frame = ttk.Frame(self)
        frm_checks.grid(row=5, column=0, columnspan=2, sticky=tk.EW, pady=(0, 4))
        need_tpl: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_NEED_REMOVAL
        )
        for col_idx, (need_key, item_label, _, _) in enumerate(self._removal_specs):
            need_var: tk.BooleanVar = tk.BooleanVar(value=False)
            self._removal_need_vars[need_key] = need_var
            chk_need = ttk.Checkbutton(
                frm_checks,
                text=need_tpl.format(item_label=item_label),
                variable=need_var,
            )
            chk_need.grid(row=col_idx, column=0, sticky=tk.W)
            self._removal_need_checks[need_key] = chk_need
        self._chk_need_parts = ttk.Checkbutton(
            frm_checks,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_NEED_PARTS
            ),
            variable=self._var_need_parts,
        )
        self._chk_need_parts.grid(row=len(self._removal_specs), column=0, sticky=tk.W)

        # 工程外作業時のみ表示する確認報告エリア
        self._frm_extra_confirm = ttk.Frame(self)
        self._frm_extra_confirm.columnconfigure(0, weight=1)
        self._txt_confirm_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            self._frm_extra_confirm,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CONFIRM_HEADING
            ),
            height=4,
        )
        self._txt_confirm_report.grid(row=0, column=0, sticky=tk.EW, pady=(0, 2))
        self._chk_confirm_done = ttk.Checkbutton(
            self._frm_extra_confirm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_CONFIRM_DONE
            ),
            variable=self._var_work_confirm_done,
        )
        self._chk_confirm_done.grid(row=1, column=0, sticky=tk.W, pady=(0, 4))

        # 作業開始報告
        self._txt_start_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            self,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_HEADING
            ),
            height=4,
        )
        self._txt_start_report.grid(row=7, column=0, columnspan=2, sticky=tk.EW, pady=(0, 2))
        self._chk_start_done = ttk.Checkbutton(
            self,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_START_DONE
            ),
            variable=self._var_work_start_done,
        )
        self._chk_start_done.grid(row=8, column=0, columnspan=2, sticky=tk.W, pady=(0, 4))

        # 抜去開始報告エリア
        self._frm_removal_container = ttk.Frame(self)
        self._frm_removal_container.columnconfigure(0, weight=1)
        self._frm_removal_container.grid(row=9, column=0, columnspan=2, sticky=tk.EW, pady=(0, 2))
        removal_heading_tpl: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_GRID_TITLE
        )
        removal_done_tpl: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_REMOVAL_DONE
        )
        for need_key, item_label, _, done_key in self._removal_specs:
            frm_area = ttk.Frame(self._frm_removal_container)
            frm_area.columnconfigure(0, weight=1)
            field = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
                frm_area,
                label_text=removal_heading_tpl.format(item_label=item_label),
                height=3,
            )
            field.grid(row=0, column=0, sticky=tk.EW, pady=(0, 2))
            done_var = tk.BooleanVar(value=False)
            self._removal_done_vars[done_key] = done_var
            chk_done = ttk.Checkbutton(
                frm_area,
                text=removal_done_tpl.format(item_label=item_label),
                variable=done_var,
            )
            chk_done.grid(row=1, column=0, sticky=tk.W, pady=(0, 4))
            self._removal_done_checks[done_key] = chk_done
            self._removal_fields[need_key] = (frm_area, field)

        # 交換パーツ2階層リスト
        self._frm_replace_area = ttk.Frame(self)
        self._frm_replace_area.columnconfigure(0, weight=1)
        frm_replace_bar: ttk.Frame = ttk.Frame(self._frm_replace_area)
        frm_replace_bar.columnconfigure(0, weight=1)
        frm_replace_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 2))
        ttk.Label(
            frm_replace_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REPLACE_GRID_TITLE
            ),
        ).grid(row=0, column=0, sticky=tk.W)
        self._btn_add_spare = ttk.Button(frm_replace_bar, text="＋予備品")
        self._btn_add_spare.grid(row=0, column=1)
        self._frm_replace_spares = ttk.Frame(self._frm_replace_area)
        self._frm_replace_spares.columnconfigure(0, weight=1)
        self._frm_replace_spares.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))

        # 作業完了報告
        self._txt_end_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            self,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_HEADING
            ),
            height=6,
        )
        self._txt_end_report.grid(row=11, column=0, columnspan=2, sticky=tk.EW, pady=(0, 2))
        self._chk_end_done = ttk.Checkbutton(
            self,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_END_DONE
            ),
            variable=self._var_work_end_done,
        )
        self._chk_end_done.grid(row=12, column=0, columnspan=2, sticky=tk.W)

    def _bind_events(self) -> None:
        """
        Summary:
            ブロック内各コントロールの変更・連動イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._btn_up.configure(command=functools.partial(self._on_move_up, self))
        self._btn_down.configure(command=functools.partial(self._on_move_down, self))
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
        self._cmb_work_type.bind("<<ComboboxSelected>>", self._on_work_type_select, add="+")
        self._chk_final_step.configure(command=self._on_final_step_toggle)
        self._ent_work_content.bind("<FocusOut>", self._on_basic_input_change, add="+")
        self._ent_work_content.bind("<Return>", self._on_basic_input_change, add="+")
        self._chk_has_branch.configure(command=self._on_branch_toggle)
        self._txt_branch.text_widget.bind("<FocusOut>", self._on_basic_input_change, add="+")

        for need_key, chk_need in self._removal_need_checks.items():
            chk_need.configure(command=functools.partial(self._on_removal_need_toggle, need_key))
        for chk_done in self._removal_done_checks.values():
            chk_done.configure(command=self._on_plain_change)
        for _, field in self._removal_fields.values():
            field.bind_text_change(self._on_plain_change)

        self._chk_need_parts.configure(command=self._on_need_parts_toggle)
        self._btn_add_spare.configure(command=self._on_add_spare_click)

        self._txt_confirm_report.bind_text_change(self._on_plain_change)
        self._chk_confirm_done.configure(command=self._on_plain_change)
        self._txt_start_report.bind_text_change(self._on_plain_change)
        self._chk_start_done.configure(command=self._on_start_done_toggle)
        self._txt_end_report.bind_text_change(self._on_plain_change)
        self._chk_end_done.configure(command=self._on_end_done_toggle)
    #endregion

    #region Public Methods
    def set_index(self, index: int) -> None:
        """
        Summary:
            作業工程ブロック見出しの連番を更新します。
        Args:
            index: int - 0始まり連番。
        Returns:
            None - 戻り値なし。
        """
        prefix: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_BLOCK_TITLE_PREFIX
        )
        self._lbl_title.configure(text=f"{prefix}{index + 1}")

    def is_basic_input_empty(self) -> bool:
        """
        Summary:
            作業内容および枝番有無が未入力初期状態であるかを判定します。
        Args:
            なし
        Returns:
            bool - 未入力初期状態の場合は True。
        """
        return (
            self._ent_work_content.get().strip() == ""
            and not bool(self._var_has_branch.get())
        )

    def refresh_initial_reports(self) -> None:
        """
        Summary:
            未編集の報告文（開始・完了・工程外確認）を現在入力から自動生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._refresh_auto_reports(
            update_confirm=self._is_extra_work(),
            update_start=True,
            update_end=True,
        )

    def sync_branch_state(self) -> None:
        """
        Summary:
            作業枝番有無チェックに応じて枝番詳細テキスト欄の活性状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_enabled: bool = bool(self._var_has_branch.get())
        text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=not is_enabled)
        self._txt_branch.text_widget.configure(
            state="normal" if is_enabled else "disabled",
            background=text_bg,
            foreground=text_fg,
        )

    def refresh_rm_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            全交換パーツ予備品ブロックの背番号候補リストを更新します。
        Args:
            candidates: list[str] - 新しい背番号候補リスト。
        Returns:
            None - 戻り値なし。
        """
        for spare_block in self._spare_blocks:
            spare_block.set_rm_candidates(candidates)

    def clear_values(self) -> None:
        """
        Summary:
            最後の1件削除時に工程ブロックの全入力値を初期状態へクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._set_data({})

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            工程ブロック内の全入力値を v1 互換フラット辞書で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 作業工程ブロック状態辞書。
        """
        data: dict[str, Any] = {
            "work_type": self._cmb_work_type.get().strip(),
            "is_final_step": bool(self._var_is_final_step.get()),
            "work_content_input": self._ent_work_content.get().strip(),
            "has_branch_no": bool(self._var_has_branch.get()),
            "branch_numbers_text": str(self._txt_branch.get("1.0", "end-1c")),
            "need_parts": bool(self._var_need_parts.get()),
            "work_confirm_report_text": self._txt_confirm_report.get_text(),
            "is_work_confirm_done": bool(self._var_work_confirm_done.get()),
            "work_start_report_text": self._txt_start_report.get_text(),
            "is_work_start_done": bool(self._var_work_start_done.get()),
            "replace_parts": [block.get_data() for block in self._spare_blocks],
            "work_end_report_text": self._txt_end_report.get_text(),
            "is_work_end_done": bool(self._var_work_end_done.get()),
        }
        for need_key, _, report_key, done_key in self._removal_specs:
            data[need_key] = bool(self._removal_need_vars[need_key].get())
            data[report_key] = self._removal_fields[need_key][1].get_text()
            data[done_key] = bool(self._removal_done_vars[done_key].get())
        return data
    #endregion

    #region Private Methods
    def _set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データから工程ブロックの全ウィジェット・表示状態・保護キャッシュを復元します。
        Args:
            data: dict[str, Any] - 復元データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self._is_restoring = True
        try:
            work_type: str = str(data.get("work_type", self._work_type_normal))
            if work_type not in (self._work_type_normal, self._work_type_extra):
                work_type = self._work_type_normal
            self._cmb_work_type.set(work_type)
            self._var_is_final_step.set(bool(data.get("is_final_step", False)))
            self._ent_work_content.delete(0, tk.END)
            self._ent_work_content.insert(0, str(data.get("work_content_input", "")))
            self._var_has_branch.set(bool(data.get("has_branch_no", False)))

            self._txt_branch.text_widget.configure(state="normal")
            self._txt_branch.delete("1.0", tk.END)
            branch_text: str = str(data.get("branch_numbers_text", ""))
            if branch_text:
                self._txt_branch.insert("1.0", branch_text)

            default_removal_tpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_DEFAULT_TEXT
            )
            for need_key, item_label, report_key, done_key in self._removal_specs:
                self._removal_need_vars[need_key].set(bool(data.get(need_key, False)))
                report_val: str = (
                    str(data[report_key])
                    if report_key in data
                    else default_removal_tpl.format(item_label=item_label)
                )
                self._removal_fields[need_key][1].set_text(report_val)
                self._removal_done_vars[done_key].set(bool(data.get(done_key, False)))

            self._var_need_parts.set(bool(data.get("need_parts", False)))
            for spare_block in self._spare_blocks:
                spare_block.destroy()
            self._spare_blocks.clear()
            raw_replace: Any = data.get("replace_parts", [])
            if isinstance(raw_replace, list):
                for item in raw_replace:
                    if isinstance(item, dict):
                        self._append_spare_block(item)
            if bool(self._var_need_parts.get()) and not self._spare_blocks:
                self._append_spare_block({})
            self._relayout_spare_blocks()

            self._txt_confirm_report.set_text(str(data.get("work_confirm_report_text", "")))
            self._var_work_confirm_done.set(bool(data.get("is_work_confirm_done", False)))
            self._txt_start_report.set_text(str(data.get("work_start_report_text", "")))
            self._var_work_start_done.set(bool(data.get("is_work_start_done", False)))
            self._txt_end_report.set_text(str(data.get("work_end_report_text", "")))
            self._var_work_end_done.set(bool(data.get("is_work_end_done", False)))

            self._sync_conditional_areas()
            self.sync_branch_state()
            self._sync_last_auto_reports_from_state()
        finally:
            self._is_restoring = False

    def _is_extra_work(self) -> bool:
        """
        Summary:
            現在の作業種別が工程外作業かを判定します。
        Args:
            なし
        Returns:
            bool - 工程外作業の場合は True。
        """
        return self._cmb_work_type.get() == self._work_type_extra

    def _sync_conditional_areas(self) -> None:
        """
        Summary:
            工程外確認・抜去開始報告3種・交換パーツエリアの表示状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_extra_work():
            self._frm_extra_confirm.grid(row=6, column=0, columnspan=2, sticky=tk.EW)
        else:
            self._frm_extra_confirm.grid_forget()

        row_idx: int = 0
        for need_key, _, _, _ in self._removal_specs:
            frm_area, _ = self._removal_fields[need_key]
            if bool(self._removal_need_vars[need_key].get()):
                frm_area.grid(row=row_idx, column=0, sticky=tk.EW)
                row_idx += 1
            else:
                frm_area.grid_forget()

        if bool(self._var_need_parts.get()):
            self._frm_replace_area.grid(row=10, column=0, columnspan=2, sticky=tk.EW)
        else:
            self._frm_replace_area.grid_forget()

    def _append_spare_block(self, item: dict[str, Any]) -> None:
        """
        Summary:
            交換パーツの予備品ブロックを1件追加します。
        Args:
            item: dict[str, Any] - 予備品データ辞書。
        Returns:
            None - 戻り値なし。
        """
        spare_block = _FwsReplaceSpareBlock(
            self._frm_replace_spares,
            data=item,
            rm_candidates=self._rm_candidates_provider(),
            on_change=self._on_replace_parts_change,
            on_delete=self._on_delete_spare_block,
        )
        self._spare_blocks.append(spare_block)

    def _relayout_spare_blocks(self) -> None:
        """
        Summary:
            交換パーツ予備品ブロックの配置を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, block in enumerate(self._spare_blocks):
            block.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 3))

    def _build_work_report_text(self, header: str, first_suffix: str, branch_header: str) -> str:
        """
        Summary:
            作業内容と枝番情報から基本報告文を生成します。
        Args:
            header: str - 1行目の見出し文字列。
            first_suffix: str - 作業内容末尾の連結文言。
            branch_header: str - 枝番あり時の案内文言。
        Returns:
            str - 生成された報告文文字列。
        """
        work_content: str = self._ent_work_content.get().strip()
        lines: list[str] = [header, f"{work_content}{first_suffix}"]
        if bool(self._var_has_branch.get()):
            lines.append(branch_header)
            branch_text: str = str(self._txt_branch.get("1.0", "end-1c"))
            if branch_text:
                lines.append(branch_text)
        return "\n".join(lines)

    def _get_work_end_header(self) -> str:
        """
        Summary:
            最終工程チェック状態に応じた完了報告見出しを返却します。
        Args:
            なし
        Returns:
            str - 完了報告見出し文字列。
        """
        base_header: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_REPORT_HEADER
        )
        if bool(self._var_is_final_step.get()):
            return (
                base_header
                + fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_END_FINAL_HEADER_SUFFIX
                )
            )
        return base_header

    def _build_work_end_report_text(self) -> str:
        """
        Summary:
            作業完了報告文を交換パーツ明細（T0015_034）込みで生成します。
        Args:
            なし
        Returns:
            str - 整形済み作業完了報告文。
        """
        base_text: str = self._build_work_report_text(
            header=self._get_work_end_header(),
            first_suffix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_SUFFIX
            ),
            branch_header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_BRANCH_HEADER
            ),
        )
        if not bool(self._var_need_parts.get()):
            return base_text

        part_template: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_PART_TEMPLATE
        )
        part_sections: list[str] = []
        for spare_block in self._spare_blocks:
            item: dict[str, Any] = spare_block.get_data()
            for removed in item["removed_parts"]:
                part_sections.append(
                    part_template.format(
                        spare_rm=item["spare_rm_number"],
                        spare_model=item["spare_model_name"],
                        spare_serial=item["spare_serial_number"],
                        removed_model=removed["removed_model_name"],
                        removed_serial=removed["removed_serial_number"],
                        assumed_rm=removed["assumed_rm_number"],
                    )
                )
        if not part_sections:
            return base_text
        intro: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_PARTS_INTRO
        )
        return "\n\n".join([base_text, intro, *part_sections])

    def _get_expected_confirm_report_text(self) -> str:
        """
        Summary:
            現在入力に対する想定作業内容確認報告文を返却します。
        Args:
            なし
        Returns:
            str - 想定確認報告文。
        """
        if not self._is_extra_work() or self.is_basic_input_empty():
            return ""
        return self._build_work_report_text(
            header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CONFIRM_REPORT_HEADER
            ),
            first_suffix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_SUFFIX
            ),
            branch_header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_BRANCH_HEADER
            ),
        )

    def _get_expected_start_report_text(self) -> str:
        """
        Summary:
            現在入力に対する想定作業開始報告文を返却します。
        Args:
            なし
        Returns:
            str - 想定開始報告文。
        """
        if self.is_basic_input_empty():
            return ""
        return self._build_work_report_text(
            header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_REPORT_HEADER
            ),
            first_suffix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_SUFFIX
            ),
            branch_header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_BRANCH_HEADER
            ),
        )

    def _get_expected_end_report_text(self) -> str:
        """
        Summary:
            現在入力に対する想定作業完了報告文を返却します。
        Args:
            なし
        Returns:
            str - 想定完了報告文。
        """
        if self.is_basic_input_empty() and not bool(self._var_need_parts.get()):
            return ""
        return self._build_work_end_report_text()

    def _sync_last_auto_reports_from_state(self) -> None:
        """
        Summary:
            復元直後の報告文と想定自動生成値を照合し、手動編集保護キャッシュを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for field, expected, attr_name in (
            (self._txt_confirm_report, self._get_expected_confirm_report_text(), "_last_auto_confirm_report"),
            (self._txt_start_report, self._get_expected_start_report_text(), "_last_auto_start_report"),
            (self._txt_end_report, self._get_expected_end_report_text(), "_last_auto_end_report"),
        ):
            saved: str = field.get_text()
            setattr(self, attr_name, saved if (saved == "" or saved == expected) else None)

    def _apply_auto_report(
        self,
        field: fws_view_component_chat_template_checklist_section.FwsCopyableTextField,
        generated_text: str,
        last_auto_attr: str,
    ) -> None:
        """
        Summary:
            空欄または前回自動生成値と一致する場合のみ報告文を自動更新します（手動編集保護）。
        Args:
            field: FwsCopyableTextField - 更新対象テキスト欄。
            generated_text: str - 新規生成文字列。
            last_auto_attr: str - 前回自動生成値を保持する属性名。
        Returns:
            None - 戻り値なし。
        """
        current_text: str = field.get_text()
        last_auto: str | None = getattr(self, last_auto_attr)
        if current_text == "" or current_text == last_auto:
            if current_text != generated_text:
                field.set_text(generated_text)
            setattr(self, last_auto_attr, generated_text)

    def _refresh_auto_reports(
        self,
        update_confirm: bool,
        update_start: bool,
        update_end: bool,
    ) -> None:
        """
        Summary:
            指定された報告文の保護付き自動更新を実行します。
        Args:
            update_confirm: bool - 確認報告を更新判定するか。
            update_start: bool - 開始報告を更新判定するか。
            update_end: bool - 完了報告を更新判定するか。
        Returns:
            None - 戻り値なし。
        """
        if update_confirm:
            self._apply_auto_report(
                self._txt_confirm_report,
                self._get_expected_confirm_report_text(),
                "_last_auto_confirm_report",
            )
        if update_start:
            self._apply_auto_report(
                self._txt_start_report,
                self._get_expected_start_report_text(),
                "_last_auto_start_report",
            )
        if update_end:
            self._apply_auto_report(
                self._txt_end_report,
                self._get_expected_end_report_text(),
                "_last_auto_end_report",
            )

    def _apply_final_step_to_first_line(self, current_text: str) -> None:
        """
        Summary:
            手動編集済み完了報告文の2行目以降を保護しつつ1行目見出し末尾のみ同期します。
        Args:
            current_text: str - 現在の作業完了報告文全文。
        Returns:
            None - 戻り値なし。
        """
        base_header: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_REPORT_HEADER
        )
        final_suffix: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_FINAL_HEADER_SUFFIX
        )
        lines: list[str] = current_text.split("\n")
        first_line: str = lines[0]
        if bool(self._var_is_final_step.get()):
            if final_suffix not in first_line:
                if base_header in first_line:
                    first_line = first_line.replace(base_header, f"{base_header}{final_suffix}", 1)
                else:
                    first_line = f"{first_line}{final_suffix}"
        else:
            first_line = first_line.replace(final_suffix, "")
        if first_line != lines[0]:
            lines[0] = first_line
            self._txt_end_report.set_text("\n".join(lines))

    def _on_work_type_select(self, _event: Any = None) -> None:
        """
        Summary:
            作業種別切替時に確認エリア表示と報告文更新を実行します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._sync_conditional_areas()
        self._refresh_auto_reports(
            update_confirm=self._is_extra_work(),
            update_start=True,
            update_end=True,
        )
        self._on_change()

    def _on_final_step_toggle(self) -> None:
        """
        Summary:
            現地最終工程チェック切替時に完了報告見出しを連動更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        current_text: str = self._txt_end_report.get_text()
        if current_text == "" or current_text == self._last_auto_end_report:
            self._refresh_auto_reports(update_confirm=False, update_start=False, update_end=True)
        else:
            self._apply_final_step_to_first_line(current_text)
        self._on_change()

    def _on_branch_toggle(self) -> None:
        """
        Summary:
            作業枝番有無チェック切替時に枝番欄活性制御と報告文更新を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.sync_branch_state()
        self._refresh_auto_reports(
            update_confirm=self._is_extra_work(),
            update_start=True,
            update_end=True,
        )
        self._on_change()

    def _on_basic_input_change(self, _event: Any = None) -> None:
        """
        Summary:
            作業内容・枝番詳細確定時に報告文3種の保護付き自動更新を実行します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_auto_reports(
            update_confirm=self._is_extra_work(),
            update_start=True,
            update_end=True,
        )
        self._on_change()

    def _on_removal_need_toggle(self, _need_key: str) -> None:
        """
        Summary:
            抜去要否チェック切替時に表示エリアを同期して通知します。
        Args:
            _need_key: str - 変更された抜去キー（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._sync_conditional_areas()
        fws_gui_util_style.apply_widget_theme(self._frm_removal_container)
        self._on_change()

    def _on_need_parts_toggle(self) -> None:
        """
        Summary:
            パーツ交換要否チェック切替時に表示切替・初期1行補完・完了報告文更新を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sync_conditional_areas()
        if bool(self._var_need_parts.get()) and not self._spare_blocks:
            self._append_spare_block({})
            self._relayout_spare_blocks()
        self._refresh_auto_reports(update_confirm=False, update_start=False, update_end=True)
        self._on_change()

    def _on_add_spare_click(self) -> None:
        """
        Summary:
            交換パーツの予備品ブロックを1件追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_spare_block({})
        self._relayout_spare_blocks()
        self._on_replace_parts_change()

    def _on_delete_spare_block(self, target_block: "_FwsReplaceSpareBlock") -> None:
        """
        Summary:
            指定の予備品ブロックを削除します。
        Args:
            target_block: _FwsReplaceSpareBlock - 削除対象ブロック。
        Returns:
            None - 戻り値なし。
        """
        self._spare_blocks.remove(target_block)
        target_block.destroy()
        self._relayout_spare_blocks()
        self._on_replace_parts_change()

    def _on_replace_parts_change(self) -> None:
        """
        Summary:
            交換パーツ編集時に完了報告文を保護付き自動更新して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_restoring:
            return
        self._refresh_auto_reports(update_confirm=False, update_start=False, update_end=True)
        self._on_change()

    def _on_start_done_toggle(self) -> None:
        """
        Summary:
            開始報告完了チェック変更時に状態通知と T0015_022 メモ追記を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
        if bool(self._var_work_start_done.get()) and not self._is_restoring:
            self._on_append_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_START_DONE_MEMO
                ).format(work_content_input=self._ent_work_content.get().strip())
            )

    def _on_end_done_toggle(self) -> None:
        """
        Summary:
            完了報告完了チェック変更時に状態通知と T0015_025 メモ追記を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
        if bool(self._var_work_end_done.get()) and not self._is_restoring:
            self._on_append_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_END_DONE_MEMO
                ).format(work_content_input=self._ent_work_content.get().strip())
            )

    def _on_plain_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に上位へ状態変更を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion


class _FwsReplaceSpareBlock(ttk.Frame):
    """
    Summary:
        交換パーツ2階層リストの親（予備品）ブロッククラス。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        rm_candidates: list[str],
        on_change: Callable[[], None],
        on_delete: Callable[["_FwsReplaceSpareBlock"], None],
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            予備品ブロックを初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            data: dict[str, Any] - 予備品・抜去品初期データ辞書。
            rm_candidates: list[str] - 背番号候補リスト。
            on_change: Callable[[], None] - 変更通知コールバック。
            on_delete: Callable - 削除コールバック。
            style: str - フレームスタイル名。
            padding: Any - 内側余白。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_delete: Callable[["_FwsReplaceSpareBlock"], None] = on_delete
        """Callable - 削除コールバック"""
        self._removed_rows: list[_FwsReplaceRemovedRow] = []
        """list[_FwsReplaceRemovedRow] - 配下の抜去品行リスト"""
        self._cmb_rm: ttk.Combobox
        """ttk.Combobox - 予備品背番号コンボ"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 予備品型番入力欄"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - 予備品シリアル入力欄"""
        self._btn_delete: ttk.Button
        """ttk.Button - 予備品削除ボタン"""
        self._btn_add_removed: ttk.Button
        """ttk.Button - 抜去品追加ボタン"""
        self._frm_removed: ttk.Frame
        """ttk.Frame - 抜去品行配置コンテナ"""

        self.columnconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)
        self.columnconfigure(5, weight=1)

        ttk.Label(self, text="背番号").grid(row=0, column=0, padx=(0, 3))
        self._cmb_rm = ttk.Combobox(self, values=rm_candidates, width=1)
        self._cmb_rm.set(str(data.get("spare_rm_number", "")))
        self._cmb_rm.grid(row=0, column=1, sticky=tk.EW, padx=(0, 4))
        ttk.Label(self, text="型番").grid(row=0, column=2, padx=(0, 3))
        self._ent_model = ttk.Entry(self, width=1)
        self._ent_model.insert(0, str(data.get("spare_model_name", "")))
        self._ent_model.grid(row=0, column=3, sticky=tk.EW, padx=(0, 4))
        ttk.Label(self, text="S/N").grid(row=0, column=4, padx=(0, 3))
        self._ent_serial = ttk.Entry(self, width=1)
        self._ent_serial.insert(0, str(data.get("spare_serial_number", "")))
        self._ent_serial.grid(row=0, column=5, sticky=tk.EW, padx=(0, 4))
        self._btn_delete = ttk.Button(self, text="削除", width=5)
        self._btn_delete.grid(row=0, column=6)

        frm_rem_bar: ttk.Frame = ttk.Frame(self)
        frm_rem_bar.columnconfigure(0, weight=1)
        frm_rem_bar.grid(row=1, column=0, columnspan=7, sticky=tk.EW, pady=(3, 1))
        ttk.Label(
            frm_rem_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REPLACE_REMOVED_HEADING
            ),
        ).grid(row=0, column=0, sticky=tk.W)
        self._btn_add_removed = ttk.Button(frm_rem_bar, text="＋抜去品")
        self._btn_add_removed.grid(row=0, column=1)

        self._frm_removed = ttk.Frame(self)
        self._frm_removed.columnconfigure(0, weight=1)
        self._frm_removed.grid(row=2, column=0, columnspan=7, sticky=tk.EW, padx=(12, 0))

        self._cmb_rm.bind("<<ComboboxSelected>>", self._on_field_change, add="+")
        self._cmb_rm.bind("<FocusOut>", self._on_field_change, add="+")
        self._ent_model.bind("<FocusOut>", self._on_field_change, add="+")
        self._ent_serial.bind("<FocusOut>", self._on_field_change, add="+")
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
        self._btn_add_removed.configure(command=self._on_add_removed_click)

        raw_removed: Any = data.get("removed_parts", [])
        if isinstance(raw_removed, list):
            for rem in raw_removed:
                if isinstance(rem, dict):
                    self._append_removed_row(rem)
        self._relayout_removed_rows()
    #endregion

    #region Public Methods
    def set_rm_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            背番号コンボボックスの候補一覧を更新します。
        Args:
            candidates: list[str] - 新しい候補リスト。
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm["values"] = candidates

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            予備品および配下抜去品データを辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 予備品・抜去品データ辞書。
        """
        return {
            "spare_rm_number": self._cmb_rm.get().strip(),
            "spare_model_name": self._ent_model.get().strip(),
            "spare_serial_number": self._ent_serial.get().strip(),
            "removed_parts": [row.get_data() for row in self._removed_rows],
        }
    #endregion

    #region Private Methods
    def _append_removed_row(self, rem_data: dict[str, Any]) -> None:
        """
        Summary:
            抜去品行を1件追加します。
        Args:
            rem_data: dict[str, Any] - 抜去品初期データ辞書。
        Returns:
            None - 戻り値なし。
        """
        row = _FwsReplaceRemovedRow(
            self._frm_removed,
            data=rem_data,
            on_change=self._on_change,
            on_delete=self._on_delete_removed_row,
        )
        self._removed_rows.append(row)

    def _relayout_removed_rows(self) -> None:
        """
        Summary:
            抜去品行の配置を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, row in enumerate(self._removed_rows):
            row.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 1))

    def _on_add_removed_click(self) -> None:
        """
        Summary:
            抜去品行を1件追加して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_removed_row({})
        self._relayout_removed_rows()
        self._on_change()

    def _on_delete_removed_row(self, row: "_FwsReplaceRemovedRow") -> None:
        """
        Summary:
            指定の抜去品行を削除して通知します。
        Args:
            row: _FwsReplaceRemovedRow - 削除対象行。
        Returns:
            None - 戻り値なし。
        """
        self._removed_rows.remove(row)
        row.destroy()
        self._relayout_removed_rows()
        self._on_change()

    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に上位へ通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion


class _FwsReplaceRemovedRow(ttk.Frame):
    """
    Summary:
        交換パーツ2階層リストの子（抜去品）1行クラス。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        on_change: Callable[[], None],
        on_delete: Callable[["_FwsReplaceRemovedRow"], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            抜去品行を初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            data: dict[str, Any] - 抜去品初期データ辞書。
            on_change: Callable[[], None] - 変更通知コールバック。
            on_delete: Callable - 削除コールバック。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_delete: Callable[["_FwsReplaceRemovedRow"], None] = on_delete
        """Callable - 削除コールバック"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 抜去品型番入力欄"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - 抜去品シリアル入力欄"""
        self._ent_assumed_rm: ttk.Entry
        """ttk.Entry - 想定背番号入力欄"""
        self._btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""

        self.columnconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)
        self.columnconfigure(5, weight=1)
        ttk.Label(self, text="型番").grid(row=0, column=0, padx=(0, 2))
        self._ent_model = ttk.Entry(self, width=1)
        self._ent_model.grid(row=0, column=1, sticky=tk.EW, padx=(0, 3))
        ttk.Label(self, text="S/N").grid(row=0, column=2, padx=(0, 2))
        self._ent_serial = ttk.Entry(self, width=1)
        self._ent_serial.grid(row=0, column=3, sticky=tk.EW, padx=(0, 3))
        ttk.Label(self, text="想定背番号").grid(row=0, column=4, padx=(0, 2))
        self._ent_assumed_rm = ttk.Entry(self, width=1)
        self._ent_assumed_rm.grid(row=0, column=5, sticky=tk.EW, padx=(0, 3))
        self._btn_delete = ttk.Button(self, text="削除", width=5)
        self._btn_delete.grid(row=0, column=6)

        for ent, key in (
            (self._ent_model, "removed_model_name"),
            (self._ent_serial, "removed_serial_number"),
            (self._ent_assumed_rm, "assumed_rm_number"),
        ):
            ent.insert(0, str(data.get(key, "")))
            ent.bind("<FocusOut>", self._on_field_change, add="+")
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, str]:
        """
        Summary:
            抜去品行の現在入力値を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - removed_model_name/removed_serial_number/assumed_rm_number 辞書。
        """
        return {
            "removed_model_name": self._ent_model.get().strip(),
            "removed_serial_number": self._ent_serial.get().strip(),
            "assumed_rm_number": self._ent_assumed_rm.get().strip(),
        }
    #endregion

    #region Private Methods
    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に親へ通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion
#endregion
