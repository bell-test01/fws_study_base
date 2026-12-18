"""
Summary:
    SQLite Viewer用データベースアクセス（DAO）モジュール。
Description:
    ユーザーが指定した任意のSQLiteデータベースファイルの接続管理、テーブル一覧・スキーマ・DDL取得、
    およびSQL実行・バルクインサート・レコード更新/挿入・トランザクション制御を行います。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
from pathlib import Path
import sqlite3
from typing import Any

from fws_apps.tkinter.fws_sqlite_viewer.businesses.entity import fws_entity_sqlite_viewer_table_schema
from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsDatabaseAccessSqliteViewerDatabase:
    """
    Summary:
        SQLiteデータベースへの接続・CRUD・スキーマ参照を担うDAOクラス。
    Description:
        ステートフルな sqlite3.Connection を保持し、DB接続/切断、アタッチ/デタッチ、
        スキーマやDDLの参照、SQLの実行とトランザクション管理を担当します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            SQLiteコネクションおよび現在接続中DBパス保持属性を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._connection_obj: sqlite3.Connection | None = None
        """sqlite3.Connection | None - 現在接続中のSQLiteコネクション"""
        self._current_db_path: Path | None = None
        """Path | None - 現在接続しているメインDBのパス"""
    #endregion

    #region Public Methods
    def connect(self, db_path: str) -> None:
        """
        Summary:
            指定されたパスのSQLiteデータベースに接続します。
        Description:
            既存の接続があれば閉じた上で、指定パスへ新規接続します。
        Args:
            db_path: str - データベースファイルのパス文字列。
        Returns:
            None - 戻り値なし。
        """
        self.close()
        try:
            self._connection_obj = sqlite3.connect(db_path)
            self._current_db_path = Path(db_path)
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc

    def close(self) -> None:
        """
        Summary:
            現在のデータベース接続を閉じます。
        Description:
            コネクションをクローズし、保持している接続参照とDBパスを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._connection_obj is not None:
            self._connection_obj.close()
            self._connection_obj = None
        self._current_db_path = None

    def is_connected(self) -> bool:
        """
        Summary:
            データベースに接続されているかを返却します。
        Description:
            内部保持しているコネクションオブジェクトの有無を返却します。
        Args:
            なし
        Returns:
            bool - 接続中の場合は True、未接続の場合は False。
        """
        return self._connection_obj is not None

    def get_current_db_path(self) -> Path | None:
        """
        Summary:
            現在接続中のメインデータベースパスを取得します。
        Description:
            connect により設定されたメインDBの Path オブジェクトを返却します。
        Args:
            なし
        Returns:
            Path | None - 接続中のDBパス（未接続時は None）。
        """
        return self._current_db_path

    def select_database_list(self) -> list[tuple[Any, ...]]:
        """
        Summary:
            接続・アタッチされているすべてのデータベース一覧を取得します。
        Description:
            PRAGMA database_list; を実行し、全データベースの情報を返却します。
        Args:
            なし
        Returns:
            list[tuple[Any, ...]] - (seq, name, file) のタプルリスト。
        """
        if self._connection_obj is None:
            return []
        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute("PRAGMA database_list;")
            return cursor.fetchall()
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def select_tables_and_views(self) -> dict[str, dict[str, list[str]]]:
        """
        Summary:
            接続されている全データベースのテーブルおよびビュー一覧を取得します。
        Description:
            PRAGMA database_list でDB一覧を取得し、各DBの sqlite_master から
            テーブルとビューを抽出して階層化された辞書で返却します。
        Args:
            なし
        Returns:
            dict[str, dict[str, list[str]]] - DBエイリアスをキーとし、'Tables' と 'Views' を保持する辞書。
        """
        if self._connection_obj is None:
            return {}

        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute("PRAGMA database_list;")
            db_list: list[tuple[Any, ...]] = cursor.fetchall()

            tables_dict: dict[str, dict[str, list[str]]] = {}
            for _db_seq, db_name, _db_file in db_list:
                # 各DBの sqlite_master を参照し、アクセス不可・未初期化スキーマはスキップして取得を継続する
                try:
                    quoted_db: str = self._quote_identifier(str(db_name))
                    cursor.execute(
                        f"SELECT name, type FROM {quoted_db}.sqlite_master "
                        "WHERE type IN ('table', 'view') ORDER BY name;"
                    )
                    rows: list[tuple[Any, ...]] = cursor.fetchall()
                    tables: list[str] = [str(row[0]) for row in rows if row[1] == "table"]
                    views: list[str] = [str(row[0]) for row in rows if row[1] == "view"]
                    tables_dict[str(db_name)] = {"Tables": tables, "Views": views}
                except sqlite3.Error:
                    pass
            return tables_dict
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def attach_database(self, db_path: str, alias: str) -> None:
        """
        Summary:
            指定されたデータベースを新しいエイリアスでアタッチします。
        Description:
            ATTACH DATABASE 文を発行して現在の接続へ追加のデータベースを接続します。
        Args:
            db_path: str - アタッチ対象DBファイルパス。
            alias: str - データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        if self._connection_obj is None:
            raise RuntimeError(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED))

        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute("ATTACH DATABASE ? AS ?;", (db_path, alias))
            self._connection_obj.commit()
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def detach_database(self, alias: str) -> None:
        """
        Summary:
            指定されたエイリアスのデータベースをデタッチします。
        Description:
            "main" の場合はメインDB接続をクローズし、それ以外の場合は DETACH DATABASE 文を実行します。
        Args:
            alias: str - デタッチ対象のデータベースエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        if self._connection_obj is None:
            return
        if alias == "main":
            self.close()
            return

        quoted_alias: str = self._quote_identifier(alias)
        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute(f"DETACH DATABASE {quoted_alias};")
            self._connection_obj.commit()
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def select_table_schema(
        self,
        table_name: str,
        alias: str = "main",
    ) -> list[fws_entity_sqlite_viewer_table_schema.FwsEntitySqliteViewerTableSchema]:
        """
        Summary:
            指定されたテーブルのスキーマ情報を取得します。
        Description:
            PRAGMA table_info を使用してカラム定義を取得し、Entityリストへ変換して返却します。
        Args:
            table_name: str - スキーマを取得するテーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            list[fws_entity_sqlite_viewer_table_schema.FwsEntitySqliteViewerTableSchema] - スキーマEntityリスト。
        """
        if self._connection_obj is None:
            return []

        # PRAGMA句はバインド変数を使用できないため、エイリアスとテーブル名を個別にエスケープする
        quoted_alias: str = self._quote_identifier(alias)
        escaped_table: str = table_name.replace("'", "''")
        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute(f"PRAGMA {quoted_alias}.table_info('{escaped_table}');")
            rows: list[tuple[Any, ...]] = cursor.fetchall()
            return [
                fws_entity_sqlite_viewer_table_schema.FwsEntitySqliteViewerTableSchema(
                    cid=int(row[0]),
                    name=str(row[1]),
                    type_name=str(row[2]),
                    notnull=int(row[3]),
                    dflt_value=row[4],
                    pk=int(row[5]),
                )
                for row in rows
            ]
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def select_table_ddl(self, table_name: str, alias: str = "main") -> str:
        """
        Summary:
            指定されたテーブルの CREATE TABLE 文（DDL）を取得します。
        Description:
            対象スキーマの sqlite_master から CREATE TABLE 文を取得して返却します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            str - CREATE TABLE 文。取得できない場合は空文字。
        """
        if self._connection_obj is None:
            return ""

        quoted_alias: str = self._quote_identifier(alias)
        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute(
                f"SELECT sql FROM {quoted_alias}.sqlite_master WHERE type = 'table' AND name = ?;",
                (table_name,),
            )
            row: tuple[Any, ...] | None = cursor.fetchone()
            if row and row[0]:
                return str(row[0])
            return ""
        except sqlite3.Error:
            return ""
        finally:
            cursor.close()

    def select_related_ddl(self, table_name: str, alias: str = "main") -> list[str]:
        """
        Summary:
            指定されたテーブルに関連するインデックスおよびトリガーのDDLを取得します。
        Description:
            対象スキーマの sqlite_master から、tbl_name が一致する index/trigger のDDL文字列リストを返却します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            list[str] - 関連DDL文字列のリスト。
        """
        if self._connection_obj is None:
            return []

        quoted_alias: str = self._quote_identifier(alias)
        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute(
                f"SELECT sql FROM {quoted_alias}.sqlite_master "
                "WHERE type IN ('index', 'trigger') AND tbl_name = ? AND sql IS NOT NULL;",
                (table_name,),
            )
            rows: list[tuple[Any, ...]] = cursor.fetchall()
            return [str(row[0]) for row in rows if row[0]]
        except sqlite3.Error:
            return []
        finally:
            cursor.close()

    def execute_bulk_insert_rows(
        self,
        table_name: str,
        alias: str,
        first_row: list[str],
        row_iterator: Any,
    ) -> int:
        """
        Summary:
            解析済みの行データを対象テーブルへ一括挿入します。
        Description:
            先頭行からプレースホルダー数を決定し、executemany でトランザクション実行・コミットします。
            非 sqlite3 例外発生時もロールバックを実行した上で例外を再送出します。
        Args:
            table_name: str - 挿入先のテーブル名。
            alias: str - データベースエイリアス名。
            first_row: list[str] - 挿入する最初のデータ行。
            row_iterator: Any - 残りのデータ行を供給するイテレータ。
        Returns:
            int - 挿入された行数。
        """
        if self._connection_obj is None:
            raise RuntimeError(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED))

        placeholders: str = ",".join(["?"] * len(first_row))
        target_table: str = (
            f"{self._quote_identifier(alias)}.{self._quote_identifier(table_name)}"
            if alias != "main"
            else self._quote_identifier(table_name)
        )
        insert_sql: str = f"INSERT INTO {target_table} VALUES ({placeholders})"

        # 先読み済みの先頭行と残りのイテレータを連結し、executemany へ1ストリームとして供給する
        def _row_generator() -> Any:
            yield first_row
            yield from row_iterator

        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.executemany(insert_sql, _row_generator())
            self._connection_obj.commit()
            return cursor.rowcount
        except Exception as exc:
            # 読み取り途中のエンコーディング/CSV解析エラー等も含めて確実にロールバックする
            self._connection_obj.rollback()
            if isinstance(exc, sqlite3.Error):
                raise RuntimeError(str(exc)) from exc
            raise
        finally:
            cursor.close()

    def update_record(
        self,
        table_name: str,
        target_col: str,
        new_value: Any,
        old_row_dict: dict[str, Any],
    ) -> int:
        """
        Summary:
            指定されたテーブルの1レコードを更新します。
        Description:
            old_row_dict に含まれる元の全カラム値をWHERE句の条件にして対象レコードを更新します。
        Args:
            table_name: str - 更新対象のテーブル名（alias.table 形式可）。
            target_col: str - 更新するカラム名。
            new_value: Any - 新しい値。
            old_row_dict: dict[str, Any] - 更新前レコードのカラム名と値の辞書。
        Returns:
            int - 更新された行数。
        """
        if self._connection_obj is None:
            raise RuntimeError(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED))

        where_clauses: list[str] = []
        parameters: list[Any] = [new_value]

        for col_name, old_val in old_row_dict.items():
            quoted_col: str = self._quote_identifier(col_name)
            # SQLでは NULL と '= ?' の比較が常に真にならないため IS NULL へ分岐する
            if old_val is None:
                where_clauses.append(f"{quoted_col} IS NULL")
            else:
                where_clauses.append(f"{quoted_col} = ?")
                parameters.append(old_val)

        where_sql: str = " AND ".join(where_clauses)
        formatted_table: str = self._format_table_identifier(table_name)
        quoted_target_col: str = self._quote_identifier(target_col)
        update_sql: str = f"UPDATE {formatted_table} SET {quoted_target_col} = ? WHERE {where_sql}"

        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute(update_sql, parameters)
            self._connection_obj.commit()
            return cursor.rowcount
        except sqlite3.Error as exc:
            self._connection_obj.rollback()
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def insert_record(self, table_name: str, new_row_dict: dict[str, Any]) -> int:
        """
        Summary:
            指定されたテーブルに1レコードを挿入します。
        Description:
            new_row_dict のカラム名と値から INSERT 文を組み立てて実行・コミットします。
        Args:
            table_name: str - 挿入先のテーブル名（alias.table 形式可）。
            new_row_dict: dict[str, Any] - 挿入するカラム名と値の辞書。
        Returns:
            int - 挿入された行数。
        """
        if self._connection_obj is None:
            raise RuntimeError(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED))

        columns: list[str] = []
        parameters: list[Any] = []
        placeholders: list[str] = []

        for col_name, val in new_row_dict.items():
            columns.append(self._quote_identifier(col_name))
            parameters.append(val)
            placeholders.append("?")

        col_sql: str = ", ".join(columns)
        val_sql: str = ", ".join(placeholders)
        formatted_table: str = self._format_table_identifier(table_name)
        insert_sql: str = f"INSERT INTO {formatted_table} ({col_sql}) VALUES ({val_sql})"

        cursor: sqlite3.Cursor = self._connection_obj.cursor()
        try:
            cursor.execute(insert_sql, parameters)
            self._connection_obj.commit()
            return cursor.rowcount
        except sqlite3.Error as exc:
            self._connection_obj.rollback()
            raise RuntimeError(str(exc)) from exc
        finally:
            cursor.close()

    def open_query_cursor(self) -> Any:
        """
        Summary:
            クエリ実行用のデータベースカーソルを開設します。
        Description:
            現在のコネクションから sqlite3.Cursor を生成して返却します。
        Args:
            なし
        Returns:
            Any - 開設されたデータベースカーソル。
        """
        if self._connection_obj is None:
            raise RuntimeError(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED))
        return self._connection_obj.cursor()

    def close_cursor(self, cursor: Any) -> None:
        """
        Summary:
            開設されたデータベースカーソルを閉じます。
        Description:
            渡されたカーソルオブジェクトの close() を安全に呼び出します。
        Args:
            cursor: Any - クローズ対象のデータベースカーソル。
        Returns:
            None - 戻り値なし。
        """
        cursor.close()

    def execute_statement(self, cursor: Any, sql_text: str) -> tuple[list[str], list[tuple[Any, ...]], int]:
        """
        Summary:
            指定カーソル上で単一のSQL文を実行します。
        Description:
            SELECT等の結果セットがある場合はカラム名リスト・全行・件数を返却し、
            更新系の場合は空リスト・空リスト・影響行数を返却します。
        Args:
            cursor: Any - 実行に使用するデータベースカーソル。
            sql_text: str - 実行する単一SQL文字列。
        Returns:
            tuple[list[str], list[tuple[Any, ...]], int] - (columns, rows, rowcount) のタプル。
        """
        try:
            cursor.execute(sql_text)
            # cursor.description の有無で結果セットを返す文（SELECT等）と更新系SQLを判別する
            if cursor.description:
                columns: list[str] = [str(desc[0]) for desc in cursor.description]
                rows: list[tuple[Any, ...]] = cursor.fetchall()
                return (columns, rows, len(rows))
            return ([], [], int(cursor.rowcount))
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc

    def execute_load_rows(
        self,
        cursor: Any,
        table_name: str,
        first_row: list[str],
        row_iterator: Any,
    ) -> int:
        """
        Summary:
            トランザクション内の指定カーソル上でloadコマンド用の行データ一括挿入を実行します。
        Description:
            先頭行から列数を決定し、executemany で INSERT 文を実行して挿入件数を返却します。
        Args:
            cursor: Any - 実行に使用するデータベースカーソル。
            table_name: str - 挿入先のテーブル名。
            first_row: list[str] - 挿入する最初のデータ行。
            row_iterator: Any - 残りのデータ行を供給するイテレータ。
        Returns:
            int - 挿入された行数。
        """
        placeholders: str = ",".join(["?"] * len(first_row))
        formatted_table: str = self._format_table_identifier(table_name)
        insert_sql: str = f"INSERT INTO {formatted_table} VALUES ({placeholders})"

        def _row_generator() -> Any:
            yield first_row
            yield from row_iterator

        try:
            cursor.executemany(insert_sql, _row_generator())
            return int(cursor.rowcount)
        except sqlite3.Error as exc:
            raise RuntimeError(str(exc)) from exc

    def commit(self) -> None:
        """
        Summary:
            現在のトランザクションをコミットします。
        Description:
            コネクションが存在する場合、変更内容を確定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._connection_obj is not None:
            try:
                self._connection_obj.commit()
            except sqlite3.Error as exc:
                raise RuntimeError(str(exc)) from exc

    def rollback(self) -> None:
        """
        Summary:
            現在のトランザクションをロールバックします。
        Description:
            コネクションが存在する場合、未確定の変更を取り消します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._connection_obj is not None:
            self._connection_obj.rollback()
    #endregion

    #region Private Methods
    def _quote_identifier(self, identifier: str) -> str:
        """
        Summary:
            SQL識別子をダブルクォートで安全に囲みます。
        Description:
            識別子内のダブルクォートを二重化エスケープした上で前後をダブルクォートで囲みます。
        Args:
            identifier: str - クォート対象の識別子文字列。
        Returns:
            str - エスケープおよびクォート済みの識別子。
        """
        # SQLite標準の識別子エスケープ規則に従い、内部のダブルクォートを二重化する
        escaped: str = identifier.replace('"', '""')
        return f'"{escaped}"'

    def _format_table_identifier(self, table_name: str) -> str:
        """
        Summary:
            テーブル名（エイリアス付き含む）をSQL用にダブルクォートで整形します。
        Description:
            "schema.table" 形式であれば '"schema"."table"' へ、単独名であれば '"table"' へ整形します。
        Args:
            table_name: str - 整形対象のテーブル名文字列。
        Returns:
            str - クォート済みのSQLテーブル識別子。
        """
        # "schema.table" 形式の場合はピリオドを区切りとしてスキーマ名・テーブル名を個別にクォートする
        if "." in table_name:
            schema_name, raw_table_name = table_name.split(".", 1)
            return f"{self._quote_identifier(schema_name)}.{self._quote_identifier(raw_table_name)}"
        return self._quote_identifier(table_name)
    #endregion
#endregion
