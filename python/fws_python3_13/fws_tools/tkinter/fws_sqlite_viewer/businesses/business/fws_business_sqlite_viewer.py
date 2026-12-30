"""
Summary:
    SQLite Viewer ビジネスロジックモジュール。
Description:
    Database Access層を呼び出し、DB接続・アタッチ順序管理・セッションスナップショット取得・
    クエリ解析・複数クエリ実行・独自コマンド（source / load）・CSV/TSVインポート・
    スキーマ/DDL取得・再作成スクリプト生成・子画面入力検証を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import csv
import io
from pathlib import Path
import re
import sqlite3
import time
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_file

from fws_tools.tkinter.fws_sqlite_viewer.businesses.database_access import (
    fws_database_access_sqlite_viewer_database,
)
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_types_sqlite_viewer
#endregion


#region classes
class FwsBusinessSqliteViewer:
    """
    Summary:
        SQLite Viewer の業務ロジック全体を統括するクラス。
    Description:
        DAO（FwsDatabaseAccessSqliteViewerDatabase）を保持し、DB接続制御、
        アタッチDB表示順管理、SQL実行・解析、CSV/TSV一括挿入、
        およびテーブル作成・バルクインサート・レコード挿入の検証処理を提供します。
    Example:
        fws_business_sqlite_viewer_obj = FwsBusinessSqliteViewer()
        fws_business_sqlite_viewer_obj.connect("sample.db")
        # -> sample.db へ接続
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            SQLiteデータベースアクセス用DAOインスタンスおよびアタッチDB表示順リストを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_sqlite_viewer_obj = FwsBusinessSqliteViewer()
        """
        self._fws_database_access_sqlite_viewer_database_obj: (
            fws_database_access_sqlite_viewer_database.FwsDatabaseAccessSqliteViewerDatabase
        ) = fws_database_access_sqlite_viewer_database.FwsDatabaseAccessSqliteViewerDatabase()
        """fws_database_access_sqlite_viewer_database.FwsDatabaseAccessSqliteViewerDatabase - DBアクセスDAOオブジェクト"""
        self._attached_alias_order: list[str] = []
        """list[str] - アタッチ済みデータベースエイリアスの表示順リスト"""
    #endregion

    #region Public Methods
    def connect(self, db_path: str) -> None:
        """
        Summary:
            指定されたパスのSQLiteデータベースに接続します。
        Description:
            既存のアタッチ順序をクリアした上で、DAO経由で既存接続を閉じて新規接続します。
        Args:
            db_path: str - データベースファイルのパス文字列。
        Returns:
            None - 戻り値なし。
        Raises:
            sqlite3.Error: データベース接続に失敗した場合。
        Example:
            fws_business_sqlite_viewer_obj.connect("sample.db")
            # -> None
        """
        self._attached_alias_order.clear()
        self._fws_database_access_sqlite_viewer_database_obj.connect(db_path)

    def close(self) -> None:
        """
        Summary:
            データベース接続を閉じます。
        Description:
            アタッチ順序リストをクリアし、DAO経由で現在のコネクションをクローズします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_sqlite_viewer_obj.close()
            # -> None
        """
        self._attached_alias_order.clear()
        self._fws_database_access_sqlite_viewer_database_obj.close()

    def is_connected(self) -> bool:
        """
        Summary:
            データベースに接続されているかを返却します。
        Description:
            DAOの接続状態を返却します。
        Args:
            なし
        Returns:
            bool - 接続中の場合は True、未接続の場合は False。
        Example:
            connected = fws_business_sqlite_viewer_obj.is_connected()
            # -> True
        """
        return self._fws_database_access_sqlite_viewer_database_obj.is_connected()

    def get_tables(self) -> dict[str, fws_types_sqlite_viewer.TablesAndViewsEntry]:
        """
        Summary:
            接続中データベースのテーブルおよびビュー一覧を表示順で取得します。
        Description:
            DAOから取得した辞書を、main を先頭固定・アタッチDBを _attached_alias_order 順に整列して返却します。
        Args:
            なし
        Returns:
            dict[str, fws_types_sqlite_viewer.TablesAndViewsEntry] - エイリアス別テーブル・ビュー一覧辞書。
        Raises:
            sqlite3.Error: データベース一覧取得に失敗した場合。
        Example:
            tables = fws_business_sqlite_viewer_obj.get_tables()
            # -> {'main': {'Tables': ['users'], 'Views': []}}
        """
        raw_tables: dict[str, fws_types_sqlite_viewer.TablesAndViewsEntry] = (
            self._fws_database_access_sqlite_viewer_database_obj.select_tables_and_views()
        )
        if not raw_tables:
            return {}

        actual_attached: list[str] = [alias for alias in raw_tables if alias != "main"]
        self._sync_attached_alias_order(actual_attached)

        # main を先頭に固定し、アタッチ済みDBは画面上の表示順リストに従って並べ替える
        ordered_tables: dict[str, fws_types_sqlite_viewer.TablesAndViewsEntry] = {}
        if "main" in raw_tables:
            ordered_tables["main"] = raw_tables["main"]
        for alias in self._attached_alias_order:
            if alias in raw_tables:
                ordered_tables[alias] = raw_tables[alias]
        return ordered_tables

    def get_database_list(self) -> list[tuple[Any, ...]]:
        """
        Summary:
            アタッチされているすべてのデータベース一覧を取得します。
        Description:
            DAO経由で PRAGMA database_list; の結果を返却します。
        Args:
            なし
        Returns:
            list[tuple[Any, ...]] - (seq, name, file) のタプルリスト。
        Raises:
            sqlite3.Error: PRAGMA実行に失敗した場合。
        Example:
            db_list = fws_business_sqlite_viewer_obj.get_database_list()
            # -> [(0, 'main', 'C:/db/sample.db')]
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_database_list()

    def attach_db(self, db_path: str, alias: str | None = None) -> str:
        """
        Summary:
            追加のデータベースをアタッチし、使用されたエイリアス名を返却します。
        Description:
            解決済み絶対パスの比較により同一ファイルの二重アタッチを防止します。
            alias 未指定時はファイル名から安全な一意識別子を自動採番してアタッチし、表示順リストへ追加します。
        Args:
            db_path: str - アタッチ対象DBファイルパス。
            alias: str | None - 明示指定するエイリアス名（自動決定時は None）。
        Returns:
            str - 決定されたデータベースエイリアス名。
        Raises:
            ValueError: 同一データベースファイルが既にアタッチされている場合。
            RuntimeError: メインデータベース未接続の場合。
            sqlite3.Error: ATTACH DATABASE 実行に失敗した場合。
        Example:
            used_alias = fws_business_sqlite_viewer_obj.attach_db("sub.db")
            # -> 'sub'
        """
        abs_db_path: Path = Path(db_path).resolve()
        database_list: list[tuple[Any, ...]] = self.get_database_list()

        # 同一DBファイルの二重アタッチを解決済み絶対パス比較で防止する
        for _seq, db_name, db_file in database_list:
            if db_file and Path(str(db_file)).resolve() == abs_db_path:
                raise ValueError(
                    fws_common_master.get_message(
                        fws_const_sqlite_viewer.MSG_ERR_ALREADY_ATTACHED,
                        [str(db_name)],
                    )
                )

        final_alias: str = alias or ""
        if not final_alias:
            # ファイル名からSQL識別子として安全な英数字・アンダースコアのみのエイリアスを自動生成する
            safe_name: str = re.sub(r"[^a-zA-Z0-9_]", "_", abs_db_path.stem)
            if not safe_name:
                safe_name = "db"
            elif safe_name[0].isdigit():
                safe_name = f"db_{safe_name}"

            # 既存エイリアスとの衝突を避けるため、重複時は連番サフィックスを付与する
            existing_aliases: list[str] = [str(name) for _seq, name, _file in database_list]
            final_alias = safe_name
            counter: int = 1
            while final_alias in existing_aliases:
                final_alias = f"{safe_name}_{counter}"
                counter += 1

        self._fws_database_access_sqlite_viewer_database_obj.attach_database(db_path, final_alias)
        if final_alias not in self._attached_alias_order:
            self._attached_alias_order.append(final_alias)
        return final_alias

    def detach_db(self, alias: str) -> None:
        """
        Summary:
            指定されたエイリアスのデータベースをデタッチします。
        Description:
            DAO経由で DETACH DATABASE 文を実行（"main" の場合はクローズ）し、表示順リストを更新します。
        Args:
            alias: str - デタッチするエイリアス名。
        Returns:
            None - 戻り値なし。
        Raises:
            sqlite3.Error: DETACH DATABASE 実行に失敗した場合。
        Example:
            fws_business_sqlite_viewer_obj.detach_db("sub_db")
            # -> None
        """
        self._fws_database_access_sqlite_viewer_database_obj.detach_database(alias)
        if alias == "main":
            self._attached_alias_order.clear()
        elif alias in self._attached_alias_order:
            self._attached_alias_order.remove(alias)

    def reorder_attached_dbs(self, ordered_aliases: list[str]) -> None:
        """
        Summary:
            アタッチ済みデータベースの表示順を更新します。
        Description:
            実在するアタッチ済みDBエイリアス一覧を基準に指定順序を正規化して _attached_alias_order を更新します。
        Args:
            ordered_aliases: list[str] - 並び替え後のエイリアス名リスト。
        Returns:
            None - 戻り値なし。
        Raises:
            sqlite3.Error: PRAGMA database_list 実行に失敗した場合。
        Example:
            fws_business_sqlite_viewer_obj.reorder_attached_dbs(["db_b", "db_a"])
            # -> None
        """
        actual_aliases: list[str] = [
            str(name)
            for _seq, name, _file_path in self.get_database_list()
            if name not in ("main", "temp")
        ]
        # 指定順序から実在アタッチDBのみ重複排除して採用し、未指定のDBは末尾へ同期補完する
        self._attached_alias_order = list(
            dict.fromkeys(alias for alias in ordered_aliases if alias in actual_aliases)
        )
        self._sync_attached_alias_order(actual_aliases)

    def get_connected_session_snapshot(
        self,
    ) -> tuple[str | None, list[fws_types_sqlite_viewer.AttachedDbEntry]]:
        """
        Summary:
            現在接続中のメインDBおよびアタッチ済みDBのセッション保存用スナップショットを取得します。
        Description:
            未接続時は (None, []) を返却します。接続時は PRAGMA database_list から main と
            temp 以外のファイルパスありDBを抽出し、_attached_alias_order 順で返却します。
        Args:
            なし
        Returns:
            tuple[str | None, list[fws_types_sqlite_viewer.AttachedDbEntry]] - (main_db_path, attached_dbs)。
        Raises:
            sqlite3.Error: PRAGMA database_list 実行に失敗した場合。
        Example:
            main_db, attached = fws_business_sqlite_viewer_obj.get_connected_session_snapshot()
            # -> ('C:/db/main.db', [{'alias': 'sub', 'path': 'C:/db/sub.db'}])
        """
        if not self.is_connected():
            return (None, [])

        db_list: list[tuple[Any, ...]] = self.get_database_list()
        main_db: str | None = None
        attached_map: dict[str, str] = {}
        for _seq, name, file_path in db_list:
            if name == "main":
                main_db = str(file_path) if file_path else None
            # SQLite組み込みの temp スキーマやファイルパスのないインメモリDBは保存対象外とする
            elif name != "temp" and file_path:
                attached_map[str(name)] = str(file_path)

        self._sync_attached_alias_order(list(attached_map.keys()))
        attached_dbs: list[fws_types_sqlite_viewer.AttachedDbEntry] = [
            {"alias": alias, "path": attached_map[alias]}
            for alias in self._attached_alias_order
        ]
        return (main_db, attached_dbs)

    def get_table_schema(
        self,
        table_name: str,
        alias: str = "main",
    ) -> list[fws_types_sqlite_viewer.TableSchemaRow]:
        """
        Summary:
            指定されたテーブルのスキーマ情報を取得します。
        Description:
            DAO経由でテーブルのカラムスキーマ辞書リストを取得します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            list[fws_types_sqlite_viewer.TableSchemaRow] - カラムスキーマ辞書リスト。
        Raises:
            sqlite3.Error: PRAGMA実行に失敗した場合。
        Example:
            schema = fws_business_sqlite_viewer_obj.get_table_schema("users", "main")
            # -> [{'cid': 0, 'name': 'id', 'type_name': 'INTEGER', 'notnull': 1, 'dflt_value': None, 'pk': 1}]
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_table_schema(
            table_name,
            alias,
        )

    def get_table_ddl(self, table_name: str, alias: str = "main") -> str:
        """
        Summary:
            指定されたテーブルの CREATE TABLE 文（DDL）を取得します。
        Description:
            DAO経由で対象テーブルのDDL文字列を取得します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            str - CREATE TABLE 文。該当テーブルがない場合は空文字。
        Raises:
            sqlite3.Error: SQL実行に失敗した場合。
        Example:
            ddl = fws_business_sqlite_viewer_obj.get_table_ddl("users", "main")
            # -> 'CREATE TABLE users (id INTEGER PRIMARY KEY)'
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_table_ddl(
            table_name,
            alias,
        )

    def get_related_ddl(self, table_name: str, alias: str = "main") -> list[str]:
        """
        Summary:
            指定されたテーブルに関連するインデックスやトリガーのDDLを取得します。
        Description:
            DAO経由で関連インデックス・トリガーのDDL文字列リストを取得します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            list[str] - 関連DDL文字列のリスト。
        Raises:
            sqlite3.Error: SQL実行に失敗した場合。
        Example:
            ddls = fws_business_sqlite_viewer_obj.get_related_ddl("users", "main")
            # -> ['CREATE INDEX idx_users_name ON users (name)']
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_related_ddl(
            table_name,
            alias,
        )

    def generate_select_top_500_sql(self, table_name: str, alias: str) -> str:
        """
        Summary:
            指定テーブルの上位500件を取得する SELECT 文を生成します。
        Description:
            エイリアスおよびテーブル名をダブルクォートで囲み、LIMIT 500 の SELECT 文を返却します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名。
        Returns:
            str - 生成された SELECT SQL文字列。
        Example:
            sql = fws_business_sqlite_viewer_obj.generate_select_top_500_sql("users", "main")
            # -> 'SELECT * FROM "main"."users" LIMIT 500;'
        """
        return f'SELECT * FROM "{alias}"."{table_name}" LIMIT 500;'

    def generate_recreate_script(self, table_name: str, alias: str = "main") -> str:
        """
        Summary:
            テーブル再作成スクリプトを生成します。
        Description:
            対象テーブルのスキーマ、CREATE TABLE DDL、および関連インデックス・トリガーDDLを取得し、
            一時テーブル退避・再作成・データ移行を含むトランザクションSQLスクリプトを組み立てます。
            main 以外のアタッチDBでは CREATE 文直後へエイリアス修飾名を補完します。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            str - 生成されたSQLスクリプト文字列（生成不可時は空文字）。
        Raises:
            sqlite3.Error: スキーマまたはDDL取得に失敗した場合。
        Example:
            script = fws_business_sqlite_viewer_obj.generate_recreate_script("users", "main")
            # -> 'BEGIN TRANSACTION;...'
        """
        schemas: list[fws_types_sqlite_viewer.TableSchemaRow] = self.get_table_schema(
            table_name,
            alias,
        )
        if not schemas:
            return ""

        col_names: list[str] = [self._quote_identifier(schema["name"]) for schema in schemas]
        col_name_str: str = ",\n    ".join(col_names)

        table_ddl: str = self.get_table_ddl(table_name, alias)
        related_ddls: list[str] = self.get_related_ddl(table_name, alias)
        if not table_ddl:
            return ""

        quoted_alias: str = self._quote_identifier(alias)
        quoted_table: str = self._quote_identifier(table_name)
        quoted_temp_table: str = self._quote_identifier(f"temp_{table_name}")
        full_table_name: str = f"{quoted_alias}.{quoted_table}" if alias != "main" else quoted_table
        # sqlite_master 内のDDLは修飾名を含まないため、main 以外のアタッチDBでは CREATE 直後へ "alias". を挿入する
        if alias != "main":
            pattern: re.Pattern[str] = re.compile(
                r"^(CREATE\s+(?:TEMP\s+|TEMPORARY\s+|UNIQUE\s+)?(?:TABLE|INDEX|TRIGGER)\s+(?:IF\s+NOT\s+EXISTS\s+)?)",
                re.IGNORECASE,
            )
            table_ddl = pattern.sub(r"\1" + f"{quoted_alias}.", table_ddl, count=1)
            related_ddls = [
                pattern.sub(r"\1" + f"{quoted_alias}.", ddl, count=1) for ddl in related_ddls
            ]

        related_ddl_str: str = "\n".join(f"{ddl};" for ddl in related_ddls)
        if related_ddl_str:
            related_ddl_str = "\n" + related_ddl_str + "\n"

        # 一時テーブル退避 → 旧テーブル削除 → 新DDL/関連DDL再作成 → 全カラム指定復元を1トランザクションで組み立てる
        return (
            f"BEGIN TRANSACTION;\n\n"
            f"DROP TABLE IF EXISTS temp.{quoted_temp_table};\n"
            f"CREATE TEMP TABLE {quoted_temp_table} AS \n"
            f"SELECT * FROM {full_table_name};\n\n"
            f"DROP TABLE {full_table_name};\n"
            f"{table_ddl};{related_ddl_str}\n"
            f"INSERT INTO {full_table_name} \n"
            f"SELECT\n"
            f"    {col_name_str}\n"
            f"FROM\n"
            f"    {quoted_temp_table};\n\n"
            f"COMMIT;"
        )

    def extract_table_name_from_sql(self, sql: str) -> tuple[str, str] | None:
        """
        Summary:
            SELECT 文からテーブル名とエイリアスを抽出します。
        Description:
            単純な SELECT ... FROM <table> 文を解析し、(alias, table_name) のタプルを返却します。
            クォート済み識別子にも対応し、解析できない場合は None を返却します。
        Args:
            sql: str - 解析対象のSQL文字列。
        Returns:
            tuple[str, str] | None - (alias, table_name) のタプル（解析不可時は None）。
        Example:
            target = fws_business_sqlite_viewer_obj.extract_table_name_from_sql('SELECT * FROM "main"."users";')
            # -> ('main', 'users')
        """
        # 単純な単一テーブル参照の SELECT ... FROM [alias.]table のみを編集可能対象として抽出する
        pattern: str = (
            r"^\s*SELECT\s+.*?\s+FROM\s+"
            r"((?:\"[^\"]+\"|`[^`]+`|\[[^\]]+\]|[a-zA-Z0-9_]+)"
            r"(?:\.(?:\"[^\"]+\"|`[^`]+`|\[[^\]]+\]|[a-zA-Z0-9_]+))?)"
            r"(?:\s+WHERE|\s+ORDER|\s+LIMIT|\s+GROUP|\s*$|\;)"
        )
        match: re.Match[str] | None = re.match(pattern, sql, re.IGNORECASE | re.DOTALL)
        if match is None:
            return None

        # 各種SQLクォート記号（" / ` / []）を剥がして素の識別子名へ正規化する
        full_table_name: str = (
            match.group(1)
            .replace('"', "")
            .replace("`", "")
            .replace("[", "")
            .replace("]", "")
        )
        if "." in full_table_name:
            alias, table_name = full_table_name.split(".", 1)
            return (alias, table_name)
        return ("main", full_table_name)

    def execute_query(self, sql_query: str) -> fws_types_sqlite_viewer.QueryExecutionResult:
        """
        Summary:
            任意のSQLクエリ（複数クエリ・source/load コマンド対応）を実行します。
        Description:
            クォート保護付きセミコロン分割・コメント除去・source 展開・load CSV/TSV一括取込を
            単一トランザクションで実行します。失敗時はトランザクション全体をロールバックして
            error_message にエラー内容を設定し、is_success を False として返却します。
        Args:
            sql_query: str - 実行するSQL文字列。
        Returns:
            fws_types_sqlite_viewer.QueryExecutionResult - クエリ実行結果辞書。
        Example:
            result = fws_business_sqlite_viewer_obj.execute_query("SELECT * FROM users;")
            # -> {'columns': ['id'], 'rows': [(1,)], 'rowcount': 1, 'error_message': None, ...}
        """
        result: fws_types_sqlite_viewer.QueryExecutionResult = {
            "columns": [],
            "rows": [],
            "rowcount": 0,
            "error_message": None,
            "execution_time_ms": 0.0,
            "execution_history": [],
            "executed_select_sql": "",
            "is_success": True,
        }

        if not self.is_connected():
            result["error_message"] = fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED
            )
            result["is_success"] = False
            return result

        queries: list[str] = self._split_queries(sql_query)
        if not queries:
            result["error_message"] = fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_ERR_EMPTY_QUERY
            )
            result["is_success"] = False
            return result

        start_time: float = time.perf_counter()
        cursor: Any = self._fws_database_access_sqlite_viewer_database_obj.open_query_cursor()

        last_columns: list[str] = []
        last_rows: list[tuple[Any, ...]] = []
        last_select_query: str = ""
        last_rowcount: int = 0
        has_select_result: bool = False

        try:
            # source コマンドによる外部SQLの動的展開・先頭差し込みを許容するためキューとして順次処理する
            query_queue: list[str] = list(queries)
            while query_queue:
                q: str = query_queue.pop(0)
                # コメント付き行でも独自コマンド（source / load）を正しく判定できるようSQLコメントを除去する
                cleaned_q: str = re.sub(r"--.*$", "", q, flags=re.MULTILINE)
                cleaned_q = re.sub(r"/\*.*?\*/", "", cleaned_q, flags=re.DOTALL).strip()

                match_source: re.Match[str] | None = re.match(
                    r"^\s*source\s+['\"]?(.+?)['\"]?\s*$",
                    cleaned_q,
                    re.IGNORECASE,
                )
                if match_source is not None:
                    sub_queries: list[str] = self._read_source_queries(match_source.group(1))
                    # 展開したサブクエリを残りキューの先頭に挿入し、記述順通りに連続実行する
                    if sub_queries:
                        query_queue = sub_queries + query_queue
                    continue

                match_load: re.Match[str] | None = re.match(
                    r"^\s*load\s+['\"]?(.+?)['\"]?\s+into\s+([a-zA-Z0-9_]+)(?:\s+(with\s+header|no\s+header))?\s*$",
                    cleaned_q,
                    re.IGNORECASE,
                )
                if match_load is not None:
                    load_count: int = self._execute_load_command(
                        cursor=cursor,
                        file_path=match_load.group(1),
                        table_name=match_load.group(2),
                        header_opt=match_load.group(3),
                    )
                    # load は更新系扱いのため履歴・影響行数のみ更新し、直前のSELECT結果は保持する
                    last_rowcount = load_count
                    result["execution_history"].append((q, load_count))
                    continue

                columns, rows, rowcount = (
                    self._fws_database_access_sqlite_viewer_database_obj.execute_statement(cursor, q)
                )
                # 結果セットを返す文（SELECT等）があれば最後の結果セットを表示対象として上書き保持する
                if columns:
                    last_columns = columns
                    last_rows = rows
                    has_select_result = True
                    last_select_query = q
                    result["execution_history"].append((q, len(last_rows)))
                else:
                    last_rowcount = rowcount
                    result["execution_history"].append((q, rowcount))

            # 全クエリの実行が完了した段階でのみ一括コミットし、原子性を保証する
            self._fws_database_access_sqlite_viewer_database_obj.commit()

            if has_select_result:
                result["columns"] = last_columns
                result["rows"] = last_rows
                result["rowcount"] = len(last_rows)
                result["executed_select_sql"] = last_select_query
            else:
                result["rowcount"] = last_rowcount
        except (sqlite3.Error, OSError, ValueError, RuntimeError, csv.Error) as exc:
            result["error_message"] = str(exc)
            result["is_success"] = False
            # 途中の1文または独自コマンドで失敗した場合は全体を取り消す
            self._fws_database_access_sqlite_viewer_database_obj.rollback()
        finally:
            self._fws_database_access_sqlite_viewer_database_obj.close_cursor(cursor)

        result["execution_time_ms"] = (time.perf_counter() - start_time) * 1000.0
        return result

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
            DAO経由で対象レコードを更新し、更新件数を返却します。
        Args:
            table_name: str - 更新対象のテーブル名（alias.table 形式可）。
            target_col: str - 更新するカラム名。
            new_value: Any - 新しい値。
            old_row_dict: dict[str, Any] - 更新前レコードのカラム名と値の辞書。
        Returns:
            int - 更新された行数。
        Raises:
            RuntimeError: データベース未接続の場合。
            sqlite3.Error: UPDATE文の実行に失敗した場合。
        Example:
            updated = fws_business_sqlite_viewer_obj.update_record("users", "name", "Bob", {"id": 1, "name": "Alice"})
            # -> 1
        """
        return self._fws_database_access_sqlite_viewer_database_obj.update_record(
            table_name=table_name,
            target_col=target_col,
            new_value=new_value,
            old_row_dict=old_row_dict,
        )

    def insert_record(
        self,
        table_name: str,
        alias: str,
        new_row_dict: dict[str, Any],
    ) -> int:
        """
        Summary:
            指定されたテーブルに1レコードを挿入します。
        Description:
            alias が "main" 以外の場合は修飾名（alias.table_name）へ整形した上で、DAO経由で挿入を実行します。
        Args:
            table_name: str - 挿入先のテーブル名。
            alias: str - データベースエイリアス名。
            new_row_dict: dict[str, Any] - 挿入するカラム名と値の辞書。
        Returns:
            int - 挿入された行数。
        Raises:
            RuntimeError: データベース未接続の場合。
            sqlite3.Error: INSERT文の実行に失敗した場合。
        Example:
            inserted = fws_business_sqlite_viewer_obj.insert_record("users", "main", {"name": "Alice"})
            # -> 1
        """
        full_table_name: str = f"{alias}.{table_name}" if alias != "main" else table_name
        return self._fws_database_access_sqlite_viewer_database_obj.insert_record(
            table_name=full_table_name,
            new_row_dict=new_row_dict,
        )

    def bulk_insert(
        self,
        table_name: str,
        alias: str,
        data: str,
        is_file: bool,
        delimiter: str,
        has_header: bool,
    ) -> int:
        """
        Summary:
            ファイルまたは文字列からデータを解析し、指定テーブルへバルクインサートします。
        Description:
            csv.reader を用いてCSV/TSVデータを解析し、DAOの execute_bulk_insert_rows へ渡して一括挿入します。
        Args:
            table_name: str - 挿入先のテーブル名。
            alias: str - データベースエイリアス名。
            data: str - ファイルパスまたは生データ文字列。
            is_file: bool - data がファイルパスかどうかのフラグ。
            delimiter: str - 区切り文字。
            has_header: bool - 先頭行がヘッダーであるかどうか。
        Returns:
            int - 挿入された行数。
        Raises:
            RuntimeError: データベース未接続の場合。
            FileNotFoundError: is_file=True で対象ファイルが存在しない場合。
            sqlite3.Error: 一括挿入SQLの実行に失敗した場合。
        Example:
            count = fws_business_sqlite_viewer_obj.bulk_insert("users", "main", "id,name\\n1,Alice", False, ",", True)
            # -> 1
        """
        if not self.is_connected():
            raise RuntimeError(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED)
            )

        stream_ctx: Any
        # 入力種別（ファイルパス / 直接文字列）を同じコンテキストマネージャ変数で受けて解析処理を共通化する
        if is_file:
            path_obj: Path = Path(data)
            if not fws_file.is_file(path_obj):
                raise FileNotFoundError(
                    fws_common_master.get_message(
                        fws_const_sqlite_viewer.MSG_ERR_FILE_NOT_FOUND,
                        [data],
                    )
                )
            stream_ctx = open(path_obj, "r", encoding="utf-8")
        else:
            stream_ctx = io.StringIO(data)

        with stream_ctx as f_handle:
            reader: Any = csv.reader(f_handle, delimiter=delimiter)
            first_row: list[str] | None = self._read_first_data_row(reader, has_header)
            if first_row is None:
                return 0

            return self._fws_database_access_sqlite_viewer_database_obj.execute_bulk_insert_rows(
                table_name=table_name,
                alias=alias,
                first_row=first_row,
                row_iterator=reader,
            )

    def validate_and_build_create_table_sql(
        self,
        table_name: str,
        alias: str,
        columns_data: list[fws_types_sqlite_viewer.CreateTableColumnInput],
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
            columns_data: list[fws_types_sqlite_viewer.CreateTableColumnInput] - 各カラム行の入力データリスト。
        Returns:
            tuple[bool, str, str] - (検証成功フラグ, 生成されたSQL文字列, エラー時警告メッセージ)。
        Example:
            ok, sql, msg = fws_business_sqlite_viewer_obj.validate_and_build_create_table_sql(
                "users",
                "main",
                [{"name": "id", "type": "INTEGER", "pk": True, "notnull": True, "default": ""}],
            )
            # -> (True, 'CREATE TABLE "users" (\\n    "id" INTEGER NOT NULL,\\n    PRIMARY KEY ("id")\\n);', '')
        """
        norm_table_name: str = table_name.strip()
        if not norm_table_name:
            return (
                False,
                "",
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                    [fws_const_sqlite_viewer.MSG_PARAM_TABLE_NAME],
                ),
            )

        if not columns_data:
            return (
                False,
                "",
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                    [fws_const_sqlite_viewer.MSG_PARAM_AT_LEAST_ONE_COLUMN],
                ),
            )

        columns_def: list[str] = []
        col_names_set: set[str] = set()
        pk_columns: list[str] = []

        for row_data in columns_data:
            col_name: str = row_data["name"].strip()
            if not col_name:
                return (
                    False,
                    "",
                    fws_common_master.get_message(
                        fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                        [fws_const_sqlite_viewer.MSG_PARAM_COLUMN_NAME],
                    ),
                )

            # SQLiteのカラム名大文字小文字非区別仕様に合わせて小文字化して重複判定する
            if col_name.lower() in col_names_set:
                return (
                    False,
                    "",
                    fws_common_master.get_message(
                        fws_const_sqlite_viewer.MSG_WARN_DUPLICATE_COLUMN,
                        [col_name],
                    ),
                )
            col_names_set.add(col_name.lower())

            col_type: str = row_data["type"].strip()
            if row_data["pk"]:
                pk_columns.append(f'"{col_name}"')

            col_default: str = row_data["default"].strip()
            col_sql: str = f'"{col_name}" {col_type}' if col_type else f'"{col_name}"'
            if row_data["notnull"]:
                col_sql += " NOT NULL"
            if col_default:
                col_sql += f" DEFAULT {self._format_default_value(col_default)}"

            columns_def.append(col_sql)

        # 複合主キーにも対応するため、列定義内ではなくテーブル制約として末尾に PRIMARY KEY 句を付与する
        if pk_columns:
            columns_def.append(f"PRIMARY KEY ({', '.join(pk_columns)})")

        columns_sql: str = ",\n    ".join(columns_def)
        if alias == "main":
            create_sql: str = f'CREATE TABLE "{norm_table_name}" (\n    {columns_sql}\n);'
        else:
            create_sql = f'CREATE TABLE "{alias}"."{norm_table_name}" (\n    {columns_sql}\n);'
        return (True, create_sql, "")

    def validate_bulk_insert_input(self, data: str, is_file: bool) -> tuple[bool, str]:
        """
        Summary:
            バルクインサート入力データのバリデーションを行います。
        Description:
            ファイル指定時はファイルパスの有無、テキスト指定時はテキストデータの有無を検証し、
            未入力の場合は対応する警告メッセージを返却します。
        Args:
            data: str - ファイルパスまたはテキストデータ文字列。
            is_file: bool - 入力ソースがファイル選択モードの場合は True。
        Returns:
            tuple[bool, str] - (検証成功フラグ, エラー時警告メッセージ)。
        Example:
            ok, msg = fws_business_sqlite_viewer_obj.validate_bulk_insert_input("", True)
            # -> (False, '取り込みファイルは必須入力です。')
        """
        if not data.strip():
            # 取り込みモードに応じて必須エラー時の項目名パラメータを切り替える
            param_id: str = (
                fws_const_sqlite_viewer.MSG_PARAM_IMPORT_FILE
                if is_file
                else fws_const_sqlite_viewer.MSG_PARAM_IMPORT_TEXT
            )
            return (
                False,
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                    [param_id],
                ),
            )
        return (True, "")

    def build_insert_row_dict(
        self,
        schema_list: list[fws_types_sqlite_viewer.TableSchemaRow],
        raw_values_dict: dict[str, str],
    ) -> dict[str, Any]:
        """
        Summary:
            レコード挿入用の行データ辞書を構築します。
        Description:
            スキーマ情報に基づき、PKかつINT系型のカラムで値が空文字の場合は
            SQLiteの自動採番を期待して挿入キーから除外し、それ以外のカラムは入力値を格納して返却します。
        Args:
            schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] - テーブルのスキーマ情報リスト。
            raw_values_dict: dict[str, str] - UI入力欄から取得したカラム名と入力文字列の辞書。
        Returns:
            dict[str, Any] - INSERT実行用のカラム名と値の辞書。
        Example:
            row = fws_business_sqlite_viewer_obj.build_insert_row_dict(
                [{"cid": 0, "name": "id", "type_name": "INTEGER", "notnull": 1, "dflt_value": None, "pk": 1}],
                {"id": ""},
            )
            # -> {}
        """
        new_row_dict: dict[str, Any] = {}
        for schema in schema_list:
            col_name: str = schema["name"]
            if col_name not in raw_values_dict:
                continue
            val: str = raw_values_dict[col_name]
            if val == "":
                # PKかつINT系型で空欄の場合はSQLiteのROWID/AUTOINCREMENT自動採番を発動させるため挿入キーから除外する
                if schema["pk"] > 0 and "INT" in schema["type_name"].upper():
                    continue
                new_row_dict[col_name] = ""
            else:
                new_row_dict[col_name] = val
        return new_row_dict
    #endregion

    #region Private Methods
    def _sync_attached_alias_order(self, actual_aliases: list[str]) -> None:
        """
        Summary:
            アタッチ済みデータベースエイリアスの表示順リストを実態に合わせて同期します。
        Description:
            _attached_alias_order から実在しないエイリアスを除外し、
            実在する未登録エイリアスを末尾へ補完して表示順リストを更新します。
        Args:
            actual_aliases: list[str] - 現在実在するアタッチ済みDBエイリアスのリスト。
        Returns:
            None - 戻り値なし。
        """
        synced_order: list[str] = [
            alias for alias in self._attached_alias_order if alias in actual_aliases
        ]
        for alias in actual_aliases:
            if alias not in synced_order:
                synced_order.append(alias)
        self._attached_alias_order = synced_order

    def _resolve_relative_file_path(self, file_path: str) -> Path:
        """
        Summary:
            source / load コマンドのファイルパスを解決します。
        Description:
            相対パスの場合は現在接続中のメインDBと同じディレクトリを基準に存在確認し、
            見つかった場合はその結合パスを返却します。
        Args:
            file_path: str - コマンドに記述されたファイルパス文字列。
        Returns:
            Path - 解決されたファイルPath。
        """
        path_obj: Path = Path(file_path)
        current_db_path: Path | None = (
            self._fws_database_access_sqlite_viewer_database_obj.get_current_db_path()
        )
        # 相対パス指定時はカレントディレクトリではなく接続中メインDBの配置ディレクトリ基準を優先探索する
        if not path_obj.is_absolute() and current_db_path is not None:
            candidate_path: Path = current_db_path.parent / path_obj
            if candidate_path.exists():
                return candidate_path
        return path_obj

    def _read_source_queries(self, file_path: str) -> list[str]:
        """
        Summary:
            source コマンドで指定されたSQLファイルを読み込み、個別クエリへ分割します。
        Description:
            ファイル存在確認を行った上でUTF-8として読み込み、_split_queries でクエリリストへ分割します。
        Args:
            file_path: str - 読み込むSQLファイルパス。
        Returns:
            list[str] - 分割されたSQL文のリスト。
        Raises:
            FileNotFoundError: 対象ファイルが存在しない場合。
        """
        path_obj: Path = self._resolve_relative_file_path(file_path)
        if not fws_file.is_file(path_obj):
            raise FileNotFoundError(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_FILE_NOT_FOUND,
                    [str(path_obj)],
                )
            )
        sub_sql: str = path_obj.read_text(encoding="utf-8")
        return self._split_queries(sub_sql)

    def _execute_load_command(
        self,
        cursor: Any,
        file_path: str,
        table_name: str,
        header_opt: str | None,
    ) -> int:
        """
        Summary:
            load コマンドを解析し、CSV/TSVファイルから対象テーブルへデータを一括挿入します。
        Description:
            ファイル存在確認、拡張子に基づく区切り文字判定、ヘッダー行スキップ処理を行い、
            DAOの execute_load_rows で一括挿入を実行します。
        Args:
            cursor: Any - 実行に使用するデータベースカーソル。
            file_path: str - 取り込み対象CSV/TSVファイルパス。
            table_name: str - 挿入先のテーブル名。
            header_opt: str | None - ヘッダー指定オプション（"with header" / "no header" / None）。
        Returns:
            int - 挿入された行数。
        Raises:
            FileNotFoundError: 対象ファイルが存在しない場合。
            sqlite3.Error: 一括挿入SQLの実行に失敗した場合。
        """
        path_obj: Path = self._resolve_relative_file_path(file_path)
        if not fws_file.is_file(path_obj):
            raise FileNotFoundError(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_FILE_NOT_FOUND,
                    [str(path_obj)],
                )
            )

        # 拡張子 .tsv のみタブ区切りとし、ヘッダー指定省略時はヘッダーありを既定とする
        delimiter: str = "\t" if path_obj.suffix.lower() == ".tsv" else ","
        has_header: bool = not (header_opt is not None and header_opt.lower() == "no header")
        with open(path_obj, "r", encoding="utf-8") as f_handle:
            reader: Any = csv.reader(f_handle, delimiter=delimiter)
            first_row: list[str] | None = self._read_first_data_row(reader, has_header)
            if first_row is None:
                return 0

            return self._fws_database_access_sqlite_viewer_database_obj.execute_load_rows(
                cursor=cursor,
                table_name=table_name,
                first_row=first_row,
                row_iterator=reader,
            )

    def _read_first_data_row(self, reader: Any, has_header: bool) -> list[str] | None:
        """
        Summary:
            CSV/TSVリーダーからヘッダーをスキップし、先頭データ行を取得します。
        Description:
            has_header が True の場合は先頭行を読み飛ばした上で次のデータ行を取得します。
            データ行が存在しない場合は None を返却します。
        Args:
            reader: Any - csv.reader イテレータオブジェクト。
            has_header: bool - 先頭行がヘッダーである場合は True。
        Returns:
            list[str] | None - 先頭データ行リスト（データなし時は None）。
        """
        # 先頭行でプレースホルダー数を決めるため、ヘッダースキップ後の最初のデータ行のみ先読みする
        if has_header:
            try:
                next(reader)
            except StopIteration:
                return None

        try:
            return list(next(reader))
        except StopIteration:
            return None

    def _split_queries(self, sql_script: str) -> list[str]:
        """
        Summary:
            クエリ文字列をセミコロンで分割します。
        Description:
            クォート文字列（'...' / "..."）およびSQLコメント（-- ... / /* ... */）内の
            セミコロンやクォート記号では誤分割・状態反転しないように個別のSQL文へ分割します。
        Args:
            sql_script: str - 分割するSQL文字列全体。
        Returns:
            list[str] - 分割された個別のSQL文のリスト（空文字除外）。
        """
        queries: list[str] = []
        current_query: list[str] = []
        in_single_quote: bool = False
        in_double_quote: bool = False
        in_line_comment: bool = False
        in_block_comment: bool = False
        index: int = 0
        length: int = len(sql_script)

        # クォートおよびコメントの開閉状態を追跡し、リテラルやコメント内の ';'・クォートで誤分割しないようにする
        while index < length:
            char: str = sql_script[index]
            next_char: str = sql_script[index + 1] if index + 1 < length else ""

            if in_line_comment:
                current_query.append(char)
                if char == "\n":
                    in_line_comment = False
                index += 1
                continue

            if in_block_comment:
                if char == "*" and next_char == "/":
                    current_query.append("*/")
                    in_block_comment = False
                    index += 2
                else:
                    current_query.append(char)
                    index += 1
                continue

            if not in_single_quote and not in_double_quote:
                if char == "-" and next_char == "-":
                    current_query.append("--")
                    in_line_comment = True
                    index += 2
                    continue
                if char == "/" and next_char == "*":
                    current_query.append("/*")
                    in_block_comment = True
                    index += 2
                    continue

            if char == "'" and not in_double_quote:
                in_single_quote = not in_single_quote
                current_query.append(char)
            elif char == '"' and not in_single_quote:
                in_double_quote = not in_double_quote
                current_query.append(char)
            elif char == ";" and not in_single_quote and not in_double_quote:
                queries.append("".join(current_query).strip())
                current_query = []
            else:
                current_query.append(char)
            index += 1

        if current_query:
            queries.append("".join(current_query).strip())

        return [q for q in queries if q]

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
