"""
Summary:
    システム故障票起票（T0010）タスクカード本体モジュール。
Description:
    T0010「システム故障票起票」タスクカード用のUI定義（システム故障票確認・起票セクション＋次のアクション指示入力セクション）を構築します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import tkinter as tk
from typing import Any

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
)
#endregion


#region classes
class FwsViewTimelineCardChatTemplateSysFaultCreate(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        システム故障票起票（T0010）タスクカード本体クラス。
    Description:
        システム故障票の確認・起票（UI_SYS_FAULT_CREATE）および次のアクション指示入力（UI_NEXT_ACTION_INPUT）セクションを構築・状態管理します。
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
            基底クラスを初期化し、状態データ辞書および項目コンテキストを保持します。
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
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            システム故障票起票カードのUIを構築・配置します。
        Description:
            sys_fault_create セクション（親スキップ・手順書リンク・入れ子スキップ・起票完了チェック）
            および共用の next_action セクション（UI_NEXT_ACTION_INPUT）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_key: str = "sys_fault_create"
        self._create_section(sec_key)
        self._add_header_skip(sec_key, "is_skip", "システム故障票の確認実施", level=0)
        self._add_hyperlink(
            sec_key,
            "手順書:",
            fws_const_chat_template.KEY_MANUAL_SYS_FAULT,
        )
        self._add_header_skip(sec_key, "is_skip_fault_create", "故障票起票", level=1)
        self._add_checkbox(
            sec_key,
            "is_checked_fault_create",
            "起票完了",
            memo_template="[時刻] システム故障票起票完了",
        )
        self._finalize_section(sec_key)

        self._build_next_action_section(is_input_mode=True)
    #endregion
#endregion
