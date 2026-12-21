"""
Summary:
    共通参照データアクセスモジュール。
Description:
    複数機能から重複参照され得る読み取り専用の参照行動（マスタ参照・チケット候補検索・過去履歴集約）を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.68.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_chat_template.businesses.entity import (
    fws_entity_chat_template_r_spare_master,
    fws_entity_chat_template_task_template,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

#region classes
class FwsDatabaseAccessChatTemplateCommonReference:
    """
    Summary:
        共通参照データアクセスクラス。
    Description:
        マスタテーブル参照、チケット候補検索、および過去履歴集約の読み取り専用データアクセスを担当します。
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
    def select_model_names(self) -> list[str]:
        """
        Summary:
            機器機種名一覧を取得します。
        Description:
            fws_master_r.master_device_models テーブルから sort_order 昇順で機器機種名を取得し、リストで返却します。
        Args:
            なし
        Returns:
            list[str] - 機器機種名のリスト。
        """
        sql_text: str = (
            "SELECT model_name "
            "FROM fws_master_r.master_device_models "
            "ORDER BY sort_order ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text)
        return [str(row["model_name"]) for row in rows]

    def select_canonical_model_name(self, model_name: str) -> str:
        """
        Summary:
            入力機種名に含まれる正式機種名をマスタテーブルから検索して取得します。
        Description:
            model_name の前後空白を除去し、空文字の場合は空文字列を返却します。
            非空の場合は fws_master_r.master_device_models から入力文字列に大文字・小文字を区別せず部分一致する
            正式機種名を文字長降順・sort_order 昇順で1件取得し、前後空白を除去して返却します。
            一致するマスタが存在しない場合は空文字列を返却します。
        Args:
            model_name: str - 検索対象の入力機種名。
        Returns:
            str - 一致した正式機種名。未一致または空入力時は空文字列。
        """
        trimmed_model: str = model_name.strip()
        if not trimmed_model:
            return ""

        # 入力文字列に内包されるマスタ機種名を文字長降順で取得し、部分一致する最長の正式名称を優先採用する
        sql_text: str = (
            "SELECT model_name "
            "FROM fws_master_r.master_device_models "
            "WHERE model_name != '' "
            "AND INSTR(LOWER(?), LOWER(model_name)) > 0 "
            "ORDER BY LENGTH(model_name) DESC, sort_order ASC "
            "LIMIT 1"
        )
        rows: list[Any] = self._fetch_rows(sql_text, (trimmed_model,))
        if not rows:
            return ""
        return str(rows[0]["model_name"]).strip()

    def select_part_names(self) -> list[str]:
        """
        Summary:
            交換パーツ名一覧を取得します。
        Description:
            fws_master_r.master_parts テーブルから sort_order 昇順で交換パーツ名を取得し、リストで返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名のリスト。
        """
        sql_text: str = (
            "SELECT part_name "
            "FROM fws_master_r.master_parts "
            "ORDER BY sort_order ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text)
        return [str(row["part_name"]) for row in rows]

    def select_all_r_spares(
        self,
    ) -> list[fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster]:
        """
        Summary:
            R指定予備品マスタ一覧を取得します。
        Description:
            fws_master_r.master_r_spares テーブルから sort_order 昇順で全レコードを取得し、Entityリストで返却します。
        Args:
            なし
        Returns:
            list[fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster] - R指定予備品マスタエンティティのリスト。
        """
        sql_text: str = (
            "SELECT"
            "   rm_number"
            "   ,model_name"
            "   ,item_name"
            "   ,description"
            "   ,sort_order"
            "   ,created_at"
            "   ,updated_at "
            "FROM"
            "   fws_master_r.master_r_spares "
            "ORDER BY"
            "   sort_order ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text)
        return [self._map_row_to_r_spare_master_entity(row) for row in rows]

    def select_all_categories(self) -> list[str]:
        """
        Summary:
            全作業分類名一覧を取得します。
        Description:
            fws_master_r.master_task_templates テーブルに登録されている作業分類名を sort_order 昇順でグループ化して取得します。
        Args:
            なし
        Returns:
            list[str] - 作業分類名の文字列リスト。
        """
        sql_text: str = (
            "SELECT"
            "   category_name "
            "FROM"
            "   fws_master_r.master_task_templates "
            "GROUP BY"
            "   category_name "
            "ORDER BY"
            "   MIN(sort_order) ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text)
        return [str(row["category_name"]) for row in rows]

    def select_task_templates_by_category(
        self,
        category_name: str,
    ) -> list[fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate]:
        """
        Summary:
            指定された作業分類に属するタスクテンプレートエンティティ一覧を取得します。
        Description:
            指定された作業分類名に対応するタスクテンプレートを sort_order 昇順で取得し返却します。
            category_name が "ALL" または空文字の場合は全タスクテンプレートを取得します。
        Args:
            category_name: str - 作業分類名（"ALL" または個別分類名）。
        Returns:
            list[fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate] - タスクテンプレートエンティティのリスト。
        """
        sql_text: str = (
            "SELECT"
            "   task_template_id"
            "   ,category_name"
            "   ,task_name"
            "   ,sort_order"
            "   ,created_at"
            "   ,updated_at "
            "FROM"
            "   fws_master_r.master_task_templates "
            "WHERE"
            # 未指定・ALL・個別分類を動的SQL分岐なしで単一クエリで扱う
            "   (? = '' OR ? = 'ALL' OR category_name = ?) "
            "ORDER BY"
            "   sort_order ASC"
        )
        rows: list[Any] = self._fetch_rows(sql_text, (category_name, category_name, category_name))
        return [self._map_row_to_task_template_entity(row) for row in rows]

    def select_distinct_ticket_numbers(
        self,
        ticket_number: str = "",
        prefecture: str = "",
        building_name: str = "",
        priority: str = "",
    ) -> list[str]:
        """
        Summary:
            条件に一致するチケット番号の重複排除（DISTINCT）一覧を取得します。
        Description:
            ticket_number, prefecture, building_name, priority の各条件（空文字時は全件対象）で tickets テーブルを検索し、
            重複を除いたチケット番号を昇順で取得してリストで返却します。論理削除されたレコードは除外されます。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
            priority: str - 優先度（未指定時は空文字）。
        Returns:
            list[str] - 重複を除いたチケット番号の文字列リスト。
        """
        return self._select_distinct_ticket_column("ticket_number", ticket_number, prefecture, building_name, priority)

    def select_distinct_prefectures(
        self,
        ticket_number: str = "",
        prefecture: str = "",
        building_name: str = "",
        priority: str = "",
    ) -> list[str]:
        """
        Summary:
            条件に一致する県域の重複排除（DISTINCT）一覧を取得します。
        Description:
            ticket_number, prefecture, building_name, priority の各条件（空文字時は全件対象）で tickets テーブルを検索し、
            重複を除いた県域を昇順で取得してリストで返却します。論理削除されたレコードは除外されます。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
            priority: str - 優先度（未指定時は空文字）。
        Returns:
            list[str] - 重複を除いた県域の文字列リスト。
        """
        return self._select_distinct_ticket_column("prefecture", ticket_number, prefecture, building_name, priority)

    def select_distinct_building_names(
        self,
        ticket_number: str = "",
        prefecture: str = "",
        building_name: str = "",
        priority: str = "",
    ) -> list[str]:
        """
        Summary:
            条件に一致するビル名の重複排除（DISTINCT）一覧を取得します。
        Description:
            ticket_number, prefecture, building_name, priority の各条件（空文字時は全件対象）で tickets テーブルを検索し、
            重複を除いたビル名を昇順で取得してリストで返却します。論理削除されたレコードは除外されます。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
            priority: str - 優先度（未指定時は空文字）。
        Returns:
            list[str] - 重複を除いたビル名の文字列リスト。
        """
        return self._select_distinct_ticket_column("building_name", ticket_number, prefecture, building_name, priority)

    def select_distinct_priorities(
        self,
        ticket_number: str = "",
        prefecture: str = "",
        building_name: str = "",
        priority: str = "",
    ) -> list[str]:
        """
        Summary:
            条件に一致する優先度の重複排除（DISTINCT）一覧を取得します。
        Description:
            ticket_number, prefecture, building_name, priority の各条件（空文字時は全件対象）で tickets テーブルを検索し、
            重複を除いた非空の優先度を昇順で取得してリストで返却します。論理削除されたレコードは除外されます。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
            priority: str - 優先度（未指定時は空文字）。
        Returns:
            list[str] - 重複を除いた優先度の文字列リスト。
        """
        return self._select_distinct_ticket_column("priority", ticket_number, prefecture, building_name, priority)

    def select_affiliation_history(self) -> list[str]:
        """
        Summary:
            全有効チケットの最新有効リビジョンから所属名履歴一覧を集約取得します。
        Description:
            有効チケット（tickets.is_deleted = 0）それぞれの最新リビジョン（a.revision = t.revision）に属する
            is_deleted = 0 かつ affiliation_name != '' のレコードを新しい順（updated_at DESC, rowid DESC）で取得し、
            重複排除した所属名文字列リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 新しい順・重複排除済みの所属名文字列リスト。
        """
        # 各有効チケットの最新リビジョンのみを更新日時降順で取得し、出現順を維持して重複排除する
        sql_text: str = (
            "SELECT"
            "   a.affiliation_name "
            "FROM"
            "   ticket_onsite_affiliations a "
            "INNER JOIN"
            "   tickets t"
            "   ON a.ticket_number = t.ticket_number"
            "   AND a.prefecture = t.prefecture"
            "   AND a.building_name = t.building_name "
            "WHERE"
            "   t.is_deleted = 0"
            "   AND a.is_deleted = 0"
            "   AND a.affiliation_name != ''"
            "   AND a.revision = t.revision "
            "ORDER BY"
            "   a.updated_at DESC"
            "   ,a.rowid DESC"
        )
        rows: list[Any] = self._fetch_rows(sql_text)

        history_list: list[str] = []
        seen_names: set[str] = set()
        for row in rows:
            affiliation_name: str = str(row["affiliation_name"])
            if affiliation_name not in seen_names:
                seen_names.add(affiliation_name)
                history_list.append(affiliation_name)
        return history_list

    def select_member_history(self) -> list[dict[str, str]]:
        """
        Summary:
            全有効チケットの最新有効リビジョンから所属別保守員履歴一覧を集約取得します。
        Description:
            tickets（is_deleted = 0）および ticket_onsite_affiliations（is_deleted = 0, affiliation_name != ''）と結合し、
            各有効チケットの最新リビジョン（m.revision = t.revision, a.revision = t.revision）に属する
            is_deleted = 0 かつ engineer_name != '' のレコードを新しい順（m.updated_at DESC, m.rowid DESC）で取得します。
            同一 (affiliation_name, engineer_name) は最新1件のみを採用し、新しい順を維持して返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - 保守員履歴辞書リスト（affiliation_name, engineer_name, furigana）。
        """
        # 所属×保守員のペアを最新更新順（チケット最新リビジョン基準）で取得し、最新の組み合わせのみ採用する
        sql_text: str = (
            "SELECT"
            "   a.affiliation_name"
            "   ,m.engineer_name"
            "   ,m.furigana "
            "FROM"
            "   ticket_onsite_affiliation_members m "
            "INNER JOIN"
            "   tickets t"
            "   ON m.ticket_number = t.ticket_number"
            "   AND m.prefecture = t.prefecture"
            "   AND m.building_name = t.building_name "
            "INNER JOIN"
            "   ticket_onsite_affiliations a"
            "   ON m.ticket_number = a.ticket_number"
            "   AND m.prefecture = a.prefecture"
            "   AND m.building_name = a.building_name"
            "   AND m.revision = a.revision"
            "   AND m.affiliation_item_number = a.item_number "
            "WHERE"
            "   t.is_deleted = 0"
            "   AND a.is_deleted = 0"
            "   AND a.affiliation_name != ''"
            "   AND m.is_deleted = 0"
            "   AND m.engineer_name != ''"
            "   AND m.revision = t.revision"
            "   AND a.revision = t.revision "
            "ORDER BY"
            "   m.updated_at DESC"
            "   ,m.rowid DESC"
        )
        rows: list[Any] = self._fetch_rows(sql_text)

        history_list: list[dict[str, str]] = []
        seen_pairs: set[tuple[str, str]] = set()
        for row in rows:
            affiliation_name: str = str(row["affiliation_name"])
            engineer_name: str = str(row["engineer_name"])
            pair: tuple[str, str] = (affiliation_name, engineer_name)
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                history_list.append(
                    {
                        "affiliation_name": affiliation_name,
                        "engineer_name": engineer_name,
                        "furigana": str(row["furigana"]),
                    }
                )
        return history_list
    #endregion

    #region Private Methods
    def _fetch_rows(self, sql_text: str, params: tuple[Any, ...] = ()) -> list[Any]:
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

    def _select_distinct_ticket_column(
        self,
        column_name: str,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        priority: str,
    ) -> list[str]:
        """
        Summary:
            条件に一致するチケット指定カラムの重複排除（DISTINCT）一覧を取得します。
        Description:
            ticket_number, prefecture, building_name, priority の各条件（空文字時は全件対象）で tickets テーブルを検索し、
            指定カラムの重複を除いた非空値を昇順で取得してリストで返却します。
        Args:
            column_name: str - 取得対象カラム名。
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
            priority: str - 優先度（未指定時は空文字）。
        Returns:
            list[str] - 重複を除いた対象カラム値の文字列リスト。
        """
        # 空文字条件は全件一致として扱い、4キーの任意組み合わせ絞り込みを単一SQLで実行する
        sql_text: str = (
            f"SELECT DISTINCT {column_name} "
            "FROM"
            "   tickets "
            "WHERE"
            "   (? = '' OR ticket_number = ?)"
            "   AND (? = '' OR prefecture = ?)"
            "   AND (? = '' OR building_name = ?)"
            "   AND (? = '' OR priority = ?)"
            f"   AND {column_name} != ''"
            "   AND is_deleted = 0 "
            f"ORDER BY {column_name} ASC"
        )
        rows: list[Any] = self._fetch_rows(
            sql_text,
            (
                ticket_number,
                ticket_number,
                prefecture,
                prefecture,
                building_name,
                building_name,
                priority,
                priority,
            ),
        )
        return [str(row[column_name]) for row in rows]

    def _map_row_to_r_spare_master_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster:
        """
        Summary:
            DB取得行データをR指定予備品マスタEntityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateRSpareMaster の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
        Returns:
            fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster - マッピングされたR指定予備品マスタエンティティ。
        """
        return fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster(
            rm_number=str(row["rm_number"]),
            model_name=str(row["model_name"]),
            item_name=str(row["item_name"]),
            description=str(row["description"]),
            sort_order=int(row["sort_order"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def _map_row_to_task_template_entity(
        self,
        row: Any,
    ) -> fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate:
        """
        Summary:
            DB取得行データをタスクテンプレートEntityへマッピングします。
        Description:
            sqlite3.Row オブジェクトの各列を FwsEntityChatTemplateTaskTemplate の属性に設定して返却します。
        Args:
            row: Any - sqlite3.Row またはマッピング互換オブジェクト。
        Returns:
            fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate - マッピングされたエンティティ。
        """
        return fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate(
            task_template_id=str(row["task_template_id"]),
            category_name=str(row["category_name"]),
            task_name=str(row["task_name"]),
            sort_order=int(row["sort_order"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )
    #endregion
#endregion
