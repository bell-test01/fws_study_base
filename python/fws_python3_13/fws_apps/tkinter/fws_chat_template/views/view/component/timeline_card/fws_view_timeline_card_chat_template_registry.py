"""
Summary:
    時系列タスクカード生成レジストリモジュール。
Description:
    タスクテンプレートID（T0006/T0007/T0014/T0013/T0015）と具象タスクカードクラスの対応辞書、
    および未定義ID時にフォールバック案内カードを返すファクトリ関数を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_engineer_report,
    fws_view_timeline_card_chat_template_onsite_briefing,
    fws_view_timeline_card_chat_template_onsite_prep,
    fws_view_timeline_card_chat_template_onsite_work,
    fws_view_timeline_card_chat_template_tehai_start,
)
#endregion

#region constants
TIMELINE_CARD_REGISTRY: dict[
    str,
    type[fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase],
] = {
    "T0006": fws_view_timeline_card_chat_template_tehai_start.FwsViewTimelineCardChatTemplateTehaiStart,
    "T0007": fws_view_timeline_card_chat_template_engineer_report.FwsViewTimelineCardChatTemplateEngineerReport,
    "T0014": fws_view_timeline_card_chat_template_onsite_briefing.FwsViewTimelineCardChatTemplateOnsiteBriefing,
    "T0013": fws_view_timeline_card_chat_template_onsite_prep.FwsViewTimelineCardChatTemplateOnsitePrep,
    "T0015": fws_view_timeline_card_chat_template_onsite_work.FwsViewTimelineCardChatTemplateOnsiteWork,
}
"""dict[str, type[FwsViewTimelineCardChatTemplateBase]] - タスクテンプレートIDとカードクラスの対応辞書"""
#endregion

#region Public Functions
def create_timeline_card_body(
    parent: tk.Misc,
    task_template_id: str,
    state_data: dict[str, Any],
    card_context: fws_view_timeline_card_chat_template_base.FwsTimelineCardContext,
) -> fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase:
    """
    Summary:
        タスクテンプレートIDに対応するタスクカードインスタンスを生成して返却します。
    Description:
        TIMELINE_CARD_REGISTRY に登録済みのIDは該当具象カードを生成し、
        未登録IDの場合は案内ラベルを表示する FwsViewTimelineCardChatTemplateFallback を返します。
    Args:
        parent: tk.Misc - 配置先の親ウィジェット。
        task_template_id: str - タスクテンプレートID（例: "T0006"）。
        state_data: dict[str, Any] - カード復元用の状態辞書。
        card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
    Returns:
        FwsViewTimelineCardChatTemplateBase - 生成されたタスクカードインスタンス。
    Example:
        card = create_timeline_card_body(parent, "T0006", {}, context)
        # -> <FwsViewTimelineCardChatTemplateTehaiStart object>
    """
    card_cls = TIMELINE_CARD_REGISTRY.get(task_template_id)
    if card_cls is None:
        return fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateFallback(
            parent,
            task_template_id=task_template_id,
            state_data=state_data,
            card_context=card_context,
        )
    return card_cls(parent, state_data=state_data, card_context=card_context)
#endregion
