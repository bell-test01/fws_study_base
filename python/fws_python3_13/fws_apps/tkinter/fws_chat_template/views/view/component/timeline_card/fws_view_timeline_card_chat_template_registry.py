"""
Summary:
    時系列タスクカード本体ファクトリおよびレジストリモジュール。
Description:
    タスクテンプレートID（T0006〜T0013）に対応する各カード本体クラスを TIMELINE_CARD_REGISTRY へマッピングし、
    create_timeline_card_body() ファクトリ関数を提供します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import tkinter as tk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_apps_fault_create,
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_manual_check,
    fws_view_timeline_card_chat_template_onsite,
    fws_view_timeline_card_chat_template_onsite_arrange,
    fws_view_timeline_card_chat_template_onsite_v2,
    fws_view_timeline_card_chat_template_parts,
    fws_view_timeline_card_chat_template_sys_fault_create,
    fws_view_timeline_card_chat_template_sys_wt_create,
    fws_view_timeline_card_chat_template_tehai_start,
)
#endregion


TIMELINE_CARD_REGISTRY: dict[
    str,
    type[fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase],
] = {
    "T0006": fws_view_timeline_card_chat_template_tehai_start.FwsViewTimelineCardChatTemplateTehaiStart,
    "T0007": fws_view_timeline_card_chat_template_manual_check.FwsViewTimelineCardChatTemplateManualCheck,
    "T0008": fws_view_timeline_card_chat_template_onsite.FwsViewTimelineCardChatTemplateOnsite,
    "T0009": fws_view_timeline_card_chat_template_apps_fault_create.FwsViewTimelineCardChatTemplateAppsFaultCreate,
    "T0010": fws_view_timeline_card_chat_template_sys_fault_create.FwsViewTimelineCardChatTemplateSysFaultCreate,
    "T0011": fws_view_timeline_card_chat_template_sys_wt_create.FwsViewTimelineCardChatTemplateSysWtCreate,
    "T0012": fws_view_timeline_card_chat_template_onsite_arrange.FwsViewTimelineCardChatTemplateOnsiteArrange,
    "T0013": fws_view_timeline_card_chat_template_onsite_v2.FwsViewTimelineCardChatTemplateOnsiteV2,
}
"""dict[str, type[FwsViewTimelineCardChatTemplateBase]] - タスクテンプレートIDとカード本体クラスのマッピング辞書"""


def create_timeline_card_body(
    master: tk.Widget,
    task_template_id: str,
    state_data: dict[str, Any],
    item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
) -> fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase:
    """
    Summary:
        タスクテンプレートIDに対応するカード本体インスタンスを生成します。
    Description:
        TIMELINE_CARD_REGISTRY から task_template_id に対応するクラスを検索してインスタンスを返却します。
        未定義の task_template_id が渡された場合は FwsViewTimelineCardChatTemplateFallback を返却します。
    Args:
        master: tk.Widget - 親ウィジェット。
        task_template_id: str - タスクテンプレートID（例: "T0006"）。
        state_data: dict[str, Any] - カード全体の状態データ辞書。
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
    Returns:
        fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase - 生成されたカード本体インスタンス。
    """
    card_cls: (
        type[fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase] | None
    ) = TIMELINE_CARD_REGISTRY.get(task_template_id)
    if card_cls is not None:
        return card_cls(master, state_data=state_data, item_context=item_context)
    return fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateFallback(
        master,
        state_data=state_data,
        item_context=item_context,
        task_template_id=task_template_id,
    )
