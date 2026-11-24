"""
Summary:
    チケット基本情報（ヘッダ・詳細・左ペイン集約）エンティティモジュール。
Description:
    データベースの tickets テーブル、ticket_descriptions テーブル、および左ペイン全子テーブルの
    集約データ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from dataclasses import dataclass, field

from fws_apps.tkinter.fws_chat_template.businesses.entity import (
    fws_entity_chat_template_ticket_device,
    fws_entity_chat_template_ticket_onsite_engineer,
    fws_entity_chat_template_ticket_onsite_spare,
    fws_entity_chat_template_ticket_planned_part,
    fws_entity_chat_template_ticket_r_spare,
)
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicket:
    """
    Summary:
        チケット基本情報（ヘッダ・詳細・左ペイン集約）エンティティクラス。
    Description:
        tickets テーブルおよび ticket_descriptions、左ペイン関連子エンティティ群の集約構造を保持します。
    """

    ticket_number: str = ""
    """str - チケット管理番号（複合主キー）"""
    prefecture: str = ""
    """str - 都道府県（複合主キー）"""
    building_name: str = ""
    """str - 物件名（複合主キー）"""
    revision: int = 1
    """int - 世代管理リビジョン番号"""
    description: str = ""
    """str - チケット詳細テキスト本文"""
    devices: list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] = field(
        default_factory=list
    )
    """list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] - 機器明細エンティティリスト"""
    planned_parts: list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] = field(
        default_factory=list
    )
    """list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] - 交換予定パーツエンティティリスト"""
    r_spares: list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] = field(
        default_factory=list
    )
    """list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] - R指定予備品エンティティリスト"""
    onsite_spares: list[fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare] = field(
        default_factory=list
    )
    """list[fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare] - オンサイト報告予備品エンティティリスト"""
    onsite_engineer: fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer = field(
        default_factory=fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer
    )
    """fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer - オンサイト報告保守員情報エンティティ"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
