"""
Summary:
    オンサイト手配実施（T0012）タスクカード本体モジュール。
Description:
    T0012「オンサイト手配実施」タスクカード用のUI定義（オンサイト手配確認・メール送信・電話連絡セクション＋次のアクション指示入力セクション）を構築します。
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
class FwsViewTimelineCardChatTemplateOnsiteArrange(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        オンサイト手配実施（T0012）タスクカード本体クラス。
    Description:
        オンサイト手配確認・メール送信・電話連絡（UI_ONSITE_ARRANGE、N担当者/オンサイト担当者/会話中メモ展開付き）と
        次のアクション指示入力（UI_NEXT_ACTION_INPUT）セクションを構築・状態管理します。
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
            オンサイト手配実施カードのUIを構築・配置します。
        Description:
            onsite_arrange セクション（スキップ見出し・手順書リンク・メール送信・電話連絡入力・完了チェック）
            および共用の next_action セクション（UI_NEXT_ACTION_INPUT）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_key: str = "onsite_arrange"
        self._create_section(sec_key, entry_labels=["N担当者", "オンサイト担当者"])
        self._add_header_skip(sec_key, "is_skip", "オンサイト手配確認実施", level=0)
        self._add_hyperlink(
            sec_key,
            "手順書:",
            fws_const_chat_template.KEY_MANUAL_ONSITE_ARRANGE,
        )
        self._add_label(sec_key, "・メール送信実施")
        self._add_checkbox(
            sec_key,
            "is_checked_mail",
            "メール送信完了",
            memo_template="[時刻] メール送信実施完了",
            indent=1,
        )
        self._add_label(sec_key, "・電話連絡実施")
        self._add_entry(sec_key, "noc_person", label="N担当者")
        self._add_entry(sec_key, "onsite_person", label="オンサイト担当者")
        self._add_label(sec_key, "会話中メモ", indent=1)
        self._add_text(sec_key, "call_memo", default_value="", height=3)
        self._add_checkbox(
            sec_key,
            "is_checked_onsite_arrange",
            "オンサイト手配を完了",
            memo_template=(
                "[時刻] N/{noc_person} ⇒ オンサイト/{onsite_person} オンサイト手配実施\n"
                "・会話内容\n"
                "--------------------------------------\n"
                "{call_memo}\n"
                "--------------------------------------"
            ),
            indent=1,
        )
        self._finalize_section(sec_key)

        self._build_next_action_section(is_input_mode=True)
    #endregion
#endregion
