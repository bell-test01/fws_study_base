"""
Summary:
    チケット指定予備品情報エンティティモジュール。
Description:
    データベースの ticket_r_spares テーブルの1レコードに対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.49.0.0
"""
#region imports
from dataclasses import dataclass
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketRSpare:
    """
    Summary:
        チケット指定予備品情報エンティティクラス。
    Description:
        データベースの ticket_r_spares テーブルの1レコード構造（交換予定パーツ配下の背番号・型番・品名）を保持します。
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
    planned_part_item_number: int = 0
    """int - 親交換予定パーツのリストインデックス（0始まり）"""
    item_number: int = 0
    """int - リストインデックス（0始まり）"""
    rm_number: str = ""
    """str - 背番号"""
    model_name: str = ""
    """str - 型番"""
    item_name: str = ""
    """str - 品名"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
