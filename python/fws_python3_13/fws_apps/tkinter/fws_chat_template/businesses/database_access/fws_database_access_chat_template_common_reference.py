"""
Summary:
    共通参照データアクセスモジュール。
Description:
    fws_master_r のマスタテーブル群（機種・交換パーツ・R指定予備品・タスクテンプレート）および
    過去チケット履歴（所属名・保守員氏名・フリガナ・電話番号）に対する読み取り専用DBアクセスを提供します。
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
class FwsDatabaseAccessChatTemplateCommonReference:
    """
    Summary:
        共通参照データアクセスクラス。
    Description:
        fws_master_r マスタテーブル参照および有効チケット履歴からの入力候補集約を担当します。
    Example:
        fws_database_access_chat_template_common_reference_obj = (
            FwsDatabaseAccessChatTemplateCommonReference()
        )
        # -> <FwsDatabaseAccessChatTemplateCommonReference object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            共通参照データアクセスクラスを初期化します。
        Description:
            アプリケーション定数から自アプリDBパスおよびATTACH DB辞書を保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_chat_template_common_reference_obj = (
                FwsDatabaseAccessChatTemplateCommonReference()
            )
            # -> <FwsDatabaseAccessChatTemplateCommonReference object>
        """
        self._db_path: Path = fws_const_chat_template.FWS_APP_PATHS.path_app_db_file
        """Path - 自アプリ用SQLiteデータベースファイルパス"""
        self._attache_db_paths: dict[str, str | Path] = fws_const_chat_template.ATTACHE_DB_PATHS
        """dict[str, str | Path] - ATTACH対象データベースパス辞書"""
    #endregion

    #region Public Methods
    def select_model_names(self) -> list[str]:
        """
        Summary:
            機器機種名一覧を取得します。
        Description:
            fws_master_r.master_device_models から sort_order 昇順で機種名を取得します。
        Args:
            なし
        Returns:
            list[str] - 機器機種名のリスト。
        Example:
            models = fws_database_access_chat_template_common_reference_obj.select_model_names()
            # -> ['RTX1210', 'RTX1220', ...]
        """
        sql_text: str = (
            "SELECT model_name "
            "FROM fws_master_r.master_device_models "
            "ORDER BY sort_order ASC"
        )
        rows: list[sqlite3.Row] = self._fetch_rows(sql_text)
        return [str(row["model_name"]) for row in rows]

    def select_canonical_model_name(self, raw_model_name: str) -> str:
        """
        Summary:
            入力機種名に含まれる正式機種名をマスタから検索します。
        Description:
            大文字小文字を区別せず部分一致する正式機種名を文字長降順・sort_order 昇順で1件取得します。
            空入力または未一致時は空文字列を返却します。
        Args:
            raw_model_name: str - 検索対象の入力機種名。
        Returns:
            str - 一致した正式機種名。未一致または空入力時は空文字列。
        Example:
            canonical = (
                fws_database_access_chat_template_common_reference_obj
                .select_canonical_model_name("YAMAHA RTX1220 ルータ")
            )
            # -> 'RTX1220'
        """
        trimmed_model: str = raw_model_name.strip()
        if not trimmed_model:
            return ""

        # 入力文字列に内包されるマスタ機種名のうち最長一致を優先採用して表記ゆれを吸収する
        sql_text: str = (
            "SELECT model_name "
            "FROM fws_master_r.master_device_models "
            "WHERE model_name != '' "
            "AND INSTR(LOWER(?), LOWER(model_name)) > 0 "
            "ORDER BY LENGTH(model_name) DESC, sort_order ASC "
            "LIMIT 1"
        )
        rows: list[sqlite3.Row] = self._fetch_rows(sql_text, (trimmed_model,))
        if not rows:
            return ""
        return str(rows[0]["model_name"]).strip()

    def select_part_names(self) -> list[str]:
        """
        Summary:
            交換パーツ名一覧を取得します。
        Description:
            fws_master_r.master_parts から sort_order 昇順で交換パーツ名を取得します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名のリスト。
        Example:
            parts = fws_database_access_chat_template_common_reference_obj.select_part_names()
            # -> ['本体（シャーシ）', '電源ユニット (PSU)', ...]
        """
        sql_text: str = (
            "SELECT part_name "
            "FROM fws_master_r.master_parts "
            "ORDER BY sort_order ASC"
        )
        rows: list[sqlite3.Row] = self._fetch_rows(sql_text)
        return [str(row["part_name"]) for row in rows]

    def select_all_r_spares(self) -> list[fws_types_chat_template.FwsRSpareMasterRecord]:
        """
        Summary:
            R指定予備品マスタ一覧を取得します。
        Description:
            fws_master_r.master_r_spares から sort_order 昇順で全レコードを取得します。
        Args:
            なし
        Returns:
            list[fws_types_chat_template.FwsRSpareMasterRecord] - R指定予備品マスタのリスト。
        Example:
            spares = fws_database_access_chat_template_common_reference_obj.select_all_r_spares()
            # -> [{'rm_number': 'RM-0001', ...}, ...]
        """
        sql_text: str = (
            "SELECT rm_number, model_name, item_name, description, sort_order "
            "FROM fws_master_r.master_r_spares "
            "ORDER BY sort_order ASC"
        )
        rows: list[sqlite3.Row] = self._fetch_rows(sql_text)
        return [
            {
                "rm_number": str(row["rm_number"]),
                "model_name": str(row["model_name"]),
                "item_name": str(row["item_name"]),
                "description": str(row["description"]),
                "sort_order": int(row["sort_order"]),
            }
            for row in rows
        ]

    def select_all_categories(self) -> list[str]:
        """
        Summary:
            全作業分類名一覧を取得します。
        Description:
            fws_master_r.master_task_templates から分類名を MIN(sort_order) 昇順で取得します。
        Args:
            なし
        Returns:
            list[str] - 作業分類名のリスト。
        Example:
            categories = fws_database_access_chat_template_common_reference_obj.select_all_categories()
            # -> ['手配', '現地対応']
        """
        sql_text: str = (
            "SELECT category_name "
            "FROM fws_master_r.master_task_templates "
            "GROUP BY category_name "
            "ORDER BY MIN(sort_order) ASC"
        )
        rows: list[sqlite3.Row] = self._fetch_rows(sql_text)
        return [str(row["category_name"]) for row in rows]

    def select_task_templates_by_category(
        self,
        category_name: str,
    ) -> list[fws_types_chat_template.FwsTaskTemplateRecord]:
        """
        Summary:
            指定分類のタスクテンプレート一覧を取得します。
        Description:
            category_name が "ALL" または空文字の場合は全件、それ以外は指定分類一致レコードを
            sort_order 昇順で返却します。
        Args:
            category_name: str - 作業分類名（"ALL" または空文字で全件取得）。
        Returns:
            list[fws_types_chat_template.FwsTaskTemplateRecord] - タスクテンプレートのリスト。
        Example:
            templates = (
                fws_database_access_chat_template_common_reference_obj
                .select_task_templates_by_category("手配")
            )
            # -> [{'task_template_id': 'T0006', ...}, ...]
        """
        sql_text: str = (
            "SELECT task_template_id, category_name, task_name, sort_order "
            "FROM fws_master_r.master_task_templates "
            # 未指定・ALL・個別分類を単一SQLで扱う
            "WHERE (? = '' OR ? = 'ALL' OR category_name = ?) "
            "ORDER BY sort_order ASC"
        )
        rows: list[sqlite3.Row] = self._fetch_rows(
            sql_text,
            (category_name, category_name, category_name),
        )
        return [
            {
                "task_template_id": str(row["task_template_id"]),
                "category_name": str(row["category_name"]),
                "task_name": str(row["task_name"]),
                "sort_order": int(row["sort_order"]),
            }
            for row in rows
        ]

    def select_engineer_history_candidates(
        self,
    ) -> fws_types_chat_template.FwsEngineerHistoryCandidates:
        """
        Summary:
            有効チケットの過去履歴から保守員関連入力候補一覧をDISTINCT取得します。
        Description:
            親チケットおよび子レコードがいずれも is_deleted = 0 のデータから、
            所属名・保守員氏名・フリガナ・電話番号それぞれの非空・重複排除・昇順ソート済みリストを取得します。
        Args:
            なし
        Returns:
            fws_types_chat_template.FwsEngineerHistoryCandidates - 保守員履歴候補辞書。
        Example:
            history = (
                fws_database_access_chat_template_common_reference_obj
                .select_engineer_history_candidates()
            )
            # -> {'affiliation_names': [...], 'engineer_names': [...], 'furiganas': [...], 'phone_numbers': [...]}
        """
        affiliation_sql: str = (
            "SELECT DISTINCT a.affiliation_name "
            "FROM ticket_onsite_affiliations a "
            "INNER JOIN tickets t ON a.ticket_number = t.ticket_number "
            "WHERE t.is_deleted = 0 AND a.is_deleted = 0 AND a.affiliation_name != '' "
            "ORDER BY a.affiliation_name ASC"
        )
        engineer_sql: str = (
            "SELECT DISTINCT m.engineer_name "
            "FROM ticket_onsite_affiliation_members m "
            "INNER JOIN tickets t ON m.ticket_number = t.ticket_number "
            "WHERE t.is_deleted = 0 AND m.is_deleted = 0 AND m.engineer_name != '' "
            "ORDER BY m.engineer_name ASC"
        )
        furigana_sql: str = (
            "SELECT DISTINCT m.furigana "
            "FROM ticket_onsite_affiliation_members m "
            "INNER JOIN tickets t ON m.ticket_number = t.ticket_number "
            "WHERE t.is_deleted = 0 AND m.is_deleted = 0 AND m.furigana != '' "
            "ORDER BY m.furigana ASC"
        )
        phone_sql: str = (
            "SELECT DISTINCT c.phone_number "
            "FROM ticket_onsite_contacts c "
            "INNER JOIN tickets t ON c.ticket_number = t.ticket_number "
            "WHERE t.is_deleted = 0 AND c.is_deleted = 0 AND c.phone_number != '' "
            "ORDER BY c.phone_number ASC"
        )
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            aff_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(affiliation_sql)
            eng_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(engineer_sql)
            furi_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(furigana_sql)
            phone_rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(phone_sql)

        return {
            "affiliation_names": [str(row["affiliation_name"]) for row in aff_rows],
            "engineer_names": [str(row["engineer_name"]) for row in eng_rows],
            "furiganas": [str(row["furigana"]) for row in furi_rows],
            "phone_numbers": [str(row["phone_number"]) for row in phone_rows],
        }
    #endregion

    #region Private Methods
    def _fetch_rows(self, sql_text: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """
        Summary:
            SELECT クエリを実行し全行を取得します。
        Description:
            FwsSqlite コネクションを用いてSQLおよびパラメータを実行し、結果行リストを返却します。
        Args:
            sql_text: str - 実行する SELECT SQL 文字列。
            params: tuple[Any, ...] - バインドパラメータタプル。
        Returns:
            list[sqlite3.Row] - 取得行リスト。
        """
        with fws_sqlite.FwsSqlite(self._db_path, self._attache_db_paths) as fws_sqlite_obj:
            return fws_sqlite_obj.execute_fetch_all(sql_text, params)
    #endregion
#endregion
