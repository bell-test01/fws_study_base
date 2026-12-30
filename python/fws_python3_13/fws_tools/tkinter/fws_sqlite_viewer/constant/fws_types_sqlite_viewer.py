"""
Summary:
    SQLite Viewer アプリケーション共通の TypedDict 型定義モジュール。
Description:
    DAO層・Business層・Event層・View層の間で受け渡す辞書構造の型定義を
    typing.TypedDict として一元管理します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from typing import Any, TypedDict
#endregion


#region classes
class TableSchemaRow(TypedDict):
    """
    Summary:
        PRAGMA table_info の1カラム分スキーマ情報を表す型定義。
    Description:
        テーブル作成・レコード挿入・スキーマ一覧表示で共通利用します。
    Example:
        schema_row: TableSchemaRow = {
            "cid": 0,
            "name": "id",
            "type_name": "INTEGER",
            "notnull": 1,
            "dflt_value": None,
            "pk": 1,
        }
    """

    cid: int
    """int - カラムインデックス（0始まり）"""
    name: str
    """str - カラム名"""
    type_name: str
    """str - データ型名"""
    notnull: int
    """int - NOT NULL制約フラグ（0/1）"""
    dflt_value: Any
    """Any - デフォルト値（未設定時は None）"""
    pk: int
    """int - 主キー順序（0は非主キー）"""


class QueryExecutionResult(TypedDict):
    """
    Summary:
        SQLクエリ実行結果全体を表す型定義。
    Description:
        複数クエリ実行における最後のSELECT結果セット、影響行数、実行時間、
        全クエリ実行履歴、およびエラー情報を保持します。
    Example:
        result: QueryExecutionResult = {
            "columns": ["id"],
            "rows": [(1,)],
            "rowcount": 1,
            "error_message": None,
            "execution_time_ms": 1.2,
            "execution_history": [("SELECT id FROM users", 1)],
            "executed_select_sql": "SELECT id FROM users",
            "is_success": True,
        }
    """

    columns: list[str]
    """list[str] - 最終SELECT結果のカラム名リスト"""
    rows: list[tuple[Any, ...]]
    """list[tuple[Any, ...]] - 最終SELECT結果の行タプルリスト"""
    rowcount: int
    """int - 取得件数または最終更新件数"""
    error_message: str | None
    """str | None - エラー発生時のメッセージ（成功時は None）"""
    execution_time_ms: float
    """float - クエリ全体の実行時間（ミリ秒）"""
    execution_history: list[tuple[str, int]]
    """list[tuple[str, int]] - (実行SQL文, 件数) の履歴リスト"""
    executed_select_sql: str
    """str - 結果セットを表示した最終SELECT文"""
    is_success: bool
    """bool - 実行成功フラグ"""


class AttachedDbEntry(TypedDict):
    """
    Summary:
        セッション保存・復元用のアタッチ済みDBエントリを表す型定義。
    Description:
        アタッチ時のエイリアス名とDBファイルパス文字列を保持します。
    Example:
        entry: AttachedDbEntry = {"alias": "sub_db", "path": "C:/db/sub.db"}
    """

    alias: str
    """str - データベースエイリアス名"""
    path: str
    """str - データベースファイルパス文字列"""


class CreateTableColumnInput(TypedDict):
    """
    Summary:
        テーブル作成画面から渡される1カラム分の入力値を表す型定義。
    Description:
        CREATE TABLE SQLのバリデーションおよび組み立てに利用します。
    Example:
        col: CreateTableColumnInput = {
            "name": "id",
            "type": "INTEGER",
            "pk": True,
            "notnull": True,
            "default": "",
        }
    """

    name: str
    """str - カラム名"""
    type: str
    """str - データ型文字列"""
    pk: bool
    """bool - 主キー指定フラグ"""
    notnull: bool
    """bool - NOT NULL指定フラグ"""
    default: str
    """str - デフォルト値文字列"""


class TablesAndViewsEntry(TypedDict):
    """
    Summary:
        1データベース配下のテーブルおよびビュー名一覧を表す型定義。
    Description:
        sqlite_master から抽出したテーブル名リストとビュー名リストを保持します。
    Example:
        entry: TablesAndViewsEntry = {"Tables": ["users"], "Views": ["v_users"]}
    """

    Tables: list[str]
    """list[str] - テーブル名リスト"""
    Views: list[str]
    """list[str] - ビュー名リスト"""
#endregion
