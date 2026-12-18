"""
Summary:
    チケット交換予定パーツ情報エンティティモジュール。
Description:
    データベースの ticket_planned_parts テーブルおよび配下の ticket_r_spares テーブルの
    集約構造に対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    Implemented
"""
#region imports
from dataclasses import dataclass, field

from fws_apps.tkinter.fws_chat_template.businesses.entity import fws_entity_chat_template_ticket_r_spare
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketPlannedPart:
    """
    Summary:
        チケット交換予定パーツ情報エンティティクラス。
    Description:
        データベースの ticket_planned_parts テーブルの1レコード構造および配下の指定予備品リストを保持します。
    """

    ticket_number: str = ""
    """str - チケット管理番号"""
    prefecture: str = ""
    """str - 都道府県"""
    building_name: str = ""
    """str - 物件名"""
    revision: int = 1
    """int - リビジョン番号（世代管理）"""
    device_item_number: int = 0
    """int - 親機器明細のリストインデックス（0始まり）"""
    item_number: int = 0
    """int - リストインデックス（0始まり）"""
    part_name: str = ""
    """str - 交換パーツ名"""
    serial_number: str = ""
    """str - シリアル番号"""
    manual_file_name: str = ""
    """str - 手順書ファイル名"""
    r_spares: list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] = field(
        default_factory=list
    )
    """list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] - 指定予備品エンティティリスト"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
