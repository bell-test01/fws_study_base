"""
Summary:
    SQLite Viewer メイン画面ロジックモジュール。
Description:
    Business層を呼び出して得られたEntityをUI層向けの辞書・基本型へ変換し、
    テーブル名抽出や再作成スクリプト組み立て等の画面向けデータ加工処理を提供します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
from pathlib import Path
import re
from typing import Any

from fws_apps.tkinter.fws_sqlite_viewer.businesses.business import fws_business_sqlite_viewer
from fws_apps.tkinter.fws_sqlite_viewer.businesses.entity import (
    fws_entity_sqlite_viewer_query_result,
    fws_entity_sqlite_viewer_table_schema,
)
from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsLogicSqliteViewer:
    """
    Summary:
        SQLiteビューアーのメイン画面ロジッククラス。
    Description:
        Business層を呼び出し、取得結果をView/Event層向けの辞書・リスト形式へ変換して返却します。
        UIコンポーネントには依存しません。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ビジネスロジッククラスのインスタンスを生成・保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_business_sqlite_viewer_obj: fws_business_sqlite_viewer.FwsBusinessSqliteViewer = (
            fws_business_sqlite_viewer.FwsBusinessSqliteViewer()
        )
        """fws_business_sqlite_viewer.FwsBusinessSqliteViewer - ビジネスロジックオブジェクト"""
        self._attached_alias_order: list[str] = []
        """list[str] - アタッチ済みデータベースエイリアスの表示順リスト"""
    #endregion

    #region Public Methods
    def load_db(self, db_path: str) -> dict[str, dict[str, list[str]]]:
        """
        Summary:
            データベースに接続し、テーブルおよびビュー一覧を取得します。
        Description:
            過去の並び順をクリアした上でBusiness層の connect を呼び出し、get_tables の結果を返却します。
        Args:
            db_path: str - データベースファイルパス。
        Returns:
            dict[str, dict[str, list[str]]] - エイリアス別テーブル・ビュー一覧辞書。
        """
        self._attached_alias_order.clear()
        self._fws_business_sqlite_viewer_obj.connect(db_path)
        return self.get_tables()

    def close_db(self) -> None:
        """
        Summary:
            データベース接続をクローズします。
        Description:
            アタッチ済みDBの並び順をクリアし、Business層の close を呼び出して現在のDB接続を終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._attached_alias_order.clear()
        self._fws_business_sqlite_viewer_obj.close()

    def is_connected(self) -> bool:
        """
        Summary:
            データベースに接続されているかを返却します。
        Description:
            Business層の is_connected の結果を返却します。
        Args:
            なし
        Returns:
            bool - 接続中の場合は True、未接続の場合は False。
        """
        return self._fws_business_sqlite_viewer_obj.is_connected()

    def get_tables(self) -> dict[str, dict[str, list[str]]]:
        """
        Summary:
            接続中データベースのテーブルおよびビュー一覧を取得します。
        Description:
            Business層の get_tables を呼び出して取得した辞書を、main 先頭および _attached_alias_order 順に並べ替えて返却します。
        Args:
            なし
        Returns:
            dict[str, dict[str, list[str]]] - エイリアス別テーブル・ビュー一覧辞書。
        """
        raw_tables: dict[str, dict[str, list[str]]] = self._fws_business_sqlite_viewer_obj.get_tables()
        if not raw_tables:
            return {}

        actual_attached: list[str] = [alias for alias in raw_tables if alias != "main"]
        self._sync_attached_alias_order(actual_attached)

        # mainを先頭に固定し、アタッチ済みDBは画面上の表示順リストに従って並べ替える
        ordered_tables: dict[str, dict[str, list[str]]] = {}
        if "main" in raw_tables:
            ordered_tables["main"] = raw_tables["main"]
        for alias in self._attached_alias_order:
            if alias in raw_tables:
                ordered_tables[alias] = raw_tables[alias]
        return ordered_tables

    def get_database_list(self) -> list[tuple[Any, ...]]:
        """
        Summary:
            接続・アタッチされている全データベースの一覧を取得します。
        Description:
            Business層の get_database_list を呼び出して PRAGMA database_list の結果を返却します。
        Args:
            なし
        Returns:
            list[tuple[Any, ...]] - (seq, name, file) のタプルリスト。
        """
        return self._fws_business_sqlite_viewer_obj.get_database_list()

    def save_connected_session(self) -> None:
        """
        Summary:
            現在接続中のメインDBおよびアタッチDB情報をセッションへ保存します。
        Description:
            未接続時は空の接続情報、接続時は PRAGMA database_list から main と各アタッチDBを抽出し、
            _attached_alias_order に沿った順序で定数モジュールの save_connected_dbs を通じて session.json を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self.is_connected():
            fws_const_sqlite_viewer.save_connected_dbs(None, [])
            return

        db_list: list[tuple[Any, ...]] = self.get_database_list()
        main_db: str | None = None
        attached_map: dict[str, str] = {}
        for _seq, name, file_path in db_list:
            if name == "main":
                main_db = str(file_path) if file_path else None
            # SQLite組み込みのtempスキーマやファイルパスのないインメモリDBは保存対象外とする
            elif name != "temp" and file_path:
                attached_map[str(name)] = str(file_path)

        self._sync_attached_alias_order(list(attached_map.keys()))
        attached_dbs: list[dict[str, str]] = [
            {"alias": alias, "path": attached_map[alias]}
            for alias in self._attached_alias_order
        ]

        fws_const_sqlite_viewer.save_connected_dbs(main_db, attached_dbs)

    def attach_db(self, db_path: str, alias: str | None = None) -> str:
        """
        Summary:
            追加のデータベースをアタッチし、使用されたエイリアス名を返却します。
        Description:
            同一ファイルが既にアタッチされている場合はエラーを送出します。
            alias 未指定時はファイル名から安全な一意エイリアスを生成してアタッチし、表示順リストへ追加します。
        Args:
            db_path: str - アタッチ対象DBファイルパス。
            alias: str | None - 明示指定するエイリアス名（自動決定時は None）。
        Returns:
            str - 決定されたデータベースエイリアス名。
        """
        abs_db_path: Path = Path(db_path).resolve()
        database_list: list[tuple[Any, ...]] = self.get_database_list()

        # 同一DBファイルの二重アタッチを解決済み絶対パス比較で防止する
        for _seq, db_name, db_file in database_list:
            if db_file and Path(str(db_file)).resolve() == abs_db_path:
                raise ValueError(
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_ERR_ALREADY_ATTACHED,
                        [str(db_name)],
                    )
                )

        final_alias: str = alias or ""
        if not final_alias:
            # ファイル名からSQL識別子として安全な英数字・アンダースコアのみのエイリアスを自動生成する
            stem: str = abs_db_path.stem
            safe_name: str = re.sub(r"[^a-zA-Z0-9_]", "_", stem)
            if not safe_name:
                safe_name = "db"
            elif safe_name[0].isdigit():
                safe_name = "db_" + safe_name

            # 既存エイリアスとの衝突を避けるため、重複時は連番サフィックスを付与する
            existing_aliases: list[str] = [str(name) for _seq, name, _file in database_list]
            final_alias = safe_name
            counter: int = 1
            while final_alias in existing_aliases:
                final_alias = f"{safe_name}_{counter}"
                counter += 1

        self._fws_business_sqlite_viewer_obj.attach_db(db_path, final_alias)
        if final_alias not in self._attached_alias_order:
            self._attached_alias_order.append(final_alias)
        return final_alias

    def detach_db(self, alias: str) -> None:
        """
        Summary:
            指定エイリアスのデータベースをデタッチします。
        Description:
            Business層の detach_db を呼び出してアタッチ解除（またはmain終了）を行い、表示順リストを更新します。
        Args:
            alias: str - データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        self._fws_business_sqlite_viewer_obj.detach_db(alias)
        if alias == "main":
            self._attached_alias_order.clear()
        elif alias in self._attached_alias_order:
            self._attached_alias_order.remove(alias)

    def reorder_attached_dbs(self, ordered_aliases: list[str]) -> None:
        """
        Summary:
            アタッチ済みデータベースの表示順を更新し、セッションへ即時保存します。
        Description:
            実在するアタッチ済みDBエイリアス一覧を基準に指定順序を正規化して _attached_alias_order を更新し、
            save_connected_session を呼び出して session.json へ保存します。
        Args:
            ordered_aliases: list[str] - 並び替え後のエイリアス名リスト。
        Returns:
            None - 戻り値なし。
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
        self.save_connected_session()

    def read_table_schema(self, table_name: str, alias: str = "main") -> list[dict[str, Any]]:
        """
        Summary:
            指定されたテーブルのスキーマ情報を辞書リストとして取得します。
        Description:
            Business層から取得したスキーマEntityリストをUI表示用の辞書リストへ変換して返却します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            list[dict[str, Any]] - カラムスキーマ情報辞書のリスト。
        """
        fws_entity_sqlite_viewer_table_schema_list: list[
            fws_entity_sqlite_viewer_table_schema.FwsEntitySqliteViewerTableSchema
        ] = self._fws_business_sqlite_viewer_obj.get_table_schema(table_name, alias)
        return [
            {
                "cid": fws_entity_sqlite_viewer_table_schema_obj.cid,
                "name": fws_entity_sqlite_viewer_table_schema_obj.name,
                "type_name": fws_entity_sqlite_viewer_table_schema_obj.type_name,
                "notnull": fws_entity_sqlite_viewer_table_schema_obj.notnull,
                "dflt_value": fws_entity_sqlite_viewer_table_schema_obj.dflt_value,
                "pk": fws_entity_sqlite_viewer_table_schema_obj.pk,
            }
            for fws_entity_sqlite_viewer_table_schema_obj in fws_entity_sqlite_viewer_table_schema_list
        ]

    def run_query(self, sql: str) -> dict[str, Any]:
        """
        Summary:
            入力されたSQLを実行し、結果を辞書形式で返却します。
        Description:
            Business層の execute_query を呼び出し、返却されたEntityをEvent/View層向けの辞書へ変換します。
        Args:
            sql: str - 実行するSQL文字列。
        Returns:
            dict[str, Any] - 実行結果を格納した辞書。
        """
        fws_entity_sqlite_viewer_query_result_obj: (
            fws_entity_sqlite_viewer_query_result.FwsEntitySqliteViewerQueryResult
        ) = self._fws_business_sqlite_viewer_obj.execute_query(sql)
        return {
            "columns": fws_entity_sqlite_viewer_query_result_obj.columns,
            "rows": fws_entity_sqlite_viewer_query_result_obj.rows,
            "rowcount": fws_entity_sqlite_viewer_query_result_obj.rowcount,
            "error_message": fws_entity_sqlite_viewer_query_result_obj.error_message,
            "execution_time_ms": fws_entity_sqlite_viewer_query_result_obj.execution_time_ms,
            "execution_history": fws_entity_sqlite_viewer_query_result_obj.execution_history,
            "executed_select_sql": fws_entity_sqlite_viewer_query_result_obj.executed_select_sql,
            "is_success": fws_entity_sqlite_viewer_query_result_obj.is_success,
        }

    def update_record(
        self,
        table_name: str,
        target_col: str,
        new_value: Any,
        old_row_dict: dict[str, Any],
    ) -> int:
        """
        Summary:
            指定テーブルの1レコードを更新します。
        Description:
            Business層の update_record を呼び出して更新を実行し、更新件数を返却します。
        Args:
            table_name: str - 更新対象のテーブル名。
            target_col: str - 更新するカラム名。
            new_value: Any - 新しい値。
            old_row_dict: dict[str, Any] - 更新前レコードのカラム名と値の辞書。
        Returns:
            int - 更新された行数。
        """
        return self._fws_business_sqlite_viewer_obj.update_record(
            table_name,
            target_col,
            new_value,
            old_row_dict,
        )

    def insert_record(
        self,
        table_name: str,
        alias: str,
        new_row_dict: dict[str, Any],
    ) -> int:
        """
        Summary:
            指定テーブルに1レコードを挿入します。
        Description:
            エイリアスとテーブル名から修飾名を生成し、Business層の insert_record を実行します。
        Args:
            table_name: str - 挿入先のテーブル名。
            alias: str - データベースエイリアス名。
            new_row_dict: dict[str, Any] - 挿入するカラム名と値の辞書。
        Returns:
            int - 挿入された行数。
        """
        full_table_name: str = f"{alias}.{table_name}" if alias != "main" else table_name
        return self._fws_business_sqlite_viewer_obj.insert_record(full_table_name, new_row_dict)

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
            指定テーブルへCSV/TSVデータの一括挿入（バルクインサート）を実行します。
        Description:
            Business層の bulk_insert へ引数をそのまま委譲し、挿入された行数を返却します。
        Args:
            table_name: str - 挿入先テーブル名。
            alias: str - 対象データベースエイリアス名。
            data: str - ファイルパスまたはテキストデータ文字列。
            is_file: bool - data がファイルパスである場合は True。
            delimiter: str - 区切り文字。
            has_header: bool - 先頭行がヘッダーである場合は True。
        Returns:
            int - 挿入された行数。
        """
        return self._fws_business_sqlite_viewer_obj.bulk_insert(
            table_name=table_name,
            alias=alias,
            data=data,
            is_file=is_file,
            delimiter=delimiter,
            has_header=has_header,
        )

    def extract_table_name_from_sql(self, sql: str) -> tuple[str, str] | None:
        """
        Summary:
            SELECT文からテーブル名とエイリアスを抽出します。
        Description:
            単純な SELECT ... FROM <table> 文を正規表現で解析し、(alias, table_name) のタプルを返却します。
            クォート済み識別子にも対応し、解析できない場合は None を返却します。
        Args:
            sql: str - 解析対象のSQL文字列。
        Returns:
            tuple[str, str] | None - (alias, table_name) のタプル（解析不可時は None）。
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
        alias: str = "main"
        table_name: str = full_table_name
        if "." in full_table_name:
            alias, table_name = full_table_name.split(".", 1)
        return (alias, table_name)

    def generate_select_top_500_sql(self, table_name: str, alias: str) -> str:
        """
        Summary:
            指定テーブルの上位500件を取得するSELECT文を生成します。
        Description:
            エイリアスおよびテーブル名をダブルクォートで囲み、LIMIT 500 のSELECT文を返却します。
        Args:
            table_name: str - テーブル名。
            alias: str - データベースエイリアス名。
        Returns:
            str - 生成されたSELECT SQL文字列。
        """
        return f'SELECT * FROM "{alias}"."{table_name}" LIMIT 500;'

    def generate_recreate_script(self, table_name: str, alias: str = "main") -> str:
        """
        Summary:
            テーブル再作成スクリプトを生成します。
        Description:
            対象テーブルのスキーマ、CREATE TABLE DDL、および関連インデックス・トリガーDDLを取得し、
            一時テーブル退避・再作成・データ移行を含むトランザクションSQLスクリプトを組み立てます。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - データベースエイリアス名（デフォルト: "main"）。
        Returns:
            str - 生成されたSQLスクリプト文字列（生成不可時は空文字）。
        """
        schemas: list[dict[str, Any]] = self.read_table_schema(table_name, alias)
        if not schemas:
            return ""

        col_names: list[str] = [str(schema["name"]) for schema in schemas]
        col_name_str: str = ",\n    ".join(col_names)

        table_ddl: str = self._fws_business_sqlite_viewer_obj.get_table_ddl(table_name, alias)
        related_ddls: list[str] = self._fws_business_sqlite_viewer_obj.get_related_ddl(table_name, alias)
        if not table_ddl:
            return ""

        full_table_name: str = f"{alias}.{table_name}" if alias != "main" else table_name
        # sqlite_master 内のDDLは修飾名を含まないため、main以外のアタッチDBでは CREATE 直後へ alias. を挿入する
        if alias != "main":
            pattern: re.Pattern[str] = re.compile(
                r"^(CREATE\s+(?:TEMP\s+|TEMPORARY\s+|UNIQUE\s+)?(?:TABLE|INDEX|TRIGGER)\s+(?:IF\s+NOT\s+EXISTS\s+)?)",
                re.IGNORECASE,
            )
            table_ddl = pattern.sub(r"\1" + f"{alias}.", table_ddl, count=1)
            related_ddls = [pattern.sub(r"\1" + f"{alias}.", ddl, count=1) for ddl in related_ddls]

        related_ddl_str: str = "\n".join([f"{ddl};" for ddl in related_ddls])
        if related_ddl_str:
            related_ddl_str = "\n" + related_ddl_str + "\n"

        # 一時テーブル退避 → 旧テーブル削除 → 新DDL/関連DDL再作成 → 全カラム指定復元を1トランザクションで組み立てる
        return (
            f"BEGIN TRANSACTION;\n\n"
            f"DROP TABLE IF EXISTS temp.temp_{table_name};\n"
            f"CREATE TEMP TABLE temp_{table_name} AS \n"
            f"SELECT * FROM {full_table_name};\n\n"
            f"DROP TABLE {full_table_name};\n"
            f"{table_ddl};{related_ddl_str}\n"
            f"INSERT INTO {full_table_name} \n"
            f"SELECT\n"
            f"    {col_name_str}\n"
            f"FROM\n"
            f"    temp_{table_name};\n\n"
            f"COMMIT;"
        )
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
    #endregion
#endregion
