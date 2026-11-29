"""
Summary:
    手順書確認（T0007）タスクカード本体モジュール。
Description:
    T0007「手順書確認」タスクカード用のUI定義（手順書確認セクション＋次のアクション指示セクション）を構築します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import tkinter as tk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
)
#endregion


#region classes
class FwsViewTimelineCardChatTemplateManualCheck(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        手順書確認（T0007）タスクカード本体クラス。
    Description:
        手順書確認（UI_MANUAL_CHECK）および次のアクション指示（UI_NEXT_ACTION）セクションを構築・状態管理します。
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
            手順書確認カードのUIを構築・配置します。
        Description:
            manual_check セクション（見出しスキップ・複数行テキスト・完了チェック）および
            共用の next_action セクション（UI_NEXT_ACTION）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_key: str = "manual_check"
        self._create_section(sec_key)
        self._add_header_skip(sec_key, "is_skip", "手順書確認")
        self._add_text(
            sec_key,
            "note_text",
            default_value="本件利用の手順書は以下で相違ないでしょうか。\n・",
            height=3,
        )
        self._add_checkbox(
            sec_key,
            "is_checked",
            "手順書確認実施した。",
            memo_template="[時刻] NOC ⇒ A\n・手順書確認実施",
        )
        self._finalize_section(sec_key)

        self._build_next_action_section(is_input_mode=False)
    #endregion
#endregion
