"""
Summary:
    共通マスタDB（master_tools / master_messages / master_code_value）用DAOモジュール。
Description:
    SQLite 共通マスタデータベースへの接続および3テーブルに対する
    検索・存在確認・登録・更新・終了日更新・物理削除のSQL発行とEntityマッピングを行います。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
import sqlite3

from fws_lib.general import fws_sqlite

from fws_tools.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_code_value,
)
from fws_tools.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_message,
)
from fws_tools.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_tool,
)
#endregion


#region classes
class FwsDatabaseAccessMasterManagerCommon:
    """
    Summary:
        共通マスタDBに対する純粋なSQL操作を提供するDAOクラス。
    Description:
        master_tools、master_messages、master_code_value の各テーブルに対するCRUDおよび
        絞り込み用一覧取得SQLを発行し、Entityリスト等を返却します。
    Example:
        fws_database_access_master_manager_common_obj = FwsDatabaseAccessMasterManagerCommon(
            Path("fws_master_common.db")
        )
        # -> <FwsDatabaseAccessMasterManagerCommon object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            接続対象の共通マスタDBパスを受け取って初期化します。
        Args:
            db_path: Path - 共通マスタDBファイルのパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj = FwsDatabaseAccessMasterManagerCommon(
                Path("fws_master_common.db")
            )
        """
        self._db_path: Path = db_path
        """Path - 共通マスタDBファイルパス"""
    #endregion

    #region Public Methods
    def select_tools(
        self,
        active_date: str = "",
    ) -> list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool]:
        """
        Summary:
            ツールマスタの一覧を取得します。
        Description:
            active_date が指定された場合は該当日に有効な世代のみを抽出し、
            tool_id 昇順・start_date 降順で返却します。
        Args:
            active_date: str - 有効判定基準日（YYYY-MM-DD）。空文字の場合は全履歴を取得。
        Returns:
            list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] - ツールエンティティ一覧。
        Example:
            tools = fws_database_access_master_manager_common_obj.select_tools("2026-04-01")
            # -> [FwsEntityMasterManagerTool(...), ...]
        """
        sql_text: str = (
            "SELECT tool_id, start_date, end_date, tool_code, tool_name, "
            "description, created_at, updated_at "
            "FROM master_tools "
        )
        params: list[str] = []
        if active_date:
            sql_text += "WHERE start_date <= ? AND ? <= end_date "
            params.extend((active_date, active_date))
        sql_text += "ORDER BY tool_id ASC, start_date DESC;"

        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [self._to_tool_entity(row) for row in rows]

    def exists_tool(self, tool_id: str, start_date: str) -> bool:
        """
        Summary:
            指定主キーのツールマスタレコードが存在するか判定します。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            bool - 存在する場合は True、存在しない場合は False。
        Example:
            fws_database_access_master_manager_common_obj.exists_tool("T0001", "2026-01-01")
            # -> True
        """
        sql_text: str = (
            "SELECT 1 FROM master_tools WHERE tool_id = ? AND start_date = ? LIMIT 1;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                sql_text,
                (tool_id, start_date),
            )
        return row is not None

    def insert_tool(
        self,
        fws_entity_master_manager_tool_obj: fws_entity_master_manager_tool.FwsEntityMasterManagerTool,
    ) -> None:
        """
        Summary:
            ツールマスタに1件のレコードを新規登録します。
        Args:
            fws_entity_master_manager_tool_obj: FwsEntityMasterManagerTool - 登録対象のツールエンティティ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.insert_tool(tool_entity_obj)
            # -> None
        """
        sql_text: str = (
            "INSERT INTO master_tools ("
            "tool_id, start_date, end_date, tool_code, tool_name, description"
            ") VALUES (?, ?, ?, ?, ?, ?);"
        )
        params: tuple[str, ...] = (
            fws_entity_master_manager_tool_obj.tool_id,
            fws_entity_master_manager_tool_obj.start_date,
            fws_entity_master_manager_tool_obj.end_date,
            fws_entity_master_manager_tool_obj.tool_code,
            fws_entity_master_manager_tool_obj.tool_name,
            fws_entity_master_manager_tool_obj.description,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def update_tool(
        self,
        fws_entity_master_manager_tool_obj: fws_entity_master_manager_tool.FwsEntityMasterManagerTool,
    ) -> None:
        """
        Summary:
            ツールマスタの既存レコードを更新します。
        Args:
            fws_entity_master_manager_tool_obj: FwsEntityMasterManagerTool - 更新対象のツールエンティティ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.update_tool(tool_entity_obj)
            # -> None
        """
        sql_text: str = (
            "UPDATE master_tools "
            "SET end_date = ?, tool_code = ?, tool_name = ?, description = ?, "
            "updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND start_date = ?;"
        )
        params: tuple[str, ...] = (
            fws_entity_master_manager_tool_obj.end_date,
            fws_entity_master_manager_tool_obj.tool_code,
            fws_entity_master_manager_tool_obj.tool_name,
            fws_entity_master_manager_tool_obj.description,
            fws_entity_master_manager_tool_obj.tool_id,
            fws_entity_master_manager_tool_obj.start_date,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def update_tool_end_date(
        self,
        tool_id: str,
        start_date: str,
        end_date: str,
    ) -> None:
        """
        Summary:
            指定ツールレコードの適用終了日を更新します。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
            end_date: str - 新しい適用終了日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.update_tool_end_date(
                "T0002", "2026-01-01", "2026-03-31"
            )
            # -> None
        """
        sql_text: str = (
            "UPDATE master_tools "
            "SET end_date = ?, updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND start_date = ?;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, (end_date, tool_id, start_date))

    def delete_tool(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            指定主キーのツールマスタレコードを物理削除します。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.delete_tool("T0002", "2026-01-01")
            # -> None
        """
        sql_text: str = "DELETE FROM master_tools WHERE tool_id = ? AND start_date = ?;"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, (tool_id, start_date))

    def select_distinct_tool_choices(self) -> list[tuple[str, str]]:
        """
        Summary:
            ツールIDごとの最新世代のツール名を取得して選択肢一覧を返却します。
        Description:
            同一 tool_id に複数世代が存在する場合、start_date が最大のレコードから
            tool_name を抽出し、(tool_id, tool_name) のタプルを tool_id 昇順で返却します。
        Args:
            なし
        Returns:
            list[tuple[str, str]] - (tool_id, tool_name) のリスト。
        Example:
            fws_database_access_master_manager_common_obj.select_distinct_tool_choices()
            # -> [('T0000', '全アプリ共通'), ('T0001', 'FWS マスタ管理ツール')]
        """
        # 複合主キー (tool_id, start_date) のため、tool_id ごとの最大 start_date で最新世代を1件に一意化する
        sql_text: str = (
            "SELECT t1.tool_id, t1.tool_name "
            "FROM master_tools AS t1 "
            "WHERE t1.start_date = ("
            "    SELECT MAX(t2.start_date) "
            "    FROM master_tools AS t2 "
            "    WHERE t2.tool_id = t1.tool_id"
            ") "
            "ORDER BY t1.tool_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [(row["tool_id"], row["tool_name"]) for row in rows]

    def select_all_tool_ids(self) -> list[str]:
        """
        Summary:
            登録済みの全ツールIDを重複なく昇順で取得します。
        Args:
            なし
        Returns:
            list[str] - ツールIDのリスト。
        Example:
            fws_database_access_master_manager_common_obj.select_all_tool_ids()
            # -> ['T0000', 'T0001']
        """
        sql_text: str = "SELECT DISTINCT tool_id FROM master_tools ORDER BY tool_id ASC;"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [row["tool_id"] for row in rows]

    def select_messages(
        self,
        tool_id: str = "",
        active_date: str = "",
    ) -> list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage]:
        """
        Summary:
            メッセージマスタの一覧を取得します。
        Description:
            tool_id および active_date が指定された場合は該当条件で絞り込み、
            tool_id 昇順・message_id 昇順・start_date 降順で返却します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
            active_date: str - 有効判定基準日（YYYY-MM-DD）。空文字の場合は全履歴を取得。
        Returns:
            list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage] - メッセージエンティティ一覧。
        Example:
            messages = fws_database_access_master_manager_common_obj.select_messages("T0000", "2026-04-01")
            # -> [FwsEntityMasterManagerMessage(...), ...]
        """
        conditions: list[str] = []
        params: list[str] = []
        if tool_id:
            conditions.append("tool_id = ?")
            params.append(tool_id)
        if active_date:
            conditions.append("start_date <= ? AND ? <= end_date")
            params.extend((active_date, active_date))

        sql_text: str = (
            "SELECT tool_id, message_id, start_date, end_date, message_text, "
            "description, created_at, updated_at "
            "FROM master_messages "
        )
        if conditions:
            sql_text += "WHERE " + " AND ".join(conditions) + " "
        sql_text += "ORDER BY tool_id ASC, message_id ASC, start_date DESC;"

        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [self._to_message_entity(row) for row in rows]

    def exists_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> bool:
        """
        Summary:
            指定主キーのメッセージマスタレコードが存在するか判定します。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            bool - 存在する場合は True、存在しない場合は False。
        Example:
            fws_database_access_master_manager_common_obj.exists_message("T0000", "I001", "2026-01-01")
            # -> True
        """
        sql_text: str = (
            "SELECT 1 FROM master_messages "
            "WHERE tool_id = ? AND message_id = ? AND start_date = ? LIMIT 1;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                sql_text,
                (tool_id, message_id, start_date),
            )
        return row is not None

    def insert_message(
        self,
        fws_entity_master_manager_message_obj: fws_entity_master_manager_message.FwsEntityMasterManagerMessage,
    ) -> None:
        """
        Summary:
            メッセージマスタに1件のレコードを新規登録します。
        Args:
            fws_entity_master_manager_message_obj: FwsEntityMasterManagerMessage - 登録対象のメッセージエンティティ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.insert_message(message_entity_obj)
            # -> None
        """
        sql_text: str = (
            "INSERT INTO master_messages ("
            "tool_id, message_id, start_date, end_date, message_text, description"
            ") VALUES (?, ?, ?, ?, ?, ?);"
        )
        params: tuple[str, ...] = (
            fws_entity_master_manager_message_obj.tool_id,
            fws_entity_master_manager_message_obj.message_id,
            fws_entity_master_manager_message_obj.start_date,
            fws_entity_master_manager_message_obj.end_date,
            fws_entity_master_manager_message_obj.message_text,
            fws_entity_master_manager_message_obj.description,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def update_message(
        self,
        fws_entity_master_manager_message_obj: fws_entity_master_manager_message.FwsEntityMasterManagerMessage,
    ) -> None:
        """
        Summary:
            メッセージマスタの既存レコードを更新します。
        Args:
            fws_entity_master_manager_message_obj: FwsEntityMasterManagerMessage - 更新対象のメッセージエンティティ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.update_message(message_entity_obj)
            # -> None
        """
        sql_text: str = (
            "UPDATE master_messages "
            "SET end_date = ?, message_text = ?, description = ?, "
            "updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND message_id = ? AND start_date = ?;"
        )
        params: tuple[str, ...] = (
            fws_entity_master_manager_message_obj.end_date,
            fws_entity_master_manager_message_obj.message_text,
            fws_entity_master_manager_message_obj.description,
            fws_entity_master_manager_message_obj.tool_id,
            fws_entity_master_manager_message_obj.message_id,
            fws_entity_master_manager_message_obj.start_date,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def update_message_end_date(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
        end_date: str,
    ) -> None:
        """
        Summary:
            指定メッセージレコードの適用終了日を更新します。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
            end_date: str - 新しい適用終了日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.update_message_end_date(
                "T0000", "I001", "2026-01-01", "2026-03-31"
            )
            # -> None
        """
        sql_text: str = (
            "UPDATE master_messages "
            "SET end_date = ?, updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND message_id = ? AND start_date = ?;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (end_date, tool_id, message_id, start_date),
            )

    def delete_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定主キーのメッセージマスタレコードを物理削除します。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.delete_message("T0000", "I999", "2026-01-01")
            # -> None
        """
        sql_text: str = (
            "DELETE FROM master_messages "
            "WHERE tool_id = ? AND message_id = ? AND start_date = ?;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, (tool_id, message_id, start_date))

    def select_message_ids_by_tool(self, tool_id: str) -> list[str]:
        """
        Summary:
            指定ツールIDに登録済みのメッセージIDを重複なく昇順で取得します。
        Args:
            tool_id: str - 対象ツールID。
        Returns:
            list[str] - メッセージIDの昇順リスト。
        Example:
            fws_database_access_master_manager_common_obj.select_message_ids_by_tool("T0001")
            # -> ['I101', 'I102', 'W101', 'W102']
        """
        sql_text: str = (
            "SELECT DISTINCT message_id FROM master_messages "
            "WHERE tool_id = ? ORDER BY message_id ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                sql_text, (tool_id,)
            )
        return [row["message_id"] for row in rows]

    def select_code_values(
        self,
        tool_id: str = "",
        code_group_id: str = "",
        active_date: str = "",
    ) -> list[fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue]:
        """
        Summary:
            固定値マスタの一覧を取得します。
        Description:
            tool_id、code_group_id、active_date の指定に応じて絞り込み、
            tool_id 昇順・code_group_id 昇順・display_order 昇順・code_id 昇順・start_date 降順で返却します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
            code_group_id: str - 絞り込み対象のコードグループID。空文字の場合は全グループ対象。
            active_date: str - 有効判定基準日（YYYY-MM-DD）。空文字の場合は全履歴を取得。
        Returns:
            list[fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue] - 固定値エンティティ一覧。
        Example:
            values = fws_database_access_master_manager_common_obj.select_code_values("T0000", "APP_FONT")
            # -> [FwsEntityMasterManagerCodeValue(...), ...]
        """
        conditions: list[str] = []
        params: list[str] = []
        if tool_id:
            conditions.append("tool_id = ?")
            params.append(tool_id)
        if code_group_id:
            conditions.append("code_group_id = ?")
            params.append(code_group_id)
        if active_date:
            conditions.append("start_date <= ? AND ? <= end_date")
            params.extend((active_date, active_date))

        sql_text: str = (
            "SELECT tool_id, code_group_id, code_id, start_date, end_date, "
            "display_order, value_type, value_text, value_display_text, "
            "description, created_at, updated_at "
            "FROM master_code_value "
        )
        if conditions:
            sql_text += "WHERE " + " AND ".join(conditions) + " "
        sql_text += (
            "ORDER BY tool_id ASC, code_group_id ASC, display_order ASC, "
            "code_id ASC, start_date DESC;"
        )

        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [self._to_code_value_entity(row) for row in rows]

    def exists_code_value(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
    ) -> bool:
        """
        Summary:
            指定主キーの固定値マスタレコードが存在するか判定します。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            bool - 存在する場合は True、存在しない場合は False。
        Example:
            fws_database_access_master_manager_common_obj.exists_code_value(
                "T0000", "APP_FONT", "FONT_SIZE", "2026-01-01"
            )
            # -> True
        """
        sql_text: str = (
            "SELECT 1 FROM master_code_value "
            "WHERE tool_id = ? AND code_group_id = ? AND code_id = ? AND start_date = ? LIMIT 1;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                sql_text,
                (tool_id, code_group_id, code_id, start_date),
            )
        return row is not None

    def insert_code_value(
        self,
        fws_entity_master_manager_code_value_obj: fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue,
    ) -> None:
        """
        Summary:
            固定値マスタに1件のレコードを新規登録します。
        Args:
            fws_entity_master_manager_code_value_obj: FwsEntityMasterManagerCodeValue - 登録対象の固定値エンティティ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.insert_code_value(code_value_entity_obj)
            # -> None
        """
        sql_text: str = (
            "INSERT INTO master_code_value ("
            "tool_id, code_group_id, code_id, start_date, end_date, "
            "display_order, value_type, value_text, value_display_text, description"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);"
        )
        params: tuple[str | int, ...] = (
            fws_entity_master_manager_code_value_obj.tool_id,
            fws_entity_master_manager_code_value_obj.code_group_id,
            fws_entity_master_manager_code_value_obj.code_id,
            fws_entity_master_manager_code_value_obj.start_date,
            fws_entity_master_manager_code_value_obj.end_date,
            fws_entity_master_manager_code_value_obj.display_order,
            fws_entity_master_manager_code_value_obj.value_type,
            fws_entity_master_manager_code_value_obj.value_text,
            fws_entity_master_manager_code_value_obj.value_display_text,
            fws_entity_master_manager_code_value_obj.description,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def update_code_value(
        self,
        fws_entity_master_manager_code_value_obj: fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue,
    ) -> None:
        """
        Summary:
            固定値マスタの既存レコードを更新します。
        Args:
            fws_entity_master_manager_code_value_obj: FwsEntityMasterManagerCodeValue - 更新対象の固定値エンティティ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.update_code_value(code_value_entity_obj)
            # -> None
        """
        sql_text: str = (
            "UPDATE master_code_value "
            "SET end_date = ?, display_order = ?, value_type = ?, value_text = ?, "
            "value_display_text = ?, description = ?, updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND code_group_id = ? AND code_id = ? AND start_date = ?;"
        )
        params: tuple[str | int, ...] = (
            fws_entity_master_manager_code_value_obj.end_date,
            fws_entity_master_manager_code_value_obj.display_order,
            fws_entity_master_manager_code_value_obj.value_type,
            fws_entity_master_manager_code_value_obj.value_text,
            fws_entity_master_manager_code_value_obj.value_display_text,
            fws_entity_master_manager_code_value_obj.description,
            fws_entity_master_manager_code_value_obj.tool_id,
            fws_entity_master_manager_code_value_obj.code_group_id,
            fws_entity_master_manager_code_value_obj.code_id,
            fws_entity_master_manager_code_value_obj.start_date,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def update_code_value_end_date(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
        end_date: str,
    ) -> None:
        """
        Summary:
            指定固定値レコードの適用終了日を更新します。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
            end_date: str - 新しい適用終了日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.update_code_value_end_date(
                "T0000", "APP_FONT", "FONT_SIZE", "2026-01-01", "2026-03-31"
            )
            # -> None
        """
        sql_text: str = (
            "UPDATE master_code_value "
            "SET end_date = ?, updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND code_group_id = ? AND code_id = ? AND start_date = ?;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (end_date, tool_id, code_group_id, code_id, start_date),
            )

    def delete_code_value(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定主キーの固定値マスタレコードを物理削除します。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_master_manager_common_obj.delete_code_value(
                "T0001", "VALUE_TYPES", "STR", "2026-01-01"
            )
            # -> None
        """
        sql_text: str = (
            "DELETE FROM master_code_value "
            "WHERE tool_id = ? AND code_group_id = ? AND code_id = ? AND start_date = ?;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                sql_text,
                (tool_id, code_group_id, code_id, start_date),
            )

    def select_distinct_code_group_ids(self, tool_id: str = "") -> list[str]:
        """
        Summary:
            登録済みのコードグループIDを重複なく昇順で取得します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
        Returns:
            list[str] - コードグループIDのリスト。
        Example:
            fws_database_access_master_manager_common_obj.select_distinct_code_group_ids("T0000")
            # -> ['APP_FONT']
        """
        sql_text: str = "SELECT DISTINCT code_group_id FROM master_code_value "
        params: list[str] = []
        if tool_id:
            sql_text += "WHERE tool_id = ? "
            params.append(tool_id)
        sql_text += "ORDER BY code_group_id ASC;"

        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text, params)
        return [row["code_group_id"] for row in rows]

    def select_code_ids_and_max_order(
        self,
        tool_id: str,
        code_group_id: str,
    ) -> tuple[list[str], int]:
        """
        Summary:
            指定ツールID・コードグループIDの既存コードID一覧と表示順最大値を取得します。
        Args:
            tool_id: str - 対象ツールID。
            code_group_id: str - 対象コードグループID。
        Returns:
            tuple[list[str], int] - (コードID昇順リスト, 表示順最大値)。0件時は ([], 0)。
        Example:
            fws_database_access_master_manager_common_obj.select_code_ids_and_max_order(
                "T0001", "VALUE_TYPES"
            )
            # -> (['BOOL', 'FLOAT', 'INT', 'STR'], 4)
        """
        sql_ids: str = (
            "SELECT DISTINCT code_id FROM master_code_value "
            "WHERE tool_id = ? AND code_group_id = ? ORDER BY code_id ASC;"
        )
        sql_max_order: str = (
            "SELECT COALESCE(MAX(display_order), 0) AS max_order FROM master_code_value "
            "WHERE tool_id = ? AND code_group_id = ?;"
        )
        params: tuple[str, str] = (tool_id, code_group_id)
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            id_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                sql_ids, params
            )
            max_row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                sql_max_order, params
            )
        code_ids: list[str] = [row["code_id"] for row in id_rows]
        max_order: int = int(max_row["max_order"]) if max_row is not None else 0
        return (code_ids, max_order)

    def select_existing_tool_pks(self) -> set[tuple[str, str]]:
        """
        Summary:
            ツールマスタに登録済みの全主キー集合を取得します。
        Args:
            なし
        Returns:
            set[tuple[str, str]] - (tool_id, start_date) の主キー集合。
        Example:
            pks = fws_database_access_master_manager_common_obj.select_existing_tool_pks()
            # -> {('T0000', '2026-01-01'), ('T0001', '2026-01-01')}
        """
        sql_text: str = "SELECT tool_id, start_date FROM master_tools;"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return {(row["tool_id"], row["start_date"]) for row in rows}

    def select_existing_message_pks(self) -> set[tuple[str, str, str]]:
        """
        Summary:
            メッセージマスタに登録済みの全主キー集合を取得します。
        Args:
            なし
        Returns:
            set[tuple[str, str, str]] - (tool_id, message_id, start_date) の主キー集合。
        Example:
            pks = fws_database_access_master_manager_common_obj.select_existing_message_pks()
            # -> {('T0000', 'I001', '2026-01-01'), ...}
        """
        sql_text: str = "SELECT tool_id, message_id, start_date FROM master_messages;"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return {
            (row["tool_id"], row["message_id"], row["start_date"]) for row in rows
        }

    def select_existing_code_value_pks(self) -> set[tuple[str, str, str, str]]:
        """
        Summary:
            固定値マスタに登録済みの全主キー集合を取得します。
        Args:
            なし
        Returns:
            set[tuple[str, str, str, str]] - (tool_id, code_group_id, code_id, start_date) の主キー集合。
        Example:
            pks = fws_database_access_master_manager_common_obj.select_existing_code_value_pks()
            # -> {('T0000', 'APP_FONT', 'FONT_NAME', '2026-01-01'), ...}
        """
        sql_text: str = (
            "SELECT tool_id, code_group_id, code_id, start_date FROM master_code_value;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return {
            (
                row["tool_id"],
                row["code_group_id"],
                row["code_id"],
                row["start_date"],
            )
            for row in rows
        }

    def upsert_tools_batch(
        self,
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool],
    ) -> tuple[int, int]:
        """
        Summary:
            ツールマスタのエンティティ一覧を単一トランザクションで一括登録・更新します。
        Description:
            主キーが既に存在する場合は UPDATE（created_at を保持し updated_at を現在時刻へ更新）、
            未登録の場合は INSERT を実行します。
        Args:
            entities: list[FwsEntityMasterManagerTool] - 登録・更新対象のツールエンティティ一覧。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数) のタプル。
        Example:
            inserted, updated = fws_database_access_master_manager_common_obj.upsert_tools_batch(entities)
            # -> (1, 2)
        """
        sql_exists: str = (
            "SELECT 1 FROM master_tools WHERE tool_id = ? AND start_date = ? LIMIT 1;"
        )
        sql_insert: str = (
            "INSERT INTO master_tools ("
            "tool_id, start_date, end_date, tool_code, tool_name, description"
            ") VALUES (?, ?, ?, ?, ?, ?);"
        )
        sql_update: str = (
            "UPDATE master_tools "
            "SET end_date = ?, tool_code = ?, tool_name = ?, description = ?, "
            "updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND start_date = ?;"
        )
        inserted_count: int = 0
        updated_count: int = 0
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            with fws_sqlite_obj.transaction():
                for fws_entity_master_manager_tool_obj in entities:
                    row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                        sql_exists,
                        (
                            fws_entity_master_manager_tool_obj.tool_id,
                            fws_entity_master_manager_tool_obj.start_date,
                        ),
                    )
                    if row is not None:
                        fws_sqlite_obj.execute_non_query(
                            sql_update,
                            (
                                fws_entity_master_manager_tool_obj.end_date,
                                fws_entity_master_manager_tool_obj.tool_code,
                                fws_entity_master_manager_tool_obj.tool_name,
                                fws_entity_master_manager_tool_obj.description,
                                fws_entity_master_manager_tool_obj.tool_id,
                                fws_entity_master_manager_tool_obj.start_date,
                            ),
                        )
                        updated_count += 1
                    else:
                        fws_sqlite_obj.execute_non_query(
                            sql_insert,
                            (
                                fws_entity_master_manager_tool_obj.tool_id,
                                fws_entity_master_manager_tool_obj.start_date,
                                fws_entity_master_manager_tool_obj.end_date,
                                fws_entity_master_manager_tool_obj.tool_code,
                                fws_entity_master_manager_tool_obj.tool_name,
                                fws_entity_master_manager_tool_obj.description,
                            ),
                        )
                        inserted_count += 1
        return (inserted_count, updated_count)

    def upsert_messages_batch(
        self,
        entities: list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage],
    ) -> tuple[int, int]:
        """
        Summary:
            メッセージマスタのエンティティ一覧を単一トランザクションで一括登録・更新します。
        Description:
            主キーが既に存在する場合は UPDATE（created_at を保持し updated_at を現在時刻へ更新）、
            未登録の場合は INSERT を実行します。
        Args:
            entities: list[FwsEntityMasterManagerMessage] - 登録・更新対象のメッセージエンティティ一覧。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数) のタプル。
        Example:
            inserted, updated = fws_database_access_master_manager_common_obj.upsert_messages_batch(entities)
            # -> (3, 1)
        """
        sql_exists: str = (
            "SELECT 1 FROM master_messages "
            "WHERE tool_id = ? AND message_id = ? AND start_date = ? LIMIT 1;"
        )
        sql_insert: str = (
            "INSERT INTO master_messages ("
            "tool_id, message_id, start_date, end_date, message_text, description"
            ") VALUES (?, ?, ?, ?, ?, ?);"
        )
        sql_update: str = (
            "UPDATE master_messages "
            "SET end_date = ?, message_text = ?, description = ?, "
            "updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND message_id = ? AND start_date = ?;"
        )
        inserted_count: int = 0
        updated_count: int = 0
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            with fws_sqlite_obj.transaction():
                for fws_entity_master_manager_message_obj in entities:
                    row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                        sql_exists,
                        (
                            fws_entity_master_manager_message_obj.tool_id,
                            fws_entity_master_manager_message_obj.message_id,
                            fws_entity_master_manager_message_obj.start_date,
                        ),
                    )
                    if row is not None:
                        fws_sqlite_obj.execute_non_query(
                            sql_update,
                            (
                                fws_entity_master_manager_message_obj.end_date,
                                fws_entity_master_manager_message_obj.message_text,
                                fws_entity_master_manager_message_obj.description,
                                fws_entity_master_manager_message_obj.tool_id,
                                fws_entity_master_manager_message_obj.message_id,
                                fws_entity_master_manager_message_obj.start_date,
                            ),
                        )
                        updated_count += 1
                    else:
                        fws_sqlite_obj.execute_non_query(
                            sql_insert,
                            (
                                fws_entity_master_manager_message_obj.tool_id,
                                fws_entity_master_manager_message_obj.message_id,
                                fws_entity_master_manager_message_obj.start_date,
                                fws_entity_master_manager_message_obj.end_date,
                                fws_entity_master_manager_message_obj.message_text,
                                fws_entity_master_manager_message_obj.description,
                            ),
                        )
                        inserted_count += 1
        return (inserted_count, updated_count)

    def upsert_code_values_batch(
        self,
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ],
    ) -> tuple[int, int]:
        """
        Summary:
            固定値マスタのエンティティ一覧を単一トランザクションで一括登録・更新します。
        Description:
            主キーが既に存在する場合は UPDATE（created_at を保持し updated_at を現在時刻へ更新）、
            未登録の場合は INSERT を実行します。
        Args:
            entities: list[FwsEntityMasterManagerCodeValue] - 登録・更新対象の固定値エンティティ一覧。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数) のタプル。
        Example:
            inserted, updated = fws_database_access_master_manager_common_obj.upsert_code_values_batch(entities)
            # -> (2, 4)
        """
        sql_exists: str = (
            "SELECT 1 FROM master_code_value "
            "WHERE tool_id = ? AND code_group_id = ? AND code_id = ? AND start_date = ? LIMIT 1;"
        )
        sql_insert: str = (
            "INSERT INTO master_code_value ("
            "tool_id, code_group_id, code_id, start_date, end_date, "
            "display_order, value_type, value_text, value_display_text, description"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);"
        )
        sql_update: str = (
            "UPDATE master_code_value "
            "SET end_date = ?, display_order = ?, value_type = ?, value_text = ?, "
            "value_display_text = ?, description = ?, updated_at = DATETIME('now', 'localtime') "
            "WHERE tool_id = ? AND code_group_id = ? AND code_id = ? AND start_date = ?;"
        )
        inserted_count: int = 0
        updated_count: int = 0
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            with fws_sqlite_obj.transaction():
                for fws_entity_master_manager_code_value_obj in entities:
                    row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                        sql_exists,
                        (
                            fws_entity_master_manager_code_value_obj.tool_id,
                            fws_entity_master_manager_code_value_obj.code_group_id,
                            fws_entity_master_manager_code_value_obj.code_id,
                            fws_entity_master_manager_code_value_obj.start_date,
                        ),
                    )
                    if row is not None:
                        fws_sqlite_obj.execute_non_query(
                            sql_update,
                            (
                                fws_entity_master_manager_code_value_obj.end_date,
                                fws_entity_master_manager_code_value_obj.display_order,
                                fws_entity_master_manager_code_value_obj.value_type,
                                fws_entity_master_manager_code_value_obj.value_text,
                                fws_entity_master_manager_code_value_obj.value_display_text,
                                fws_entity_master_manager_code_value_obj.description,
                                fws_entity_master_manager_code_value_obj.tool_id,
                                fws_entity_master_manager_code_value_obj.code_group_id,
                                fws_entity_master_manager_code_value_obj.code_id,
                                fws_entity_master_manager_code_value_obj.start_date,
                            ),
                        )
                        updated_count += 1
                    else:
                        fws_sqlite_obj.execute_non_query(
                            sql_insert,
                            (
                                fws_entity_master_manager_code_value_obj.tool_id,
                                fws_entity_master_manager_code_value_obj.code_group_id,
                                fws_entity_master_manager_code_value_obj.code_id,
                                fws_entity_master_manager_code_value_obj.start_date,
                                fws_entity_master_manager_code_value_obj.end_date,
                                fws_entity_master_manager_code_value_obj.display_order,
                                fws_entity_master_manager_code_value_obj.value_type,
                                fws_entity_master_manager_code_value_obj.value_text,
                                fws_entity_master_manager_code_value_obj.value_display_text,
                                fws_entity_master_manager_code_value_obj.description,
                            ),
                        )
                        inserted_count += 1
        return (inserted_count, updated_count)
    #endregion

    #region Private Methods
    def _to_tool_entity(
        self,
        row: sqlite3.Row,
    ) -> fws_entity_master_manager_tool.FwsEntityMasterManagerTool:
        """
        Summary:
            sqlite3.Row をツールエンティティへ変換します。
        Args:
            row: sqlite3.Row - DB取得行。
        Returns:
            fws_entity_master_manager_tool.FwsEntityMasterManagerTool - ツールエンティティ。
        """
        return fws_entity_master_manager_tool.FwsEntityMasterManagerTool(
            tool_id=row["tool_id"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            tool_code=row["tool_code"],
            tool_name=row["tool_name"],
            description=row["description"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_message_entity(
        self,
        row: sqlite3.Row,
    ) -> fws_entity_master_manager_message.FwsEntityMasterManagerMessage:
        """
        Summary:
            sqlite3.Row をメッセージエンティティへ変換します。
        Args:
            row: sqlite3.Row - DB取得行。
        Returns:
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage - メッセージエンティティ。
        """
        return fws_entity_master_manager_message.FwsEntityMasterManagerMessage(
            tool_id=row["tool_id"],
            message_id=row["message_id"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            message_text=row["message_text"],
            description=row["description"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_code_value_entity(
        self,
        row: sqlite3.Row,
    ) -> fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue:
        """
        Summary:
            sqlite3.Row を固定値エンティティへ変換します。
        Args:
            row: sqlite3.Row - DB取得行。
        Returns:
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue - 固定値エンティティ。
        """
        return fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue(
            tool_id=row["tool_id"],
            code_group_id=row["code_group_id"],
            code_id=row["code_id"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            display_order=int(row["display_order"]),
            value_type=row["value_type"],
            value_text=row["value_text"],
            value_display_text=row["value_display_text"],
            description=row["description"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
    #endregion
#endregion
