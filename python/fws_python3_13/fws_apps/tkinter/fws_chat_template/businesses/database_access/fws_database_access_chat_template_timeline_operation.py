"""
Summary:
    時系列操作データアクセスモジュール。
Description:
    ticket_timeline_tasks および ticket_timeline_task_checklists テーブルに対する取得（マスタJOIN・チェックリスト集約含む）・追加・並び替え・状態更新・論理削除を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.database import fws_sqlite_util

from fws_apps.tkinter.fws_chat_template.businesses.entity import (
    fws_entity_chat_template_ticket_timeline_task,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

_TIMELINE_TABLES: tuple[str, ...] = (
    "ticket_timeline_tasks",
    "ticket_timeline_task_checklists",
)
"""tuple[str, ...] - チケット単位で論理削除する時系列関連テーブル一覧"""

#region classes
class FwsDatabaseAccessChatTemplateTimelineOperation:
    """
    Summary:
        時系列操作データアクセスクラス。
    Description:
        時系列タスクおよびチェックリストの取得、単一トランザクション追加、表示順更新、状態更新、および論理削除を担当します。
    """

    #region Constructor
    def __init__(
        self,
        db_path: Path = fws_const_chat_template.PATH_APP_DB_FILE,
        attache_db_paths: dict[str, str | Path] = fws_const_chat_template.ATTACHE_DB_PATHS,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            対象のデータベースパスおよびアタッチデータベースパス辞書を保持して初期化します。
        Args:
            db_path: Path - データベースファイルパス（デフォルト: PATH_APP_DB_FILE）。
            attache_db_paths: dict[str, str | Path] - アタッチデータベースパス辞書（デフォルト: ATTACHE_DB_PATHS）。
        Returns:
            None - 戻り値なし。
        """
        self._db_path: Path = db_path
        """Path - データベースファイルパス"""
        self._attache_db_paths: dict[str, str | Path] = attache_db_paths
        """dict[str, str | Path] - アタッチデータベースパス辞書"""
    #endregion

    #region Public Methods
    def select_latest_tasks_by_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        sort_order: str = fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL,
    ) -> list[fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask]:
        """
        Summary:
            指定された複合キーの最新有効リビジョンに属する時系列タスク（チェックリスト内包）一覧を取得します。
        Description:
            単一の FwsSqliteUtil コネクション内で ticket_timeline_tasks（fws_mst_r.mst_task_templates と LEFT JOIN）および
            ticket_timeline_task_checklists テーブルから指定された複合キーかつ有効（is_deleted = 0）な最大 revision のレコードを取得し、
            check_items を各タスク Entity に格納して返却します。存在しない場合は空リストを返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            sort_order: str - 並び替え種別（デフォルト: TIMELINE_SORT_ORDER_CHRONOLOGICAL）。
        Returns:
            list[fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask] - チェックリスト内包時系列タスクエンティティのリスト。
        """
        order_by_clause: str = (
            "ORDER BY COALESCE(mst.sort_order, 999999) ASC, t.display_order ASC, t.item_number ASC"
            if sort_order == fws_const_chat_template.TIMELINE_SORT_ORDER_CATEGORY
            else "ORDER BY t.display_order ASC, t.item_number ASC"
        )
        task_sql: str = (
            "SELECT"
            "   t.ticket_number"
            "   ,t.prefecture"
            "   ,t.building_name"
            "   ,t.revision"
            "   ,t.item_number"
            "   ,t.display_order"
            "   ,t.task_template_id"
            "   ,t.category_name"
            "   ,t.task_name"
            "   ,t.task_time"
            "   ,t.memo"
            "   ,t.is_completed"
            "   ,t.is_deleted"
            "   ,t.created_at"
            "   ,t.updated_at "
            "FROM"
            "   ticket_timeline_tasks t "
            "   LEFT JOIN fws_mst_r.mst_task_templates mst"
            "       ON t.task_template_id = mst.task_template_id "
            "WHERE"
            "   t.ticket_number = ?"
            "   AND t.prefecture = ?"
            "   AND t.building_name = ?"
            "   AND t.is_deleted = 0 "
            "   AND t.revision = ("
            "       SELECT MAX(revision) FROM ticket_timeline_tasks"
            "       WHERE ticket_number = ?"
            "         AND prefecture = ?"
            "         AND building_name = ?"
            "         AND is_deleted = 0"
            "   ) "
            f"{order_by_clause}"
        )
        checklist_sql: str = (
            "SELECT"
            "   task_item_number"
            "   ,item_seq"
            "   ,checklist_template_id"
            "   ,extra_builder"
            "   ,extra_data"
            "   ,title"
            "   ,display_text"
            "   ,append_text"
            "   ,is_checked"
            "   ,is_skip "
            "FROM"
            "   ticket_timeline_task_checklists "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND is_deleted = 0 "
            "   AND revision = ("
            "       SELECT MAX(revision) FROM ticket_timeline_task_checklists"
            "       WHERE ticket_number = ?"
            "         AND prefecture = ?"
            "         AND building_name = ?"
            "         AND is_deleted = 0"
            "   ) "
            "ORDER BY"
            "   task_item_number ASC"
            "   ,item_seq ASC"
        )
        params: tuple[Any, ...] = (
            ticket_number,
            prefecture,
            building_name,
            ticket_number,
            prefecture,
            building_name,
        )
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            task_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(task_sql, params)
            checklist_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(checklist_sql, params)

        checklist_rows_by_task: dict[int, list[Any]] = {}
        for chk_row in checklist_rows:
            checklist_rows_by_task.setdefault(int(chk_row["task_item_number"]), []).append(chk_row)

        tasks: list[fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask] = []
        for task_row in task_rows:
            task_template_id: str = str(task_row["task_template_id"])
            item_number: int = int(task_row["item_number"])
            check_items: list[dict[str, Any]] = [
                {
                    "checklist_template_id": str(chk["checklist_template_id"]),
                    "task_template_id": task_template_id,
                    "item_seq": int(chk["item_seq"]),
                    "title": str(chk["title"]),
                    "display_text": str(chk["display_text"]),
                    "append_text": str(chk["append_text"]),
                    "extra_builder": str(chk["extra_builder"]),
                    "extra_data": str(chk["extra_data"]),
                    "is_checked": bool(int(chk["is_checked"])),
                    "is_skip": bool(int(chk["is_skip"])),
                }
                for chk in checklist_rows_by_task.get(item_number, [])
            ]
            tasks.append(self._map_row_to_task_entity(task_row, check_items))
        return tasks

    def select_max_task_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> int:
        """
        Summary:
            指定された複合キーの最大リビジョン番号を取得します。
        Description:
            ticket_timeline_tasks テーブルから指定キーの MAX(revision) を取得します。
            レコードが未登録の場合は 0 を返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            int - 最大リビジョン番号（未登録時は 0）。
        """
        sql_text: str = (
            "SELECT"
            "   MAX(revision) "
            "FROM"
            "   ticket_timeline_tasks "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
        )
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            max_rev: Any = fws_sqlite_util_obj.execute_scalar(
                sql_text,
                (ticket_number, prefecture, building_name),
            )
            return int(max_rev or 0)

    def select_max_task_item_number(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> int | None:
        """
        Summary:
            指定された複合キーおよびリビジョンにおける最大タスク連番（item_number）を取得します。
        Description:
            ticket_timeline_tasks テーブルから指定キーおよびリビジョンの MAX(item_number) を取得します。
            レコードが未登録の場合は None を返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            int | None - 最大タスク連番（レコード未存在時は None）。
        """
        sql_text: str = (
            "SELECT"
            "   MAX(item_number) "
            "FROM"
            "   ticket_timeline_tasks "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
        )
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            max_item: Any = fws_sqlite_util_obj.execute_scalar(
                sql_text,
                (ticket_number, prefecture, building_name, revision),
            )
            return int(max_item) if max_item is not None else None

    def insert_task_with_checklists(
        self,
        task_entity: fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask,
        ordered_item_numbers: list[int],
    ) -> None:
        """
        Summary:
            新規時系列タスク・配下チェックリスト登録および表示順序更新を単一トランザクションで実行します。
        Description:
            1つの FwsSqliteUtil トランザクション内で、ticket_timeline_tasks への INSERT、
            task_entity.check_items を分解した ticket_timeline_task_checklists への一括 INSERT、
            および ordered_item_numbers に基づく display_order 一括 UPDATE を原子実行します。
        Args:
            task_entity: fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask - チェックリストを内包した登録対象のタスクエンティティ。
            ordered_item_numbers: list[int] - 更新後の表示順通りの item_number リスト。
        Returns:
            None - 戻り値なし。
        """
        task_insert_sql: str = (
            "INSERT INTO"
            "   ticket_timeline_tasks ("
            "       ticket_number, prefecture, building_name, revision, item_number,"
            "       display_order, task_template_id, category_name, task_name,"
            "       task_time, memo, is_completed, is_deleted"
            "   ) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        checklist_insert_sql: str = (
            "INSERT INTO"
            "   ticket_timeline_task_checklists ("
            "       ticket_number, prefecture, building_name, revision, task_item_number,"
            "       item_seq, checklist_template_id, extra_builder, extra_data,"
            "       title, display_text, append_text, is_checked, is_skip, is_deleted"
            "   ) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            fws_sqlite_util_obj.execute_non_query(
                task_insert_sql,
                (
                    task_entity.ticket_number,
                    task_entity.prefecture,
                    task_entity.building_name,
                    task_entity.revision,
                    task_entity.item_number,
                    task_entity.display_order,
                    task_entity.task_template_id,
                    task_entity.category_name,
                    task_entity.task_name,
                    task_entity.task_time,
                    task_entity.memo,
                    task_entity.is_completed,
                    task_entity.is_deleted,
                ),
            )
            for chk in task_entity.check_items:
                fws_sqlite_util_obj.execute_non_query(
                    checklist_insert_sql,
                    (
                        task_entity.ticket_number,
                        task_entity.prefecture,
                        task_entity.building_name,
                        task_entity.revision,
                        task_entity.item_number,
                        int(chk["item_seq"]),
                        str(chk["checklist_template_id"]),
                        str(chk["extra_builder"]),
                        str(chk["extra_data"]),
                        str(chk["title"]),
                        str(chk["display_text"]),
                        str(chk["append_text"]),
                        int(bool(chk.get("is_checked", False))),
                        int(bool(chk.get("is_skip", False))),
                        task_entity.is_deleted,
                    ),
                )
            self._update_display_orders_in_tx(
                fws_sqlite_util_obj,
                task_entity.ticket_number,
                task_entity.prefecture,
                task_entity.building_name,
                task_entity.revision,
                ordered_item_numbers,
            )

    def update_task_display_orders(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        ordered_item_numbers: list[int],
    ) -> None:
        """
        Summary:
            指定された複合キーおよびリビジョンの時系列タスクの表示順序（display_order）を一括更新します。
        Description:
            単一の FwsSqliteUtil コネクション内で、ordered_item_numbers の並び順に従い
            各 item_number の display_order を 0, 1, 2... および updated_at を現在日時に一括更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            ordered_item_numbers: list[int] - 並び順通りの item_number リスト。
        Returns:
            None - 戻り値なし。
        """
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            self._update_display_orders_in_tx(
                fws_sqlite_util_obj,
                ticket_number,
                prefecture,
                building_name,
                revision,
                ordered_item_numbers,
            )

    def update_task_memo(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        item_number: int,
        memo: str,
    ) -> None:
        """
        Summary:
            指定タスクのメモ文字列を更新します。
        Description:
            ticket_timeline_tasks テーブルの該当タスクレコードの memo および updated_at を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            item_number: int - タスク連番。
            memo: str - 更新後メモ文字列。
        Returns:
            None - 戻り値なし。
        """
        self._update_task_column(
            "memo",
            memo,
            ticket_number,
            prefecture,
            building_name,
            revision,
            item_number,
        )

    def update_task_completed(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        item_number: int,
        is_completed: int,
    ) -> None:
        """
        Summary:
            指定タスクの作業完了フラグを更新します。
        Description:
            ticket_timeline_tasks テーブルの該当タスクレコードの is_completed および updated_at を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            item_number: int - タスク連番。
            is_completed: int - 作業完了フラグ（1: 完了、0: 未完了）。
        Returns:
            None - 戻り値なし。
        """
        self._update_task_column(
            "is_completed",
            is_completed,
            ticket_number,
            prefecture,
            building_name,
            revision,
            item_number,
        )

    def update_checklist_status(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        task_item_number: int,
        item_seq: int,
        is_checked: int,
    ) -> None:
        """
        Summary:
            指定チェック項目のチェック状態を更新します。
        Description:
            ticket_timeline_task_checklists テーブルの該当レコードの is_checked および updated_at を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
            is_checked: int - チェック状態（1: ON、0: OFF）。
        Returns:
            None - 戻り値なし。
        """
        self._update_checklist_column(
            "is_checked",
            is_checked,
            ticket_number,
            prefecture,
            building_name,
            revision,
            task_item_number,
            item_seq,
        )

    def update_checklist_skip_status(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        task_item_number: int,
        item_seq: int,
        is_skip: int,
    ) -> None:
        """
        Summary:
            指定チェック項目のスキップ状態を更新します。
        Description:
            ticket_timeline_task_checklists テーブルの該当レコードの is_skip および updated_at を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
            is_skip: int - スキップ状態（1: ON、0: OFF）。
        Returns:
            None - 戻り値なし。
        """
        self._update_checklist_column(
            "is_skip",
            is_skip,
            ticket_number,
            prefecture,
            building_name,
            revision,
            task_item_number,
            item_seq,
        )

    def update_checklist_extra_data(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        task_item_number: int,
        item_seq: int,
        extra_data: str,
    ) -> None:
        """
        Summary:
            指定チェック項目の補足UI入力データ（JSON）を更新します。
        Description:
            ticket_timeline_task_checklists テーブルの該当レコードの extra_data および updated_at を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
            extra_data: str - 補足UI入力データ（JSON文字列）。
        Returns:
            None - 戻り値なし。
        """
        self._update_checklist_column(
            "extra_data",
            extra_data,
            ticket_number,
            prefecture,
            building_name,
            revision,
            task_item_number,
            item_seq,
        )

    def logical_delete_task_item(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        item_number: int,
    ) -> None:
        """
        Summary:
            指定された単一タスクおよび配下チェックリストを単一トランザクションで論理削除します。
        Description:
            1つの FwsSqliteUtil トランザクション内で、ticket_timeline_tasks および
            ticket_timeline_task_checklists の該当タスクに属するレコードの is_deleted を 1 に、
            updated_at を現在日時に更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            item_number: int - タスク連番。
        Returns:
            None - 戻り値なし。
        """
        task_delete_sql: str = (
            "UPDATE"
            "   ticket_timeline_tasks "
            "SET"
            "   is_deleted = 1"
            "   ,updated_at = DATETIME('now', 'localtime') "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND item_number = ?"
        )
        checklist_delete_sql: str = (
            "UPDATE"
            "   ticket_timeline_task_checklists "
            "SET"
            "   is_deleted = 1"
            "   ,updated_at = DATETIME('now', 'localtime') "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND task_item_number = ?"
        )
        params: tuple[Any, ...] = (ticket_number, prefecture, building_name, revision, item_number)
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            fws_sqlite_util_obj.execute_non_query(task_delete_sql, params)
            fws_sqlite_util_obj.execute_non_query(checklist_delete_sql, params)

    def logical_delete_by_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> None:
        """
        Summary:
            指定された複合キーの時系列タスクおよびチェックリスト全リビジョンを単一トランザクションで論理削除します。
        Description:
            1つの FwsSqliteUtil トランザクション内で、ticket_timeline_tasks および
            ticket_timeline_task_checklists の該当チケット全リビジョンの is_deleted を 1 に、
            updated_at を現在日時に更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            None - 戻り値なし。
        """
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            for table_name in _TIMELINE_TABLES:
                sql_text: str = (
                    f"UPDATE {table_name} "
                    "SET"
                    "   is_deleted = 1"
                    "   ,updated_at = DATETIME('now', 'localtime') "
                    "WHERE"
                    "   ticket_number = ?"
                    "   AND prefecture = ?"
                    "   AND building_name = ?"
                )
                fws_sqlite_util_obj.execute_non_query(
                    sql_text,
                    (ticket_number, prefecture, building_name),
                )
    #endregion

    #region Private Methods
    def _update_display_orders_in_tx(
        self,
        fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        ordered_item_numbers: list[int],
    ) -> None:
        """
        Summary:
            トランザクション内で時系列タスクの表示順序（display_order）を一括更新します。
        Description:
            ordered_item_numbers の並び順に従い各 item_number の display_order を 0, 1, 2... へ更新します。
        Args:
            fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil - 実行中トランザクションのDBユーティリティ。
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            ordered_item_numbers: list[int] - 並び順通りの item_number リスト。
        Returns:
            None - 戻り値なし。
        """
        sql_text: str = (
            "UPDATE"
            "   ticket_timeline_tasks "
            "SET"
            "   display_order = ?"
            "   ,updated_at = DATETIME('now', 'localtime') "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND item_number = ?"
        )
        for display_order, item_number in enumerate(ordered_item_numbers):
            fws_sqlite_util_obj.execute_non_query(
                sql_text,
                (
                    display_order,
                    ticket_number,
                    prefecture,
                    building_name,
                    revision,
                    item_number,
                ),
            )

    def _update_task_column(
        self,
        column_name: str,
        value: Any,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        item_number: int,
    ) -> None:
        """
        Summary:
            時系列タスクレコードの指定カラムを更新します。
        Description:
            ticket_timeline_tasks テーブルの該当タスクの指定カラムおよび updated_at を現在日時で更新します。
        Args:
            column_name: str - 更新対象カラム名。
            value: Any - 更新後の値。
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            item_number: int - タスク連番。
        Returns:
            None - 戻り値なし。
        """
        sql_text: str = (
            "UPDATE"
            "   ticket_timeline_tasks "
            f"SET {column_name} = ?"
            "   ,updated_at = DATETIME('now', 'localtime') "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND item_number = ?"
        )
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            fws_sqlite_util_obj.execute_non_query(
                sql_text,
                (value, ticket_number, prefecture, building_name, revision, item_number),
            )

    def _update_checklist_column(
        self,
        column_name: str,
        value: Any,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
        task_item_number: int,
        item_seq: int,
    ) -> None:
        """
        Summary:
            時系列チェックリストレコードの指定カラムを更新します。
        Description:
            ticket_timeline_task_checklists テーブルの該当チェック項目の指定カラムおよび updated_at を現在日時で更新します。
        Args:
            column_name: str - 更新対象カラム名。
            value: Any - 更新後の値。
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
        Returns:
            None - 戻り値なし。
        """
        sql_text: str = (
            "UPDATE"
            "   ticket_timeline_task_checklists "
            f"SET {column_name} = ?"
            "   ,updated_at = DATETIME('now', 'localtime') "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND task_item_number = ?"
            "   AND item_seq = ?"
        )
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            fws_sqlite_util_obj.execute_non_query(
                sql_text,
                (
                    value,
                    ticket_number,
                    prefecture,
                    building_name,
                    revision,
                    task_item_number,
                    item_seq,
                ),
            )

    def _map_row_to_task_entity(
        self,
        row: Any,
        check_items: list[dict[str, Any]],
    ) -> fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask:
        """
        Summary:
            DB取得行データを時系列タスクEntityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列およびチェックリスト項目辞書リストを
            FwsEntityChatTemplateTicketTimelineTask に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
            check_items: list[dict[str, Any]] - 配下チェックリスト項目辞書のリスト。
        Returns:
            fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask - マッピングされたタスクエンティティ。
        """
        return fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            item_number=int(row["item_number"]),
            display_order=int(row["display_order"]),
            task_template_id=str(row["task_template_id"]),
            category_name=str(row["category_name"]),
            task_name=str(row["task_name"]),
            task_time=str(row["task_time"]),
            memo=str(row["memo"]),
            is_completed=int(row["is_completed"]),
            check_items=check_items,
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )
    #endregion
#endregion
