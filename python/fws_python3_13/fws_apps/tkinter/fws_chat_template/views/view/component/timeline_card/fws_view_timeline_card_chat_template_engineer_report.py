"""
Summary:
    保守員報告（T0007）タスクカードモジュール。
Description:
    作業ビルDC判定チェックおよび報告内容テキスト欄を備え、
    左ペイン保守員情報から報告文を初期生成・DC切替時に強制上書き再生成します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Iterable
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
class FwsViewTimelineCardChatTemplateEngineerReport(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        保守員報告（T0007）タスクカード本体クラス。
    Description:
        単一セクション（engineer_report）に「作業ビルはDC？」チェックと報告文コピー付きテキスト欄を配置します。
        未保存初回のみ左ペイン保守員情報から生成し、DCチェック変更時は報告文を強制上書き再生成します。
    Example:
        card = FwsViewTimelineCardChatTemplateEngineerReport(parent, state_data={}, card_context=context)
        # -> <FwsViewTimelineCardChatTemplateEngineerReport object>
    """

    CONTINUATION_INDENT: str = "\u3000\u3000 "
    """str - 氏名・電話の2件目以降に付与する字下げ文字列"""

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
            保守員報告カードを初期化してUI構築と状態復元を実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            state_data: dict[str, Any] - 復元対象のカード状態辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateEngineerReport(parent, state_data={}, card_context=context)
            # -> <FwsViewTimelineCardChatTemplateEngineerReport object>
        """
        super().__init__(parent, state_data=state_data, card_context=card_context, **kwargs)
        self._var_is_dc_building: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 作業ビルはDC？チェック状態変数"""
        self._sec_engineer_report: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 保守員報告セクション"""
        self._chk_dc_building: ttk.Checkbutton
        """ttk.Checkbutton - 作業ビルはDC？チェックボタン"""
        self._txt_report_text: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 報告内容テキスト欄"""

        self._create_widgets()
        self._bind_events()
        self._restore_state()

    def _create_widgets(self) -> None:
        """
        Summary:
            保守員報告セクションおよびDC判定チェック・報告内容欄を生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sec_engineer_report = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_DONE_LABEL
            ),
            skip_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_C0000_SKIP_CHECK_LABEL
            ),
            on_skip_change=self._on_skip_change,
            on_done_change=self._on_done_change,
        )
        self._sec_engineer_report.grid(row=0, column=0, sticky=tk.EW)

        frm_content: ttk.Frame = self._sec_engineer_report.frm_content
        self._chk_dc_building = ttk.Checkbutton(
            frm_content,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_CHK_DC_BUILDING
            ),
            variable=self._var_is_dc_building,
        )
        self._chk_dc_building.grid(row=0, column=0, sticky=tk.W, pady=(0, 4))

        self._txt_report_text = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            frm_content,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_FIELD_REPORT
            ),
            height=8,
        )
        self._txt_report_text.grid(row=1, column=0, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            DC判定チェックおよび報告内容テキストの変更イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._chk_dc_building.configure(command=self._on_dc_toggle)
        self._txt_report_text.bind_text_change(self._on_report_change)
    #endregion

    #region Public Methods
    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            保守員報告セクションの現在状態を v1 互換辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 保守員報告カードの状態辞書。
        Example:
            state = card.get_state_data()
            # -> {'engineer_report': {...}}
        """
        return {
            "engineer_report": {
                "is_skipped": self._sec_engineer_report.is_skipped(),
                "is_checked": self._sec_engineer_report.is_done(),
                "is_dc_building": bool(self._var_is_dc_building.get()),
                "report_text": self._txt_report_text.get_text(),
            }
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            保守員報告セクション全体のロック状態を切り替えます。
        Args:
            is_disabled: bool - ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            card.set_disabled(True)
            # -> None
        """
        self._sec_engineer_report.set_section_disabled(is_disabled)
    #endregion

    #region Private Methods
    def _restore_state(self) -> None:
        """
        Summary:
            保存済み状態データまたは左ペイン保守員情報からの初期文面を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_restoring = True
        try:
            raw: Any = self._state_data.get("engineer_report", {})
            section_data: dict[str, Any] = raw if isinstance(raw, dict) else {}
            is_dc_building: bool = bool(section_data.get("is_dc_building", False))
            self._var_is_dc_building.set(is_dc_building)
            # 未保存の初回構築時のみ左ペインから初期生成し、保存済み（手動編集含む）は保護する
            report_text: str = (
                str(section_data["report_text"])
                if "report_text" in section_data
                else self._build_report_text(is_dc_building)
            )
            self._txt_report_text.set_text(report_text)
            self._sec_engineer_report.set_skipped(bool(section_data.get("is_skipped", False)))
            self._sec_engineer_report.set_done(bool(section_data.get("is_checked", False)))
        finally:
            self._is_restoring = False

    def _build_report_text(self, is_dc_building: bool) -> str:
        """
        Summary:
            左ペイン保守員情報とDC判定に応じた報告内容テキストを生成します。
        Description:
            非DC時は未入力項目も空文字のまま展開して左ペイン側の入力漏れを可視化します。
        Args:
            is_dc_building: bool - 作業ビルがDCの場合は True。
        Returns:
            str - 生成された保守員報告テキスト。
        """
        engineer_data: dict[str, Any] = dict(
            self._card_context.providers.onsite_engineer_provider()
        )
        lines: list[str] = [
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_HEADER
            ),
        ]
        if is_dc_building:
            lines.append(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0007_REPORT_DC_NOTICE
                )
            )
        else:
            aff_tmpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_AFFILIATION_LINE
            )
            mem_tmpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_MEMBER_LINE
            )
            phone_tmpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_PHONE_LINE
            )
            for affiliation in engineer_data.get("affiliations", []):
                lines.append(
                    aff_tmpl.format(affiliation_name=affiliation.get("affiliation_name", ""))
                )
                self._append_continued_lines(lines, mem_tmpl, affiliation.get("members", []))
            self._append_continued_lines(
                lines,
                phone_tmpl,
                (
                    {"phone_number": phone_number}
                    for phone_number in engineer_data.get("phone_numbers", [])
                ),
            )

        arrival_tmpl: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0007_REPORT_ARRIVAL_LINE
        )
        lines.append(
            arrival_tmpl.format(
                scheduled_arrival_at=engineer_data.get("scheduled_arrival_at", "")
            )
        )
        return "\n".join(lines)

    def _append_continued_lines(
        self,
        lines: list[str],
        line_template: str,
        params_list: Iterable[dict[str, Any]],
    ) -> None:
        """
        Summary:
            先頭行のみ項目ラベルを付け、2件目以降は全角字下げして報告行へ追加します。
        Args:
            lines: list[str] - 追加先の報告行リスト。
            line_template: str - "ラベル:{プレースホルダー}" 形式のテンプレート。
            params_list: Iterable[dict[str, Any]] - 展開する値辞書列。
        Returns:
            None - 戻り値なし。
        """
        body_template: str = line_template.partition(":")[2]
        for idx, params in enumerate(params_list):
            tmpl: str = line_template if idx == 0 else f"{self.CONTINUATION_INDENT}{body_template}"
            lines.append(tmpl.format(**params))

    def _on_dc_toggle(self) -> None:
        """
        Summary:
            作業ビルはDC？チェック切替時に報告文を強制上書き再生成して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # DC切替時は報告フォーマット自体が変わるため手動編集保護せず強制再生成する
        is_dc_building: bool = bool(self._var_is_dc_building.get())
        self._txt_report_text.set_text(self._build_report_text(is_dc_building))
        self._notify_state_change()

    def _on_report_change(self) -> None:
        """
        Summary:
            報告内容テキストのフォーカス離脱時に状態変更を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_skip_change(self, _skipped: bool) -> None:
        """
        Summary:
            スキップ状態変更時にカード状態変更を通知します。
        Args:
            _skipped: bool - スキップ状態（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_done_change(self, done: bool) -> None:
        """
        Summary:
            完了チェック変更時に状態通知と完了メモ追記を実行します。
        Args:
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
        if not done or self._is_restoring:
            return
        self._append_done_memo(
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_DONE_MEMO
            ).format(report_text=self._txt_report_text.get_text())
        )
    #endregion
#endregion
