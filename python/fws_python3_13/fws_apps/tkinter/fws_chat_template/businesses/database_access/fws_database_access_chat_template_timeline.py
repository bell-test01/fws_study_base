"""
Summary:
    時系列タスク関連テーブルDAOモジュール。
Description:
    単一主キー（ticket_number）＋論理削除（is_deleted）設計に基づき、
    ticket_timeline_tasks / ticket_timeline_task_memos / ticket_timeline_task_items の
    取得・追加・表示順更新・時刻/完了/メモ/明細更新・論理削除を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from pathlib import Path
import sqlite3
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region classes
class FwsDatabaseAccessChatTemplateTimeline:
    """
    Summary:
        時系列タスク3テーブルのCRUD操作を担当するDAOクラス。
    Description:
        時系列タスクヘッダ、メモ、および明細項目の取得と単一トランザクション更新を行います。
    Example:
        fws_database_access_chat_template_timeline_obj = FwsDatabaseAccessChatTemplateTimeline()
        # -> <FwsDatabaseAccessChatTemplateTimeline object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            時系列タスクDAOを初期化します。
        Description:
            アプリケーション定数から自アプリ用SQLite DBファイルパスを保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj = FwsDatabaseAccessChatTemplateTimeline()
            # -> <FwsDatabaseAccessChatTemplateTimeline object>
        """
        self._db_path: Path = fws_const_chat_template.FWS_APP_PATHS.path_app_db_file
        """Path - 自アプリ用SQLiteデータベースファイルパス"""
    #endregion

    #region Public Methods
    def select_tasks_by_ticket(self, ticket_number: str) -> list[dict[str, Any]]:
        """
        Summary:
            指定チケットの有効な時系列タスク一覧（メモ・明細項目結合済み）を取得します。
        Description:
            display_order 昇順・item_number 昇順で取得し、各タスク辞書に memo と
            items（list[FwsTimelineTaskItemRecord]）を付与して返却します。
        Args:
            ticket_number: str - 取得対象のチケット番号。
        Returns:
            list[dict[str, Any]] - 時系列タスク生データ辞書のリスト。
        Example:
            rows = fws_database_access_chat_template_timeline_obj.select_tasks_by_ticket(
                "TKT-20260101-00001",
            )
            # -> [{'item_number': 0, 'display_order': 0, 'memo': '', 'items': [...], ...}]
        """
        task_sql: str = (
            "SELECT"
            "   t.item_number"
            "   ,t.display_order"
            "   ,t.task_template_id"
            "   ,t.category_name"
            "   ,t.task_name"
            "   ,t.task_time"
            "   ,t.is_completed"
            "   ,COALESCE(m.memo, '') AS memo "
            "FROM"
            "   ticket_timeline_tasks t "
            "LEFT JOIN ticket_timeline_task_memos m"
            "   ON t.ticket_number = m.ticket_number"
            "   AND t.item_number = m.task_item_number"
            "   AND m.is_deleted = 0 "
            "WHERE"
            "   t.ticket_number = ?"
            "   AND t.is_deleted = 0 "
            "ORDER BY"
            "   t.display_order ASC"
            "   ,t.item_number ASC"
        )
        item_sql: str = (
            "SELECT"
            "   task_item_number"
            "   ,section_key"
            "   ,block_path"
            "   ,part_key"
            "   ,value_type"
            "   ,item_value "
            "FROM"
            "   ticket_timeline_task_items "
            "WHERE"
            "   ticket_number = ?"
            "   AND is_deleted = 0 "
            "ORDER BY"
            "   task_item_number ASC"
            "   ,section_key ASC"
            "   ,block_path ASC"
            "   ,part_key ASC"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            task_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                task_sql,
                (ticket_number,),
            )
            if not task_rows:
                return []
            item_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                item_sql,
                (ticket_number,),
            )

        items_by_task: dict[int, list[fws_types_chat_template.FwsTimelineTaskItemRecord]] = {}
        for item_row in item_rows:
            task_item_number: int = int(item_row["task_item_number"])
            items_by_task.setdefault(task_item_number, []).append(
                {
                    "section_key": str(item_row["section_key"]),
                    "block_path": str(item_row["block_path"]),
                    "part_key": str(item_row["part_key"]),
                    "value_type": str(item_row["value_type"]),
                    "item_value": str(item_row["item_value"]),
                }
            )

        return [
            {
                "item_number": int(task_row["item_number"]),
                "display_order": int(task_row["display_order"]),
                "task_template_id": str(task_row["task_template_id"]),
                "category_name": str(task_row["category_name"]),
                "task_name": str(task_row["task_name"]),
                "task_time": str(task_row["task_time"]),
                "is_completed": int(task_row["is_completed"]),
                "memo": str(task_row["memo"]),
                "items": items_by_task.get(int(task_row["item_number"]), []),
            }
            for task_row in task_rows
        ]

    def insert_task(
        self,
        ticket_number: str,
        task_template_id: str,
        category_name: str,
        task_name: str,
        task_time: str,
        insert_order: int | None,
        now_str: str,
    ) -> int:
        """
        Summary:
            新規時系列タスクおよび初期メモ行を単一トランザクションで登録し、表示順を再採番します。
        Description:
            論理削除済みを含む MAX(item_number) + 1 で一意採番し、insert_order の位置へ挿入した上で
            有効タスク全体の display_order を 0 から再採番します。
        Args:
            ticket_number: str - 対象チケット番号。
            task_template_id: str - タスクテンプレートID。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_time: str - タスク時刻。
            insert_order: int | None - 挿入先インデックス（None は末尾追加）。
            now_str: str - 作成・更新日時文字列。
        Returns:
            int - 採番された新規 item_number。
        Example:
            item_no = fws_database_access_chat_template_timeline_obj.insert_task(
                "TKT-20260101-00001", "T0006", "手配", "手配受領", "10:00", None, "2026-01-01 10:00:00",
            )
            # -> 0
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            # 論理削除行との主キー衝突を避けるため全行対象の MAX(item_number) から採番する
            max_item_no: Any = fws_sqlite_obj.execute_scalar(
                "SELECT MAX(item_number) FROM ticket_timeline_tasks WHERE ticket_number = ?",
                (ticket_number,),
            )
            new_item_number: int = 0 if max_item_no is None else int(max_item_no) + 1

            existing_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT item_number FROM ticket_timeline_tasks "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY display_order ASC, item_number ASC",
                (ticket_number,),
            )
            ordered_item_numbers: list[int] = [int(row["item_number"]) for row in existing_rows]
            if insert_order is None:
                insert_pos: int = len(ordered_item_numbers)
            else:
                insert_pos = max(0, min(insert_order, len(ordered_item_numbers)))
            ordered_item_numbers.insert(insert_pos, new_item_number)

            fws_sqlite_obj.execute_non_query(
                "INSERT INTO ticket_timeline_tasks ("
                "    ticket_number, item_number, display_order, task_template_id, "
                "    category_name, task_name, task_time, is_completed, is_deleted, created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)",
                (
                    ticket_number,
                    new_item_number,
                    insert_pos,
                    task_template_id,
                    category_name,
                    task_name,
                    task_time,
                    now_str,
                    now_str,
                ),
            )
            fws_sqlite_obj.execute_non_query(
                "INSERT INTO ticket_timeline_task_memos ("
                "    ticket_number, task_item_number, memo, is_deleted, created_at, updated_at"
                ") VALUES (?, ?, '', 0, ?, ?)",
                (ticket_number, new_item_number, now_str, now_str),
            )
            for display_order, item_number in enumerate(ordered_item_numbers):
                fws_sqlite_obj.execute_non_query(
                    "UPDATE ticket_timeline_tasks "
                    "SET display_order = ?, updated_at = ? "
                    "WHERE ticket_number = ? AND item_number = ?",
                    (display_order, now_str, ticket_number, item_number),
                )

        return new_item_number

    def update_task_display_orders(
        self,
        ticket_number: str,
        ordered_item_numbers: list[int],
        now_str: str,
    ) -> None:
        """
        Summary:
            時系列タスクの表示順（display_order）を一括更新します。
        Description:
            ordered_item_numbers の並び順に従い display_order を 0, 1, 2... へ更新します。
        Args:
            ticket_number: str - 対象チケット番号。
            ordered_item_numbers: list[int] - 並び替え後の item_number リスト。
            now_str: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj.update_task_display_orders(
                "TKT-20260101-00001", [1, 0], "2026-01-01 10:05:00",
            )
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            for display_order, item_number in enumerate(ordered_item_numbers):
                fws_sqlite_obj.execute_non_query(
                    "UPDATE ticket_timeline_tasks "
                    "SET display_order = ?, updated_at = ? "
                    "WHERE ticket_number = ? AND item_number = ? AND is_deleted = 0",
                    (display_order, now_str, ticket_number, item_number),
                )

    def update_task_time(
        self,
        ticket_number: str,
        item_number: int,
        task_time: str,
        now_str: str,
    ) -> None:
        """
        Summary:
            指定タスクのタスク時刻を更新します。
        Description:
            有効な ticket_timeline_tasks レコードの task_time と updated_at を更新します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            task_time: str - 更新後タスク時刻文字列。
            now_str: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj.update_task_time(
                "TKT-20260101-00001", 0, "10:15", "2026-01-01 10:15:00",
            )
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE ticket_timeline_tasks "
                "SET task_time = ?, updated_at = ? "
                "WHERE ticket_number = ? AND item_number = ? AND is_deleted = 0",
                (task_time, now_str, ticket_number, item_number),
            )

    def update_task_completed(
        self,
        ticket_number: str,
        item_number: int,
        is_completed: int,
        now_str: str,
    ) -> None:
        """
        Summary:
            指定タスクの作業完了フラグを更新します。
        Description:
            有効な ticket_timeline_tasks レコードの is_completed と updated_at を更新します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            is_completed: int - 作業完了フラグ（1: 完了、0: 未完了）。
            now_str: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj.update_task_completed(
                "TKT-20260101-00001", 0, 1, "2026-01-01 10:20:00",
            )
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE ticket_timeline_tasks "
                "SET is_completed = ?, updated_at = ? "
                "WHERE ticket_number = ? AND item_number = ? AND is_deleted = 0",
                (is_completed, now_str, ticket_number, item_number),
            )

    def update_task_memo(
        self,
        ticket_number: str,
        item_number: int,
        memo: str,
        now_str: str,
    ) -> None:
        """
        Summary:
            指定タスクのメモ文字列を UPSERT 更新します。
        Description:
            メモ行未作成または論理削除済みの場合でも ON CONFLICT で is_deleted = 0 として保存します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            memo: str - 更新後メモ文字列。
            now_str: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj.update_task_memo(
                "TKT-20260101-00001", 0, "報告済み", "2026-01-01 10:25:00",
            )
            # -> None
        """
        sql_text: str = """
            INSERT INTO ticket_timeline_task_memos (
                ticket_number,
                task_item_number,
                memo,
                is_deleted,
                created_at,
                updated_at
            ) VALUES (?, ?, ?, 0, ?, ?)
            ON CONFLICT(ticket_number, task_item_number) DO UPDATE SET
                memo = excluded.memo,
                is_deleted = 0,
                updated_at = excluded.updated_at
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (ticket_number, item_number, memo, now_str, now_str),
            )

    def save_task_items(
        self,
        ticket_number: str,
        task_item_number: int,
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord],
        now_str: str,
    ) -> None:
        """
        Summary:
            指定タスクの明細項目一覧を単一トランザクションで洗い替え保存します。
        Description:
            対象タスクの既存行を DELETE した後、items の全要素を INSERT します。
        Args:
            ticket_number: str - 対象チケット番号。
            task_item_number: int - 対象タスク連番。
            items: list[fws_types_chat_template.FwsTimelineTaskItemRecord] - 保存対象の明細項目リスト。
            now_str: str - 作成・更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj.save_task_items(
                "TKT-20260101-00001", 0, [], "2026-01-01 10:30:00",
            )
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "DELETE FROM ticket_timeline_task_items "
                "WHERE ticket_number = ? AND task_item_number = ?",
                (ticket_number, task_item_number),
            )
            for item in items:
                fws_sqlite_obj.execute_non_query(
                    "INSERT INTO ticket_timeline_task_items ("
                    "    ticket_number, task_item_number, section_key, block_path, "
                    "    part_key, value_type, item_value, is_deleted, created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
                    (
                        ticket_number,
                        task_item_number,
                        item["section_key"],
                        item["block_path"],
                        item["part_key"],
                        item["value_type"],
                        item["item_value"],
                        now_str,
                        now_str,
                    ),
                )

    def logical_delete_task(
        self,
        ticket_number: str,
        item_number: int,
        now_str: str,
    ) -> None:
        """
        Summary:
            指定タスクおよび紐づくメモ・明細項目を単一トランザクションで論理削除します。
        Description:
            ticket_timeline_tasks / ticket_timeline_task_memos / ticket_timeline_task_items の
            該当レコードを is_deleted = 1、updated_at = now_str に更新します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - 削除対象タスク連番。
            now_str: str - 更新日時文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_timeline_obj.logical_delete_task(
                "TKT-20260101-00001", 0, "2026-01-01 10:35:00",
            )
            # -> None
        """
        targets: tuple[tuple[str, str], ...] = (
            ("ticket_timeline_tasks", "item_number"),
            ("ticket_timeline_task_memos", "task_item_number"),
            ("ticket_timeline_task_items", "task_item_number"),
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            for table_name, key_col in targets:
                fws_sqlite_obj.execute_non_query(
                    f"UPDATE {table_name} "
                    "SET is_deleted = 1, updated_at = ? "
                    f"WHERE ticket_number = ? AND {key_col} = ?",
                    (now_str, ticket_number, item_number),
                )
    #endregion
#endregion
