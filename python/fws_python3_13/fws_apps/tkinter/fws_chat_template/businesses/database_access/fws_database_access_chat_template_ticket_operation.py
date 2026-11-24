"""
Summary:
    チケット操作データアクセスモジュール。
Description:
    チケット基本情報および紐づく詳細データ群の取得・単一トランザクションでの一括保存・一括論理削除を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.database import fws_sqlite_util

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
    "ticket_r_spare_compats",
    "ticket_onsite_spares",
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
            指定された複合キーおよびリビジョンに属する機器明細一覧を取得します。
        Description:
            ticket_devices テーブルから指定された複合キー、リビジョンかつ有効（is_deleted = 0）なレコードを
            item_number 昇順で取得し、Entityリストで返却します。存在しない場合は空リストを返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] - 機器明細エンティティのリスト。
        """
        sql_text: str = (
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
        rows: list[Any] = self._fetch_rows(sql_text, (ticket_number, prefecture, building_name, revision))
        return [self._map_row_to_device_entity(row) for row in rows]

    def select_planned_parts_by_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属する交換予定パーツ一覧を取得します。
        Description:
            ticket_planned_parts テーブルから指定された複合キー、リビジョンかつ有効（is_deleted = 0）なレコードを
            item_number 昇順で取得し、Entityリストで返却します。存在しない場合は空リストを返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] - 交換予定パーツエンティティのリスト。
        """
        sql_text: str = (
            "SELECT"
            "   ticket_number"
            "   ,prefecture"
            "   ,building_name"
            "   ,revision"
            "   ,item_number"
            "   ,hostname"
            "   ,part_name"
            "   ,serial_number"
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
            "   item_number ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text, (ticket_number, prefecture, building_name, revision))
        return [self._map_row_to_planned_part_entity(row) for row in rows]

    def select_r_spares_by_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属するR指定予備品（互換品リスト内包）一覧を取得します。
        Description:
            単一の FwsSqliteUtil コネクション内で ticket_r_spares および ticket_r_spare_compats テーブルから
            有効（is_deleted = 0）なレコードを取得し、親の compats に互換背番号リストを格納した Entity リストを返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] - R指定予備品エンティティのリスト。
        """
        spare_sql: str = (
            "SELECT"
            "   ticket_number"
            "   ,prefecture"
            "   ,building_name"
            "   ,revision"
            "   ,item_number"
            "   ,rm_number"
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
            "   item_number ASC"
        )
        compat_sql: str = (
            "SELECT"
            "   r_spare_item_number"
            "   ,compat_rm_number "
            "FROM"
            "   ticket_r_spare_compats "
            "WHERE"
            "   ticket_number = ?"
            "   AND prefecture = ?"
            "   AND building_name = ?"
            "   AND revision = ?"
            "   AND is_deleted = 0 "
            "ORDER BY"
            "   r_spare_item_number ASC"
            "   ,item_number ASC"
        )
        params: tuple[Any, ...] = (ticket_number, prefecture, building_name, revision)
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            spare_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(spare_sql, params)
            compat_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(compat_sql, params)

        compats_by_parent: dict[int, list[str]] = {}
        for compat_row in compat_rows:
            compats_by_parent.setdefault(int(compat_row["r_spare_item_number"]), []).append(
                str(compat_row["compat_rm_number"])
            )

        return [
            self._map_row_to_r_spare_entity(
                row,
                compats_by_parent.get(int(row["item_number"]), []),
            )
            for row in spare_rows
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
            単一の FwsSqliteUtil コネクション内で ticket_onsite_contacts、ticket_onsite_affiliations、
            および ticket_onsite_affiliation_members テーブルから有効（is_deleted = 0）なレコードを取得し、
            FwsEntityChatTemplateTicketOnsiteEngineer に集約して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer - オンサイト報告保守員情報エンティティ。
        """
        contact_sql: str = (
            "SELECT phone_number "
            "FROM ticket_onsite_contacts "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? AND revision = ? AND is_deleted = 0 "
            "LIMIT 1"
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
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            contact_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(contact_sql, params)
            affiliation_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(affiliation_sql, params)
            member_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(member_sql, params)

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
        phone_number: str = str(contact_rows[0]["phone_number"]) if contact_rows else ""

        return fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            revision=revision,
            phone_number=phone_number,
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
            1つの FwsSqliteUtil トランザクション内で tickets を is_deleted 条件なしで検索し、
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

        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            new_rev: int = self._upsert_ticket_header_in_tx(
                fws_sqlite_util_obj,
                ticket_number,
                prefecture,
                building_name,
            )
            ticket_entity.revision = new_rev
            ticket_entity.is_deleted = 0

            self._insert_rows_in_tx(
                fws_sqlite_util_obj,
                "ticket_descriptions",
                ("ticket_number", "prefecture", "building_name", "revision", "description", "is_deleted"),
                [(ticket_number, prefecture, building_name, new_rev, ticket_entity.description, 0)],
            )
            self._insert_entities_in_tx(
                fws_sqlite_util_obj,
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
            self._insert_entities_in_tx(
                fws_sqlite_util_obj,
                "ticket_planned_parts",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "item_number",
                    "hostname",
                    "part_name",
                    "serial_number",
                    "is_deleted",
                ),
                ticket_entity.planned_parts,
                new_rev,
            )
            self._insert_entities_in_tx(
                fws_sqlite_util_obj,
                "ticket_r_spares",
                ("ticket_number", "prefecture", "building_name", "revision", "item_number", "rm_number", "is_deleted"),
                ticket_entity.r_spares,
                new_rev,
            )

            compat_rows: list[tuple[Any, ...]] = [
                (
                    ticket_number,
                    prefecture,
                    building_name,
                    new_rev,
                    spare.item_number,
                    compat_idx,
                    str(compat_rm_number).strip(),
                    0,
                )
                for spare in ticket_entity.r_spares
                for compat_idx, compat_rm_number in enumerate(spare.compats, start=0)
            ]
            self._insert_rows_in_tx(
                fws_sqlite_util_obj,
                "ticket_r_spare_compats",
                (
                    "ticket_number",
                    "prefecture",
                    "building_name",
                    "revision",
                    "r_spare_item_number",
                    "item_number",
                    "compat_rm_number",
                    "is_deleted",
                ),
                compat_rows,
            )

            self._insert_entities_in_tx(
                fws_sqlite_util_obj,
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

            phone_number: str = engineer.phone_number.strip()
            if phone_number:
                self._insert_rows_in_tx(
                    fws_sqlite_util_obj,
                    "ticket_onsite_contacts",
                    ("ticket_number", "prefecture", "building_name", "revision", "phone_number", "is_deleted"),
                    [(ticket_number, prefecture, building_name, new_rev, phone_number, 0)],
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
                fws_sqlite_util_obj,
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
                fws_sqlite_util_obj,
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
            単一の FwsSqliteUtil トランザクション内で、tickets および左ペイン9子テーブルの全リビジョンの
            is_deleted を 1 に、updated_at を現在日時に一括更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            None - 戻り値なし。
        """
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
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
                fws_sqlite_util_obj.execute_non_query(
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
            FwsSqliteUtil コネクションを用いて SQL とパラメータを実行し、取得行リストを返却します。
        Args:
            sql_text: str - 実行する SELECT SQL 文字列。
            params: tuple[Any, ...] - バインドパラメータタプル。
        Returns:
            list[Any] - 取得行リスト。
        """
        with fws_sqlite_util.FwsSqliteUtil(self._db_path, self._attache_db_paths) as fws_sqlite_util_obj:
            return fws_sqlite_util_obj.execute_fetch_all(sql_text, params)

    def _upsert_ticket_header_in_tx(
        self,
        fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> int:
        """
        Summary:
            トランザクション内でチケット基本情報ヘッダの登録またはリビジョン更新を行います。
        Description:
            tickets テーブルを is_deleted 条件なしで検索し、存在すれば revision + 1 で UPDATE（is_deleted = 0）、
            存在しなければ revision = 1 で INSERT（is_deleted = 0）を実行して採番後のリビジョン番号を返却します。
        Args:
            fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil - 実行中トランザクションのDBユーティリティ。
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            int - 採番されたリビジョン番号。
        """
        select_sql: str = (
            "SELECT revision "
            "FROM tickets "
            "WHERE ticket_number = ? AND prefecture = ? AND building_name = ? "
            "LIMIT 1"
        )
        rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(
            select_sql,
            (ticket_number, prefecture, building_name),
        )
        if rows:
            new_rev: int = int(rows[0]["revision"]) + 1
            update_sql: str = (
                "UPDATE"
                "   tickets "
                "SET"
                "   revision = ?"
                "   ,is_deleted = 0"
                "   ,updated_at = DATETIME('now', 'localtime') "
                "WHERE"
                "   ticket_number = ?"
                "   AND prefecture = ?"
                "   AND building_name = ?"
            )
            fws_sqlite_util_obj.execute_non_query(
                update_sql,
                (new_rev, ticket_number, prefecture, building_name),
            )
            return new_rev

        new_rev = 1
        insert_sql: str = (
            "INSERT INTO"
            "   tickets (ticket_number, prefecture, building_name, revision, is_deleted) "
            "VALUES (?, ?, ?, ?, ?)"
        )
        fws_sqlite_util_obj.execute_non_query(
            insert_sql,
            (ticket_number, prefecture, building_name, new_rev, 0),
        )
        return new_rev

    def _insert_entities_in_tx(
        self,
        fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil,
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
            fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil - 実行中トランザクションのDBユーティリティ。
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
        self._insert_rows_in_tx(fws_sqlite_util_obj, table_name, columns, param_rows)

    def _insert_rows_in_tx(
        self,
        fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil,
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
            fws_sqlite_util_obj: fws_sqlite_util.FwsSqliteUtil - 実行中トランザクションのDBユーティリティ。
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
            fws_sqlite_util_obj.execute_non_query(sql_text, params)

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
            revision=int(row["revision"]),
            description=str(row["description"]),
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_device_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice:
        """
        Summary:
            DB取得行データを機器明細Entityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateTicketDevice の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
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
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_planned_part_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart:
        """
        Summary:
            DB取得行データを交換予定パーツEntityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateTicketPlannedPart の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
        Returns:
            fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart - マッピングされた交換予定パーツエンティティ。
        """
        return fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            item_number=int(row["item_number"]),
            hostname=str(row["hostname"]),
            part_name=str(row["part_name"]),
            serial_number=str(row["serial_number"]),
            is_deleted=int(row["is_deleted"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_r_spare_entity(
        self,
        row: Any,
        compats: list[str],
    ) -> fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare:
        """
        Summary:
            DB取得行データをR指定予備品Entityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列および互換背番号リストを FwsEntityChatTemplateTicketRSpare に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
            compats: list[str] - 配下の互換背番号リスト。
        Returns:
            fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare - マッピングされたR指定予備品エンティティ。
        """
        return fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare(
            ticket_number=str(row["ticket_number"]),
            prefecture=str(row["prefecture"]),
            building_name=str(row["building_name"]),
            revision=int(row["revision"]),
            item_number=int(row["item_number"]),
            rm_number=str(row["rm_number"]),
            compats=compats,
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
