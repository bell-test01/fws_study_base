"""
Summary:
    手順書シート管理アプリケーションのデータアクセスモジュール。
Description:
    manual_sheets テーブルの初期化、最新リビジョン検索、詳細取得、
    リビジョン採番、挿入、および論理削除の SQL 実行を担当します。
Attachment:
    data/init_db.sql
Version:
    0.1.0.0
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
        """
        ddl_sql: str = fws_file.read_text_all(self._init_sql_path)
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_script(ddl_sql)

    def select_latest_manuals(self, keyword: str, sheet_type: str) -> list[dict[str, Any]]:
        """
        Summary:
            未削除の手順書について各 manual_id の最新リビジョン一覧を検索します。
        Description:
            種別フィルタおよびタイトル・検索テキストの部分一致条件を指定して
            各手順書の最新リビジョンを取得し、更新日時の降順で返却します。
        Args:
            keyword: str - 検索キーワード（空文字時は全件対象）。
            sheet_type: str - シート種別フィルタ（'ALL' 時は全種別対象）。
        Returns:
            list[dict[str, Any]] - 検索結果の手順書サマリ辞書リスト。
        """
        # 各 manual_id の最大リビジョンを算出して内部結合し、過去リビジョンを除いた最新行のみを抽出する
        # また 'ALL' 指定と空キーワードはそれぞれ SQL 側のショートサーキット条件で全件通過させる
        sql_text: str = """
            SELECT
                m.manual_id,
                m.revision,
                m.title,
                m.sheet_type,
                m.source_manual_id,
                m.created_at,
                m.updated_at
            FROM manual_sheets AS m
            INNER JOIN (
                SELECT
                    manual_id,
                    MAX(revision) AS max_revision
                FROM manual_sheets
                GROUP BY manual_id
            ) AS latest
                ON m.manual_id = latest.manual_id
               AND m.revision = latest.max_revision
            WHERE m.is_deleted = 0
              AND (? = 'ALL' OR m.sheet_type = ?)
              AND (
                  ? = ''
                  OR m.title LIKE '%' || ? || '%'
                  OR m.search_text LIKE '%' || ? || '%'
              )
            ORDER BY m.updated_at DESC, m.manual_id DESC
        """
        params: tuple[str, str, str, str, str] = (
            sheet_type,
            sheet_type,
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
            指定された manual_id の未削除最新リビジョンを1件取得します。
        Description:
            対象 manual_id かつ未削除レコードのうち最大リビジョンの行を取得し、辞書化して返却します。
            該当レコードが存在しない場合は ValueError を送出します。
        Args:
            manual_id: str - 取得対象の手順書ID。
        Returns:
            dict[str, Any] - 取得された手順書レコード辞書。
        """
        sql_text: str = """
            SELECT
                manual_id,
                revision,
                title,
                sheet_type,
                source_manual_id,
                search_text,
                sheet_json,
                created_at,
                updated_at
            FROM manual_sheets
            WHERE manual_id = ?
              AND is_deleted = 0
            ORDER BY revision DESC
            LIMIT 1
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(sql_text, (manual_id,))
        if row is None:
            raise ValueError(f"対象の手順書が見つかりません: {manual_id}")
        return dict(row)

    def select_next_revision(self, manual_id: str) -> int:
        """
        Summary:
            指定された manual_id の次期リビジョン番号を取得します。
        Description:
            manual_sheets テーブル上の既存最大リビジョンに 1 を加算した値を返却します。
            新規 ID の場合は 1 を返却します。
        Args:
            manual_id: str - 採番対象の手順書ID。
        Returns:
            int - 次に登録すべきリビジョン番号。
        """
        sql_text: str = "SELECT COALESCE(MAX(revision), 0) + 1 FROM manual_sheets WHERE manual_id = ?"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            next_revision: Any = fws_sqlite_obj.execute_scalar(sql_text, (manual_id,), default=1)
        return int(next_revision)

    def insert_manual_revision(self, record: dict[str, Any]) -> None:
        """
        Summary:
            手順書の新規リビジョンレコードを挿入します。
        Description:
            名前付きパラメータを用いて manual_sheets テーブルへ 1 リビジョン分のレコードを登録します。
        Args:
            record: dict[str, Any] - 登録する手順書レコード辞書。
        Returns:
            None - 戻り値なし。
        """
        sql_text: str = """
            INSERT INTO manual_sheets (
                manual_id,
                revision,
                title,
                sheet_type,
                source_manual_id,
                search_text,
                sheet_json,
                is_deleted,
                created_at,
                updated_at
            ) VALUES (
                :manual_id,
                :revision,
                :title,
                :sheet_type,
                :source_manual_id,
                :search_text,
                :sheet_json,
                0,
                :created_at,
                :updated_at
            )
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, record)

    def logical_delete_manual(self, manual_id: str, updated_at: str) -> None:
        """
        Summary:
            指定された manual_id の全リビジョンを論理削除します。
        Description:
            対象 manual_id のレコードに対して is_deleted = 1 および更新日時を設定します。
        Args:
            manual_id: str - 削除対象の手順書ID。
            updated_at: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        """
        sql_text: str = "UPDATE manual_sheets SET is_deleted = 1, updated_at = ? WHERE manual_id = ?"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, (updated_at, manual_id))
    #endregion
#endregion
