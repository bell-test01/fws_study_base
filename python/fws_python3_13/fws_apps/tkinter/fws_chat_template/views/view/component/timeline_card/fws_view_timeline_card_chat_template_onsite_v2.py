"""
Summary:
    現地対応_v2（T0013）タスクカード本体モジュール。
Description:
    T0013「現地対応_v2」タスクカード用の本体クラスを定義します。
    段階的開発の初期ステップとして、左ペイン本体は空のままカード外枠のみを表示します。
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
class FwsViewTimelineCardChatTemplateOnsiteV2(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        現地対応_v2（T0013）タスクカード本体クラス。
    Description:
        FwsViewTimelineCardChatTemplateBase を継承した段階開発用のカード本体クラスです。
        事前準備（onsite_prep）セクションの見出しおよびスキップチェックボックスを構築・状態管理します。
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
            現地対応_v2カードのUIを構築・配置します。
        Description:
            事前準備セクション（onsite_prep）に「事前準備」見出しスキップおよび
            「事前LED確認が必要？」チェックボックスを配置し、保存済み状態の復元とスキップ連動を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_prep: str = "onsite_prep"
        self._create_section(sec_prep)
        self._add_header_skip(sec_prep, "is_skip", "事前準備")
        self._add_checkbox(sec_prep, "need_led", "事前LED確認が必要？")
        self._finalize_section(sec_prep)
    #endregion
#endregion
