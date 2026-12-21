"""
Summary:
    チャットテンプレートアプリのチケットテーブルDAOモジュール。
Description:
    tickets テーブルに対するUPSERT、主キー1件取得、および候補絞り込み検索などの純粋なDBアクセスを提供します。
    業務ロジックや文字列エスケープは含めません。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from pathlib import Path
import sqlite3

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
#endregion

#region classes
class FwsDatabaseAccessChatTemplateTicket:
    """
    Summary:
        tickets テーブルのCRUD操作を担当するDAOクラス。
    Description:
        自アプリ専用SQLite DBの tickets テーブルに対して、
        UPSERT保存およびチケット番号による1件検索を実行します。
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
            ticket_number が未登録の場合は新規INSERTし、既存の場合は
            created_at を保持したまま各項目および updated_at を更新します。
            RETURNING 句により DB に実際に保存された created_at を返却します。
        Args:
            ticket_record: fws_types_chat_template.FwsTicketRecord - 保存対象のチケットレコード辞書。
        Returns:
            str - DBに保存された created_at 文字列。
        Example:
            persisted_created_at = fws_database_access_chat_template_ticket_obj.upsert_ticket(ticket_record)
            # -> "2026-01-01 12:00:00"
        """
        sql_text: str = """
            INSERT INTO tickets (
                ticket_number,
                urgency,
                prefecture,
                building_name,
                description,
                created_at,
                updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(ticket_number) DO UPDATE SET
                urgency = excluded.urgency,
                prefecture = excluded.prefecture,
                building_name = excluded.building_name,
                description = excluded.description,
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
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            row: sqlite3.Row | None = fws_sqlite_obj.execute_fetch_one(sql_text, params)
        if row is None:
            raise RuntimeError("チケット保存結果の取得に失敗しました。")
        return str(row["created_at"])

    def select_ticket_by_number(
        self,
        ticket_number: str,
    ) -> fws_types_chat_template.FwsTicketRecord | None:
        """
        Summary:
            チケット番号をキーに tickets テーブルから1件取得します。
        Description:
            該当レコードが存在する場合は FwsTicketRecord 辞書へマッピングして返却し、
            存在しない場合は None を返却します。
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
            指定された基本情報条件で tickets テーブルを絞り込み、4項目の候補一覧を取得します。
        Description:
            非空の指定項目について完全一致で絞り込む単一SQLを発行し、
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
        # 空文字パラメータは絞り込み条件から除外し、非空項目のみ完全一致でAND結合する
        sql_text: str = """
            SELECT
                urgency,
                ticket_number,
                prefecture,
                building_name
            FROM tickets
            WHERE (? = '' OR ticket_number = ?)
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
    #endregion
#endregion
