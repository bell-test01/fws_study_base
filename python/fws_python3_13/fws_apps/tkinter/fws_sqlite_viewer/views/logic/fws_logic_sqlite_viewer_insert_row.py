"""
Summary:
    SQLite Viewer レコード挿入ダイアログ用ロジックモジュール。
Description:
    テーブルスキーマ情報とUI入力値から、INSERT文実行用のカラム・値辞書を構築するロジックを提供します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
from typing import Any
#endregion

#region classes
class FwsLogicSqliteViewerInsertRow:
    """
    Summary:
        レコード挿入ダイアログ用ロジッククラス。
    Description:
        スキーマの主キー・データ型判定に基づき、AUTOINCREMENT対象列の除外を含む
        挿入用データ辞書の構築を行います。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ロジッククラスを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
    #endregion

    #region Public Methods
    def build_insert_row_dict(
        self,
        schema_list: list[dict[str, Any]],
        raw_values_dict: dict[str, str],
    ) -> dict[str, Any]:
        """
        Summary:
            挿入用の行データ辞書を構築します。
        Description:
            スキーマ情報に基づき、PKかつINTEGER型のカラムで値が空文字の場合は
            SQLiteの自動採番を期待して挿入キーから除外し、それ以外のカラムは入力値を格納して返却します。
        Args:
            schema_list: list[dict[str, Any]] - テーブルのスキーマ情報辞書リスト。
            raw_values_dict: dict[str, str] - UI入力欄から取得したカラム名と入力文字列の辞書。
        Returns:
            dict[str, Any] - INSERT実行用のカラム名と値の辞書。
        """
        new_row_dict: dict[str, Any] = {}
        for schema in schema_list:
            col_name: str = str(schema.get("name", ""))
            if col_name not in raw_values_dict:
                continue
            val: str = raw_values_dict[col_name]
            if val == "":
                is_pk: bool = int(schema.get("pk", 0)) > 0
                type_name: str = str(schema.get("type_name", "")).upper()
                # PKかつINT系型で空欄の場合はSQLiteのROWID/AUTOINCREMENT自動採番を発動させるため挿入キーから除外する
                if is_pk and "INT" in type_name:
                    continue
                new_row_dict[col_name] = ""
            else:
                new_row_dict[col_name] = val
        return new_row_dict
    #endregion
#endregion
