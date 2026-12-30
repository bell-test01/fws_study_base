"""
Summary:
    手配受領（T0006）タスクカードモジュール。
Description:
    手配開始報告（tehai_start）・手順書確認（manual_check）・次のアクション指示（next_action）の
    3つのチェックリスト定型セクションを構築し、v1 互換の state_data と完了メモ追記を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_checklist_section,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
)
#endregion

#region classes
class FwsViewTimelineCardChatTemplateTehaiStart(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        手配受領（T0006）タスクカード本体クラス。
    Description:
        3つの FwsViewComponentChatTemplateChecklistSection を縦配置し、
        未保存初回構築時のみ手順書ファイル名一覧から手順書確認文を生成します。
    Example:
        card = FwsViewTimelineCardChatTemplateTehaiStart(parent, state_data={}, card_context=context)
        # -> <FwsViewTimelineCardChatTemplateTehaiStart object>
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
            手配受領カードを初期化し、3セクションと初期状態を構築します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            state_data: dict[str, Any] - 復元対象のカード状態辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateTehaiStart(parent, state_data={}, card_context=context)
            # -> <FwsViewTimelineCardChatTemplateTehaiStart object>
        """
        super().__init__(parent, state_data=state_data, card_context=card_context, **kwargs)
        self._sec_tehai_start: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 手配開始報告セクション"""
        self._sec_manual_check: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 手順書確認セクション"""
        self._sec_next_action: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 次のアクション指示セクション"""
        self._ent_report_text: ttk.Entry
        """ttk.Entry - 手配開始報告文入力欄"""
        self._txt_manual_check: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 手順書確認文入力欄"""
        self._txt_next_action: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 次のアクション指示入力欄"""

        self._create_widgets()
        self._bind_events()
        self._restore_state()

    def _create_widgets(self) -> None:
        """
        Summary:
            手配開始報告・手順書確認・次のアクション指示の3セクションを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        skip_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_C0000_SKIP_CHECK_LABEL
        )

        # 1. 手配開始報告セクション
        self._sec_tehai_start = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_REPORT_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_REPORT_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=functools.partial(self._on_skip_change, "tehai_start"),
            on_done_change=functools.partial(self._on_done_change, "tehai_start"),
        )
        self._sec_tehai_start.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        frm_report_row: ttk.Frame = self._sec_tehai_start.frm_content
        frm_report_row.columnconfigure(1, weight=1)
        lbl_report: ttk.Label = ttk.Label(
            frm_report_row,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_REPORT_ITEM_NAME
            ),
        )
        lbl_report.grid(row=0, column=0, sticky=tk.W, padx=(0, 8))
        self._ent_report_text = ttk.Entry(frm_report_row, width=1)
        self._ent_report_text.grid(row=0, column=1, sticky=tk.EW)

        # 2. 手順書確認セクション
        self._sec_manual_check = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=functools.partial(self._on_skip_change, "manual_check"),
            on_done_change=functools.partial(self._on_done_change, "manual_check"),
        )
        self._sec_manual_check.grid(row=1, column=0, sticky=tk.EW, pady=(0, 6))

        self._txt_manual_check = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            self._sec_manual_check.frm_content,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_ITEM_NAME
            ),
            height=4,
        )
        self._txt_manual_check.grid(row=0, column=0, sticky=tk.EW)

        # 3. 次のアクション指示セクション
        self._sec_next_action = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=functools.partial(self._on_skip_change, "next_action"),
            on_done_change=functools.partial(self._on_done_change, "next_action"),
        )
        self._sec_next_action.grid(row=2, column=0, sticky=tk.EW)

        self._txt_next_action = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            self._sec_next_action.frm_content,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_ITEM_NAME
            ),
            height=3,
        )
        self._txt_next_action.grid(row=0, column=0, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            入力欄の変更確定イベントを状態更新通知へ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_report_text.bind("<FocusOut>", self._on_input_change, add="+")
        self._ent_report_text.bind("<Return>", self._on_input_change, add="+")
        self._txt_manual_check.bind_text_change(self._on_input_change)
        self._txt_next_action.bind_text_change(self._on_input_change)
    #endregion

    #region Public Methods
    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            3セクションの現在入力値を v1 互換辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 手配受領カードの状態辞書。
        Example:
            state = card.get_state_data()
            # -> {'tehai_start': {...}, 'manual_check': {...}, 'next_action': {...}}
        """
        return {
            "tehai_start": {
                "is_skipped": self._sec_tehai_start.is_skipped(),
                "is_checked": self._sec_tehai_start.is_done(),
                "report_text": self._ent_report_text.get().strip(),
            },
            "manual_check": {
                "is_skipped": self._sec_manual_check.is_skipped(),
                "is_checked": self._sec_manual_check.is_done(),
                "manual_check_text": self._txt_manual_check.get_text(),
            },
            "next_action": {
                "is_skipped": self._sec_next_action.is_skipped(),
                "is_checked": self._sec_next_action.is_done(),
                "note_text": self._txt_next_action.get_text(),
            },
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            3セクション全体のロック状態を一括設定します。
        Args:
            is_disabled: bool - ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            card.set_disabled(True)
            # -> None
        """
        self._sec_tehai_start.set_section_disabled(is_disabled)
        self._sec_manual_check.set_section_disabled(is_disabled)
        self._sec_next_action.set_section_disabled(is_disabled)
    #endregion

    #region Private Methods
    def _restore_state(self) -> None:
        """
        Summary:
            保存済み状態データまたは初期定型文を各セクションへ復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_restoring = True
        try:
            tehai_raw: Any = self._state_data.get("tehai_start", {})
            tehai: dict[str, Any] = tehai_raw if isinstance(tehai_raw, dict) else {}
            report_text: str = (
                str(tehai["report_text"])
                if "report_text" in tehai
                else fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0006_REPORT_CONTENT_TEXT
                )
            )
            self._ent_report_text.delete(0, tk.END)
            self._ent_report_text.insert(0, report_text)
            self._sec_tehai_start.set_skipped(bool(tehai.get("is_skipped", False)))
            self._sec_tehai_start.set_done(bool(tehai.get("is_checked", False)))

            manual_raw: Any = self._state_data.get("manual_check", {})
            manual: dict[str, Any] = manual_raw if isinstance(manual_raw, dict) else {}
            # 未保存の初期構築時のみ左ペイン手順書ファイル名一覧から展開し、手動クリア済みは保護する
            manual_text: str = (
                str(manual["manual_check_text"])
                if "manual_check_text" in manual
                else self._build_manual_check_text()
            )
            self._txt_manual_check.set_text(manual_text)
            self._sec_manual_check.set_skipped(bool(manual.get("is_skipped", False)))
            self._sec_manual_check.set_done(bool(manual.get("is_checked", False)))

            next_raw: Any = self._state_data.get("next_action", {})
            next_data: dict[str, Any] = next_raw if isinstance(next_raw, dict) else {}
            note_text: str = (
                str(next_data["note_text"])
                if "note_text" in next_data
                else fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_DEFAULT_NOTE
                )
            )
            self._txt_next_action.set_text(note_text)
            self._sec_next_action.set_skipped(bool(next_data.get("is_skipped", False)))
            self._sec_next_action.set_done(bool(next_data.get("is_checked", False)))
        finally:
            self._is_restoring = False

    def _build_manual_check_text(self) -> str:
        """
        Summary:
            左ペイン機器一覧の交換予定パーツから手順書確認文を生成します。
        Description:
            manual_file_name の非空値を出現順で重複排除し、1件以上ある場合のみテンプレート展開します。
        Args:
            なし
        Returns:
            str - 生成された手順書確認文（0件時は空文字）。
        """
        manual_names: list[str] = list(
            dict.fromkeys(
                manual_name
                for device in self._card_context.providers.device_provider()
                for part in device.get("planned_parts", [])
                if (manual_name := part.get("manual_file_name", "").strip())
            )
        )
        if not manual_names:
            return ""
        return fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_TEMPLATE
        ).format(manual_files="\n".join(manual_names))

    def _on_input_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時にカード全体の状態変更を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_skip_change(self, _section_key: str, _skipped: bool) -> None:
        """
        Summary:
            スキップ状態切替時にカード全体の状態変更を通知します。
        Args:
            _section_key: str - セクション識別キー（未使用）。
            _skipped: bool - スキップ状態（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_done_change(self, section_key: str, done: bool) -> None:
        """
        Summary:
            完了チェック変更時に状態通知と完了メモ追記を実行します。
        Args:
            section_key: str - セクション識別キー。
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
        if not done or self._is_restoring:
            return
        if section_key == "tehai_start":
            self._append_done_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0006_REPORT_DONE_MEMO
                )
            )
        elif section_key == "manual_check":
            self._append_done_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_DONE_MEMO
                ).format(manual_check_text=self._txt_manual_check.get_text())
            )
        elif section_key == "next_action":
            self._append_done_memo(self._txt_next_action.get_text())
    #endregion
#endregion
