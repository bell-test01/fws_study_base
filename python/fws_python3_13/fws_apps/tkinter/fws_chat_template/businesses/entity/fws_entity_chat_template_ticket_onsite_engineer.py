"""
Summary:
    チケットオンサイト報告保守員情報エンティティモジュール。
Description:
    データベースの ticket_onsite_dates, ticket_onsite_contacts, ticket_onsite_affiliations, および ticket_onsite_affiliation_members テーブルの
    集約構造に対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.57.0.0
"""
#region imports
from dataclasses import dataclass, field
from typing import Any
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketOnsiteEngineer:
    """
    Summary:
        チケットオンサイト報告保守員情報エンティティクラス。
    Description:
        オンサイト報告保守員エリア（日付・連絡先電話番号・所属・所属保守員）の集約構造を保持します。
    """

    ticket_number: str = ""
    """str - チケット管理番号"""
    prefecture: str = ""
    """str - 都道府県"""
    building_name: str = ""
    """str - 物件名"""
    revision: int = 1
    """int - リビジョン番号（世代管理）"""
    scheduled_arrival_at: str = ""
    """str - 到着予定日時"""
    pre_departure_at: str = ""
    """str - 出発前日時"""
    phone_numbers: list[str] = field(default_factory=list)
    """list[str] - 電話番号リスト"""
    affiliations: list[dict[str, Any]] = field(default_factory=list)
    """list[dict[str, Any]] - 所属および所属保守員情報辞書リスト（[{"affiliation_name": str, "members": list[dict[str, str]]}, ...]）"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
