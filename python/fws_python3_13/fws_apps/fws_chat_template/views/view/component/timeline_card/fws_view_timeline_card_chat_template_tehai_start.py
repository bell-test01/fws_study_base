"""
Summary:
    手配受領（T0006）タスクカード本体モジュール。
Description:
    T0006「手配受領」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateTehaiStart）および
    各セクションクラス（手配開始報告・次のアクション指示）を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.43.0.0
"""
#region imports
from __future__ import annotations

from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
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
        FwsViewTimelineCardChatTemplateBase を継承し、手配開始報告（tehai_start）および
        次のアクション指示（next_action）の2セクションを構築・集約管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        state_data: dict[str, Any],
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底クラスを初期化し、各セクションインスタンス参照属性を宣言します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            state_data: dict[str, Any] - カード全体の状態データ辞書。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, state_data=state_data, item_context=item_context, **kwargs)
        self.sec_tehai_start: FwsTimelineTehaiStartReportSection
        """FwsTimelineTehaiStartReportSection - 手配開始報告セクション"""
        self.sec_next_action: FwsTimelineTehaiStartNextActionSection
        """FwsTimelineTehaiStartNextActionSection - 次のアクション指示セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            手配受領カードのUIを構築・配置します。
        Description:
            手配開始報告セクション（tehai_start）および次のアクション指示セクション（next_action）を
            この順で構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.sec_tehai_start = FwsTimelineTehaiStartReportSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "tehai_start"),
        )
        self._add_section(self.sec_tehai_start)

        self.sec_next_action = FwsTimelineTehaiStartNextActionSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "next_action"),
        )
        self._add_section(self.sec_next_action)
    #endregion


class FwsTimelineTehaiStartReportSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        手配受領（T0006）手配開始報告セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、「・手配開始報告実施」見出しラベル、
        読み取り専用定型文言エントリー、および下端の手配開始報告実施チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            手配開始報告セクションの共通定義で基底クラスを初期化し、固有ウィジェット参照属性を宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="tehai_start",
            title="手配開始報告",
            done_part_key="is_checked",
            done_label="手配開始報告実施した。",
            done_memo_template="[時刻] NOC ⇒ R\n・手配開始報告実施",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.lbl_report_execute: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 手配開始報告実施見出しラベル"""
        self.part_entry_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry - 手配開始定型文エントリーパーツ"""
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            手配開始報告セクションの中段コンテンツ領域を構築・配置します。
        Description:
            「・手配開始報告実施」ラベルおよび読み取り専用エントリー（「手配開始いたします」）を
            生成・配置し、非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.lbl_report_execute = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・手配開始報告実施",
        )
        self.lbl_report_execute.build_ui()
        self.lbl_report_execute.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_report_execute)

        self.part_entry_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry(
            frm_content,
            on_change=self._notify_change,
            is_readonly=True,
        )
        self.part_entry_text.build_ui()
        self.part_entry_text.set_data("手配開始いたします")
        self.part_entry_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("entry_text", self.part_entry_text)
    #endregion


class FwsTimelineTehaiStartNextActionSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        手配受領（T0006）次のアクション指示セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、次のアクション指示入力用複数行テキストパーツ、
        および下端の故障票転記完了チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            次のアクション指示セクションの共通定義で基底クラスを初期化し、固有ウィジェット参照属性を宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="next_action",
            title="次のアクション指示",
            done_part_key="is_checked",
            done_label="故障票に次のアクションを転記した。",
            done_memo_template="{note_text}",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.part_note_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 次のアクション指示入力テキストパーツ"""
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            次のアクション指示セクションの中段コンテンツ領域を構築・配置します。
        Description:
            初期テンプレート（「■次のアクション\n・」）を設定した複数行テキストパーツを生成・配置し、
            非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.part_note_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=3,
        )
        self.part_note_text.build_ui()
        self.part_note_text.set_data("■次のアクション\n・")
        self.part_note_text.pack(fill=tk.X, expand=True, pady=(0, 4))
        self._register_content_part("note_text", self.part_note_text)
    #endregion
#endregion
