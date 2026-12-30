"""
Summary:
    チャットテンプレートアプリのチケット関連テーブルDAOモジュール。
Description:
    単一主キー（ticket_number）＋論理削除（is_deleted）設計に基づき、
    tickets および左ペイン子8テーブル・時系列3テーブルの取得・保存・論理削除を提供します。
    業務ロジックや文字列エスケープは含めません。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from pathlib import Path
import sqlite3

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region constants
_LEFT_PANE_CHILD_TABLES: tuple[str, ...] = (
    "ticket_devices",
    "ticket_planned_parts",
    "ticket_r_spares",
    "ticket_onsite_spares",
    "ticket_onsite_dates",
    "ticket_onsite_contacts",
    "ticket_onsite_affiliations",
    "ticket_onsite_affiliation_members",
)
"""tuple[str, ...] - ticket_number 単位で洗い替え保存する左ペイン子8テーブル一覧"""

_ALL_TICKET_TABLES: tuple[str, ...] = (
    "tickets",
    *_LEFT_PANE_CHILD_TABLES,
    "ticket_timeline_tasks",
    "ticket_timeline_task_memos",
    "ticket_timeline_task_items",
)
"""tuple[str, ...] - チケット論理削除対象の全12テーブル一覧"""
#endregion

#region classes
class FwsDatabaseAccessChatTemplateTicket:
    """
    Summary:
        チケット親テーブルおよび左ペイン子8テーブルのCRUD操作を担当するDAOクラス。
    Description:
        単一主キー ticket_number に対するUPSERT（論理削除からの復帰を含む）、
        有効レコード限定の検索、完全データの一括読込・単一トランザクション保存、
        および全12テーブルの一括論理削除を実行します。
    Example:
        fws_database_access_chat_template_ticket_obj = FwsDatabaseAccessChatTemplateTicket()
        # -> <FwsDatabaseAccessChatTemplateTicket object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            チケットテーブルDAOを初期化します。
        Description:
            アプリケーション定数から自アプリ用SQLite DBファイルパスを保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_ticket_obj = FwsDatabaseAccessChatTemplateTicket()
            # -> <FwsDatabaseAccessChatTemplateTicket object>
        """
        self._db_path: Path = fws_const_chat_template.FWS_APP_PATHS.path_app_db_file
        """Path - 自アプリ用SQLiteデータベースファイルパス"""
    #endregion

    #region Public Methods
    def upsert_ticket(self, ticket_record: fws_types_chat_template.FwsTicketRecord) -> str:
        """
        Summary:
            チケットレコードを tickets テーブルへ登録または更新（UPSERT）します。
        Description:
            既存行がある場合は created_at を保持したまま各項目を更新し、is_deleted を 0 に復帰させます。
            RETURNING 句により DB に保存された created_at を返却します。
        Args:
            ticket_record: fws_types_chat_template.FwsTicketRecord - 保存対象のチケットレコード辞書。
        Returns:
            str - DBに保存された created_at 文字列。
        Example:
            persisted_created_at = fws_database_access_chat_template_ticket_obj.upsert_ticket(ticket_record)
            # -> "2026-01-01 12:00:00"
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            return self._upsert_ticket_row(fws_sqlite_obj, ticket_record)

    def select_ticket_by_number(
        self,
        ticket_number: str,
    ) -> fws_types_chat_template.FwsTicketRecord | None:
        """
        Summary:
            チケット番号をキーに有効な tickets レコードを1件取得します。
        Description:
            is_deleted = 0 のレコードを検索し、存在しない場合は None を返却します。
        Args:
            ticket_number: str - 検索対象のチケット番号。
        Returns:
            fws_types_chat_template.FwsTicketRecord | None - 取得したチケットレコード。未存在時は None。
        Example:
            record = fws_database_access_chat_template_ticket_obj.select_ticket_by_number("TKT-20260101-00001")
            # -> <FwsTicketRecord dict or None>
        """
        sql_text: str = """
            SELECT
                ticket_number,
                urgency,
                prefecture,
                building_name,
                description,
                created_at,
                updated_at
            FROM tickets
            WHERE ticket_number = ?
              AND is_deleted = 0
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(sql_text, (ticket_number,))
        if row is None:
            return None
        return {
            "ticket_number": str(row["ticket_number"]),
            "urgency": str(row["urgency"]),
            "prefecture": str(row["prefecture"]),
            "building_name": str(row["building_name"]),
            "description": str(row["description"]),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    def select_ticket_candidates(
        self,
        ticket_number: str = "",
        urgency: str = "",
        prefecture: str = "",
        building_name: str = "",
    ) -> fws_types_chat_template.FwsTicketCandidates:
        """
        Summary:
            指定された基本情報条件で有効チケットを絞り込み、4項目の候補一覧を取得します。
        Description:
            is_deleted = 0 かつ非空の指定項目に完全一致するレコードから、
            緊急度・チケット番号・県域・ビル名の重複排除済み・空文字除外・ソート済みリストを返却します。
        Args:
            ticket_number: str - 絞り込み対象のチケット番号。空文字の場合は条件から除外。
            urgency: str - 絞り込み対象の緊急度。空文字の場合は条件から除外。
            prefecture: str - 絞り込み対象の県域。空文字の場合は条件から除外。
            building_name: str - 絞り込み対象のビル名。空文字の場合は条件から除外。
        Returns:
            fws_types_chat_template.FwsTicketCandidates - 4項目の候補一覧辞書。
        Example:
            candidates = fws_database_access_chat_template_ticket_obj.select_ticket_candidates(
                prefecture="東京",
            )
            # -> <FwsTicketCandidates dict>
        """
        sql_text: str = """
            SELECT
                urgency,
                ticket_number,
                prefecture,
                building_name
            FROM tickets
            WHERE is_deleted = 0
              AND (? = '' OR ticket_number = ?)
              AND (? = '' OR urgency = ?)
              AND (? = '' OR prefecture = ?)
              AND (? = '' OR building_name = ?)
            ORDER BY ticket_number ASC
        """
        params: tuple[str, str, str, str, str, str, str, str] = (
            ticket_number,
            ticket_number,
            urgency,
            urgency,
            prefecture,
            prefecture,
            building_name,
            building_name,
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(sql_text, params)

        urgencies: set[str] = set()
        ticket_numbers: set[str] = set()
        prefectures: set[str] = set()
        building_names: set[str] = set()
        for row in rows:
            row_urgency: str = str(row["urgency"])
            row_ticket_number: str = str(row["ticket_number"])
            row_prefecture: str = str(row["prefecture"])
            row_building_name: str = str(row["building_name"])
            if row_urgency:
                urgencies.add(row_urgency)
            if row_ticket_number:
                ticket_numbers.add(row_ticket_number)
            if row_prefecture:
                prefectures.add(row_prefecture)
            if row_building_name:
                building_names.add(row_building_name)

        return {
            "urgencies": sorted(urgencies),
            "ticket_numbers": sorted(ticket_numbers),
            "prefectures": sorted(prefectures),
            "building_names": sorted(building_names),
        }

    def select_ticket_full_by_number(
        self,
        ticket_number: str,
    ) -> fws_types_chat_template.FwsTicketFullData | None:
        """
        Summary:
            チケット番号をキーに親チケットおよび左ペイン子8テーブルを単一接続で一括取得します。
        Description:
            すべてのテーブルで is_deleted = 0 の有効レコードのみを取得し、
            機器→交換予定パーツ→指定予備品、および所属→保守員の階層へ組み立てて返却します。
        Args:
            ticket_number: str - 検索対象のチケット番号。
        Returns:
            fws_types_chat_template.FwsTicketFullData | None - チケット完全データ。未存在時は None。
        Example:
            full_data = fws_database_access_chat_template_ticket_obj.select_ticket_full_by_number(
                "TKT-20260101-00001",
            )
            # -> <FwsTicketFullData dict or None>
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            ticket_row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                "SELECT ticket_number, urgency, prefecture, building_name, description, created_at, updated_at "
                "FROM tickets "
                "WHERE ticket_number = ? AND is_deleted = 0",
                (ticket_number,),
            )
            if ticket_row is None:
                return None

            device_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT item_number, rack_name, hostname, model_name, serial_number "
                "FROM ticket_devices "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY item_number ASC",
                (ticket_number,),
            )
            part_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT device_item_number, item_number, part_name, serial_number, manual_file_name "
                "FROM ticket_planned_parts "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY device_item_number ASC, item_number ASC",
                (ticket_number,),
            )
            r_spare_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT device_item_number, planned_part_item_number, rm_number, model_name, item_name "
                "FROM ticket_r_spares "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY device_item_number ASC, planned_part_item_number ASC, item_number ASC",
                (ticket_number,),
            )
            onsite_spare_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT rm_number, model_name, serial_number "
                "FROM ticket_onsite_spares "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY item_number ASC",
                (ticket_number,),
            )
            date_row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(
                "SELECT scheduled_arrival_at, pre_departure_at "
                "FROM ticket_onsite_dates "
                "WHERE ticket_number = ? AND is_deleted = 0",
                (ticket_number,),
            )
            contact_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT phone_number "
                "FROM ticket_onsite_contacts "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY item_number ASC",
                (ticket_number,),
            )
            affiliation_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT item_number, affiliation_name "
                "FROM ticket_onsite_affiliations "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY item_number ASC",
                (ticket_number,),
            )
            member_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
                "SELECT affiliation_item_number, engineer_name, furigana "
                "FROM ticket_onsite_affiliation_members "
                "WHERE ticket_number = ? AND is_deleted = 0 "
                "ORDER BY affiliation_item_number ASC, item_number ASC",
                (ticket_number,),
            )

        # 下位階層（指定予備品→パーツ→機器、保守員→所属）をキー辞書へまとめて組み立てる
        r_spares_by_part: dict[tuple[int, int], list[fws_types_chat_template.FwsTicketRSpareData]] = {}
        for row in r_spare_rows:
            key: tuple[int, int] = (int(row["device_item_number"]), int(row["planned_part_item_number"]))
            r_spares_by_part.setdefault(key, []).append(
                {
                    "rm_number": str(row["rm_number"]),
                    "model_name": str(row["model_name"]),
                    "item_name": str(row["item_name"]),
                }
            )

        parts_by_device: dict[int, list[fws_types_chat_template.FwsTicketPlannedPartData]] = {}
        for row in part_rows:
            device_item_number: int = int(row["device_item_number"])
            part_item_number: int = int(row["item_number"])
            parts_by_device.setdefault(device_item_number, []).append(
                {
                    "part_name": str(row["part_name"]),
                    "serial_number": str(row["serial_number"]),
                    "manual_file_name": str(row["manual_file_name"]),
                    "r_spares": r_spares_by_part.get((device_item_number, part_item_number), []),
                }
            )

        devices: list[fws_types_chat_template.FwsTicketDeviceData] = [
            {
                "rack_name": str(row["rack_name"]),
                "hostname": str(row["hostname"]),
                "model_name": str(row["model_name"]),
                "serial_number": str(row["serial_number"]),
                "planned_parts": parts_by_device.get(int(row["item_number"]), []),
            }
            for row in device_rows
        ]

        onsite_spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData] = [
            {
                "rm_number": str(row["rm_number"]),
                "model_name": str(row["model_name"]),
                "serial_number": str(row["serial_number"]),
            }
            for row in onsite_spare_rows
        ]

        members_by_aff: dict[int, list[fws_types_chat_template.FwsTicketEngineerMemberData]] = {}
        for row in member_rows:
            aff_item_number: int = int(row["affiliation_item_number"])
            members_by_aff.setdefault(aff_item_number, []).append(
                {
                    "engineer_name": str(row["engineer_name"]),
                    "furigana": str(row["furigana"]),
                }
            )

        affiliations: list[fws_types_chat_template.FwsTicketAffiliationData] = [
            {
                "affiliation_name": str(row["affiliation_name"]),
                "members": members_by_aff.get(int(row["item_number"]), []),
            }
            for row in affiliation_rows
        ]

        onsite_engineer: fws_types_chat_template.FwsTicketOnsiteEngineerData = {
            "scheduled_arrival_at": str(date_row["scheduled_arrival_at"]) if date_row else "",
            "pre_departure_at": str(date_row["pre_departure_at"]) if date_row else "",
            "phone_numbers": [str(row["phone_number"]) for row in contact_rows],
            "affiliations": affiliations,
        }

        return {
            "ticket_number": str(ticket_row["ticket_number"]),
            "urgency": str(ticket_row["urgency"]),
            "prefecture": str(ticket_row["prefecture"]),
            "building_name": str(ticket_row["building_name"]),
            "description": str(ticket_row["description"]),
            "created_at": str(ticket_row["created_at"]),
            "updated_at": str(ticket_row["updated_at"]),
            "devices": devices,
            "onsite_spares": onsite_spares,
            "onsite_engineer": onsite_engineer,
        }

    def save_ticket_full(self, ticket_data: fws_types_chat_template.FwsTicketFullData) -> str:
        """
        Summary:
            親チケットおよび左ペイン子8テーブルを単一トランザクションで保存します。
        Description:
            親 tickets を UPSERT（is_deleted = 0 復帰）した上で、
            左ペイン子8テーブルの既存行を DELETE して新しい明細を全件 INSERT します。
            時系列3テーブルは変更しません。
        Args:
            ticket_data: fws_types_chat_template.FwsTicketFullData - 保存対象のチケット完全データ。
        Returns:
            str - DBに保存された created_at 文字列。
        Example:
            created_at = fws_database_access_chat_template_ticket_obj.save_ticket_full(ticket_data)
            # -> "2026-01-01 12:00:00"
        """
        ticket_number: str = ticket_data["ticket_number"]
        created_at_input: str = ticket_data["created_at"]
        updated_at: str = ticket_data["updated_at"]
        parent_record: fws_types_chat_template.FwsTicketRecord = {
            "ticket_number": ticket_number,
            "urgency": ticket_data["urgency"],
            "prefecture": ticket_data["prefecture"],
            "building_name": ticket_data["building_name"],
            "description": ticket_data["description"],
            "created_at": created_at_input,
            "updated_at": updated_at,
        }

        # 親UPSERTと子8テーブル洗い替えを単一トランザクションで原子実行し、途中失敗時の不整合を防ぐ
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            persisted_created_at: str = self._upsert_ticket_row(fws_sqlite_obj, parent_record)
            for table_name in _LEFT_PANE_CHILD_TABLES:
                fws_sqlite_obj.execute_non_query(
                    f"DELETE FROM {table_name} WHERE ticket_number = ?",
                    (ticket_number,),
                )

            for device_idx, device in enumerate(ticket_data["devices"]):
                fws_sqlite_obj.execute_non_query(
                    "INSERT INTO ticket_devices ("
                    "    ticket_number, item_number, rack_name, hostname, model_name, "
                    "    serial_number, is_deleted, created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)",
                    (
                        ticket_number,
                        device_idx,
                        device["rack_name"],
                        device["hostname"],
                        device["model_name"],
                        device["serial_number"],
                        updated_at,
                        updated_at,
                    ),
                )
                for part_idx, part in enumerate(device["planned_parts"]):
                    fws_sqlite_obj.execute_non_query(
                        "INSERT INTO ticket_planned_parts ("
                        "    ticket_number, device_item_number, item_number, part_name, "
                        "    serial_number, manual_file_name, is_deleted, created_at, updated_at"
                        ") VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)",
                        (
                            ticket_number,
                            device_idx,
                            part_idx,
                            part["part_name"],
                            part["serial_number"],
                            part["manual_file_name"],
                            updated_at,
                            updated_at,
                        ),
                    )
                    for spare_idx, spare in enumerate(part["r_spares"]):
                        fws_sqlite_obj.execute_non_query(
                            "INSERT INTO ticket_r_spares ("
                            "    ticket_number, device_item_number, planned_part_item_number, item_number, "
                            "    rm_number, model_name, item_name, is_deleted, created_at, updated_at"
                            ") VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
                            (
                                ticket_number,
                                device_idx,
                                part_idx,
                                spare_idx,
                                spare["rm_number"],
                                spare["model_name"],
                                spare["item_name"],
                                updated_at,
                                updated_at,
                            ),
                        )

            for spare_idx, onsite_spare in enumerate(ticket_data["onsite_spares"]):
                fws_sqlite_obj.execute_non_query(
                    "INSERT INTO ticket_onsite_spares ("
                    "    ticket_number, item_number, rm_number, model_name, serial_number, "
                    "    is_deleted, created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, 0, ?, ?)",
                    (
                        ticket_number,
                        spare_idx,
                        onsite_spare["rm_number"],
                        onsite_spare["model_name"],
                        onsite_spare["serial_number"],
                        updated_at,
                        updated_at,
                    ),
                )

            onsite_engineer: fws_types_chat_template.FwsTicketOnsiteEngineerData = ticket_data[
                "onsite_engineer"
            ]
            if onsite_engineer["scheduled_arrival_at"] or onsite_engineer["pre_departure_at"]:
                fws_sqlite_obj.execute_non_query(
                    "INSERT INTO ticket_onsite_dates ("
                    "    ticket_number, scheduled_arrival_at, pre_departure_at, "
                    "    is_deleted, created_at, updated_at"
                    ") VALUES (?, ?, ?, 0, ?, ?)",
                    (
                        ticket_number,
                        onsite_engineer["scheduled_arrival_at"],
                        onsite_engineer["pre_departure_at"],
                        updated_at,
                        updated_at,
                    ),
                )

            for phone_idx, phone_number in enumerate(onsite_engineer["phone_numbers"]):
                fws_sqlite_obj.execute_non_query(
                    "INSERT INTO ticket_onsite_contacts ("
                    "    ticket_number, item_number, phone_number, is_deleted, created_at, updated_at"
                    ") VALUES (?, ?, ?, 0, ?, ?)",
                    (ticket_number, phone_idx, phone_number, updated_at, updated_at),
                )

            for aff_idx, affiliation in enumerate(onsite_engineer["affiliations"]):
                fws_sqlite_obj.execute_non_query(
                    "INSERT INTO ticket_onsite_affiliations ("
                    "    ticket_number, item_number, affiliation_name, is_deleted, created_at, updated_at"
                    ") VALUES (?, ?, ?, 0, ?, ?)",
                    (
                        ticket_number,
                        aff_idx,
                        affiliation["affiliation_name"],
                        updated_at,
                        updated_at,
                    ),
                )
                for member_idx, member in enumerate(affiliation["members"]):
                    fws_sqlite_obj.execute_non_query(
                        "INSERT INTO ticket_onsite_affiliation_members ("
                        "    ticket_number, affiliation_item_number, item_number, engineer_name, "
                        "    furigana, is_deleted, created_at, updated_at"
                        ") VALUES (?, ?, ?, ?, ?, 0, ?, ?)",
                        (
                            ticket_number,
                            aff_idx,
                            member_idx,
                            member["engineer_name"],
                            member["furigana"],
                            updated_at,
                            updated_at,
                        ),
                    )

        return persisted_created_at

    def logical_delete_ticket(self, ticket_number: str, updated_at: str) -> None:
        """
        Summary:
            指定チケットの全12テーブル（親・左ペイン子8・時系列3）を単一トランザクションで論理削除します。
        Description:
            _ALL_TICKET_TABLES に定義された全テーブルで該当 ticket_number の
            is_deleted を 1、updated_at を指定日時へ一括更新します。
        Args:
            ticket_number: str - 削除対象のチケット番号。
            updated_at: str - 更新日時文字列（YYYY-MM-DD HH:MM:SS）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_ticket_obj.logical_delete_ticket(
                "TKT-20260101-00001",
                "2026-01-02 10:00:00",
            )
            # -> None
        """
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            for table_name in _ALL_TICKET_TABLES:
                fws_sqlite_obj.execute_non_query(
                    f"UPDATE {table_name} SET is_deleted = 1, updated_at = ? WHERE ticket_number = ?",
                    (updated_at, ticket_number),
                )
    #endregion

    #region Private Methods
    def _upsert_ticket_row(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        ticket_record: fws_types_chat_template.FwsTicketRecord,
    ) -> str:
        """
        Summary:
            既存トランザクション内で tickets テーブル1行を UPSERT します。
        Description:
            既存行がある場合は created_at を保持しつつ is_deleted = 0 へ復帰させ、
            DBに保存された created_at を返却します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中コネクション。
            ticket_record: fws_types_chat_template.FwsTicketRecord - 登録・更新対象レコード。
        Returns:
            str - DBに保存された created_at 文字列。
        Raises:
            RuntimeError: RETURNING 結果の取得に失敗した場合。
        """
        sql_text: str = """
            INSERT INTO tickets (
                ticket_number,
                urgency,
                prefecture,
                building_name,
                description,
                is_deleted,
                created_at,
                updated_at
            ) VALUES (?, ?, ?, ?, ?, 0, ?, ?)
            ON CONFLICT(ticket_number) DO UPDATE SET
                urgency = excluded.urgency,
                prefecture = excluded.prefecture,
                building_name = excluded.building_name,
                description = excluded.description,
                is_deleted = 0,
                -- created_at は初回登録日時を保持するため更新対象から除外
                updated_at = excluded.updated_at
            RETURNING created_at
        """
        params: tuple[str, str, str, str, str, str, str] = (
            ticket_record["ticket_number"],
            ticket_record["urgency"],
            ticket_record["prefecture"],
            ticket_record["building_name"],
            ticket_record["description"],
            ticket_record["created_at"],
            ticket_record["updated_at"],
        )
        row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(sql_text, params)
        if row is None:
            raise RuntimeError("チケット保存結果の取得に失敗しました。")
        return str(row["created_at"])
    #endregion
#endregion
