"""
Summary:
    チケットR指定予備品情報エンティティモジュール。
Description:
    データベースの ticket_r_spares テーブル（親テーブル）および ticket_r_spare_compats テーブル（互換品）の
    集約構造に対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from dataclasses import dataclass, field
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketRSpare:
    """
    Summary:
        チケットR指定予備品情報エンティティクラス。
    Description:
        データベースの ticket_r_spares テーブルおよび配下の互換品リスト構造（親背番号単位）を保持します。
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
    rm_number: str = ""
    """str - 背番号"""
    compats: list[str] = field(default_factory=list)
    """list[str] - 互換背番号のリスト"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
