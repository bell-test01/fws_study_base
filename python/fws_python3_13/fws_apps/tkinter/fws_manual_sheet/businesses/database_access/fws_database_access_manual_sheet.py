"""
Summary:
    手順書シート管理アプリケーションのデータアクセスモジュール。
Description:
    manual_sheets テーブルの初期化、種別別一覧検索、詳細取得、
    新規登録、上書き更新、および論理削除の SQL 実行を担当します。
Attachment:
    data/init_db.sql
Version:
    0.7.0.0
"""
#region imports
from pathlib import Path
import sqlite3
from typing import Any

from fws_lib.general import fws_file
from fws_lib.general import fws_sqlite
#endregion


#region classes
class FwsDatabaseAccessManualSheet:
    """
    Summary:
        手順書シートデータの SQLite アクセス専門クラス。
    Description:
        SQLite データベースへの接続、DDL 実行、および manual_sheets テーブルに対する
        検索・登録・更新処理を提供します。
    Example:
        fws_database_access_manual_sheet_obj = FwsDatabaseAccessManualSheet(db_path, init_sql_path)
        # -> <FwsDatabaseAccessManualSheet instance>
    """

    #region Constructor
    def __init__(self, db_path: Path, init_sql_path: Path) -> None:
        """
        Summary:
            データベースパスおよび初期化SQLパスを保持して初期化します。
        Description:
            データアクセス対象となる SQLite ファイルパスと DDL スクリプトパスをインスタンス変数へ設定します。
        Args:
            db_path: Path - SQLite データベースファイルパス。
            init_sql_path: Path - テーブル初期化用 SQL ファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj = FwsDatabaseAccessManualSheet(db_path, init_sql_path)
            # -> <FwsDatabaseAccessManualSheet instance>
        """
        self._db_path: Path = db_path
        """Path - SQLiteデータベースファイルパス"""
        self._init_sql_path: Path = init_sql_path
        """Path - 初期化用SQLファイルパス"""
    #endregion

    #region Public Methods
    def initialize_db(self) -> None:
        """
        Summary:
            初期化用 SQL を読み込み、テーブルを作成します。
        Description:
            init_db.sql の内容をすべて読み込み、FwsSqlite 経由で DDL スクリプトを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.initialize_db()
            # -> manual_sheets テーブルが初期化される
        """
        ddl_sql: str = fws_file.read_text_all(self._init_sql_path)
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_script(ddl_sql)

    def select_manuals_by_type(self, keyword: str, sheet_type: str) -> list[dict[str, Any]]:
        """
        Summary:
            未削除の手順書を指定種別およびキーワードで検索します。
        Description:
            シート種別と、タイトル・検索テキスト・メモの部分一致条件で絞り込み、
            タイトル昇順・ID昇順で返却します。
        Args:
            keyword: str - 検索キーワード（空文字時は全件対象）。
            sheet_type: str - シート種別コード（TEMPLATE / EXECUTION）。
        Returns:
            list[dict[str, Any]] - 検索結果の手順書サマリ辞書リスト。
        Example:
            rows = fws_database_access_manual_sheet_obj.select_manuals_by_type("", "TEMPLATE")
            # -> [{"manual_id": "M2026...", "title": "手順書A", ...}]
        """
        sql_text: str = """
            SELECT manual_id, title, sheet_type, source_manual_id, created_at, updated_at
            FROM manual_sheets
            WHERE is_deleted = 0
              AND sheet_type = ?
              AND (
                  ? = ''
                  OR title LIKE '%' || ? || '%'
                  OR search_text LIKE '%' || ? || '%'
                  OR memo LIKE '%' || ? || '%'
              )
            ORDER BY title ASC, manual_id ASC
        """
        params: tuple[str, str, str, str, str] = (
            sheet_type,
            keyword,
            keyword,
            keyword,
            keyword,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [dict(row) for row in rows]

    def select_manual_by_id(self, manual_id: str) -> dict[str, Any]:
        """
        Summary:
            指定された manual_id の未削除手順書を1件取得します。
        Description:
            対象 manual_id かつ未削除レコードを取得し、辞書化して返却します。
            該当レコードが存在しない場合は ValueError を送出します。
        Args:
            manual_id: str - 取得対象の手順書ID。
        Returns:
            dict[str, Any] - 取得された手順書レコード辞書。
        Example:
            record = fws_database_access_manual_sheet_obj.select_manual_by_id("M20260101_0001")
            # -> {"manual_id": "M20260101_0001", "title": "手順書A", "memo": "", ...}
        """
        sql_text: str = """
            SELECT
                manual_id,
                title,
                sheet_type,
                source_manual_id,
                search_text,
                sheet_json,
                memo,
                created_at,
                updated_at
            FROM manual_sheets
            WHERE manual_id = ?
              AND is_deleted = 0
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(sql_text, (manual_id,))
        if row is None:
            raise ValueError(f"対象の手順書が見つかりません: {manual_id}")
        return dict(row)

    def insert_manual(self, record: dict[str, Any]) -> None:
        """
        Summary:
            手順書レコードを新規登録します。
        Description:
            名前付きパラメータを用いて manual_sheets テーブルへ 1 件分のレコードを挿入します。
        Args:
            record: dict[str, Any] - 登録する手順書レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.insert_manual(record)
            # -> manual_sheets テーブルへ1件登録される
        """
        sql_text: str = """
            INSERT INTO manual_sheets (
                manual_id,
                title,
                sheet_type,
                source_manual_id,
                search_text,
                sheet_json,
                memo,
                is_deleted,
                created_at,
                updated_at
            ) VALUES (
                :manual_id,
                :title,
                :sheet_type,
                :source_manual_id,
                :search_text,
                :sheet_json,
                :memo,
                0,
                :created_at,
                :updated_at
            )
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, record)

    def update_manual(self, record: dict[str, Any]) -> None:
        """
        Summary:
            既存の手順書レコードを上書き更新します。
        Description:
            指定 manual_id の未削除レコードに対し、タイトル・検索テキスト・シートJSON・メモ・更新日時を更新します。
        Args:
            record: dict[str, Any] - 更新する手順書レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.update_manual(record)
            # -> manual_sheets テーブルの該当レコードが更新される
        """
        sql_text: str = """
            UPDATE manual_sheets
            SET title = :title,
                search_text = :search_text,
                sheet_json = :sheet_json,
                memo = :memo,
                updated_at = :updated_at
            WHERE manual_id = :manual_id
              AND is_deleted = 0
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, record)

    def logical_delete_manual(self, manual_id: str, updated_at: str) -> None:
        """
        Summary:
            指定された manual_id の手順書を論理削除します。
        Description:
            対象 manual_id のレコードに対して is_deleted = 1 および更新日時を設定します。
        Args:
            manual_id: str - 削除対象の手順書ID。
            updated_at: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.logical_delete_manual("M20260101_0001", "2026-01-01 12:00:00")
            # -> is_deleted が 1 に更新される
        """
        sql_text: str = "UPDATE manual_sheets SET is_deleted = 1, updated_at = ? WHERE manual_id = ?"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, (updated_at, manual_id))
    #endregion
#endregion
