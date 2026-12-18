"""
Summary:
    チケット機器明細情報エンティティモジュール。
Description:
    データベースの ticket_devices テーブルおよび配下の ticket_planned_parts テーブルの
    集約構造に対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    Implemented
"""
#region imports
from dataclasses import dataclass, field

from fws_apps.tkinter.fws_chat_template.businesses.entity import fws_entity_chat_template_ticket_planned_part
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketDevice:
    """
    Summary:
        チケット機器明細情報エンティティクラス。
    Description:
        データベースの ticket_devices テーブルの1レコード構造および配下の交換予定パーツリストを保持します。
    """

    ticket_number: str = ""
    """str - チケット管理番号"""
    prefecture: str = ""
    """str - 都道府県"""
    building_name: str = ""
    """str - 物件名"""
    revision: int = 1
    """int - リビジョン番号（世代管理）"""
    item_number: int = 0
    """int - リストインデックス（0始まり）"""
    rack_name: str = ""
    """str - ラック名"""
    hostname: str = ""
    """str - ホスト名"""
    model_name: str = ""
    """str - 機器機種名"""
    serial_number: str = ""
    """str - シリアル番号"""
    planned_parts: list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] = field(
        default_factory=list
    )
    """list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] - 交換予定パーツエンティティリスト"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
