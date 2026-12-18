"""
Summary:
    SQLite Viewer テーブル作成ダイアログ用ロジックモジュール。
Description:
    新規テーブル作成ダイアログにおけるカラム入力データの検証、カラム定義SQLの構築、
    および CREATE TABLE 文全体の組み立てロジックを提供します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
from typing import Any

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsLogicSqliteViewerCreateTable:
    """
    Summary:
        テーブル作成ダイアログ用ロジッククラス。
    Description:
        画面からの入力値検証および CREATE TABLE SQL文の生成処理を担当します。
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
    def validate_and_build_sql(
        self,
        table_name: str,
        alias: str,
        columns_data: list[dict[str, Any]],
    ) -> tuple[bool, str, str]:
        """
        Summary:
            テーブル作成入力値を検証し、有効であれば CREATE TABLE 文を構築します。
        Description:
            テーブル名必須、1つ以上のカラム定義存在、各カラム名必須および重複チェックを行い、
            問題なければ NOT NULL・DEFAULT・PRIMARY KEY を含めた CREATE TABLE 文を生成して返却します。
        Args:
            table_name: str - 入力されたテーブル名。
            alias: str - 対象のデータベースエイリアス。
            columns_data: list[dict[str, Any]] - 各カラム行の入力データ辞書リスト。
        Returns:
            tuple[bool, str, str] - (検証成功フラグ, 生成されたSQL文字列, エラー時警告メッセージ)。
        """
        norm_table_name: str = table_name.strip()
        if not norm_table_name:
            return (
                False,
                "",
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                    [fws_const_sqlite_viewer.MSG_PARAM_TABLE_NAME],
                ),
            )

        if not columns_data:
            return (
                False,
                "",
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                    [fws_const_sqlite_viewer.MSG_PARAM_AT_LEAST_ONE_COLUMN],
                ),
            )

        columns_def: list[str] = []
        col_names_set: set[str] = set()
        pk_columns: list[str] = []

        for row_data in columns_data:
            col_name: str = str(row_data.get("name", "")).strip()
            if not col_name:
                return (
                    False,
                    "",
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                        [fws_const_sqlite_viewer.MSG_PARAM_COLUMN_NAME],
                    ),
                )

            # SQLiteのカラム名大文字小文字非区別仕様に合わせて小文字化して重複判定する
            if col_name.lower() in col_names_set:
                return (
                    False,
                    "",
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_WARN_DUPLICATE_COLUMN,
                        [col_name],
                    ),
                )
            col_names_set.add(col_name.lower())

            col_type: str = str(row_data.get("type", "")).strip()
            is_pk: bool = bool(row_data.get("pk", False))
            if is_pk:
                pk_columns.append(f'"{col_name}"')

            is_notnull: bool = bool(row_data.get("notnull", False))
            col_default: str = str(row_data.get("default", "")).strip()

            col_sql: str = f'"{col_name}" {col_type}' if col_type else f'"{col_name}"'
            if is_notnull:
                col_sql += " NOT NULL"
            if col_default:
                col_sql += f" DEFAULT {self._format_default_value(col_default)}"

            columns_def.append(col_sql)

        # 複合主キーにも対応するため、列定義内ではなくテーブル制約として末尾にPRIMARY KEY句を付与する
        if pk_columns:
            columns_def.append(f"PRIMARY KEY ({', '.join(pk_columns)})")

        return (True, self._build_create_table_sql(norm_table_name, alias, columns_def), "")
    #endregion

    #region Private Methods
    def _build_create_table_sql(self, table_name: str, alias: str, columns_def: list[str]) -> str:
        """
        Summary:
            CREATE TABLE文を構築します。
        Description:
            テーブル名、対象DBエイリアス、およびカラム・制約定義リストから CREATE TABLE 文を生成します。
        Args:
            table_name: str - 作成するテーブル名。
            alias: str - 対象のデータベースエイリアス。
            columns_def: list[str] - 各カラム定義および主キー制約のSQL文字列リスト。
        Returns:
            str - 構築された CREATE TABLE SQL文字列。
        """
        columns_sql: str = ",\n    ".join(columns_def)
        if alias == "main":
            return f'CREATE TABLE "{table_name}" (\n    {columns_sql}\n);'
        return f'CREATE TABLE "{alias}"."{table_name}" (\n    {columns_sql}\n);'

    def _format_default_value(self, raw_default: str) -> str:
        """
        Summary:
            DEFAULT句の指定値をSQL構文向けに整形します。
        Description:
            SQL予約語・数値・既クォート文字列はそのまま返し、通常文字列はシングルクォーテーションで囲みます。
        Args:
            raw_default: str - 前後空白除去済みのデフォルト値文字列。
        Returns:
            str - SQLのDEFAULT句に埋め込む値文字列。
        """
        # SQL標準の定数・予約語、数値（負数・小数含む）、および既クォート式はそのまま出力する
        if raw_default.upper() in ("NULL", "CURRENT_TIMESTAMP", "CURRENT_DATE", "CURRENT_TIME"):
            return raw_default
        if raw_default.replace(".", "", 1).isdigit() or (
            raw_default.startswith("-") and raw_default[1:].replace(".", "", 1).isdigit()
        ):
            return raw_default
        if raw_default.startswith("'") and raw_default.endswith("'"):
            return raw_default
        # 通常文字列は内部のシングルクォートを二重化エスケープしてリテラル化する
        escaped: str = raw_default.replace("'", "''")
        return f"'{escaped}'"
    #endregion
#endregion
