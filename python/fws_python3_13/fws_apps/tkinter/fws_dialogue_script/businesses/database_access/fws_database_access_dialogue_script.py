"""
Summary:
    ダイアログスクリプトツールの台本系テーブルデータアクセスモジュール。
Description:
    dialogue_scripts / dialogue_script_steps / dialogue_script_branches テーブルに対する
    検索・取得・登録・更新・任意位置挿入・並び替え・複製・論理削除の SQL 実行を担当します。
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
class FwsDatabaseAccessDialogueScript:
    """
    Summary:
        台本・台本ステップ・台本分岐条件テーブル専用のデータベースアクセスクラス。
    Description:
        SQLite 接続とトランザクション制御および純粋な SQL 発行のみを担当し、
        業務バリデーションや UI 処理は保持しません。
    Example:
        dao = FwsDatabaseAccessDialogueScript(Path("db/fws_dialogue_script.db"))
        # -> <FwsDatabaseAccessDialogueScript object>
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
            dao = FwsDatabaseAccessDialogueScript(Path("db/fws_dialogue_script.db"))
            # -> <FwsDatabaseAccessDialogueScript object>
        """
        self._db_path: Path = db_path
        """Path - 接続対象の自アプリ SQLite データベースファイルパス"""
    #endregion

    #region Public Methods
    def select_scripts(
        self,
        category: str,
        keywords: list[str],
    ) -> list[fws_types_dialogue_script.FwsScriptRecord]:
        """
        Summary:
            カテゴリおよび複数キーワード（AND条件）に一致する未削除台本一覧を取得します。
        Description:
            LIKE の % / _ 誤一致を防ぐため INSTR + LOWER を使用し、
            未削除ステップ件数を集計した上でカテゴリ・台本名・ID昇順で返却します。
        Args:
            category: str - カテゴリ絞り込み文字列（空文字時は条件なし）。
            keywords: list[str] - AND検索対象キーワード一覧。
        Returns:
            list[fws_types_dialogue_script.FwsScriptRecord] - 一致する未削除台本一覧。
        Example:
            rows = dao.select_scripts("障害対応", ["一次"])
            # -> [{'script_id': 'SC...', ...}]
        """
        where_clauses: list[str] = [
            "s.is_deleted = 0",
            "(? = '' OR INSTR(LOWER(s.category), LOWER(?)) > 0)",
        ]
        params: list[str] = [category, category]

        for keyword in keywords:
            where_clauses.append(
                "("
                "INSTR(LOWER(s.category), LOWER(?)) > 0 "
                "OR INSTR(LOWER(s.title), LOWER(?)) > 0 "
                "OR INSTR(LOWER(s.description), LOWER(?)) > 0"
                ")"
            )
            params.extend((keyword, keyword, keyword))

        sql_text: str = (
            "SELECT "
            "    s.script_id, "
            "    s.category, "
            "    s.usage_type, "
            "    s.title, "
            "    s.description, "
            "    s.created_at, "
            "    s.updated_at, "
            "    ("
            "        SELECT COUNT(*) FROM dialogue_script_steps st "
            "        WHERE st.script_id = s.script_id AND st.is_deleted = 0"
            "    ) AS step_count "
            "FROM dialogue_scripts s "
            f"WHERE {' AND '.join(where_clauses)} "
            "ORDER BY s.category ASC, s.title ASC, s.script_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [self._row_to_script_record(row) for row in rows]

    def select_all_scripts(self) -> list[fws_types_dialogue_script.FwsScriptRecord]:
        """
        Summary:
            すべての未削除台本一覧を取得します。
        Args:
            なし
        Returns:
            list[fws_types_dialogue_script.FwsScriptRecord] - 未削除台本一覧。
        Example:
            rows = dao.select_all_scripts()
            # -> [{'script_id': 'SC...', ...}]
        """
        return self.select_scripts("", [])

    def select_script_by_id(
        self,
        script_id: str,
    ) -> fws_types_dialogue_script.FwsScriptRecord:
        """
        Summary:
            指定された台本IDの未削除レコードを1件取得します。
        Args:
            script_id: str - 取得対象の台本ID。
        Returns:
            fws_types_dialogue_script.FwsScriptRecord - 台本レコード辞書。
        Raises:
            ValueError: 対象の未削除台本が存在しない場合。
        Example:
            script = dao.select_script_by_id("SC20261230100000123_ab12")
            # -> {'script_id': 'SC...', ...}
        """
        sql_text: str = (
            "SELECT "
            "    s.script_id, "
            "    s.category, "
            "    s.usage_type, "
            "    s.title, "
            "    s.description, "
            "    s.created_at, "
            "    s.updated_at, "
            "    ("
            "        SELECT COUNT(*) FROM dialogue_script_steps st "
            "        WHERE st.script_id = s.script_id AND st.is_deleted = 0"
            "    ) AS step_count "
            "FROM dialogue_scripts s "
            "WHERE s.script_id = ? AND s.is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (script_id,))
        if row is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SCRIPT_NOT_FOUND,
                    [script_id],
                )
            )
        return self._row_to_script_record(row)

    def select_distinct_categories(self) -> list[str]:
        """
        Summary:
            未削除台本に登録されているカテゴリの重複排除一覧を取得します。
        Args:
            なし
        Returns:
            list[str] - 重複排除済みカテゴリ一覧（昇順）。
        Example:
            categories = dao.select_distinct_categories()
            # -> ['保守作業', '障害対応']
        """
        sql_text: str = (
            "SELECT DISTINCT category "
            "FROM dialogue_scripts "
            "WHERE is_deleted = 0 AND trim(category) <> '' "
            "ORDER BY category ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [str(row["category"]) for row in rows if str(row["category"]).strip()]

    def insert_script(
        self,
        record: fws_types_dialogue_script.FwsScriptInsertRecord,
    ) -> None:
        """
        Summary:
            dialogue_scripts テーブルへ台本レコードを新規登録します。
        Args:
            record: fws_types_dialogue_script.FwsScriptInsertRecord - 新規登録用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.insert_script(record)
            # -> None
        """
        sql_text: str = (
            "INSERT INTO dialogue_scripts ("
            "    script_id, category, usage_type, title, description, created_at, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?);"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["script_id"],
                    record["category"],
                    record["usage_type"],
                    record["title"],
                    record["description"],
                    record["created_at"],
                    record["updated_at"],
                ),
            )

    def update_script(
        self,
        record: fws_types_dialogue_script.FwsScriptUpdateRecord,
    ) -> None:
        """
        Summary:
            dialogue_scripts テーブルの既存未削除レコードを更新します。
        Args:
            record: fws_types_dialogue_script.FwsScriptUpdateRecord - 更新用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.update_script(record)
            # -> None
        """
        sql_text: str = (
            "UPDATE dialogue_scripts "
            "SET category = ?, usage_type = ?, title = ?, description = ?, updated_at = ? "
            "WHERE script_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["category"],
                    record["usage_type"],
                    record["title"],
                    record["description"],
                    record["updated_at"],
                    record["script_id"],
                ),
            )

    def logical_delete_script(self, script_id: str, updated_at: str) -> None:
        """
        Summary:
            指定台本および配下のステップ・分岐条件を同一トランザクションで論理削除します。
        Args:
            script_id: str - 削除対象の台本ID。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            dao.logical_delete_script("SC1", "2026-12-30T10:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_branches "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE script_id = ? AND is_deleted = 0;",
                (updated_at, script_id),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_steps "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE script_id = ? AND is_deleted = 0;",
                (updated_at, script_id),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE script_id = ? AND is_deleted = 0;",
                (updated_at, script_id),
            )

    def insert_duplicated_script(
        self,
        script_record: fws_types_dialogue_script.FwsScriptInsertRecord,
        step_records: list[fws_types_dialogue_script.FwsScriptStepInsertRecord],
        branch_records: list[fws_types_dialogue_script.FwsScriptBranchInsertRecord],
    ) -> None:
        """
        Summary:
            複製用の台本・全ステップ・全分岐条件を同一トランザクションで一括登録します。
        Args:
            script_record: fws_types_dialogue_script.FwsScriptInsertRecord - 複製先台本レコード。
            step_records: list[fws_types_dialogue_script.FwsScriptStepInsertRecord] - 複製先ステップ群。
            branch_records: list[fws_types_dialogue_script.FwsScriptBranchInsertRecord] - 複製先分岐群。
        Returns:
            None - 戻り値なし。
        Example:
            dao.insert_duplicated_script(script_rec, step_recs, branch_recs)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "INSERT INTO dialogue_scripts ("
                "    script_id, category, usage_type, title, description, created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?);",
                (
                    script_record["script_id"],
                    script_record["category"],
                    script_record["usage_type"],
                    script_record["title"],
                    script_record["description"],
                    script_record["created_at"],
                    script_record["updated_at"],
                ),
            )
            if step_records:
                fws_sqlite_obj.execute_many(
                    "INSERT INTO dialogue_script_steps ("
                    "    step_id, script_id, step_order, direction, summary, content, note, "
                    "    created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);",
                    [
                        (
                            step["step_id"],
                            step["script_id"],
                            step["step_order"],
                            step["direction"],
                            step["summary"],
                            step["content"],
                            step["note"],
                            step["created_at"],
                            step["updated_at"],
                        )
                        for step in step_records
                    ],
                )
            if branch_records:
                fws_sqlite_obj.execute_many(
                    "INSERT INTO dialogue_script_branches ("
                    "    branch_id, script_id, step_id, display_order, condition_label, "
                    "    switch_mode, target_script_id, memo, created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
                    [
                        (
                            branch["branch_id"],
                            branch["script_id"],
                            branch["step_id"],
                            branch["display_order"],
                            branch["condition_label"],
                            branch["switch_mode"],
                            branch["target_script_id"],
                            branch["memo"],
                            branch["created_at"],
                            branch["updated_at"],
                        )
                        for branch in branch_records
                    ],
                )

    def select_script_steps(
        self,
        script_id: str,
    ) -> list[fws_types_dialogue_script.FwsScriptStepRecord]:
        """
        Summary:
            指定台本の未削除ステップを表示順昇順で取得します。
        Args:
            script_id: str - 対象台本ID。
        Returns:
            list[fws_types_dialogue_script.FwsScriptStepRecord] - 未削除ステップ一覧。
        Example:
            steps = dao.select_script_steps("SC1")
            # -> [{'step_id': 'ST1', 'step_order': 1, ...}]
        """
        sql_text: str = (
            "SELECT "
            "    step_id, script_id, step_order, direction, summary, content, note, "
            "    created_at, updated_at "
            "FROM dialogue_script_steps "
            "WHERE script_id = ? AND is_deleted = 0 "
            "ORDER BY step_order ASC, step_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, (script_id,))
        return [self._row_to_script_step_record(row) for row in rows]

    def select_script_step_by_id(
        self,
        step_id: str,
    ) -> fws_types_dialogue_script.FwsScriptStepRecord:
        """
        Summary:
            指定された台本ステップIDの未削除レコードを1件取得します。
        Args:
            step_id: str - 取得対象のステップID。
        Returns:
            fws_types_dialogue_script.FwsScriptStepRecord - ステップレコード辞書。
        Raises:
            ValueError: 対象の未削除ステップが存在しない場合。
        Example:
            step = dao.select_script_step_by_id("ST1")
            # -> {'step_id': 'ST1', ...}
        """
        sql_text: str = (
            "SELECT "
            "    step_id, script_id, step_order, direction, summary, content, note, "
            "    created_at, updated_at "
            "FROM dialogue_script_steps "
            "WHERE step_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (step_id,))
        if row is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_STEP_NOT_FOUND,
                    [step_id],
                )
            )
        return self._row_to_script_step_record(row)

    def insert_script_step(
        self,
        record: fws_types_dialogue_script.FwsScriptStepInsertRecord,
        insert_index: int | None,
    ) -> None:
        """
        Summary:
            台本ステップを任意位置へ挿入し、台本全体の step_order を連番再採番します。
        Description:
            同一トランザクション内で既存ステップID列を取得し、指定インデックス位置へ新IDを差し込んだ上で
            1..N の連番を振り直します。insert_index が None の場合は末尾へ追加します。
        Args:
            record: fws_types_dialogue_script.FwsScriptStepInsertRecord - 挿入するステップレコード。
            insert_index: int | None - 0始まり挿入位置（None 時は末尾）。
        Returns:
            None - 戻り値なし。
        Example:
            dao.insert_script_step(step_record, 1)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            existing_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT step_id FROM dialogue_script_steps "
                "WHERE script_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, step_id ASC;",
                (record["script_id"],),
            )
            ordered_ids: list[str] = [str(row["step_id"]) for row in existing_rows]

            fws_sqlite_obj.execute_non_query(
                "INSERT INTO dialogue_script_steps ("
                "    step_id, script_id, step_order, direction, summary, content, note, "
                "    created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);",
                (
                    record["step_id"],
                    record["script_id"],
                    max(len(ordered_ids) + 1, 1),
                    record["direction"],
                    record["summary"],
                    record["content"],
                    record["note"],
                    record["created_at"],
                    record["updated_at"],
                ),
            )

            if insert_index is None or insert_index >= len(ordered_ids):
                ordered_ids.append(record["step_id"])
            else:
                clamped_index: int = max(0, insert_index)
                ordered_ids.insert(clamped_index, record["step_id"])

            self._renumber_script_steps(
                fws_sqlite_obj,
                record["script_id"],
                ordered_ids,
                record["updated_at"],
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts SET updated_at = ? WHERE script_id = ? AND is_deleted = 0;",
                (record["updated_at"], record["script_id"]),
            )

    def update_script_step(
        self,
        record: fws_types_dialogue_script.FwsScriptStepUpdateRecord,
    ) -> None:
        """
        Summary:
            既存の未削除台本ステップを更新します。
        Args:
            record: fws_types_dialogue_script.FwsScriptStepUpdateRecord - 更新用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.update_script_step(record)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_steps "
                "SET direction = ?, summary = ?, content = ?, note = ?, updated_at = ? "
                "WHERE step_id = ? AND is_deleted = 0;",
                (
                    record["direction"],
                    record["summary"],
                    record["content"],
                    record["note"],
                    record["updated_at"],
                    record["step_id"],
                ),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts "
                "SET updated_at = ? "
                "WHERE script_id = ("
                "    SELECT script_id FROM dialogue_script_steps WHERE step_id = ?"
                ") AND is_deleted = 0;",
                (record["updated_at"], record["step_id"]),
            )

    def reorder_script_steps(
        self,
        script_id: str,
        ordered_step_ids: list[str],
        updated_at: str,
    ) -> None:
        """
        Summary:
            指定されたステップID順に台本ステップの step_order を一括更新します。
        Args:
            script_id: str - 対象台本ID。
            ordered_step_ids: list[str] - 新しい表示順のステップID一覧。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            dao.reorder_script_steps("SC1", ["ST2", "ST1"], "2026-12-30T10:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            existing_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT step_id FROM dialogue_script_steps "
                "WHERE script_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, step_id ASC;",
                (script_id,),
            )
            existing_ids: list[str] = [str(row["step_id"]) for row in existing_rows]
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

            self._renumber_script_steps(fws_sqlite_obj, script_id, merged_ids, updated_at)
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts SET updated_at = ? WHERE script_id = ? AND is_deleted = 0;",
                (updated_at, script_id),
            )

    def logical_delete_script_step(
        self,
        script_id: str,
        step_id: str,
        updated_at: str,
    ) -> None:
        """
        Summary:
            指定台本ステップおよび配下分岐を論理削除し、残ステップの step_order を連番再採番します。
        Args:
            script_id: str - 所属台本ID。
            step_id: str - 削除対象ステップID。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            dao.logical_delete_script_step("SC1", "ST1", "2026-12-30T10:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_branches "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE step_id = ? AND is_deleted = 0;",
                (updated_at, step_id),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_steps "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE step_id = ? AND script_id = ? AND is_deleted = 0;",
                (updated_at, step_id, script_id),
            )
            remaining_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT step_id FROM dialogue_script_steps "
                "WHERE script_id = ? AND is_deleted = 0 "
                "ORDER BY step_order ASC, step_id ASC;",
                (script_id,),
            )
            remaining_ids: list[str] = [str(row["step_id"]) for row in remaining_rows]
            self._renumber_script_steps(fws_sqlite_obj, script_id, remaining_ids, updated_at)
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts SET updated_at = ? WHERE script_id = ? AND is_deleted = 0;",
                (updated_at, script_id),
            )

    def select_branches_by_step(
        self,
        step_id: str,
    ) -> list[fws_types_dialogue_script.FwsScriptBranchRecord]:
        """
        Summary:
            指定ステップに紐づく未削除分岐条件を表示順昇順で取得します。
        Args:
            step_id: str - 対象ステップID。
        Returns:
            list[fws_types_dialogue_script.FwsScriptBranchRecord] - 分岐条件一覧。
        Example:
            branches = dao.select_branches_by_step("ST1")
            # -> [{'branch_id': 'BR1', 'condition_label': 'NG', ...}]
        """
        sql_text: str = (
            "SELECT "
            "    b.branch_id, b.script_id, b.step_id, b.display_order, "
            "    b.condition_label, b.switch_mode, b.target_script_id, "
            "    COALESCE(ts.title, '（削除済み台本）') AS target_script_title, "
            "    b.memo, b.created_at, b.updated_at "
            "FROM dialogue_script_branches b "
            "LEFT JOIN dialogue_scripts ts "
            "    ON ts.script_id = b.target_script_id AND ts.is_deleted = 0 "
            "WHERE b.step_id = ? AND b.is_deleted = 0 "
            "ORDER BY b.display_order ASC, b.branch_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, (step_id,))
        return [self._row_to_branch_record(row) for row in rows]

    def select_branches_by_script(
        self,
        script_id: str,
    ) -> list[fws_types_dialogue_script.FwsScriptBranchRecord]:
        """
        Summary:
            指定台本に属するすべての未削除分岐条件を取得します。
        Args:
            script_id: str - 対象台本ID。
        Returns:
            list[fws_types_dialogue_script.FwsScriptBranchRecord] - 台本配下の全分岐条件一覧。
        Example:
            branches = dao.select_branches_by_script("SC1")
            # -> [{'branch_id': 'BR1', ...}]
        """
        sql_text: str = (
            "SELECT "
            "    b.branch_id, b.script_id, b.step_id, b.display_order, "
            "    b.condition_label, b.switch_mode, b.target_script_id, "
            "    COALESCE(ts.title, '（削除済み台本）') AS target_script_title, "
            "    b.memo, b.created_at, b.updated_at "
            "FROM dialogue_script_branches b "
            "LEFT JOIN dialogue_scripts ts "
            "    ON ts.script_id = b.target_script_id AND ts.is_deleted = 0 "
            "WHERE b.script_id = ? AND b.is_deleted = 0 "
            "ORDER BY b.step_id ASC, b.display_order ASC, b.branch_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, (script_id,))
        return [self._row_to_branch_record(row) for row in rows]

    def select_branch_by_id(
        self,
        branch_id: str,
    ) -> fws_types_dialogue_script.FwsScriptBranchRecord:
        """
        Summary:
            指定された分岐条件IDの未削除レコードを1件取得します。
        Args:
            branch_id: str - 取得対象の分岐条件ID。
        Returns:
            fws_types_dialogue_script.FwsScriptBranchRecord - 分岐条件レコード辞書。
        Raises:
            ValueError: 対象の未削除分岐条件が存在しない場合。
        Example:
            branch = dao.select_branch_by_id("BR1")
            # -> {'branch_id': 'BR1', ...}
        """
        sql_text: str = (
            "SELECT "
            "    b.branch_id, b.script_id, b.step_id, b.display_order, "
            "    b.condition_label, b.switch_mode, b.target_script_id, "
            "    COALESCE(ts.title, '（削除済み台本）') AS target_script_title, "
            "    b.memo, b.created_at, b.updated_at "
            "FROM dialogue_script_branches b "
            "LEFT JOIN dialogue_scripts ts "
            "    ON ts.script_id = b.target_script_id AND ts.is_deleted = 0 "
            "WHERE b.branch_id = ? AND b.is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (branch_id,))
        if row is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_BRANCH_NOT_FOUND,
                    [branch_id],
                )
            )
        return self._row_to_branch_record(row)

    def insert_branch(
        self,
        record: fws_types_dialogue_script.FwsScriptBranchInsertRecord,
    ) -> None:
        """
        Summary:
            dialogue_script_branches テーブルへ分岐条件を新規登録します。
        Args:
            record: fws_types_dialogue_script.FwsScriptBranchInsertRecord - 登録用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.insert_branch(record)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            next_order: int = int(
                fws_sqlite_obj.execute_scalar(
                    "SELECT COALESCE(MAX(display_order), 0) + 1 "
                    "FROM dialogue_script_branches "
                    "WHERE step_id = ? AND is_deleted = 0;",
                    (record["step_id"],),
                    default=1,
                )
            )
            fws_sqlite_obj.execute_non_query(
                "INSERT INTO dialogue_script_branches ("
                "    branch_id, script_id, step_id, display_order, condition_label, "
                "    switch_mode, target_script_id, memo, created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
                (
                    record["branch_id"],
                    record["script_id"],
                    record["step_id"],
                    next_order,
                    record["condition_label"],
                    record["switch_mode"],
                    record["target_script_id"],
                    record["memo"],
                    record["created_at"],
                    record["updated_at"],
                ),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts SET updated_at = ? WHERE script_id = ? AND is_deleted = 0;",
                (record["updated_at"], record["script_id"]),
            )

    def update_branch(
        self,
        record: fws_types_dialogue_script.FwsScriptBranchUpdateRecord,
    ) -> None:
        """
        Summary:
            既存の未削除分岐条件を更新します。
        Args:
            record: fws_types_dialogue_script.FwsScriptBranchUpdateRecord - 更新用辞書。
        Returns:
            None - 戻り値なし。
        Example:
            dao.update_branch(record)
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_branches "
                "SET condition_label = ?, switch_mode = ?, target_script_id = ?, memo = ?, updated_at = ? "
                "WHERE branch_id = ? AND is_deleted = 0;",
                (
                    record["condition_label"],
                    record["switch_mode"],
                    record["target_script_id"],
                    record["memo"],
                    record["updated_at"],
                    record["branch_id"],
                ),
            )
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_scripts "
                "SET updated_at = ? "
                "WHERE script_id = ("
                "    SELECT script_id FROM dialogue_script_branches WHERE branch_id = ?"
                ") AND is_deleted = 0;",
                (record["updated_at"], record["branch_id"]),
            )

    def logical_delete_branch(
        self,
        step_id: str,
        branch_id: str,
        updated_at: str,
    ) -> None:
        """
        Summary:
            指定分岐条件を論理削除し、同ステップ配下の表示順を連番再採番します。
        Args:
            step_id: str - 所属ステップID。
            branch_id: str - 削除対象の分岐条件ID。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            dao.logical_delete_branch("ST1", "BR1", "2026-12-30T10:00:00.000")
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                "UPDATE dialogue_script_branches "
                "SET is_deleted = 1, updated_at = ? "
                "WHERE branch_id = ? AND step_id = ? AND is_deleted = 0;",
                (updated_at, branch_id, step_id),
            )
            remaining_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT branch_id FROM dialogue_script_branches "
                "WHERE step_id = ? AND is_deleted = 0 "
                "ORDER BY display_order ASC, branch_id ASC;",
                (step_id,),
            )
            params: list[tuple[int, str, str]] = [
                (index, updated_at, str(row["branch_id"]))
                for index, row in enumerate(remaining_rows, start=1)
            ]
            if params:
                fws_sqlite_obj.execute_many(
                    "UPDATE dialogue_script_branches "
                    "SET display_order = ?, updated_at = ? "
                    "WHERE branch_id = ? AND is_deleted = 0;",
                    params,
                )
    #endregion

    #region Private Methods
    def _renumber_script_steps(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        script_id: str,
        ordered_step_ids: list[str],
        updated_at: str,
    ) -> None:
        """
        Summary:
            既存トランザクション内で指定順序に従い step_order を 1..N へ再採番します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中の SQLite 接続オブジェクト。
            script_id: str - 対象台本ID。
            ordered_step_ids: list[str] - 連番振り直し対象のステップID列。
            updated_at: str - 更新日時。
        Returns:
            None - 戻り値なし。
        """
        params: list[tuple[int, str, str, str]] = [
            (index, updated_at, step_id, script_id)
            for index, step_id in enumerate(ordered_step_ids, start=1)
        ]
        if params:
            fws_sqlite_obj.execute_many(
                "UPDATE dialogue_script_steps "
                "SET step_order = ?, updated_at = ? "
                "WHERE step_id = ? AND script_id = ? AND is_deleted = 0;",
                params,
            )

    @staticmethod
    def _row_to_script_record(row: Any) -> fws_types_dialogue_script.FwsScriptRecord:
        """
        Summary:
            sqlite3.Row を FwsScriptRecord 辞書へ変換します。
        Args:
            row: Any - 取得行オブジェクト。
        Returns:
            fws_types_dialogue_script.FwsScriptRecord - 変換後の台本レコード辞書。
        """
        return {
            "script_id": str(row["script_id"]),
            "category": str(row["category"]),
            "usage_type": str(row["usage_type"]),
            "title": str(row["title"]),
            "description": str(row["description"]),
            "step_count": int(row["step_count"]),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    @staticmethod
    def _row_to_script_step_record(row: Any) -> fws_types_dialogue_script.FwsScriptStepRecord:
        """
        Summary:
            sqlite3.Row を FwsScriptStepRecord 辞書へ変換します。
        Args:
            row: Any - 取得行オブジェクト。
        Returns:
            fws_types_dialogue_script.FwsScriptStepRecord - 変換後の台本ステップレコード辞書。
        """
        return {
            "step_id": str(row["step_id"]),
            "script_id": str(row["script_id"]),
            "step_order": int(row["step_order"]),
            "direction": str(row["direction"]),
            "summary": str(row["summary"]),
            "content": str(row["content"]),
            "note": str(row["note"]),
            "branch_count": 0,
            "branch_summary": "",
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    @staticmethod
    def _row_to_branch_record(row: Any) -> fws_types_dialogue_script.FwsScriptBranchRecord:
        """
        Summary:
            sqlite3.Row を FwsScriptBranchRecord 辞書へ変換します。
        Args:
            row: Any - 取得行オブジェクト。
        Returns:
            fws_types_dialogue_script.FwsScriptBranchRecord - 変換後の分岐条件レコード辞書。
        """
        return {
            "branch_id": str(row["branch_id"]),
            "script_id": str(row["script_id"]),
            "step_id": str(row["step_id"]),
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
