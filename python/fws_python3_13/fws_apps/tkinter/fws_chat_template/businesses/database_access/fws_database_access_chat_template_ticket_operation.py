"""
Summary:
    チケット操作データアクセスモジュール。
Description:
    チケット基本情報および紐づく詳細データ群の取得・単一トランザクションでの一括保存・一括論理削除を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_chat_template.businesses.entity import (
    fws_entity_chat_template_ticket,
    fws_entity_chat_template_ticket_device,
    fws_entity_chat_template_ticket_onsite_engineer,
    fws_entity_chat_template_ticket_onsite_spare,
    fws_entity_chat_template_ticket_planned_part,
    fws_entity_chat_template_ticket_r_spare,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

_LEFT_PANE_TARGET_TABLES: tuple[str, ...] = (
    "tickets",
    "ticket_descriptions",
    "ticket_devices",
    "ticket_planned_parts",
    "ticket_r_spares",
    "ticket_onsite_spares",
    "ticket_onsite_dates",
    "ticket_onsite_contacts",
    "ticket_onsite_affiliations",
    "ticket_onsite_affiliation_members",
)
"""tuple[str, ...] - チケット論理削除対象の左ペイン関連テーブル一覧"""

#region classes
class FwsDatabaseAccessChatTemplateTicketOperation:
    """
    Summary:
        チケット操作データアクセスクラス。
    Description:
        tickets および左ペイン9子テーブルの取得、単一トランザクション一括保存、および一括論理削除を担当します。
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
    def select_ticket_by_key(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket | None:
        """
        Summary:
            複合主キーを指定してチケット基本情報および最新リビジョンの詳細テキストを取得します。
        Description:
            tickets と ticket_descriptions（t.revision = d.revision AND d.is_deleted = 0）を LEFT JOIN し、
            論理削除されていないレコード（t.is_deleted = 0）を1件取得して Entity へマッピングし返却します。
            レコードが存在しない場合は None を返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket | None - チケットエンティティ、または存在しない場合は None。
        """
        sql_text: str = (
            "SELECT"
            "   t.ticket_number"
            "   ,t.prefecture"
            "   ,t.building_name"
            "   ,t.priority"
            "   ,t.revision"
            "   ,COALESCE(d.description, '') AS description"
            "   ,t.is_deleted"
            "   ,t.created_at"
            "   ,t.updated_at "
            "FROM"
            "   tickets t "
            "   LEFT JOIN ticket_descriptions d"
            "       ON t.ticket_number = d.ticket_number"
            "       AND t.prefecture = d.prefecture"
            "       AND t.building_name = d.building_name"
            # 過去リビジョンとの重複行取得を防ぐため、現在有効リビジョン番号で結合する
            "       AND t.revision = d.revision"
            "       AND d.is_deleted = 0 "
            "WHERE"
            "   t.ticket_number = ?"
            "   AND t.prefecture = ?"
            "   AND t.building_name = ?"
            "   AND t.is_deleted = 0 "
            "LIMIT 1"
        )
        rows: list[Any] = self._fetch_rows(sql_text, (ticket_number, prefecture, building_name))
        return self._map_row_to_ticket_entity(rows[0]) if rows else None

    def select_devices_by_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属する機器明細（交換予定パーツ・指定予備品リスト内包）一覧を取得します。
        Description:
            単一の FwsSqlite コネクション内で ticket_devices、ticket_planned_parts、および ticket_r_spares テーブルから
            有効（is_deleted = 0）なレコードを取得し、3階層集約した Entity リストを返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] - 機器明細エンティティのリスト。
        """
        device_sql: str = (
            "SELECT"
            "   ticket_number"
            "   ,prefecture"
            "   ,building_name"
            "   ,revision"
            "   ,item_number"
            "   ,rack_name"
            "   ,hostname"
            "   ,model_name"
            "   ,serial_number"
            "   ,is_deleted"
            "   ,created_at"
            "   ,updated_at "
            "FROM"
            "   ticket_devices "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND is_deleted = 0 "
            "ORDER BY"
            "   item_number ASC"
        )
        part_sql: str = (
            "SELECT"
            "   ticket_number"
            "   ,prefecture"
            "   ,building_name"
            "   ,revision"
            "   ,device_item_number"
            "   ,item_number"
            "   ,part_name"
            "   ,serial_number"
            "   ,manual_file_name"
            "   ,is_deleted"
            "   ,created_at"
            "   ,updated_at "
            "FROM"
            "   ticket_planned_parts "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND is_deleted = 0 "
            "ORDER BY"
            "   device_item_number ASC"
            "   ,item_number ASC"
        )
        r_spare_sql: str = (
            "SELECT"
            "   ticket_number"
            "   ,prefecture"
            "   ,building_name"
            "   ,revision"
            "   ,device_item_number"
            "   ,planned_part_item_number"
            "   ,item_number"
            "   ,rm_number"
            "   ,model_name"
            "   ,item_name"
            "   ,is_deleted"
            "   ,created_at"
            "   ,updated_at "
            "FROM"
            "   ticket_r_spares "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND is_deleted = 0 "
            "ORDER BY"
            "   device_item_number ASC"
            "   ,planned_part_item_number ASC"
            "   ,item_number ASC"
        )
        params: tuple[Any, ...] = (ticket_number, prefecture, building_name, revision)
        # 単一コネクションで機器・パーツ・予備品を一括取得し、Python側で3階層に集約する（N+1回避）
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            device_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(device_sql, params)
            part_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(part_sql, params)
            r_spare_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(r_spare_sql, params)

        r_spares_by_part: dict[
            tuple[int, int],
            list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare],
        ] = {}
        for r_spare_row in r_spare_rows:
            spare_key: tuple[int, int] = (
                int(r_spare_row["device_item_number"]),
                int(r_spare_row["planned_part_item_number"]),
            )
            r_spares_by_part.setdefault(spare_key, []).append(
                self._map_row_to_r_spare_entity(r_spare_row)
            )

        parts_by_device: dict[
            int,
            list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart],
        ] = {}
        for part_row in part_rows:
            device_item_number: int = int(part_row["device_item_number"])
            part_item_number: int = int(part_row["item_number"])
            parts_by_device.setdefault(device_item_number, []).append(
                self._map_row_to_planned_part_entity(
                    part_row,
                    r_spares_by_part.get((device_item_number, part_item_number), []),
                )
            )

        return [
            self._map_row_to_device_entity(
                row,
                parts_by_device.get(int(row["item_number"]), []),
            )
            for row in device_rows
        ]

    def select_onsite_spares_by_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属するオンサイト報告予備品一覧を取得します。
        Description:
            ticket_onsite_spares テーブルから指定された複合キー、リビジョンかつ有効（is_deleted = 0）なレコードを
            item_number 昇順で取得し、Entityリストで返却します。存在しない場合は空リストを返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare] - オンサイト報告予備品エンティティのリスト。
        """
        sql_text: str = (
            "SELECT"
            "   ticket_number"
            "   ,prefecture"
            "   ,building_name"
            "   ,revision"
            "   ,item_number"
            "   ,rm_number"
            "   ,model_name"
            "   ,serial_number"
            "   ,is_deleted"
            "   ,created_at"
            "   ,updated_at "
            "FROM"
            "   ticket_onsite_spares "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND is_deleted = 0 "
            "ORDER BY"
            "   item_number ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text, (ticket_number, prefecture, building_name, revision))
        return [self._map_row_to_onsite_spare_entity(row) for row in rows]

    def select_onsite_engineer_by_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer:
        """
        Summary:
            指定された複合キーおよびリビジョンに属するオンサイト報告保守員情報を取得します。
        Description:
            単一の FwsSqlite コネクション内で ticket_onsite_dates、ticket_onsite_contacts、
            ticket_onsite_affiliations、および ticket_onsite_affiliation_members テーブルから有効（is_deleted = 0）なレコードを取得し、
            FwsEntityChatTemplateTicketOnsiteEngineer に集約して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer - オンサイト報告保守員情報エンティティ。
        """
        date_sql: str = (
            "SELECT scheduled_arrival_at, pre_departure_at "
            "FROM ticket_onsite_dates "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? AND revision = ? AND is_deleted = 0 "
            "LIMIT 1"
        )
        contact_sql: str = (
            "SELECT phone_number "
            "FROM ticket_onsite_contacts "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? AND revision = ? AND is_deleted = 0 "
            "ORDER BY item_number ASC"
        )
        affiliation_sql: str = (
            "SELECT item_number, affiliation_name "
            "FROM ticket_onsite_affiliations "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? AND revision = ? AND is_deleted = 0 "
            "ORDER BY item_number ASC"
        )
        member_sql: str = (
            "SELECT affiliation_item_number, engineer_name, furigana "
            "FROM ticket_onsite_affiliation_members "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? AND revision = ? AND is_deleted = 0 "
            "ORDER BY affiliation_item_number ASC, item_number ASC"
        )
        params: tuple[Any, ...] = (ticket_number, prefecture, building_name, revision)
        # 単一コネクションでオンサイト保守員関連4テーブルを一括取得し、Python側で集約する（N+1回避）
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            date_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(date_sql, params)
            contact_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(contact_sql, params)
            affiliation_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(affiliation_sql, params)
            member_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(member_sql, params)

        scheduled_arrival_at: str = str(date_rows[0]["scheduled_arrival_at"]) if date_rows else ""
        pre_departure_at: str = str(date_rows[0]["pre_departure_at"]) if date_rows else ""

        members_by_aff: dict[int, list[dict[str, str]]] = {}
        for member_row in member_rows:
            members_by_aff.setdefault(int(member_row["affiliation_item_number"]), []).append(
                {
                    "engineer_name": str(member_row["engineer_name"]),
                    "furigana": str(member_row["furigana"]),
                }
            )

        affiliations: list[dict[str, Any]] = [
            {
                "affiliation_name": str(aff_row["affiliation_name"]),
                "members": members_by_aff.get(int(aff_row["item_number"]), []),
            }
            for aff_row in affiliation_rows
        ]
        phone_numbers: list[str] = [str(row["phone_number"]) for row in contact_rows]

        return fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            revision=revision,
            scheduled_arrival_at=scheduled_arrival_at,
            pre_departure_at=pre_departure_at,
            phone_numbers=phone_numbers,
            affiliations=affiliations,
        )

    def save_ticket_snapshot(
        self,
        ticket_entity: fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket,
    ) -> int:
        """
        Summary:
            チケット基本情報エンティティおよび左ペイン全子テーブルを単一トランザクションでスナップショット保存します。
        Description:
            1つの FwsSqlite トランザクション内で tickets を is_deleted 条件なしで検索し、
            既存なら revision + 1 で UPDATE（is_deleted = 0）、新規なら revision = 1 で INSERT（is_deleted = 0）を実行します。
            続けて受け取った ticket_entity の詳細テキストおよび全子要素へ採番済み revision と is_deleted = 0 を設定し、
            対応する各物理テーブルへ分解して同一トランザクション内で INSERT して新リビジョン番号を返却します。
        Args:
            ticket_entity: fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket - 左ペイン情報一式を集約したチケットエンティティ。
        Returns:
            int - 採番・保存されたリビジョン番号。
        """
        ticket_number: str = ticket_entity.ticket_number
        prefecture: str = ticket_entity.prefecture
        building_name: str = ticket_entity.building_name

        # 単一トランザクションでヘッダのリビジョン採番(+1)と全子テーブルの新リビジョン追記スナップショット保存を原子実行する
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            new_rev: int = self._upsert_ticket_header_in_tx(
                fws_sqlite_obj,
                ticket_number,
                prefecture,
                building_name,
                ticket_entity.priority,
            )
            ticket_entity.revision = new_rev
            ticket_entity.is_deleted = 0

            self._insert_rows_in_tx(
                fws_sqlite_obj,
                "ticket_descriptions",
                ("ticket_number", "prefecture", "building_name", "revision", "description", "is_deleted"),
                [(ticket_number, prefecture, building_name, new_rev, ticket_entity.description, 0)],
            )
            self._insert_entities_in_tx(
                fws_sqlite_obj,
                "ticket_devices",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "item_number",
                    "rack_name",
                    "hostname",
                    "model_name",
                    "serial_number",
                    "is_deleted",
                ),
                ticket_entity.devices,
                new_rev,
            )

            planned_part_rows: list[tuple[Any, ...]] = [
                (
                    ticket_number,
                    prefecture,
                    building_name,
                    new_rev,
                    device.item_number,
                    part_idx,
                    part.part_name.strip(),
                    part.serial_number.strip(),
                    part.manual_file_name.strip(),
                    0,
                )
                for device in ticket_entity.devices
                for part_idx, part in enumerate(device.planned_parts, start=0)
            ]
            self._insert_rows_in_tx(
                fws_sqlite_obj,
                "ticket_planned_parts",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "device_item_number",
                    "item_number",
                    "part_name",
                    "serial_number",
                    "manual_file_name",
                    "is_deleted",
                ),
                planned_part_rows,
            )
            r_spare_rows: list[tuple[Any, ...]] = [
                (
                    ticket_number,
                    prefecture,
                    building_name,
                    new_rev,
                    device.item_number,
                    part_idx,
                    spare_idx,
                    spare.rm_number.strip(),
                    spare.model_name.strip(),
                    spare.item_name.strip(),
                    0,
                )
                for device in ticket_entity.devices
                for part_idx, part in enumerate(device.planned_parts, start=0)
                for spare_idx, spare in enumerate(part.r_spares, start=0)
            ]
            self._insert_rows_in_tx(
                fws_sqlite_obj,
                "ticket_r_spares",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "device_item_number",
                    "planned_part_item_number",
                    "item_number",
                    "rm_number",
                    "model_name",
                    "item_name",
                    "is_deleted",
                ),
                r_spare_rows,
            )

            self._insert_entities_in_tx(
                fws_sqlite_obj,
                "ticket_onsite_spares",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "item_number",
                    "rm_number",
                    "model_name",
                    "serial_number",
                    "is_deleted",
                ),
                ticket_entity.onsite_spares,
                new_rev,
            )

            engineer: fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer = (
                ticket_entity.onsite_engineer
            )
            engineer.revision = new_rev
            engineer.is_deleted = 0

            scheduled_arrival_at: str = engineer.scheduled_arrival_at.strip()
            pre_departure_at: str = engineer.pre_departure_at.strip()
            # 日時が両方空の場合は空レコードをINSERTしない
            if scheduled_arrival_at or pre_departure_at:
                self._insert_rows_in_tx(
                    fws_sqlite_obj,
                    "ticket_onsite_dates",
                    (
                        "ticket_number",
                        "prefecture",
                        "building_name",
                        "revision",
                        "scheduled_arrival_at",
                        "pre_departure_at",
                        "is_deleted",
                    ),
                    [
                        (
                            ticket_number,
                            prefecture,
                            building_name,
                            new_rev,
                            scheduled_arrival_at,
                            pre_departure_at,
                            0,
                        )
                    ],
                )

            contact_rows: list[tuple[Any, ...]] = [
                (
                    ticket_number,
                    prefecture,
                    building_name,
                    new_rev,
                    phone_idx,
                    str(phone_number).strip(),
                    0,
                )
                for phone_idx, phone_number in enumerate(engineer.phone_numbers, start=0)
            ]
            self._insert_rows_in_tx(
                fws_sqlite_obj,
                "ticket_onsite_contacts",
                ("ticket_number", "prefecture", "building_name", "revision", "item_number", "phone_number", "is_deleted"),
                contact_rows,
            )

            affiliation_rows: list[tuple[Any, ...]] = []
            member_rows: list[tuple[Any, ...]] = []
            for aff_idx, aff in enumerate(engineer.affiliations, start=0):
                affiliation_rows.append(
                    (
                        ticket_number,
                        prefecture,
                        building_name,
                        new_rev,
                        aff_idx,
                        str(aff.get("affiliation_name", "")).strip(),
                        0,
                    )
                )
                for mem_idx, member in enumerate(aff.get("members", []), start=0):
                    member_rows.append(
                        (
                            ticket_number,
                            prefecture,
                            building_name,
                            new_rev,
                            aff_idx,
                            mem_idx,
                            str(member.get("engineer_name", "")).strip(),
                            str(member.get("furigana", "")).strip(),
                            0,
                        )
                    )
            self._insert_rows_in_tx(
                fws_sqlite_obj,
                "ticket_onsite_affiliations",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "item_number",
                    "affiliation_name",
                    "is_deleted",
                ),
                affiliation_rows,
            )
            self._insert_rows_in_tx(
                fws_sqlite_obj,
                "ticket_onsite_affiliation_members",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "affiliation_item_number",
                    "item_number",
                    "engineer_name",
                    "furigana",
                    "is_deleted",
                ),
                member_rows,
            )
            return new_rev

    def logical_delete_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> None:
        """
        Summary:
            指定された複合キーのチケット基本情報および左ペイン9子テーブルを一括論理削除します。
        Description:
            単一の FwsSqlite トランザクション内で、tickets および左ペイン9子テーブルの全リビジョンの
            is_deleted を 1 に、updated_at を現在日時に一括更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            None - 戻り値なし。
        """
        # 履歴保全のため物理削除せず、左ペイン関連全テーブルの全リビジョンを一括論理削除する
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            for table_name in _LEFT_PANE_TARGET_TABLES:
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
                fws_sqlite_obj.execute_non_query(
                    sql_text,
                    (ticket_number, prefecture, building_name),
                )
    #endregion

    #region Private Methods
    def _fetch_rows(self, sql_text: str, params: tuple[Any, ...]) -> list[Any]:
        """
        Summary:
            SELECT クエリを実行し全行を取得します。
        Description:
            FwsSqlite コネクションを用いて SQL とパラメータを実行し、取得行リストを返却します。
        Args:
            sql_text: str - 実行する SELECT SQL 文字列。
            params: tuple[Any, ...] - バインドパラメータタプル。
        Returns:
            list[Any] - 取得行リスト。
        """
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            return fws_sqlite_obj.execute_fetch_all(sql_text, params)

    def _upsert_ticket_header_in_tx(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        priority: str,
    ) -> int:
        """
        Summary:
            トランザクション内でチケット基本情報ヘッダの登録またはリビジョン更新を行います。
        Description:
            tickets テーブルを is_deleted 条件なしで検索し、存在すれば priority と revision + 1 で UPDATE（is_deleted = 0）、
            存在しなければ priority と revision = 1 で INSERT（is_deleted = 0）を実行して採番後のリビジョン番号を返却します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中トランザクションのDBユーティリティ。
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            priority: str - 優先度。
        Returns:
            int - 採番されたリビジョン番号。
        """
        # 再登録時のリビジョン一意制約衝突を防ぐため、論理削除済みも含めて既存主キーを検索し revision + 1 で復活させる
        select_sql: str = (
            "SELECT revision "
            "FROM tickets "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? "
            "LIMIT 1"
        )
        rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
            select_sql,
            (ticket_number, prefecture, building_name),
        )
        if rows:
            new_rev: int = int(rows[0]["revision"]) + 1
            update_sql: str = (
                "UPDATE"
                "   tickets "
                "SET"
                "   priority = ?"
                "   ,revision = ?"
                "   ,is_deleted = 0"
                "   ,updated_at = DATETIME('now', 'localtime') "
                "WHERE"
                "   ticket_number = ?"
                "   AND prefecture = ?"
                "   AND building_name = ?"
            )
            fws_sqlite_obj.execute_non_query(
                update_sql,
                (priority, new_rev, ticket_number, prefecture, building_name),
            )
            return new_rev

        new_rev = 1
        insert_sql: str = (
            "INSERT INTO"
            "   tickets (ticket_number, prefecture, building_name, priority, revision, is_deleted) "
            "VALUES (?, ?, ?, ?, ?, ?)"
        )
        fws_sqlite_obj.execute_non_query(
            insert_sql,
            (ticket_number, prefecture, building_name, priority, new_rev, 0),
        )
        return new_rev

    def _insert_entities_in_tx(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        table_name: str,
        columns: tuple[str, ...],
        entities: list[Any],
        new_rev: int,
    ) -> None:
        """
        Summary:
            トランザクション内で子テーブルエンティティ群を一括 INSERT します。
        Description:
            各エンティティへ採番済みリビジョン番号と is_deleted = 0 を設定し、指定テーブル・カラム順で順次 INSERT します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中トランザクションのDBユーティリティ。
            table_name: str - 挿入対象テーブル名。
            columns: tuple[str, ...] - 挿入対象カラム名（兼エンティティ属性名）タプル。
            entities: list[Any] - 登録対象エンティティのリスト。
            new_rev: int - 採番済みリビジョン番号。
        Returns:
            None - 戻り値なし。
        """
        param_rows: list[tuple[Any, ...]] = []
        for entity in entities:
            entity.revision = new_rev
            entity.is_deleted = 0
            param_rows.append(tuple(getattr(entity, col) for col in columns))
        self._insert_rows_in_tx(fws_sqlite_obj, table_name, columns, param_rows)

    def _insert_rows_in_tx(
        self,
        fws_sqlite_obj: fws_sqlite.FwsSqlite,
        table_name: str,
        columns: tuple[str, ...],
        param_rows: list[tuple[Any, ...]],
    ) -> None:
        """
        Summary:
            トランザクション内で指定テーブルへパラメータ行群を一括 INSERT します。
        Description:
            テーブル名およびカラム名タプルから INSERT SQL を構築し、各行のパラメータを実行します。
        Args:
            fws_sqlite_obj: fws_sqlite.FwsSqlite - 実行中トランザクションのDBユーティリティ。
            table_name: str - 挿入対象テーブル名。
            columns: tuple[str, ...] - 挿入対象カラム名タプル。
            param_rows: list[tuple[Any, ...]] - 挿入する各行のバインドパラメータリスト。
        Returns:
            None - 戻り値なし。
        """
        columns_sql: str = ", ".join(columns)
        placeholders_sql: str = ", ".join("?" for _ in columns)
        sql_text: str = f"INSERT INTO {table_name} ({columns_sql}) VALUES ({placeholders_sql})"
        for params in param_rows:
            fws_sqlite_obj.execute_non_query(sql_text, params)

    def _map_row_to_ticket_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket:
        """
        Summary:
            DB取得行データをチケット基本情報Entityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateTicket の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
        Returns:
            fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket - マッピングされたチケットエンティティ。
        """
        return fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            priority=str(row["priority"]),
            revision=int(row["revision"]),
            description=str(row["description"]),
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_device_entity(
        self,
        row: Any,
        planned_parts: list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart],
    ) -> fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice:
        """
        Summary:
            DB取得行データを機器明細Entityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列および配下の交換予定パーツリストを FwsEntityChatTemplateTicketDevice に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
            planned_parts: list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] - 配下の交換予定パーツリスト。
        Returns:
            fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice - マッピングされた機器明細エンティティ。
        """
        return fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            item_number=int(row["item_number"]),
            rack_name=str(row["rack_name"]),
            hostname=str(row["hostname"]),
            model_name=str(row["model_name"]),
            serial_number=str(row["serial_number"]),
            planned_parts=planned_parts,
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_planned_part_entity(
        self,
        row: Any,
        r_spares: list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare],
    ) -> fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart:
        """
        Summary:
            DB取得行データを交換予定パーツEntityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列および配下の指定予備品リストを FwsEntityChatTemplateTicketPlannedPart に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
            r_spares: list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] - 配下の指定予備品リスト。
        Returns:
            fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart - マッピングされた交換予定パーツエンティティ。
        """
        return fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            device_item_number=int(row["device_item_number"]),
            item_number=int(row["item_number"]),
            part_name=str(row["part_name"]),
            serial_number=str(row["serial_number"]),
            manual_file_name=str(row["manual_file_name"]),
            r_spares=r_spares,
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_r_spare_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare:
        """
        Summary:
            DB取得行データを指定予備品Entityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateTicketRSpare の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
        Returns:
            fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare - マッピングされた指定予備品エンティティ。
        """
        return fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            device_item_number=int(row["device_item_number"]),
            planned_part_item_number=int(row["planned_part_item_number"]),
            item_number=int(row["item_number"]),
            rm_number=str(row["rm_number"]),
            model_name=str(row["model_name"]),
            item_name=str(row["item_name"]),
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_onsite_spare_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare:
        """
        Summary:
            DB取得行データをオンサイト報告予備品Entityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateTicketOnsiteSpare の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
        Returns:
            fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare - マッピングされたオンサイト報告予備品エンティティ。
        """
        return fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            item_number=int(row["item_number"]),
            rm_number=str(row["rm_number"]),
            model_name=str(row["model_name"]),
            serial_number=str(row["serial_number"]),
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )
    #endregion
#endregion
