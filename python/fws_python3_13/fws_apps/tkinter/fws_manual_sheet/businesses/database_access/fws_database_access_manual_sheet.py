"""
Summary:
    マニュアルシートアプリの手順書テーブルデータアクセスモジュール。
Description:
    manual_sheets テーブルに対する検索・単件取得・配下実行シート件数取得・
    新規登録・更新・一括論理削除の SQL 発行のみを担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.constant import fws_types_manual_sheet
#endregion


#region classes
class FwsDatabaseAccessManualSheet:
    """
    Summary:
        manual_sheets テーブル専用のデータベースアクセスクラス。
    Description:
        SQLite 接続と純粋な SQL 実行を担当し、業務ロジックやUI処理は保持しません。
    Example:
        fws_database_access_manual_sheet_obj = FwsDatabaseAccessManualSheet(Path("db/fws_manual_sheet.db"))
        # -> <FwsDatabaseAccessManualSheet object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            接続先のデータベースパスを保持して初期化します。
        Description:
            各クエリ実行時に with FwsSqlite(self._db_path) で接続を開くためのパスを格納します。
        Args:
            db_path: Path - 接続対象の自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj = FwsDatabaseAccessManualSheet(Path("db/fws_manual_sheet.db"))
            # -> <FwsDatabaseAccessManualSheet object>
        """
        self._db_path: Path = db_path
        """Path - 接続対象の自アプリ SQLite データベースファイルパス"""
    #endregion

    #region Public Methods
    def select_active_manuals(self, keyword: str) -> list[fws_types_manual_sheet.FwsManualSheetSearchRow]:
        """
        Summary:
            未削除の全手順書と検索キーワード一致フラグを1クエリで取得します。
        Description:
            LIKE のワイルドカード文字（%, _）による誤一致を避けるため INSTR と LOWER を用いて
            タイトル・検索用テキスト・メモの部分一致を判定し、タイトル昇順・ID昇順で返却します。
        Args:
            keyword: str - 前後トリム済みの検索キーワード（空文字時は全件一致扱い）。
        Returns:
            list[fws_types_manual_sheet.FwsManualSheetSearchRow] - 一致フラグ付きの未削除手順書一覧。
        Example:
            rows = fws_database_access_manual_sheet_obj.select_active_manuals("手順")
            # -> [{'manual_id': 'M...', 'title': '作業手順A', ..., 'is_matched': 1}]
        """
        # 親が不一致でも子の一致をツリー表示する必要があるため、未削除全行を1クエリで取得して一致フラグのみ付与する
        # LIKE の % / _ ワイルドカード誤爆を避けるため INSTR + LOWER でリテラル部分一致判定を行う
        sql_text: str = (
            "SELECT "
            "    manual_id, "
            "    title, "
            "    sheet_type, "
            "    source_manual_id, "
            "    created_at, "
            "    updated_at, "
            "    CASE "
            "        WHEN ? = '' "
            "             OR INSTR(LOWER(title), LOWER(?)) > 0 "
            "             OR INSTR(LOWER(search_text), LOWER(?)) > 0 "
            "             OR INSTR(LOWER(memo), LOWER(?)) > 0 "
            "        THEN 1 "
            "        ELSE 0 "
            "    END AS is_matched "
            "FROM manual_sheets "
            "WHERE is_deleted = 0 "
            "ORDER BY title ASC, manual_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows = fws_sqlite_obj.execute_fetch_all(
                sql_text,
                (keyword, keyword, keyword, keyword),
            )
        return [
            {
                "manual_id": row["manual_id"],
                "title": row["title"],
                "sheet_type": row["sheet_type"],
                "source_manual_id": row["source_manual_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "is_matched": int(row["is_matched"]),
            }
            for row in rows
        ]

    def select_manual_by_id(self, manual_id: str) -> dict[str, Any]:
        """
        Summary:
            指定された手順書IDの未削除レコードを1件取得します。
        Description:
            manual_sheets から全カラムを取得して素の辞書として返却します。
            該当する未削除レコードが存在しない場合は ValueError を送出します。
        Args:
            manual_id: str - 取得対象の手順書ID。
        Returns:
            dict[str, Any] - 取得した手順書レコード辞書。
        Raises:
            ValueError: 対象の未削除手順書が存在しない場合。
        Example:
            row = fws_database_access_manual_sheet_obj.select_manual_by_id("M20261226120000123_ab12")
            # -> {'manual_id': 'M20261226120000123_ab12', 'title': '作業手順A', ...}
        """
        sql_text: str = (
            "SELECT "
            "    manual_id, "
            "    title, "
            "    sheet_type, "
            "    source_manual_id, "
            "    search_text, "
            "    sheet_json, "
            "    memo, "
            "    is_deleted, "
            "    created_at, "
            "    updated_at "
            "FROM manual_sheets "
            "WHERE manual_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row = fws_sqlite_obj.execute_fetch_one(sql_text, (manual_id,))
        if row is None:
            raise ValueError(f"手順書が見つかりません: {manual_id}")
        return dict(row)

    def count_active_executions_by_source(self, source_manual_id: str) -> int:
        """
        Summary:
            指定された原本手順書に紐づく未削除の実行シート件数を取得します。
        Description:
            sheet_type が EXECUTION かつ source_manual_id が一致する未削除レコード件数を返却します。
        Args:
            source_manual_id: str - 原本手順書ID。
        Returns:
            int - 配下の未削除実行シート件数。
        Example:
            count = fws_database_access_manual_sheet_obj.count_active_executions_by_source("M20261226120000123_ab12")
            # -> 2
        """
        sql_text: str = (
            "SELECT COUNT(*) "
            "FROM manual_sheets "
            "WHERE is_deleted = 0 AND sheet_type = ? AND source_manual_id = ?;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            count_value: Any = fws_sqlite_obj.execute_scalar(
                sql_text,
                (fws_const_manual_sheet.SHEET_TYPE_EXECUTION, source_manual_id),
                default=0,
            )
        return int(count_value)

    def insert_manual(self, record: fws_types_manual_sheet.FwsManualSheetInsertRecord) -> None:
        """
        Summary:
            手順書レコードを manual_sheets テーブルへ新規登録します。
        Description:
            渡された登録用レコード辞書の内容をそのまま INSERT します。
        Args:
            record: fws_types_manual_sheet.FwsManualSheetInsertRecord - 登録対象の手順書レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.insert_manual(insert_record)
            # -> None（1件登録）
        """
        sql_text: str = (
            "INSERT INTO manual_sheets ("
            "    manual_id, "
            "    title, "
            "    sheet_type, "
            "    source_manual_id, "
            "    search_text, "
            "    sheet_json, "
            "    memo, "
            "    created_at, "
            "    updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["manual_id"],
                    record["title"],
                    record["sheet_type"],
                    record["source_manual_id"],
                    record["search_text"],
                    record["sheet_json"],
                    record["memo"],
                    record["created_at"],
                    record["updated_at"],
                ),
            )

    def update_manual(self, record: fws_types_manual_sheet.FwsManualSheetUpdateRecord) -> None:
        """
        Summary:
            既存の未削除手順書レコードを上書き更新します。
        Description:
            manual_id が一致する未削除レコードのタイトル・検索用テキスト・シートJSON・メモ・更新日時を更新します。
        Args:
            record: fws_types_manual_sheet.FwsManualSheetUpdateRecord - 更新対象の手順書レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.update_manual(update_record)
            # -> None（対象1件を上書き更新）
        """
        sql_text: str = (
            "UPDATE manual_sheets "
            "SET title = ?, search_text = ?, sheet_json = ?, memo = ?, updated_at = ? "
            "WHERE manual_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["title"],
                    record["search_text"],
                    record["sheet_json"],
                    record["memo"],
                    record["updated_at"],
                    record["manual_id"],
                ),
            )

    def logical_delete_manual(self, manual_id: str, updated_at: str) -> None:
        """
        Summary:
            指定した手順書および配下の実行シートを単一SQLで一括論理削除します。
        Description:
            対象ID自身または source_manual_id が対象IDと一致する未削除レコードの
            is_deleted を 1 に更新します。
        Args:
            manual_id: str - 削除対象の手順書ID。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_manual_sheet_obj.logical_delete_manual("M20261226120000123_ab12", "2026-12-26T12:10:00.000")
            # -> None（対象と配下実行シートを論理削除）
        """
        # 原本削除時に孤立実行シートが残らないよう、単一SQL・同一トランザクションで親と子を一括論理削除する
        sql_text: str = (
            "UPDATE manual_sheets "
            "SET is_deleted = 1, updated_at = ? "
            "WHERE is_deleted = 0 AND (manual_id = ? OR source_manual_id = ?);"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (updated_at, manual_id, manual_id),
            )
    #endregion
#endregion
