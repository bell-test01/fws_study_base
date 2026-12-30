"""
Summary:
    行動記録ツールの glossary_entries テーブルデータアクセスモジュール。
Description:
    glossary_entries テーブルに対する業務・タイミング・スペース区切りANDキーワード検索、
    単件取得、業務／タイミング候補一覧取得、新規登録、更新、論理削除の SQL 発行のみを担当します。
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
class FwsDatabaseAccessWorkLogGlossary:
    """
    Summary:
        glossary_entries テーブル専用のデータベースアクセスクラス。
    Description:
        SQLite 接続と純粋な SQL 実行のみを担当し、業務ロジックや UI 処理は保持しません。
    Example:
        fws_database_access_work_log_glossary_obj = FwsDatabaseAccessWorkLogGlossary(
            Path("db/fws_work_log.db")
        )
        # -> <FwsDatabaseAccessWorkLogGlossary object>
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
            fws_database_access_work_log_glossary_obj = FwsDatabaseAccessWorkLogGlossary(
                Path("db/fws_work_log.db")
            )
            # -> <FwsDatabaseAccessWorkLogGlossary object>
        """
        self._db_path: Path = db_path
        """Path - 接続対象の自アプリ SQLite データベースファイルパス"""
    #endregion

    #region Public Methods
    def select_glossary_entries(
        self,
        work_category: str,
        timing: str,
        keywords: list[str],
    ) -> list[fws_types_work_log.FwsGlossaryRecord]:
        """
        Summary:
            業務・タイミングおよび複数キーワード（AND条件）に一致する未削除の用語一覧を取得します。
        Description:
            LIKE のワイルドカード文字（%, _）誤一致を防ぐため INSTR + LOWER を使用し、
            業務・タイミングの絞り込みに加えて、各キーワードが業務・タイミング・用語・説明のいずれかに
            すべて一致するレコードを業務・タイミング・用語昇順で返却します。
        Args:
            work_category: str - 前後トリム済みの業務絞り込み文字列（空文字時は条件なし）。
            timing: str - 前後トリム済みのタイミング絞り込み文字列（空文字時は条件なし）。
            keywords: list[str] - AND検索対象のキーワード一覧（空リスト時はキーワード絞り込みなし）。
        Returns:
            list[fws_types_work_log.FwsGlossaryRecord] - 条件に一致する未削除の用語レコード一覧。
        Example:
            rows = fws_database_access_work_log_glossary_obj.select_glossary_entries(
                "障害対応", "一次切り分け", ["疎通", "ping"]
            )
            # -> [{'entry_id': 'G...', 'term': '疎通確認', ...}]
        """
        where_clauses: list[str] = [
            "is_deleted = 0",
            "(? = '' OR INSTR(LOWER(work_category), LOWER(?)) > 0)",
            "(? = '' OR INSTR(LOWER(timing), LOWER(?)) > 0)",
        ]
        params: list[str] = [work_category, work_category, timing, timing]

        # 各キーワードが4項目のいずれかに含まれる条件を AND で連結し、横断的なAND検索を実現する
        for keyword in keywords:
            where_clauses.append(
                "("
                "INSTR(LOWER(work_category), LOWER(?)) > 0 "
                "OR INSTR(LOWER(timing), LOWER(?)) > 0 "
                "OR INSTR(LOWER(term), LOWER(?)) > 0 "
                "OR INSTR(LOWER(description), LOWER(?)) > 0"
                ")"
            )
            params.extend((keyword, keyword, keyword, keyword))

        sql_text: str = (
            "SELECT "
            "    entry_id, "
            "    work_category, "
            "    timing, "
            "    term, "
            "    description, "
            "    created_at, "
            "    updated_at "
            "FROM glossary_entries "
            f"WHERE {' AND '.join(where_clauses)} "
            "ORDER BY work_category ASC, timing ASC, term ASC, entry_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [
            {
                "entry_id": str(row["entry_id"]),
                "work_category": str(row["work_category"]),
                "timing": str(row["timing"]),
                "term": str(row["term"]),
                "description": str(row["description"]),
                "created_at": str(row["created_at"]),
                "updated_at": str(row["updated_at"]),
            }
            for row in rows
        ]

    def select_glossary_entry_by_id(
        self,
        entry_id: str,
    ) -> fws_types_work_log.FwsGlossaryRecord:
        """
        Summary:
            指定された用語IDの未削除レコードを1件取得します。
        Description:
            glossary_entries から該当レコードを取得して FwsGlossaryRecord として返却します。
            該当する未削除レコードが存在しない場合は ValueError を送出します。
        Args:
            entry_id: str - 取得対象の用語レコードID。
        Returns:
            fws_types_work_log.FwsGlossaryRecord - 取得した用語レコード辞書。
        Raises:
            ValueError: 対象の未削除用語レコードが存在しない場合。
        Example:
            row = fws_database_access_work_log_glossary_obj.select_glossary_entry_by_id("G20261230100000123_ab12")
            # -> {'entry_id': 'G20261230100000123_ab12', 'term': '疎通確認', ...}
        """
        sql_text: str = (
            "SELECT "
            "    entry_id, "
            "    work_category, "
            "    timing, "
            "    term, "
            "    description, "
            "    created_at, "
            "    updated_at "
            "FROM glossary_entries "
            "WHERE entry_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: Any = fws_sqlite_obj.execute_fetch_one(sql_text, (entry_id,))
        if row is None:
            raise ValueError(f"用語が見つかりません: {entry_id}")
        return {
            "entry_id": str(row["entry_id"]),
            "work_category": str(row["work_category"]),
            "timing": str(row["timing"]),
            "term": str(row["term"]),
            "description": str(row["description"]),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    def select_distinct_work_categories(self) -> list[str]:
        """
        Summary:
            未削除レコードに登録されている業務の重複排除一覧を取得します。
        Description:
            空文字を除いた業務名一覧を昇順で返却します。
        Args:
            なし
        Returns:
            list[str] - 重複排除された業務一覧（昇順）。
        Example:
            categories = fws_database_access_work_log_glossary_obj.select_distinct_work_categories()
            # -> ['保守手配', '障害対応']
        """
        sql_text: str = (
            "SELECT DISTINCT work_category "
            "FROM glossary_entries "
            "WHERE is_deleted = 0 AND work_category <> '' "
            "ORDER BY work_category ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [str(row["work_category"]) for row in rows if str(row["work_category"]).strip()]

    def select_distinct_timings(self) -> list[str]:
        """
        Summary:
            未削除レコードに登録されているタイミングの重複排除一覧を取得します。
        Description:
            空文字を除いたタイミング名一覧を昇順で返却します。
        Args:
            なし
        Returns:
            list[str] - 重複排除されたタイミング一覧（昇順）。
        Example:
            timings = fws_database_access_work_log_glossary_obj.select_distinct_timings()
            # -> ['一次切り分け', '完了報告']
        """
        sql_text: str = (
            "SELECT DISTINCT timing "
            "FROM glossary_entries "
            "WHERE is_deleted = 0 AND timing <> '' "
            "ORDER BY timing ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [str(row["timing"]) for row in rows if str(row["timing"]).strip()]

    def insert_glossary_entry(
        self,
        record: fws_types_work_log.FwsGlossaryInsertRecord,
    ) -> None:
        """
        Summary:
            用語レコードを glossary_entries テーブルへ新規登録します。
        Description:
            渡された登録用レコード辞書の内容をそのまま INSERT します。
        Args:
            record: fws_types_work_log.FwsGlossaryInsertRecord - 登録対象の用語レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_work_log_glossary_obj.insert_glossary_entry(insert_record)
            # -> None（1件登録）
        """
        sql_text: str = (
            "INSERT INTO glossary_entries ("
            "    entry_id, "
            "    work_category, "
            "    timing, "
            "    term, "
            "    description, "
            "    created_at, "
            "    updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?);"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["entry_id"],
                    record["work_category"],
                    record["timing"],
                    record["term"],
                    record["description"],
                    record["created_at"],
                    record["updated_at"],
                ),
            )

    def update_glossary_entry(
        self,
        record: fws_types_work_log.FwsGlossaryUpdateRecord,
    ) -> None:
        """
        Summary:
            既存の未削除用語レコードを上書き更新します。
        Description:
            entry_id が一致する未削除レコードの業務・タイミング・用語・説明・更新日時を更新します。
        Args:
            record: fws_types_work_log.FwsGlossaryUpdateRecord - 更新対象の用語レコード辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_work_log_glossary_obj.update_glossary_entry(update_record)
            # -> None（対象1件を上書き更新）
        """
        sql_text: str = (
            "UPDATE glossary_entries "
            "SET work_category = ?, timing = ?, term = ?, description = ?, updated_at = ? "
            "WHERE entry_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (
                    record["work_category"],
                    record["timing"],
                    record["term"],
                    record["description"],
                    record["updated_at"],
                    record["entry_id"],
                ),
            )

    def logical_delete_glossary_entry(self, entry_id: str, updated_at: str) -> None:
        """
        Summary:
            指定した用語レコードを論理削除します。
        Description:
            entry_id が一致する未削除レコードの is_deleted を 1 に更新します。
        Args:
            entry_id: str - 削除対象の用語レコードID。
            updated_at: str - 更新日時（ISO 8601 形式）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_work_log_glossary_obj.logical_delete_glossary_entry(
                "G20261230100000123_ab12", "2026-12-30T10:10:00.000"
            )
            # -> None（対象1件を論理削除）
        """
        sql_text: str = (
            "UPDATE glossary_entries "
            "SET is_deleted = 1, updated_at = ? "
            "WHERE entry_id = ? AND is_deleted = 0;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (updated_at, entry_id),
            )
    #endregion
#endregion
