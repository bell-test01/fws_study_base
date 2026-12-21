"""
Summary:
    R指定予備品マスタエンティティモジュール。
Description:
    データベースの master_r_spares テーブルの1レコードに対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.68.0.0
"""
#region imports
from dataclasses import dataclass
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateRSpareMaster:
    """
    Summary:
        R指定予備品マスタエンティティクラス。
    Description:
        データベースの master_r_spares テーブルの1レコード構造を保持します。
    """

    rm_number: str = ""
    """str - 背番号"""
    model_name: str = ""
    """str - 対象機種名"""
    item_name: str = ""
    """str - 品名"""
    description: str = ""
    """str - 予備品説明"""
    sort_order: int = 0
    """int - 表示順"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
