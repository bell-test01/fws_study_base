"""
Summary:
    Apps故障票起票（T0009）タスクカード本体モジュール。
Description:
    T0009「Apps故障票起票」タスクカード用のUI定義（Apps故障票確認・起票・作業フォルダ更新・手順書確認更新セクション＋次のアクション指示入力セクション）を構築します。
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
class FwsViewTimelineCardChatTemplateAppsFaultCreate(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        Apps故障票起票（T0009）タスクカード本体クラス。
    Description:
        Apps故障票の確認・起票（UI_APPS_FAULT_CREATE、入れ子スキップおよび手順書ハイパーリンク含む）と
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
            Apps故障票起票カードのUIを構築・配置します。
        Description:
            apps_fault_create セクション（親スキップ・手順書リンク・入れ子スキップ3群・手順書確認テキスト展開付きメモ転記）
            および共用の next_action セクション（UI_NEXT_ACTION_INPUT）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_key: str = "apps_fault_create"
        self._create_section(sec_key)
        self._add_header_skip(sec_key, "is_skip", "故障票の確認実施", level=0)
        self._add_hyperlink(
            sec_key,
            "手順書:",
            fws_const_chat_template.KEY_MANUAL_APPS_FAULT,
        )
        self._add_header_skip(sec_key, "is_skip_fault_create", "故障票起票", level=1)
        self._add_checkbox(
            sec_key,
            "is_checked_fault_create",
            "起票完了",
            memo_template="[時刻] Apps故障票起票完了",
        )
        self._add_header_skip(sec_key, "is_skip_work_folder", "作業フォルダ項目更新", level=1)
        self._add_checkbox(
            sec_key,
            "is_checked_folder_file",
            "作業フォルダにファイルが格納されている事を確認した",
        )
        self._add_checkbox(
            sec_key,
            "is_checked_folder_status",
            "項目[作業フォルダ格納]を[格納済]に変更した",
        )
        self._add_header_skip(sec_key, "is_skip_manual_check", "手順書確認項目更新", level=1)
        self._add_label(sec_key, "以下の手順書確認を実施する")
        self._add_text(
            sec_key,
            "manual_check_text",
            label="手順書確認文を編集",
            default_value="本件利用の手順書は以下で相違ないでしょうか。\n・",
            height=3,
        )
        self._add_checkbox(
            sec_key,
            "is_checked_manual_check",
            "手順書確認を実施した。",
            memo_template=(
                "[時刻]N ⇒ A\n"
                "手順書確認を実施\n"
                "------------------------------------\n"
                "{manual_check_text}\n"
                "------------------------------------"
            ),
        )
        self._add_checkbox(
            sec_key,
            "is_checked_manual_status",
            "項目[手順書確認]を[確認中]に変更した",
        )
        self._finalize_section(sec_key)

        self._build_next_action_section(is_input_mode=True)
    #endregion
#endregion
