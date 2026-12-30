"""
Summary:
    チャットテンプレートアプリのチケット業務ロジックモジュール。
Description:
    単一チケット・左ペイン全階層データの保存・読込・論理削除・候補検索、
    マスタ・過去履歴参照、および作業フォルダ・手順書・チェックシート・機種注意事項画像の
    ファイル連携処理を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from datetime import datetime
import os
from pathlib import Path

from fws_lib.general import fws_file
from fws_lib.general import fws_process
from fws_lib.general import fws_string

from fws_apps.tkinter.fws_chat_template.businesses.database_access import (
    fws_database_access_chat_template_common_reference,
)
from fws_apps.tkinter.fws_chat_template.businesses.database_access import (
    fws_database_access_chat_template_ticket,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region classes
class FwsBusinessChatTemplateTicket:
    """
    Summary:
        チケット・マスタ・履歴・フォルダ／ファイル連携を統括する業務ロジッククラス。
    Description:
        1行入力のトリムと必須検証、複数行Descriptionの非トリム保持および
        DB境界での可逆改行エスケープ／復元、全空ブロックのボトムアップ除外、
        ならびに外部フォルダ・ファイル操作を提供します。
    Example:
        fws_business_chat_template_ticket_obj = FwsBusinessChatTemplateTicket()
        # -> <FwsBusinessChatTemplateTicket object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            チケット業務ロジッククラスを初期化します。
        Description:
            内部で利用するチケットDAOおよび共通参照DAOを生成して保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_chat_template_ticket_obj = FwsBusinessChatTemplateTicket()
            # -> <FwsBusinessChatTemplateTicket object>
        """
        self._fws_database_access_chat_template_ticket_obj: (
            fws_database_access_chat_template_ticket.FwsDatabaseAccessChatTemplateTicket
        ) = fws_database_access_chat_template_ticket.FwsDatabaseAccessChatTemplateTicket()
        """fws_database_access_chat_template_ticket.FwsDatabaseAccessChatTemplateTicket - チケットテーブルDAO"""
        self._fws_database_access_chat_template_common_reference_obj: (
            fws_database_access_chat_template_common_reference.FwsDatabaseAccessChatTemplateCommonReference
        ) = fws_database_access_chat_template_common_reference.FwsDatabaseAccessChatTemplateCommonReference()
        """fws_database_access_chat_template_common_reference.FwsDatabaseAccessChatTemplateCommonReference - 共通参照DAO"""
    #endregion

    #region Public Methods
    def save_ticket(
        self,
        form_data: fws_types_chat_template.FwsTicketFormData,
    ) -> fws_types_chat_template.FwsTicketRecord:
        """
        Summary:
            チケット入力データを検証し、データベースへ保存（UPSERT）します。
        Description:
            1行項目のみトリムし、チケット番号が空の場合は ValueError を送出します。
            複数行 description は非トリムのまま DB 格納用レコードのみ escape_newlines で変換し、
            返却レコードには実改行のままの description を格納して返します。
        Args:
            form_data: fws_types_chat_template.FwsTicketFormData - 画面から取得した5項目の入力データ。
        Returns:
            fws_types_chat_template.FwsTicketRecord - 保存後のチケットレコード（description は実改行）。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            saved_record = fws_business_chat_template_ticket_obj.save_ticket(form_data)
            # -> <FwsTicketRecord dict>
        """
        ticket_number: str = form_data["ticket_number"].strip()
        urgency: str = form_data["urgency"].strip()
        prefecture: str = form_data["prefecture"].strip()
        building_name: str = form_data["building_name"].strip()
        raw_description: str = form_data["description"]

        if not ticket_number:
            raise ValueError("チケット番号を入力してください。")

        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        db_record: fws_types_chat_template.FwsTicketRecord = {
            "ticket_number": ticket_number,
            "urgency": urgency,
            "prefecture": prefecture,
            "building_name": building_name,
            "description": fws_string.escape_newlines(raw_description),
            "created_at": now_str,
            "updated_at": now_str,
        }
        persisted_created_at: str = self._fws_database_access_chat_template_ticket_obj.upsert_ticket(
            db_record,
        )

        return {
            "ticket_number": ticket_number,
            "urgency": urgency,
            "prefecture": prefecture,
            "building_name": building_name,
            "description": raw_description,
            "created_at": persisted_created_at,
            "updated_at": now_str,
        }

    def load_ticket(
        self,
        ticket_number: str,
    ) -> fws_types_chat_template.FwsTicketRecord | None:
        """
        Summary:
            指定されたチケット番号のレコードをデータベースから読み込みます。
        Description:
            チケット番号をトリムし、空の場合は ValueError を送出します。
            該当データが存在する場合は description を unescape_newlines で実改行へ復元して返却します。
        Args:
            ticket_number: str - 読込対象のチケット番号。
        Returns:
            fws_types_chat_template.FwsTicketRecord | None - 復元済みチケットレコード。未登録時は None。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            loaded_record = fws_business_chat_template_ticket_obj.load_ticket("TKT-20260101-00001")
            # -> <FwsTicketRecord dict or None>
        """
        normalized_ticket_number: str = ticket_number.strip()
        if not normalized_ticket_number:
            raise ValueError("読み込むチケット番号を入力してください。")

        record: fws_types_chat_template.FwsTicketRecord | None = (
            self._fws_database_access_chat_template_ticket_obj.select_ticket_by_number(
                normalized_ticket_number,
            )
        )
        if record is None:
            return None

        return {
            "ticket_number": record["ticket_number"],
            "urgency": record["urgency"],
            "prefecture": record["prefecture"],
            "building_name": record["building_name"],
            "description": fws_string.unescape_newlines(record["description"]),
            "created_at": record["created_at"],
            "updated_at": record["updated_at"],
        }

    def save_ticket_full(
        self,
        ticket_data: fws_types_chat_template.FwsTicketFullData,
    ) -> fws_types_chat_template.FwsTicketFullData:
        """
        Summary:
            チケット親および左ペイン子8テーブルの全データを正規化・検証して保存します。
        Description:
            1行項目をトリムし、description は非トリムのまま DB 境界でのみ escape_newlines を適用します。
            全項目が空のブロックはボトムアップ順で除外し、0始まりで再採番されるよう整理して保存します。
        Args:
            ticket_data: fws_types_chat_template.FwsTicketFullData - 保存対象のチケット完全データ。
        Returns:
            fws_types_chat_template.FwsTicketFullData - 正規化・保存後のチケット完全データ（description は実改行）。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            saved_full = fws_business_chat_template_ticket_obj.save_ticket_full(ticket_data)
            # -> <FwsTicketFullData dict>
        """
        ticket_number: str = ticket_data["ticket_number"].strip()
        if not ticket_number:
            raise ValueError("チケット番号を入力してください。")

        urgency: str = ticket_data["urgency"].strip()
        prefecture: str = ticket_data["prefecture"].strip()
        building_name: str = ticket_data["building_name"].strip()
        raw_description: str = ticket_data["description"]
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")

        cleaned_devices: list[fws_types_chat_template.FwsTicketDeviceData] = self._clean_devices(
            ticket_data["devices"],
        )
        cleaned_onsite_spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData] = (
            self._clean_onsite_spares(ticket_data["onsite_spares"])
        )
        cleaned_onsite_engineer: fws_types_chat_template.FwsTicketOnsiteEngineerData = (
            self._clean_onsite_engineer(ticket_data["onsite_engineer"])
        )

        db_payload: fws_types_chat_template.FwsTicketFullData = {
            "ticket_number": ticket_number,
            "urgency": urgency,
            "prefecture": prefecture,
            "building_name": building_name,
            "description": fws_string.escape_newlines(raw_description),
            "created_at": now_str,
            "updated_at": now_str,
            "devices": cleaned_devices,
            "onsite_spares": cleaned_onsite_spares,
            "onsite_engineer": cleaned_onsite_engineer,
        }
        persisted_created_at: str = self._fws_database_access_chat_template_ticket_obj.save_ticket_full(
            db_payload,
        )

        return {
            "ticket_number": ticket_number,
            "urgency": urgency,
            "prefecture": prefecture,
            "building_name": building_name,
            "description": raw_description,
            "created_at": persisted_created_at,
            "updated_at": now_str,
            "devices": cleaned_devices,
            "onsite_spares": cleaned_onsite_spares,
            "onsite_engineer": cleaned_onsite_engineer,
        }

    def load_ticket_full(
        self,
        ticket_number: str,
    ) -> fws_types_chat_template.FwsTicketFullData | None:
        """
        Summary:
            チケット親および左ペイン子8テーブルの全データを読み込みます。
        Description:
            チケット番号をトリムし、空の場合は ValueError を送出します。
            該当データが存在する場合は description を unescape_newlines で実改行へ復元して返却します。
        Args:
            ticket_number: str - 読込対象のチケット番号。
        Returns:
            fws_types_chat_template.FwsTicketFullData | None - 復元済みチケット完全データ。未存在時は None。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            loaded_full = fws_business_chat_template_ticket_obj.load_ticket_full("TKT-20260101-00001")
            # -> <FwsTicketFullData dict or None>
        """
        normalized_ticket_number: str = ticket_number.strip()
        if not normalized_ticket_number:
            raise ValueError("読み込むチケット番号を入力してください。")

        full_data: fws_types_chat_template.FwsTicketFullData | None = (
            self._fws_database_access_chat_template_ticket_obj.select_ticket_full_by_number(
                normalized_ticket_number,
            )
        )
        if full_data is None:
            return None

        full_data["description"] = fws_string.unescape_newlines(full_data["description"])
        return full_data

    def delete_ticket(self, ticket_number: str) -> None:
        """
        Summary:
            指定チケットの全テーブルデータを論理削除します。
        Description:
            チケット番号をトリムし、空の場合は ValueError を送出します。
            DAO経由で全12テーブル（親・左ペイン子8・時系列3）を is_deleted = 1 に更新します。
        Args:
            ticket_number: str - 削除対象のチケット番号。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_ticket_obj.delete_ticket("TKT-20260101-00001")
            # -> None
        """
        normalized_ticket_number: str = ticket_number.strip()
        if not normalized_ticket_number:
            raise ValueError("削除するチケット番号を入力してください。")

        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_chat_template_ticket_obj.logical_delete_ticket(
            normalized_ticket_number,
            now_str,
        )

    def get_ticket_candidates(
        self,
        ticket_number: str = "",
        urgency: str = "",
        prefecture: str = "",
        building_name: str = "",
    ) -> fws_types_chat_template.FwsTicketCandidates:
        """
        Summary:
            基本情報4項目の指定値でチケット候補一覧を取得します。
        Description:
            各引数の前後空白をトリムしてDAOの select_ticket_candidates へ委譲します。
        Args:
            ticket_number: str - 絞り込み対象のチケット番号。既定値は空文字。
            urgency: str - 絞り込み対象の緊急度。既定値は空文字。
            prefecture: str - 絞り込み対象の県域。既定値は空文字。
            building_name: str - 絞り込み対象のビル名。既定値は空文字。
        Returns:
            fws_types_chat_template.FwsTicketCandidates - 4項目の候補一覧辞書。
        Example:
            candidates = fws_business_chat_template_ticket_obj.get_ticket_candidates(urgency="high1")
            # -> <FwsTicketCandidates dict>
        """
        return self._fws_database_access_chat_template_ticket_obj.select_ticket_candidates(
            ticket_number=ticket_number.strip(),
            urgency=urgency.strip(),
            prefecture=prefecture.strip(),
            building_name=building_name.strip(),
        )

    def get_device_model_names(self) -> list[str]:
        """
        Summary:
            機器機種名一覧を取得します。
        Description:
            共通参照DAO経由で fws_master_r.master_device_models の一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 機種名の文字列リスト。
        Example:
            models = fws_business_chat_template_ticket_obj.get_device_model_names()
            # -> ['RTX1210', 'RTX1220', ...]
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_model_names()

    def get_part_names(self) -> list[str]:
        """
        Summary:
            交換パーツ名一覧を取得します。
        Description:
            共通参照DAO経由で fws_master_r.master_parts の一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名の文字列リスト。
        Example:
            parts = fws_business_chat_template_ticket_obj.get_part_names()
            # -> ['本体（シャーシ）', ...]
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_part_names()

    def get_r_spare_masters(self) -> list[fws_types_chat_template.FwsRSpareMasterRecord]:
        """
        Summary:
            R指定予備品マスタ一覧を取得します。
        Description:
            共通参照DAO経由で fws_master_r.master_r_spares の全件を返却します。
        Args:
            なし
        Returns:
            list[fws_types_chat_template.FwsRSpareMasterRecord] - R指定予備品マスタリスト。
        Example:
            spares = fws_business_chat_template_ticket_obj.get_r_spare_masters()
            # -> [{'rm_number': 'RM-0001', ...}, ...]
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_all_r_spares()

    def get_work_categories(self) -> list[str]:
        """
        Summary:
            全作業分類名一覧を取得します。
        Description:
            共通参照DAO経由で fws_master_r.master_task_templates の分類名一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 作業分類名の文字列リスト。
        Example:
            categories = fws_business_chat_template_ticket_obj.get_work_categories()
            # -> ['手配', '現地対応']
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_all_categories()

    def get_task_templates_by_category(
        self,
        category_name: str,
    ) -> list[fws_types_chat_template.FwsTaskTemplateRecord]:
        """
        Summary:
            指定分類のタスクテンプレート一覧を取得します。
        Description:
            共通参照DAO経由で指定分類（"ALL" または空文字で全件）のテンプレートを返却します。
        Args:
            category_name: str - 作業分類名。
        Returns:
            list[fws_types_chat_template.FwsTaskTemplateRecord] - タスクテンプレートリスト。
        Example:
            templates = fws_business_chat_template_ticket_obj.get_task_templates_by_category("手配")
            # -> [{'task_template_id': 'T0006', ...}, ...]
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_task_templates_by_category(
            category_name,
        )

    def get_engineer_history_candidates(self) -> fws_types_chat_template.FwsEngineerHistoryCandidates:
        """
        Summary:
            過去チケット履歴から集約した保守員入力候補一覧を取得します。
        Description:
            共通参照DAO経由で有効チケットの所属名・氏名・フリガナ・電話番号候補を返却します。
        Args:
            なし
        Returns:
            fws_types_chat_template.FwsEngineerHistoryCandidates - 保守員履歴候補辞書。
        Example:
            history = fws_business_chat_template_ticket_obj.get_engineer_history_candidates()
            # -> {'affiliation_names': [...], 'engineer_names': [...], 'furiganas': [...], 'phone_numbers': [...]}
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_engineer_history_candidates()

    def search_work_folders(self, ticket_number: str, prefecture: str = "") -> list[str]:
        """
        Summary:
            チケット番号および県域に紐づく作業フォルダを検索して返却します。
        Description:
            接尾辞（都/道/府/県）を除いた県域キーワードとチケット番号の2階層セグメントで
            WORK_FOLDER_ROOT_PATH 配下を探索し、最初に一致した1件のパス文字列リストを返却します。
        Args:
            ticket_number: str - 検索対象のチケット番号。
            prefecture: str - 絞り込み対象の県域（未指定時は空文字）。
        Returns:
            list[str] - 一致した作業フォルダパス文字列（最大1件）のリスト。
        Example:
            dirs = fws_business_chat_template_ticket_obj.search_work_folders("TKT-001", "東京都")
            # -> ['C:\\...\\東京\\TKT-001']
        """
        trimmed_ticket: str = ticket_number.strip()
        normalized_prefecture: str = self._normalize_prefecture_keyword(prefecture)
        if not trimmed_ticket or not normalized_prefecture:
            return []

        matched_dir: Path | None = fws_file.find_first_dir_by_path_segments(
            fws_const_chat_template.WORK_FOLDER_ROOT_PATH,
            [normalized_prefecture, trimmed_ticket],
        )
        return [str(matched_dir)] if matched_dir is not None else []

    def open_folder_in_explorer(self, folder_path: str) -> None:
        """
        Summary:
            指定されたフォルダをWindowsエクスプローラーで開きます。
        Description:
            対象フォルダの存在を検証し、存在しない場合は FileNotFoundError を送出します。
        Args:
            folder_path: str - 開く対象のフォルダパス。
        Returns:
            None - 戻り値なし。
        Raises:
            FileNotFoundError: 対象フォルダが存在しない場合。
        Example:
            fws_business_chat_template_ticket_obj.open_folder_in_explorer("C:\\work\\TKT-001")
            # -> None
        """
        if not fws_file.is_dir(folder_path):
            raise FileNotFoundError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_TARGET_NOT_EXISTS,
                    ["フォルダ", folder_path],
                )
            )
        fws_process.open_in_explorer(folder_path)

    def get_device_docs(self, model_name: str) -> list[str]:
        """
        Summary:
            指定機種名に紐づく手順書フォルダパスのリストを取得します。
        Description:
            マスタ最長一致で正式機種名を逆引きし、MANUAL_FOLDER_ROOT_PATH 配下から
            最初に一致した手順書フォルダをリストで返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            list[str] - 手順書フォルダパスのリスト（最大1件）。
        Example:
            docs = fws_business_chat_template_ticket_obj.get_device_docs("RTX1220")
            # -> ['C:\\...\\manuals\\RTX1220']
        """
        trimmed_model: str = model_name.strip()
        if not trimmed_model:
            return []

        canonical_model: str = (
            self._fws_database_access_chat_template_common_reference_obj.select_canonical_model_name(
                trimmed_model,
            )
        )
        if not canonical_model:
            return []

        matched_dir: Path | None = fws_file.find_first_dir_by_path_segments(
            fws_const_chat_template.MANUAL_FOLDER_ROOT_PATH,
            [canonical_model],
        )
        return [str(matched_dir)] if matched_dir is not None else []

    def resolve_checksheet_folder_path(self, model_name: str) -> str:
        """
        Summary:
            指定機種名からチェックシートフォルダパスを解決します。
        Description:
            マスタ最長一致で正式機種名を逆引きできた場合のみ、定数モジュールの
            resolve_checksheet_folder_path() を用いてパスを返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            str - 解決されたチェックシートフォルダパス文字列（未一致時は空文字）。
        Example:
            path_str = fws_business_chat_template_ticket_obj.resolve_checksheet_folder_path("RTX1220")
            # -> '<CHECKSHEET_FOLDER_ROOT_PATH>\\RTX1220_チェックシート'
        """
        trimmed_model: str = model_name.strip()
        if not trimmed_model:
            return ""

        canonical_model: str = (
            self._fws_database_access_chat_template_common_reference_obj.select_canonical_model_name(
                trimmed_model,
            )
        )
        if not canonical_model:
            return ""

        return fws_const_chat_template.resolve_checksheet_folder_path(canonical_model)

    def open_checksheet_file(self, source_file_path: str) -> str:
        """
        Summary:
            チェックシートファイルを一時フォルダへタイムスタンプ付きコピーしてOS関連付け起動します。
        Description:
            元ファイルの存在を検証し、DIR_APP_TMP 配下へ "<stem>_YYYYMMDD_HHMMSS_mmm<suffix>" 形式で
            コピーした上で fws_process.open_by_os() により起動します。
        Args:
            source_file_path: str - コピー元チェックシートファイルのパス。
        Returns:
            str - コピー先ファイルパスの文字列。
        Raises:
            FileNotFoundError: コピー元ファイルが存在しない場合。
        Example:
            copied_path = fws_business_chat_template_ticket_obj.open_checksheet_file("C:\\cs\\a.xlsx")
            # -> '<DIR_APP_TMP>\\a_20260101_120000_123.xlsx'
        """
        source_path: Path = Path(source_file_path)
        if not fws_file.is_file(source_path):
            raise FileNotFoundError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_TARGET_NOT_EXISTS,
                    ["チェックシートファイル", str(source_path)],
                )
            )

        tmp_dir: Path = fws_const_chat_template.FWS_APP_PATHS.dir_app_tmp
        fws_file.create_dir(tmp_dir)

        now: datetime = datetime.now()
        timestamp: str = f"{now.strftime('%Y%m%d_%H%M%S')}_{now.microsecond // 1000:03d}"
        dest_path: Path = tmp_dir / f"{source_path.stem}_{timestamp}{source_path.suffix}"

        fws_file.copy_file(source_path, dest_path)
        fws_process.open_by_os(dest_path)
        return str(dest_path)

    def get_device_note_images(self, model_name: str) -> list[fws_types_chat_template.FwsDeviceNoteImage]:
        """
        Summary:
            指定機種名に対応する機種注意事項画像一覧を取得します。
        Description:
            正式機種名を逆引きして DEVICE_NOTES_FOLDER_ROOT_PATH 配下を探索し、
            フォルダ直下の対応拡張子画像（Office一時ファイル ~$ 除外）をファイル名昇順で返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            list[fws_types_chat_template.FwsDeviceNoteImage] - 注意事項画像辞書のリスト。
        Example:
            images = fws_business_chat_template_ticket_obj.get_device_note_images("RTX1220")
            # -> [{'name': 'note_01', 'path': 'C:\\...\\note_01.png'}]
        """
        trimmed_model: str = model_name.strip()
        if not trimmed_model:
            return []

        canonical_model: str = (
            self._fws_database_access_chat_template_common_reference_obj.select_canonical_model_name(
                trimmed_model,
            )
        )
        if not canonical_model:
            return []

        matched_dir: Path | None = fws_file.find_first_dir_by_path_segments(
            fws_const_chat_template.DEVICE_NOTES_FOLDER_ROOT_PATH,
            [canonical_model],
        )
        if matched_dir is None:
            return []

        image_paths: list[Path] = []
        try:
            with os.scandir(matched_dir) as entries:
                for entry in entries:
                    if (
                        entry.is_file(follow_symlinks=False)
                        and not entry.name.startswith("~$")
                        and Path(entry.name).suffix.lower()
                        in fws_const_chat_template.DEVICE_NOTE_IMAGE_EXTENSIONS
                    ):
                        image_paths.append(Path(entry.path))
        except OSError:
            return []

        image_paths.sort(key=self._get_path_sort_key)
        return [{"name": path_obj.stem, "path": str(path_obj)} for path_obj in image_paths]
    #endregion

    #region Private Methods
    def _normalize_prefecture_keyword(self, prefecture: str) -> str:
        """
        Summary:
            都道府県文字列を検索用の接尾辞除去キーワードへ正規化します。
        Description:
            前後空白除去後に2文字以上かつ末尾が「都」「道」「府」「県」の場合、末尾1文字を除きます。
        Args:
            prefecture: str - 正規化対象の都道府県文字列。
        Returns:
            str - 正規化済みの県域検索キーワード。
        """
        trimmed: str = prefecture.strip()
        if len(trimmed) > 1 and trimmed[-1] in ("都", "道", "府", "県"):
            return trimmed[:-1]
        return trimmed

    def _clean_devices(
        self,
        devices: list[fws_types_chat_template.FwsTicketDeviceData],
    ) -> list[fws_types_chat_template.FwsTicketDeviceData]:
        """
        Summary:
            機器・交換予定パーツ・指定予備品の3階層から全空ブロックをボトムアップ除外します。
        Description:
            各文字列項目をトリムし、指定予備品→交換予定パーツ→機器の順で全空要素を除外します。
        Args:
            devices: list[fws_types_chat_template.FwsTicketDeviceData] - 入力機器リスト。
        Returns:
            list[fws_types_chat_template.FwsTicketDeviceData] - 整理済み機器リスト。
        """
        cleaned_devices: list[fws_types_chat_template.FwsTicketDeviceData] = []
        for device in devices:
            rack_name: str = device["rack_name"].strip()
            hostname: str = device["hostname"].strip()
            model_name: str = device["model_name"].strip()
            device_serial: str = device["serial_number"].strip()

            cleaned_parts: list[fws_types_chat_template.FwsTicketPlannedPartData] = []
            for part in device["planned_parts"]:
                part_name: str = part["part_name"].strip()
                part_serial: str = part["serial_number"].strip()
                manual_file_name: str = part["manual_file_name"].strip()

                cleaned_spares: list[fws_types_chat_template.FwsTicketRSpareData] = []
                for spare in part["r_spares"]:
                    rm_number: str = spare["rm_number"].strip()
                    spare_model: str = spare["model_name"].strip()
                    spare_item: str = spare["item_name"].strip()
                    if rm_number or spare_model or spare_item:
                        cleaned_spares.append(
                            {
                                "rm_number": rm_number,
                                "model_name": spare_model,
                                "item_name": spare_item,
                            }
                        )

                if part_name or part_serial or manual_file_name or cleaned_spares:
                    cleaned_parts.append(
                        {
                            "part_name": part_name,
                            "serial_number": part_serial,
                            "manual_file_name": manual_file_name,
                            "r_spares": cleaned_spares,
                        }
                    )

            if rack_name or hostname or model_name or device_serial or cleaned_parts:
                cleaned_devices.append(
                    {
                        "rack_name": rack_name,
                        "hostname": hostname,
                        "model_name": model_name,
                        "serial_number": device_serial,
                        "planned_parts": cleaned_parts,
                    }
                )
        return cleaned_devices

    def _clean_onsite_spares(
        self,
        onsite_spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData],
    ) -> list[fws_types_chat_template.FwsTicketOnsiteSpareData]:
        """
        Summary:
            オンサイト報告予備品リストから全空要素を除外します。
        Description:
            各文字列項目をトリムし、いずれかが非空の要素のみを返却します。
        Args:
            onsite_spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData] - 入力予備品リスト。
        Returns:
            list[fws_types_chat_template.FwsTicketOnsiteSpareData] - 整理済み予備品リスト。
        """
        cleaned_spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData] = []
        for spare in onsite_spares:
            rm_number: str = spare["rm_number"].strip()
            model_name: str = spare["model_name"].strip()
            serial_number: str = spare["serial_number"].strip()
            if rm_number or model_name or serial_number:
                cleaned_spares.append(
                    {
                        "rm_number": rm_number,
                        "model_name": model_name,
                        "serial_number": serial_number,
                    }
                )
        return cleaned_spares

    def _clean_onsite_engineer(
        self,
        onsite_engineer: fws_types_chat_template.FwsTicketOnsiteEngineerData,
    ) -> fws_types_chat_template.FwsTicketOnsiteEngineerData:
        """
        Summary:
            オンサイト報告保守員情報から全空要素をボトムアップ除外します。
        Description:
            各文字列項目をトリムし、電話番号・保守員・所属の順で空要素を除外します。
        Args:
            onsite_engineer: fws_types_chat_template.FwsTicketOnsiteEngineerData - 入力保守員情報。
        Returns:
            fws_types_chat_template.FwsTicketOnsiteEngineerData - 整理済み保守員情報。
        """
        scheduled_arrival_at: str = onsite_engineer["scheduled_arrival_at"].strip()
        pre_departure_at: str = onsite_engineer["pre_departure_at"].strip()
        phone_numbers: list[str] = [
            phone.strip() for phone in onsite_engineer["phone_numbers"] if phone.strip()
        ]

        affiliations: list[fws_types_chat_template.FwsTicketAffiliationData] = []
        for affiliation in onsite_engineer["affiliations"]:
            affiliation_name: str = affiliation["affiliation_name"].strip()
            members: list[fws_types_chat_template.FwsTicketEngineerMemberData] = []
            for member in affiliation["members"]:
                engineer_name: str = member["engineer_name"].strip()
                furigana: str = member["furigana"].strip()
                if engineer_name or furigana:
                    members.append(
                        {
                            "engineer_name": engineer_name,
                            "furigana": furigana,
                        }
                    )
            if affiliation_name or members:
                affiliations.append(
                    {
                        "affiliation_name": affiliation_name,
                        "members": members,
                    }
                )

        return {
            "scheduled_arrival_at": scheduled_arrival_at,
            "pre_departure_at": pre_departure_at,
            "phone_numbers": phone_numbers,
            "affiliations": affiliations,
        }

    def _get_path_sort_key(self, path: Path) -> str:
        """
        Summary:
            ファイルパスの大文字小文字を無視したファイル名ソートキーを返却します。
        Description:
            path.name を小文字化した文字列を名前昇順ソートのキーとして返却します。
        Args:
            path: Path - ソート対象のファイルパス。
        Returns:
            str - 小文字化済みファイル名。
        """
        return path.name.lower()
    #endregion
#endregion
