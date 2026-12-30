"""
Summary:
    ダイアログスクリプトツールの実行セッション系テーブルデータアクセスモジュール。
Description:
    dialogue_sessions / dialogue_session_steps / dialogue_session_step_branches テーブルに対する
    検索・取得・スナップショット生成・任意位置挿入・並び替え・状態遷移・分岐適用・論理削除の
    SQL 実行およびトランザクション制御を担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
#endregion


#region classes
class FwsDatabaseAccessDialogueSession:
    """
    Summary:
        実行セッション・実行ステップ・実行分岐スナップショット専用 DAO クラス。
    Description:
        SQLite 接続とトランザクション制御および純粋な SQL 実行のみを担当し、
        業務バリデーションや UI 処理は保持しません。
    Example:
        dao = FwsDatabaseAccessDialogueSession(Path("db/fws_dialogue_script.db"))
        # -> <FwsDatabaseAccessDialogueSession object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            接続先のデータベースパスを保持して初期化します。
        Args:
            db_path: Path - 接続対象の自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            dao = FwsDatabaseAccessDialogueSession(Path("db/fws_dialogue_script.db"))
            # -> <FwsDatabaseAccessDialogueSession object>
        """
        self._db_path: Path = db_path
        """Path - 接続対象の自アプリ SQLite データベースファイルパス"""
    #endregion

    #region Public Methods
    def select_sessions(
        self,
        status: str,
        keywords: list[str],
    ) -> list[fws_types_dialogue_script.FwsSessionRecord]:
        """
        Summary:
            状態および複数キーワード（AND条件）に一致する未削除実行セッション一覧を取得します。
        Description:
            LIKE の % / _ 誤一致を防ぐため INSTR + LOWER を使用し、
            ステップ総件数および完了・スキップ済み件数を集計して日時降順で返却します。
        Args:
            status: str - セッション状態フィルタ（空文字時は全状態）。
            keywords: list[str] - AND検索対象キーワード一覧。
        Returns:
            list[fws_types_dialogue_script.FwsSessionRecord] - 一致する未削除セッション一覧。
        Example:
            rows = dao.select_sessions("in_progress", ["障害"])
            # -> [{'session_id': 'SS...', ...}]
        """
        where_clauses: list[str] = [
            "s.is_deleted = 0",
            "(? = '' OR s.status = ?)",
        ]
        params: list[str] = [status, status]

        for keyword in keywords:
            where_clauses.append(
                "("
                "INSTR(LOWER(s.title), LOWER(?)) > 0 "
                "OR INSTR(LOWER(s.category), LOWER(?)) > 0 "
                "OR INSTR(LOWER(s.root_script_title), LOWER(?)) > 0 "
                "OR INSTR(LOWER(s.memo), LOWER(?)) > 0"
                ")"
            )
            params.extend((keyword, keyword, keyword, keyword))

        sql_text: str = (
            "SELECT "
            "    s.session_id, s.root_script_id, s.root_script_title, s.title, "
            "    s.category, s.session_date, s.session_time, s.status, s.memo, "
            "    s.created_at, s.updated_at, "
            "    ("
            "        SELECT COUNT(*) FROM dialogue_session_steps st "
            "        WHERE st.session_id = s.session_id AND st.is_deleted = 0"
            "    ) AS step_count, "
            "    ("
            "        SELECT COUNT(*) FROM dialogue_session_steps st "
            "        WHERE st.session_id = s.session_id AND st.is_deleted = 0 "
            "          AND st.step_status IN ('done', 'skipped')"
            "    ) AS done_count "
            "FROM dialogue_sessions s "
            f"WHERE {' AND '.join(where_clauses)} "
            "ORDER BY s.session_date DESC, s.session_time DESC, s.session_id DESC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [self._row_to_session_record(row) for row in rows]

    def select_session_by_id(
        self,
        session_id: str,
    ) -> fws_types_dialogue_script.FwsSessionRecord:
        """
        Summary:
            指定されたセッションIDの未削除レコードを1件取得します。
        Args:
            session_id: str - 取得対象のセッションID。
        Returns:
            fws_types_dialogue_script.FwsSessionRecord - セッションレコード辞書。
        Raises:
            ValueError: 対象の未削除セッションが存在しない場合。
        Example:
            session = dao.select_session_by_id("SS1")
            # -> {'session_id': 'SS1', ...}
        """
        sql_text: str = (
            "SELECT "
            "    s.session_id, s.root_script_id, s.root_script_title, s.title, "
            "    s.category, s.session_date, s.session_time, s.status, s.memo, "
            "    s.created_at, s.updated_at, "
            "    ("
            "        SELECT COUNT(*) FROM dialogue_session_steps st "
            "        WHERE st.session_id = s.session_id AND st.is_deleted = 0"
            "    ) AS step_count, "
            "    ("
            "        SELECT COUNT(*) FROM dialogue_session_steps st "
            "        WHERE st.session_id = s.session_id AND st.is_deleted = 0 "
            "          AND st.step_status IN ('done', 'skipped')"
            "    ) AS done_count "
            "FROM dialogue_sessions s "
            "WHERE s.session_id = ? AND s.is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (session_id,))
        if row is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_NOT_FOUND,
                    [session_id],
                )
            )
        return self._row_to_session_record(row)

    def create_session_with_snapshot(
        self,
        session_record: fws_types_dialogue_script.FwsSessionInsertRecord,
        step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord],
        branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord],
    ) -> None:
        """
        Summary:
            セッションヘッダ・初期実行ステップ・初期分岐スナップショットを同一トランザクションで登録します。
        Args:
            session_record: fws_types_dialogue_script.FwsSessionInsertRecord - セッション辞書。
            step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord] - 初期ステップ一覧。
            branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord] - 初期分岐一覧。
        Returns:
            None - 戻り値なし。
        Example:
            dao.create_session_with_snapshot(session_rec, step_recs, branch_recs)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "INSERT INTO dialogue_sessions ("
                "    session_id, root_script_id, root_script_title, title, category, "
                "    session_date, session_time, status, memo, created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
                (
                    session_record["session_id"],
                    session_record["root_script_id"],
                    session_record["root_script_title"],
                    session_record["title"],
                    session_record["category"],
                    session_record["session_date"],
                    session_record["session_time"],
                    session_record["status"],
                    session_record["memo"],
                    session_record["created_at"],
                    session_record["updated_at"],
                ),
            )
            self._insert_session_steps_bulk(fws_sqlite_obj, step_records)
            self._insert_session_branches_bulk(fws_sqlite_obj, branch_records)

    def update_session(
        self,
        record: fws_types_dialogue_script.FwsSessionUpdateRecord,
    ) -> None:
        """
        Summary:
            既存の未削除実行セッションのヘッダ情報を更新します。
        Args:
            record: fws_types_dialogue_script.FwsSessionUpdateRecord - 更新用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.update_session(record)
            # -> None
        """
        sql_text: str = (
            "UPDATE dialogue_sessions "
            "SET title = ?, category = ?, status = ?, memo = ?, updated_at = ? "
            "WHERE session_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["title"],
                    record["category"],
                    record["status"],
                    record["memo"],
                    record["updated_at"],
                    record["session_id"],
                ),
            )

    def update_session_status(
        self,
        session_id: str,
        status: str,
        updated_at: str,
    ) -> None:
        """
        Summary:
            指定セッションの状態のみを更新します。
        Args:
            session_id: str - 対象セッションID。
            status: str - 新しい状態コード。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        Example:
            dao.update_session_status("SS1", "completed", "2026-12-30T11:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions "
                "SET status = ?, updated_at = ? "
                "WHERE session_id = ? AND is_deleted = 0;",
                (status, updated_at, session_id),
            )

    def logical_delete_session(self, session_id: str, updated_at: str) -> None:
        """
        Summary:
            指定セッションおよび配下の実行ステップ・分岐スナップショットを論理削除します。
        Args:
            session_id: str - 削除対象セッションID。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        Example:
            dao.logical_delete_session("SS1", "2026-12-30T11:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_step_branches "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_steps "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )

    def select_session_steps(
        self,
        session_id: str,
    ) -> list[fws_types_dialogue_script.FwsSessionStepRecord]:
        """
        Summary:
            指定セッションの未削除実行ステップを表示順昇順で取得します。
        Args:
            session_id: str - 対象セッションID。
        Returns:
            list[fws_types_dialogue_script.FwsSessionStepRecord] - 未削除実行ステップ一覧。
        Example:
            steps = dao.select_session_steps("SS1")
            # -> [{'session_step_id': 'SR1', 'step_order': 1, ...}]
        """
        sql_text: str = (
            "SELECT "
            "    session_step_id, session_id, step_order, depth, direction, "
            "    summary, content, actual_response, step_status, executed_time, "
            "    origin_type, source_script_id, source_script_title, source_step_id, "
            "    applied_branch_label, applied_switch_mode, applied_target_script_id, "
            "    applied_target_script_title, created_at, updated_at "
            "FROM dialogue_session_steps "
            "WHERE session_id = ? AND is_deleted = 0 "
            "ORDER BY step_order ASC, session_step_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, (session_id,))
        return [self._row_to_session_step_record(row) for row in rows]

    def select_session_step_by_id(
        self,
        session_step_id: str,
    ) -> fws_types_dialogue_script.FwsSessionStepRecord:
        """
        Summary:
            指定された実行ステップIDの未削除レコードを1件取得します。
        Args:
            session_step_id: str - 取得対象の実行ステップID。
        Returns:
            fws_types_dialogue_script.FwsSessionStepRecord - 実行ステップ辞書。
        Raises:
            ValueError: 対象の未削除実行ステップが存在しない場合。
        Example:
            step = dao.select_session_step_by_id("SR1")
            # -> {'session_step_id': 'SR1', ...}
        """
        sql_text: str = (
            "SELECT "
            "    session_step_id, session_id, step_order, depth, direction, "
            "    summary, content, actual_response, step_status, executed_time, "
            "    origin_type, source_script_id, source_script_title, source_step_id, "
            "    applied_branch_label, applied_switch_mode, applied_target_script_id, "
            "    applied_target_script_title, created_at, updated_at "
            "FROM dialogue_session_steps "
            "WHERE session_step_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (session_step_id,))
        if row is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_STEP_NOT_FOUND,
                    [session_step_id],
                )
            )
        return self._row_to_session_step_record(row)

    def insert_session_step(
        self,
        record: fws_types_dialogue_script.FwsSessionStepInsertRecord,
        insert_index: int | None,
    ) -> None:
        """
        Summary:
            実行ステップを任意位置へ挿入し、セッション全体の step_order を連番再採番します。
        Args:
            record: fws_types_dialogue_script.FwsSessionStepInsertRecord - 挿入ステップ辞書。
            insert_index: int | None - 0始まり挿入位置（None 時は末尾）。
        Returns:
            None - 戻り値なし。
        Example:
            dao.insert_session_step(step_record, 1)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            existing_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT session_step_id FROM dialogue_session_steps "
                "WHERE session_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, session_step_id ASC;",
                (record["session_id"],),
            )
            ordered_ids: list[str] = [str(row["session_step_id"]) for row in existing_rows]

            insert_copy: fws_types_dialogue_script.FwsSessionStepInsertRecord = dict(record)  # type: ignore[assignment]
            insert_copy["step_order"] = max(len(ordered_ids) + 1, 1)
            self._insert_session_steps_bulk(fws_sqlite_obj, [insert_copy])

            if insert_index is None or insert_index >= len(ordered_ids):
                ordered_ids.append(record["session_step_id"])
            else:
                clamped_index: int = max(0, insert_index)
                ordered_ids.insert(clamped_index, record["session_step_id"])

            self._renumber_session_steps(
                fws_sqlite_obj,
                record["session_id"],
                ordered_ids,
                record["updated_at"],
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions SET updated_at = ? WHERE session_id = ? AND is_deleted = 0;",
                (record["updated_at"], record["session_id"]),
            )

    def update_session_step(
        self,
        record: fws_types_dialogue_script.FwsSessionStepUpdateRecord,
    ) -> None:
        """
        Summary:
            既存の未削除実行ステップを更新します。
        Args:
            record: fws_types_dialogue_script.FwsSessionStepUpdateRecord - 更新用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.update_session_step(record)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_steps "
                "SET direction = ?, summary = ?, content = ?, actual_response = ?, "
                "    step_status = ?, executed_time = ?, updated_at = ? "
                "WHERE session_step_id = ? AND is_deleted = 0;",
                (
                    record["direction"],
                    record["summary"],
                    record["content"],
                    record["actual_response"],
                    record["step_status"],
                    record["executed_time"],
                    record["updated_at"],
                    record["session_step_id"],
                ),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions "
                "SET updated_at = ? "
                "WHERE session_id = ("
                "    SELECT session_id FROM dialogue_session_steps WHERE session_step_id = ?"
                ") AND is_deleted = 0;",
                (record["updated_at"], record["session_step_id"]),
            )

    def advance_step_status(
        self,
        session_id: str,
        current_step_id: str,
        new_status: str,
        executed_time: str,
        next_active_step_id: str,
        updated_at: str,
    ) -> None:
        """
        Summary:
            現在ステップの状態更新と次ステップの進行中化を同一トランザクションで実行します。
        Args:
            session_id: str - 対象セッションID。
            current_step_id: str - 更新対象ステップID。
            new_status: str - 現在ステップの新状態（done / skipped）。
            executed_time: str - 実施時刻（HH:MM または空文字）。
            next_active_step_id: str - 次に進行中へ移すステップID（なければ空文字）。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        Example:
            dao.advance_step_status("SS1", "SR1", "done", "10:15", "SR2", "2026-12-30T10:15:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_steps "
                "SET step_status = ?, executed_time = ?, updated_at = ? "
                "WHERE session_step_id = ? AND session_id = ? AND is_deleted = 0;",
                (new_status, executed_time, updated_at, current_step_id, session_id),
            )
            if next_active_step_id:
                fws_sqlite_obj.execute_non_query(
                    "UPDATE dialogue_session_steps "
                    "SET step_status = ?, updated_at = ? "
                    "WHERE session_step_id = ? AND session_id = ? AND is_deleted = 0;",
                    (
                        fws_const_dialogue_script.STEP_STATUS_ACTIVE,
                        updated_at,
                        next_active_step_id,
                        session_id,
                    ),
                )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions SET updated_at = ? WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )

    def reorder_session_steps(
        self,
        session_id: str,
        ordered_step_ids: list[str],
        updated_at: str,
    ) -> None:
        """
        Summary:
            指定されたステップID順に実行ステップの step_order を一括更新します。
        Args:
            session_id: str - 対象セッションID。
            ordered_step_ids: list[str] - 新しい順序の実行ステップID一覧。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        Example:
            dao.reorder_session_steps("SS1", ["SR2", "SR1"], "2026-12-30T10:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            existing_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT session_step_id FROM dialogue_session_steps "
                "WHERE session_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, session_step_id ASC;",
                (session_id,),
            )
            existing_ids: list[str] = [str(row["session_step_id"]) for row in existing_rows]
            existing_set: set[str] = set(existing_ids)

            merged_ids: list[str] = []
            seen: set[str] = set()
            for step_id in ordered_step_ids:
                if step_id in existing_set and step_id not in seen:
                    seen.add(step_id)
                    merged_ids.append(step_id)
            for step_id in existing_ids:
                if step_id not in seen:
                    seen.add(step_id)
                    merged_ids.append(step_id)

            self._renumber_session_steps(fws_sqlite_obj, session_id, merged_ids, updated_at)
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions SET updated_at = ? WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )

    def logical_delete_session_step(
        self,
        session_id: str,
        session_step_id: str,
        updated_at: str,
    ) -> None:
        """
        Summary:
            指定実行ステップおよび配下分岐スナップショットを論理削除し、残ステップを連番再採番します。
        Args:
            session_id: str - 所属セッションID。
            session_step_id: str - 削除対象の実行ステップID。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        Example:
            dao.logical_delete_session_step("SS1", "SR1", "2026-12-30T10:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_step_branches "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE session_step_id = ? AND is_deleted = 0;",
                (updated_at, session_step_id),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_steps "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE session_step_id = ? AND session_id = ? AND is_deleted = 0;",
                (updated_at, session_step_id, session_id),
            )
            remaining_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT session_step_id FROM dialogue_session_steps "
                "WHERE session_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, session_step_id ASC;",
                (session_id,),
            )
            remaining_ids: list[str] = [str(row["session_step_id"]) for row in remaining_rows]
            self._renumber_session_steps(fws_sqlite_obj, session_id, remaining_ids, updated_at)
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions SET updated_at = ? WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )

    def select_session_branches_by_step(
        self,
        session_step_id: str,
    ) -> list[fws_types_dialogue_script.FwsSessionBranchRecord]:
        """
        Summary:
            指定実行ステップに紐づく未削除分岐スナップショットを表示順昇順で取得します。
        Args:
            session_step_id: str - 対象実行ステップID。
        Returns:
            list[fws_types_dialogue_script.FwsSessionBranchRecord] - 分岐スナップショット一覧。
        Example:
            branches = dao.select_session_branches_by_step("SR1")
            # -> [{'session_branch_id': 'SB1', ...}]
        """
        sql_text: str = (
            "SELECT "
            "    session_branch_id, session_id, session_step_id, display_order, "
            "    condition_label, switch_mode, target_script_id, target_script_title, "
            "    memo, created_at, updated_at "
            "FROM dialogue_session_step_branches "
            "WHERE session_step_id = ? AND is_deleted = 0 "
            "ORDER BY display_order ASC, session_branch_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, (session_step_id,))
        return [self._row_to_session_branch_record(row) for row in rows]

    def select_session_branches_by_session(
        self,
        session_id: str,
    ) -> list[fws_types_dialogue_script.FwsSessionBranchRecord]:
        """
        Summary:
            指定セッションに属するすべての未削除分岐スナップショットを取得します。
        Args:
            session_id: str - 対象セッションID。
        Returns:
            list[fws_types_dialogue_script.FwsSessionBranchRecord] - 分岐スナップショット一覧。
        Example:
            branches = dao.select_session_branches_by_session("SS1")
            # -> [{'session_branch_id': 'SB1', ...}]
        """
        sql_text: str = (
            "SELECT "
            "    session_branch_id, session_id, session_step_id, display_order, "
            "    condition_label, switch_mode, target_script_id, target_script_title, "
            "    memo, created_at, updated_at "
            "FROM dialogue_session_step_branches "
            "WHERE session_id = ? AND is_deleted = 0 "
            "ORDER BY session_step_id ASC, display_order ASC, session_branch_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, (session_id,))
        return [self._row_to_session_branch_record(row) for row in rows]

    def select_session_branch_by_id(
        self,
        session_branch_id: str,
    ) -> fws_types_dialogue_script.FwsSessionBranchRecord:
        """
        Summary:
            指定された実行分岐IDの未削除レコードを1件取得します。
        Args:
            session_branch_id: str - 取得対象の実行分岐ID。
        Returns:
            fws_types_dialogue_script.FwsSessionBranchRecord - 分岐スナップショット辞書。
        Raises:
            ValueError: 対象の未削除分岐スナップショットが存在しない場合。
        Example:
            branch = dao.select_session_branch_by_id("SB1")
            # -> {'session_branch_id': 'SB1', ...}
        """
        sql_text: str = (
            "SELECT "
            "    session_branch_id, session_id, session_step_id, display_order, "
            "    condition_label, switch_mode, target_script_id, target_script_title, "
            "    memo, created_at, updated_at "
            "FROM dialogue_session_step_branches "
            "WHERE session_branch_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (session_branch_id,))
        if row is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_BRANCH_NOT_FOUND,
                    [session_branch_id],
                )
            )
        return self._row_to_session_branch_record(row)

    def apply_branch_transition(
        self,
        session_id: str,
        anchor_session_step_id: str,
        anchor_step_status: str,
        anchor_executed_time: str,
        applied_branch_label: str,
        switch_mode: str,
        target_script_id: str,
        target_script_title: str,
        new_step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord],
        new_branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord],
        updated_at: str,
    ) -> None:
        """
        Summary:
            後続切替（replace）または途中差し込み（insert）を単一トランザクションで原子的に適用します。
        Description:
            ① トリガー行の step_status / executed_time / applied_* を更新します。
            ② replace の場合はトリガーより後の既存ステップと分岐スナップショットを論理削除します。
               insert の場合は既存の他 active ステップを pending へ戻します。
            ③ 新規展開ステップおよび分岐スナップショットを INSERT します。
            ④ 残存＋新規ステップ全体の step_order を 1..M で連番再採番します。
            ⑤ 親セッションの updated_at を更新します。
        Args:
            session_id: str - 対象セッションID。
            anchor_session_step_id: str - 分岐トリガーとなる実行ステップID。
            anchor_step_status: str - トリガー行に記録する状態。
            anchor_executed_time: str - トリガー行に記録する実施時刻（HH:MM）。
            applied_branch_label: str - 適用した分岐条件ラベル。
            switch_mode: str - 切替方式（replace / insert）。
            target_script_id: str - 切替先台本ID。
            target_script_title: str - 切替先台本名。
            new_step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord] - 展開ステップ群。
            new_branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord] - 展開分岐群。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: アンカーステップが見つからない場合。
        Example:
            dao.apply_branch_transition(
                "SS1", "SR2", "done", "10:30", "NG", "insert", "SC2", "例外対応",
                new_steps, new_branches, "2026-12-30T10:30:00.000"
            )
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            anchor_row: Any = fws_sqlite_obj.execute_fetch_one(
                "SELECT step_order FROM dialogue_session_steps "
                "WHERE session_step_id = ? AND session_id = ? AND is_deleted = 0;",
                (anchor_session_step_id, session_id),
            )
            if anchor_row is None:
                raise ValueError(
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_WARN_SESSION_STEP_NOT_FOUND,
                        [anchor_session_step_id],
                    )
                )
            anchor_order: int = int(anchor_row["step_order"])

            existing_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT session_step_id, step_order FROM dialogue_session_steps "
                "WHERE session_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, session_step_id ASC;",
                (session_id,),
            )

            # ① トリガー行のステータス・実施時刻・適用済み分岐情報を更新
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_session_steps "
                "SET step_status = ?, executed_time = ?, applied_branch_label = ?, "
                "    applied_switch_mode = ?, applied_target_script_id = ?, "
                "    applied_target_script_title = ?, updated_at = ? "
                "WHERE session_step_id = ? AND session_id = ? AND is_deleted = 0;",
                (
                    anchor_step_status,
                    anchor_executed_time,
                    applied_branch_label,
                    switch_mode,
                    target_script_id,
                    target_script_title,
                    updated_at,
                    anchor_session_step_id,
                    session_id,
                ),
            )

            before_and_anchor_ids: list[str] = []
            after_ids: list[str] = []
            for row in existing_rows:
                row_step_id: str = str(row["session_step_id"])
                row_order: int = int(row["step_order"])
                if row_order <= anchor_order:
                    before_and_anchor_ids.append(row_step_id)
                else:
                    after_ids.append(row_step_id)

            # ② replace 時は後続ステップと分岐を削除、insert 時は他 active ステップを pending へ戻す
            if switch_mode == fws_const_dialogue_script.SWITCH_MODE_REPLACE:
                if after_ids:
                    placeholders: str = ", ".join("?" for _ in after_ids)
                    delete_params: list[Any] = [updated_at, session_id, *after_ids]
                    fws_sqlite_obj.execute_non_query(
                        "UPDATE dialogue_session_step_branches "
                        "SET is_deleted = 1, updated_at = ? "
                        f"WHERE session_id = ? AND is_deleted = 0 AND session_step_id IN ({placeholders});",
                        delete_params,
                    )
                    fws_sqlite_obj.execute_non_query(
                        "UPDATE dialogue_session_steps "
                        "SET is_deleted = 1, updated_at = ? "
                        f"WHERE session_id = ? AND is_deleted = 0 AND session_step_id IN ({placeholders});",
                        delete_params,
                    )
                surviving_after_ids: list[str] = []
            else:
                fws_sqlite_obj.execute_non_query(
                    "UPDATE dialogue_session_steps "
                    "SET step_status = ?, updated_at = ? "
                    "WHERE session_id = ? AND is_deleted = 0 AND step_status = ? "
                    "  AND session_step_id <> ?;",
                    (
                        fws_const_dialogue_script.STEP_STATUS_PENDING,
                        updated_at,
                        session_id,
                        fws_const_dialogue_script.STEP_STATUS_ACTIVE,
                        anchor_session_step_id,
                    ),
                )
                surviving_after_ids = after_ids

            # ③ 新規展開ステップおよび分岐スナップショットを INSERT
            base_order: int = len(existing_rows) + 1
            staged_steps: list[fws_types_dialogue_script.FwsSessionStepInsertRecord] = []
            new_step_ids: list[str] = []
            for offset, step_rec in enumerate(new_step_records):
                step_copy: fws_types_dialogue_script.FwsSessionStepInsertRecord = dict(step_rec)  # type: ignore[assignment]
                step_copy["step_order"] = base_order + offset
                staged_steps.append(step_copy)
                new_step_ids.append(step_copy["session_step_id"])

            self._insert_session_steps_bulk(fws_sqlite_obj, staged_steps)
            self._insert_session_branches_bulk(fws_sqlite_obj, new_branch_records)

            # ④ 残存＋新規ステップ全体を 1..M で連番再採番
            final_ordered_ids: list[str] = (
                before_and_anchor_ids + new_step_ids + surviving_after_ids
            )
            self._renumber_session_steps(fws_sqlite_obj, session_id, final_ordered_ids, updated_at)

            # ⑤ 親セッションの更新日時を更新
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_sessions SET updated_at = ? WHERE session_id = ? AND is_deleted = 0;",
                (updated_at, session_id),
            )
    #endregion

    #region Private Methods
    def _insert_session_steps_bulk(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord],
    ) -> None:
        """
        Summary:
            既存トランザクション内で実行ステップ群を一括 INSERT します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中の SQLite 接続オブジェクト。
            step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord] - 登録ステップ群。
        Returns:
            None - 戻り値なし。
        """
        if not step_records:
            return
        fws_sqlite_obj.execute_many(
            "INSERT INTO dialogue_session_steps ("
            "    session_step_id, session_id, step_order, depth, direction, "
            "    summary, content, actual_response, step_status, executed_time, "
            "    origin_type, source_script_id, source_script_title, source_step_id, "
            "    applied_branch_label, applied_switch_mode, applied_target_script_id, "
            "    applied_target_script_title, created_at, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
            [
                (
                    step["session_step_id"],
                    step["session_id"],
                    step["step_order"],
                    step["depth"],
                    step["direction"],
                    step["summary"],
                    step["content"],
                    step["actual_response"],
                    step["step_status"],
                    step["executed_time"],
                    step["origin_type"],
                    step["source_script_id"],
                    step["source_script_title"],
                    step["source_step_id"],
                    step["applied_branch_label"],
                    step["applied_switch_mode"],
                    step["applied_target_script_id"],
                    step["applied_target_script_title"],
                    step["created_at"],
                    step["updated_at"],
                )
                for step in step_records
            ],
        )

    def _insert_session_branches_bulk(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord],
    ) -> None:
        """
        Summary:
            既存トランザクション内で分岐スナップショット群を一括 INSERT します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中の SQLite 接続オブジェクト。
            branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord] - 登録分岐群。
        Returns:
            None - 戻り値なし。
        """
        if not branch_records:
            return
        fws_sqlite_obj.execute_many(
            "INSERT INTO dialogue_session_step_branches ("
            "    session_branch_id, session_id, session_step_id, display_order, "
            "    condition_label, switch_mode, target_script_id, target_script_title, "
            "    memo, created_at, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
            [
                (
                    branch["session_branch_id"],
                    branch["session_id"],
                    branch["session_step_id"],
                    branch["display_order"],
                    branch["condition_label"],
                    branch["switch_mode"],
                    branch["target_script_id"],
                    branch["target_script_title"],
                    branch["memo"],
                    branch["created_at"],
                    branch["updated_at"],
                )
                for branch in branch_records
            ],
        )

    def _renumber_session_steps(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        session_id: str,
        ordered_step_ids: list[str],
        updated_at: str,
    ) -> None:
        """
        Summary:
            既存トランザクション内で指定順序に従い実行ステップの step_order を 1..N へ再採番します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中の SQLite 接続オブジェクト。
            session_id: str - 対象セッションID。
            ordered_step_ids: list[str] - 連番振り直し対象の実行ステップID列。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        """
        params: list[tuple[int, str, str, str]] = [
            (index, updated_at, step_id, session_id)
            for index, step_id in enumerate(ordered_step_ids, start=1)
        ]
        if params:
            fws_sqlite_obj.execute_many(
                "UPDATE dialogue_session_steps "
                "SET step_order = ?, updated_at = ? "
                "WHERE session_step_id = ? AND session_id = ? AND is_deleted = 0;",
                params,
            )

    @staticmethod
    def _row_to_session_record(row: Any) -> fws_types_dialogue_script.FwsSessionRecord:
        """
        Summary:
            sqlite3.Row を FwsSessionRecord 辞書へ変換します。
        Args:
            row: Any - 取得行オブジェクト。
        Returns:
            fws_types_dialogue_script.FwsSessionRecord - 変換後のセッションレコード辞書。
        """
        return {
            "session_id": str(row["session_id"]),
            "root_script_id": str(row["root_script_id"]),
            "root_script_title": str(row["root_script_title"]),
            "title": str(row["title"]),
            "category": str(row["category"]),
            "session_date": str(row["session_date"]),
            "session_time": str(row["session_time"]),
            "status": str(row["status"]),
            "memo": str(row["memo"]),
            "step_count": int(row["step_count"]),
            "done_count": int(row["done_count"]),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    @staticmethod
    def _row_to_session_step_record(row: Any) -> fws_types_dialogue_script.FwsSessionStepRecord:
        """
        Summary:
            sqlite3.Row を FwsSessionStepRecord 辞書へ変換します。
        Args:
            row: Any - 取得行オブジェクト。
        Returns:
            fws_types_dialogue_script.FwsSessionStepRecord - 変換後の実行ステップレコード辞書。
        """
        return {
            "session_step_id": str(row["session_step_id"]),
            "session_id": str(row["session_id"]),
            "step_order": int(row["step_order"]),
            "depth": int(row["depth"]),
            "direction": str(row["direction"]),
            "summary": str(row["summary"]),
            "content": str(row["content"]),
            "actual_response": str(row["actual_response"]),
            "step_status": str(row["step_status"]),
            "executed_time": str(row["executed_time"]),
            "origin_type": str(row["origin_type"]),
            "source_script_id": str(row["source_script_id"]),
            "source_script_title": str(row["source_script_title"]),
            "source_step_id": str(row["source_step_id"]),
            "applied_branch_label": str(row["applied_branch_label"]),
            "applied_switch_mode": str(row["applied_switch_mode"]),
            "applied_target_script_id": str(row["applied_target_script_id"]),
            "applied_target_script_title": str(row["applied_target_script_title"]),
            "branch_count": 0,
            "branch_summary": "",
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    @staticmethod
    def _row_to_session_branch_record(row: Any) -> fws_types_dialogue_script.FwsSessionBranchRecord:
        """
        Summary:
            sqlite3.Row を FwsSessionBranchRecord 辞書へ変換します。
        Args:
            row: Any - 取得行オブジェクト。
        Returns:
            fws_types_dialogue_script.FwsSessionBranchRecord - 変換後の分岐スナップショット辞書。
        """
        return {
            "session_branch_id": str(row["session_branch_id"]),
            "session_id": str(row["session_id"]),
            "session_step_id": str(row["session_step_id"]),
            "display_order": int(row["display_order"]),
            "condition_label": str(row["condition_label"]),
            "switch_mode": str(row["switch_mode"]),
            "target_script_id": str(row["target_script_id"]),
            "target_script_title": str(row["target_script_title"]),
            "memo": str(row["memo"]),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }
    #endregion
#endregion
