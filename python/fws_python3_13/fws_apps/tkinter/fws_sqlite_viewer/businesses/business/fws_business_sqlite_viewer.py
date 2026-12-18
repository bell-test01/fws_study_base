"""
Summary:
    SQLite Viewer ビジネスロジックモジュール。
Description:
    Database Access層を呼び出し、DB接続・クエリ解析・複数クエリ実行・CSV/TSVインポート・
    スキーマおよびDDL取得などの業務ロジックを実行します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import csv
import io
from pathlib import Path
import re
import time
from typing import Any

from fws_lib.general import fws_file

from fws_apps.tkinter.fws_sqlite_viewer.businesses.database_access import (
    fws_database_access_sqlite_viewer_database,
)
from fws_apps.tkinter.fws_sqlite_viewer.businesses.entity import (
    fws_entity_sqlite_viewer_query_result,
    fws_entity_sqlite_viewer_table_schema,
)
from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsBusinessSqliteViewer:
    """
    Summary:
        データベース操作を担うビジネスロジッククラス。
    Description:
        DAO（FwsDatabaseAccessSqliteViewerDatabase）を保持し、DB接続制御、
        CSV/TSVデータ解析、独自コマンド（source / load）を含む複数SQLの実行制御を提供します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            SQLiteデータベースアクセス用DAOインスタンスを生成・保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_database_access_sqlite_viewer_database_obj: (
            fws_database_access_sqlite_viewer_database.FwsDatabaseAccessSqliteViewerDatabase
        ) = fws_database_access_sqlite_viewer_database.FwsDatabaseAccessSqliteViewerDatabase()
        """fws_database_access_sqlite_viewer_database.FwsDatabaseAccessSqliteViewerDatabase - DBアクセスDAOオブジェクト"""
    #endregion

    #region Public Methods
    def connect(self, db_path: str) -> None:
        """
        Summary:
            指定されたパスのSQLiteデータベースに接続します。
        Description:
            DAO経由で既存接続を閉じた上で新しいデータベースへ接続します。
        Args:
            db_path: str - データベースファイルのパス文字列。
        Returns:
            None - 戻り値なし。
        """
        self._fws_database_access_sqlite_viewer_database_obj.connect(db_path)

    def close(self) -> None:
        """
        Summary:
            データベース接続を閉じます。
        Description:
            DAO経由で現在のコネクションをクローズします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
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
        """
        return self._fws_database_access_sqlite_viewer_database_obj.is_connected()

    def get_tables(self) -> dict[str, dict[str, list[str]]]:
        """
        Summary:
            接続されているすべてのデータベース内のテーブルおよびビュー一覧を取得します。
        Description:
            DAOから各DBのテーブル・ビュー階層辞書を取得して返却します。
        Args:
            なし
        Returns:
            dict[str, dict[str, list[str]]] - エイリアス別テーブル・ビュー一覧辞書。
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_tables_and_views()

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
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_database_list()

    def attach_db(self, db_path: str, alias: str) -> None:
        """
        Summary:
            指定されたデータベースを現在の接続へアタッチします。
        Description:
            DAO経由で ATTACH DATABASE 文を発行します。
        Args:
            db_path: str - データベースファイルパス。
            alias: str - アタッチ時のエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        self._fws_database_access_sqlite_viewer_database_obj.attach_database(db_path, alias)

    def detach_db(self, alias: str) -> None:
        """
        Summary:
            指定されたエイリアスのデータベースをデタッチします。
        Description:
            DAO経由で DETACH DATABASE 文を実行（"main" の場合はクローズ）します。
        Args:
            alias: str - デタッチするエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        self._fws_database_access_sqlite_viewer_database_obj.detach_database(alias)

    def get_table_schema(
        self,
        table_name: str,
        alias: str = "main",
    ) -> list[fws_entity_sqlite_viewer_table_schema.FwsEntitySqliteViewerTableSchema]:
        """
        Summary:
            指定されたテーブルのスキーマ情報を取得します。
        Description:
            DAO経由でテーブルのカラムスキーマEntityリストを取得します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            list[fws_entity_sqlite_viewer_table_schema.FwsEntitySqliteViewerTableSchema] - スキーマEntityリスト。
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_table_schema(table_name, alias)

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
            str - CREATE TABLE 文。取得できない場合は空文字。
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_table_ddl(table_name, alias)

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
        """
        return self._fws_database_access_sqlite_viewer_database_obj.select_related_ddl(table_name, alias)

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
        """
        if not self.is_connected():
            raise RuntimeError(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED))

        stream_ctx: Any
        # 入力種別（ファイルパス / 直接文字列）を同じコンテキストマネージャ変数で受けて解析処理を共通化する
        if is_file:
            path_obj: Path = Path(data)
            if not fws_file.is_file(path_obj):
                raise FileNotFoundError(
                    fws_const_sqlite_viewer.get_message(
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
            table_name: str - 更新対象のテーブル名。
            target_col: str - 更新するカラム名。
            new_value: Any - 新しい値。
            old_row_dict: dict[str, Any] - 更新前レコードのカラム名と値の辞書。
        Returns:
            int - 更新された行数。
        """
        return self._fws_database_access_sqlite_viewer_database_obj.update_record(
            table_name=table_name,
            target_col=target_col,
            new_value=new_value,
            old_row_dict=old_row_dict,
        )

    def insert_record(self, table_name: str, new_row_dict: dict[str, Any]) -> int:
        """
        Summary:
            指定されたテーブルに1レコードを挿入します。
        Description:
            DAO経由でレコードを挿入し、挿入件数を返却します。
        Args:
            table_name: str - 挿入先のテーブル名。
            new_row_dict: dict[str, Any] - 挿入するカラム名と値の辞書。
        Returns:
            int - 挿入された行数。
        """
        return self._fws_database_access_sqlite_viewer_database_obj.insert_record(
            table_name=table_name,
            new_row_dict=new_row_dict,
        )

    def execute_query(
        self,
        sql_query: str,
    ) -> fws_entity_sqlite_viewer_query_result.FwsEntitySqliteViewerQueryResult:
        """
        Summary:
            任意のSQLクエリ（複数クエリ・source/loadコマンド対応）を実行します。
        Description:
            セミコロン区切りの複数クエリおよび独自コマンド（source / load）を順番に実行し、
            最後に実行されたSELECT系の結果行とすべてのクエリの実行履歴をEntityで返却します。
            エラー発生時はトランザクション全体をロールバックしてエラーメッセージを返却します。
        Args:
            sql_query: str - 実行するSQL文。
        Returns:
            fws_entity_sqlite_viewer_query_result.FwsEntitySqliteViewerQueryResult - クエリ実行結果Entity。
        """
        result_entity: fws_entity_sqlite_viewer_query_result.FwsEntitySqliteViewerQueryResult = (
            fws_entity_sqlite_viewer_query_result.FwsEntitySqliteViewerQueryResult()
        )

        if not self.is_connected():
            result_entity.error_message = fws_const_sqlite_viewer.get_message(
                fws_const_sqlite_viewer.MSG_ERR_NOT_CONNECTED
            )
            return result_entity

        queries: list[str] = self._split_queries(sql_query)
        if not queries:
            result_entity.error_message = fws_const_sqlite_viewer.get_message(
                fws_const_sqlite_viewer.MSG_ERR_EMPTY_QUERY
            )
            return result_entity

        start_time: float = time.perf_counter()
        cursor: Any = self._fws_database_access_sqlite_viewer_database_obj.open_query_cursor()

        last_columns: list[str] = []
        last_rows: list[tuple[Any, ...]] = []
        last_select_query: str = ""
        last_rowcount: int = 0
        has_select_result: bool = False

        try:
            # sourceコマンドによる外部SQLの動的展開・先頭差し込みを許容するためキューとして順次処理する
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
                    # loadは更新系扱いのため履歴・影響行数のみ更新し、直前のSELECT結果は保持する
                    last_rowcount = load_count
                    result_entity.execution_history.append((q, load_count))
                    continue

                columns, rows, rowcount = (
                    self._fws_database_access_sqlite_viewer_database_obj.execute_statement(cursor, q)
                )
                # 結果セットを返す文（SELECT等）があれば最後の結果セットを画面表示対象として上書き保持する
                if columns:
                    last_columns = columns
                    last_rows = rows
                    has_select_result = True
                    last_select_query = q
                    result_entity.execution_history.append((q, len(last_rows)))
                else:
                    last_rowcount = rowcount
                    result_entity.execution_history.append((q, rowcount))

            # 全クエリの実行が完了した段階でのみ一括コミットし、原子性を保証する
            self._fws_database_access_sqlite_viewer_database_obj.commit()

            if has_select_result:
                result_entity.columns = last_columns
                result_entity.rows = last_rows
                result_entity.rowcount = len(last_rows)
                result_entity.executed_select_sql = last_select_query
            else:
                result_entity.rowcount = last_rowcount

        except Exception as exc:
            result_entity.error_message = str(exc)
            # 途中の1文または独自コマンドで失敗した場合は全体を取り消す
            self._fws_database_access_sqlite_viewer_database_obj.rollback()
        finally:
            self._fws_database_access_sqlite_viewer_database_obj.close_cursor(cursor)

        end_time: float = time.perf_counter()
        result_entity.execution_time_ms = (end_time - start_time) * 1000.0
        return result_entity
    #endregion

    #region Private Methods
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
        current_db_path: Path | None = self._fws_database_access_sqlite_viewer_database_obj.get_current_db_path()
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
        """
        path_obj: Path = self._resolve_relative_file_path(file_path)
        if not fws_file.is_file(path_obj):
            raise FileNotFoundError(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_FILE_NOT_FOUND,
                    [str(path_obj)],
                )
            )
        sub_sql: str = path_obj.read_text(encoding="utf-8")
        if not sub_sql.strip():
            return []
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
        """
        path_obj: Path = self._resolve_relative_file_path(file_path)
        if not fws_file.is_file(path_obj):
            raise FileNotFoundError(
                fws_const_sqlite_viewer.get_message(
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
            シングルクォーテーションまたはダブルクォーテーションに囲まれたセミコロンは
            区切り文字として扱わず、個別のSQL文のリストへ分割します。
        Args:
            sql_script: str - 分割するSQL文字列全体。
        Returns:
            list[str] - 分割された個別のSQL文のリスト（空文字除外）。
        """
        queries: list[str] = []
        current_query: list[str] = []
        in_single_quote: bool = False
        in_double_quote: bool = False

        # リテラル（'...'）および識別子（"..."）のクォート開閉状態を追跡し、クォート内のセミコロンを無視して分割する
        for char in sql_script:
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

        if current_query:
            last_query: str = "".join(current_query).strip()
            if last_query:
                queries.append(last_query)

        return [q for q in queries if q]
    #endregion
#endregion
