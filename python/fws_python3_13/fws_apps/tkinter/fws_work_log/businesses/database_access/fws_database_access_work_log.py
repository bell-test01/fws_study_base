"""
Summary:
    行動記録ツールの work_logs テーブルデータアクセスモジュール。
Description:
    work_logs テーブルに対する条件検索・単件取得・使用済み行動タグ一覧取得・
    新規登録・更新・論理削除の SQL 発行のみを担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
#endregion


#region classes
class FwsDatabaseAccessWorkLog:
    """
    Summary:
        work_logs テーブル専用のデータベースアクセスクラス。
    Description:
        SQLite 接続と純粋な SQL 実行のみを担当し、業務ロジックや UI 処理は保持しません。
    Example:
        fws_database_access_work_log_obj = FwsDatabaseAccessWorkLog(Path("db/fws_work_log.db"))
        # -> <FwsDatabaseAccessWorkLog object>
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
            fws_database_access_work_log_obj = FwsDatabaseAccessWorkLog(Path("db/fws_work_log.db"))
            # -> <FwsDatabaseAccessWorkLog object>
        """
        self._db_path: Path = db_path
        """Path - 接続対象の自アプリ SQLite データベースファイルパス"""
    #endregion

    #region Public Methods
    def select_work_logs(
        self,
        action_tag: str,
        date_from: str,
        date_to: str,
    ) -> list[fws_types_work_log.FwsWorkLogRecord]:
        """
        Summary:
            行動タグおよび日付期間条件に一致する未削除の行動記録一覧を取得します。
        Description:
            行動タグは LIKE のワイルドカード文字（%, _）誤一致を防ぐため INSTR + LOWER で
            リテラル部分一致判定を行い、日付・時間・ID の降順で返却します。
            各条件が空文字の場合は該当条件を無視します。
        Args:
            action_tag: str - 前後トリム済みの行動タグ絞り込み文字列（空文字時は条件なし）。
            date_from: str - 検索開始日（YYYY-MM-DD、空文字時は下限なし）。
            date_to: str - 検索終了日（YYYY-MM-DD、空文字時は上限なし）。
        Returns:
            list[fws_types_work_log.FwsWorkLogRecord] - 条件に一致する未削除の行動記録一覧。
        Example:
            rows = fws_database_access_work_log_obj.select_work_logs("調査", "2026-12-01", "2026-12-31")
            # -> [{'log_id': 'L...', 'action_tag': '調査', ...}]
        """
        # LIKE の % / _ ワイルドカード誤爆を避けるため INSTR + LOWER でリテラル部分一致判定を行う
        sql_text: str = (
            "SELECT "
            "    log_id, "
            "    action_tag, "
            "    action_date, "
            "    action_time, "
            "    memo, "
            "    created_at, "
            "    updated_at "
            "FROM work_logs "
            "WHERE is_deleted = 0 "
            "  AND (? = '' OR INSTR(LOWER(action_tag), LOWER(?)) > 0) "
            "  AND (? = '' OR action_date >= ?) "
            "  AND (? = '' OR action_date <= ?) "
            "ORDER BY action_date DESC, action_time DESC, log_id DESC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                sql_text,
                (action_tag, action_tag, date_from, date_from, date_to, date_to),
            )
        return [
            {
                "log_id": str(row["log_id"]),
                "action_tag": str(row["action_tag"]),
                "action_date": str(row["action_date"]),
                "action_time": str(row["action_time"]),
                "memo": str(row["memo"]),
                "created_at": str(row["created_at"]),
                "updated_at": str(row["updated_at"]),
            }
            for row in rows
        ]

    def select_work_log_by_id(self, log_id: str) -> fws_types_work_log.FwsWorkLogRecord:
        """
        Summary:
            指定された行動記録IDの未削除レコードを1件取得します。
        Description:
            work_logs から該当レコードを取得して FwsWorkLogRecord として返却します。
            該当する未削除レコードが存在しない場合は ValueError を送出します。
        Args:
            log_id: str - 取得対象の行動記録ID。
        Returns:
            fws_types_work_log.FwsWorkLogRecord - 取得した行動記録レコード辞書。
        Raises:
            ValueError: 対象の未削除行動記録が存在しない場合。
        Example:
            row = fws_database_access_work_log_obj.select_work_log_by_id("L20261230093000123_ab12")
            # -> {'log_id': 'L20261230093000123_ab12', 'action_tag': '調査', ...}
        """
        sql_text: str = (
            "SELECT "
            "    log_id, "
            "    action_tag, "
            "    action_date, "
            "    action_time, "
            "    memo, "
            "    created_at, "
            "    updated_at "
            "FROM work_logs "
            "WHERE log_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (log_id,))
        if row is None:
            raise ValueError(f"行動記録が見つかりません: {log_id}")
        return {
            "log_id": str(row["log_id"]),
            "action_tag": str(row["action_tag"]),
            "action_date": str(row["action_date"]),
            "action_time": str(row["action_time"]),
            "memo": str(row["memo"]),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    def select_distinct_action_tags(self) -> list[str]:
        """
        Summary:
            未削除レコードに登録されている行動タグの重複排除一覧を取得します。
        Description:
            コンボボックスの入力補完・検索候補生成用に、使用中の行動タグを昇順で返却します。
        Args:
            なし
        Returns:
            list[str] - 重複排除された行動タグ一覧（昇順）。
        Example:
            tags = fws_database_access_work_log_obj.select_distinct_action_tags()
            # -> ['実装', '調査']
        """
        sql_text: str = (
            "SELECT DISTINCT action_tag "
            "FROM work_logs "
            "WHERE is_deleted = 0 "
            "ORDER BY action_tag ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [str(row["action_tag"]) for row in rows if str(row["action_tag"]).strip()]

    def insert_work_log(self, record: fws_types_work_log.FwsWorkLogInsertRecord) -> None:
        """
        Summary:
            行動記録レコードを work_logs テーブルへ新規登録します。
        Description:
            渡された登録用レコード辞書の内容をそのまま INSERT します。
        Args:
            record: fws_types_work_log.FwsWorkLogInsertRecord - 登録対象の行動記録レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_work_log_obj.insert_work_log(insert_record)
            # -> None（1件登録）
        """
        sql_text: str = (
            "INSERT INTO work_logs ("
            "    log_id, "
            "    action_tag, "
            "    action_date, "
            "    action_time, "
            "    memo, "
            "    created_at, "
            "    updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?);"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["log_id"],
                    record["action_tag"],
                    record["action_date"],
                    record["action_time"],
                    record["memo"],
                    record["created_at"],
                    record["updated_at"],
                ),
            )

    def update_work_log(self, record: fws_types_work_log.FwsWorkLogUpdateRecord) -> None:
        """
        Summary:
            既存の未削除行動記録レコードを上書き更新します。
        Description:
            log_id が一致する未削除レコードの行動タグ・日付・時間・メモ・更新日時を更新します。
        Args:
            record: fws_types_work_log.FwsWorkLogUpdateRecord - 更新対象の行動記録レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_work_log_obj.update_work_log(update_record)
            # -> None（対象1件を上書き更新）
        """
        sql_text: str = (
            "UPDATE work_logs "
            "SET action_tag = ?, action_date = ?, action_time = ?, memo = ?, updated_at = ? "
            "WHERE log_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["action_tag"],
                    record["action_date"],
                    record["action_time"],
                    record["memo"],
                    record["updated_at"],
                    record["log_id"],
                ),
            )

    def logical_delete_work_log(self, log_id: str, updated_at: str) -> None:
        """
        Summary:
            指定した行動記録レコードを論理削除します。
        Description:
            log_id が一致する未削除レコードの is_deleted を 1 に更新します。
        Args:
            log_id: str - 削除対象の行動記録ID。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_work_log_obj.logical_delete_work_log("L20261230093000123_ab12", "2026-12-30T10:00:00.000")
            # -> None（対象1件を論理削除）
        """
        sql_text: str = (
            "UPDATE work_logs "
            "SET is_deleted = 1, updated_at = ? "
            "WHERE log_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (updated_at, log_id),
            )
    #endregion
#endregion
