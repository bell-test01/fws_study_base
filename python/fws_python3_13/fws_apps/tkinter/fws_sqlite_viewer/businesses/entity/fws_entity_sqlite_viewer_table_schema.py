"""
Summary:
    テーブルスキーマのEntityモジュール。
Description:
    Business層からLogic層へ渡されるテーブルカラムのスキーマ情報データ構造を定義します。
Attachment:
    なし
"""
#region imports
from dataclasses import dataclass
from typing import Any
#endregion

#region classes
@dataclass
class FwsEntitySqliteViewerTableSchema:
    """
    Summary:
        テーブルの各カラムスキーマ情報を保持するEntityクラス。
    Description:
        PRAGMA table_info で取得したカラム定義情報を保持します。
    """

    cid: int = 0
    """int - カラムID"""
    name: str = ""
    """str - カラム名"""
    type_name: str = ""
    """str - データ型"""
    notnull: int = 0
    """int - NOT NULL制約（1: あり, 0: なし）"""
    dflt_value: Any = None
    """Any - デフォルト値"""
    pk: int = 0
    """int - プライマリキー順（1以上: PK, 0: 非PK）"""
#endregion
