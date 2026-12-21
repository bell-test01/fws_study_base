"""
Summary:
    FWS マスタ管理ツール業務ロジックモジュール。
Description:
    共通マスタDB（master_tools / master_messages / master_code_value）の取得・登録・更新・廃止・物理削除、
    入力バリデーション、改行エスケープ／復元境界変換、および共通マスタキャッシュ再読込を提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    2.0.0.0
"""
#region imports
from collections import Counter
import csv
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
import re

from fws_lib.general import fws_common_master
from fws_lib.general import fws_csv
from fws_lib.general import fws_exception
from fws_lib.general import fws_string

from fws_apps.tkinter.fws_master_manager.businesses.database_access import (
    fws_database_access_master_manager_common,
)
from fws_apps.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_code_value,
)
from fws_apps.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_message,
)
from fws_apps.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_tool,
)
from fws_apps.tkinter.fws_master_manager.constant import fws_const_master_manager
#endregion


#region classes
class FwsBusinessMasterManager:
    """
    Summary:
        共通マスタ管理の業務ルール・検証・改行変換境界を担うビジネスクラス。
    Description:
        DAO経由での永続化操作に加え、必須項目検証、ISO日付形式および前後期間検証、
        固定値型変換検証、廃止時の前日終了日更新、および改行文字の可逆エスケープ変換を行います。
    Example:
        fws_business_master_manager_obj = FwsBusinessMasterManager()
        # -> <FwsBusinessMasterManager object>
    """

    #region Constructor
    def __init__(
        self,
        db_path: Path = fws_const_master_manager.FWS_APP_PATHS.path_master_common_db,
    ) -> None:
        """
        Summary:
            対象DBパスとDAOインスタンスを初期化します。
        Args:
            db_path: Path - 共通マスタDBファイルパス。既定値は FWS_APP_PATHS.path_master_common_db。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_master_manager_obj = FwsBusinessMasterManager()
        """
        self._db_path: Path = db_path
        """Path - 共通マスタDBファイルパス"""
        self._fws_database_access_master_manager_common_obj: (
            fws_database_access_master_manager_common.FwsDatabaseAccessMasterManagerCommon
        ) = fws_database_access_master_manager_common.FwsDatabaseAccessMasterManagerCommon(
            db_path
        )
        """FwsDatabaseAccessMasterManagerCommon - 共通マスタDAOインスタンス"""
    #endregion

    #region Public Methods
    def get_tools(
        self,
        active_only: bool,
    ) -> list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool]:
        """
        Summary:
            ツールマスタの一覧を取得します。
        Args:
            active_only: bool - True の場合は当日有効世代のみ、False の場合は全履歴を取得。
        Returns:
            list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] - 改行復元済みのツールエンティティ一覧。
        Example:
            tools = fws_business_master_manager_obj.get_tools(active_only=True)
            # -> [FwsEntityMasterManagerTool(...), ...]
        """
        active_date: str = date.today().isoformat() if active_only else ""
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] = (
            self._fws_database_access_master_manager_common_obj.select_tools(
                active_date
            )
        )
        return [
            replace(
                fws_entity_master_manager_tool_obj,
                description=fws_string.unescape_newlines(
                    fws_entity_master_manager_tool_obj.description
                ),
            )
            for fws_entity_master_manager_tool_obj in entities
        ]

    def save_tool(
        self,
        fws_entity_master_manager_tool_obj: fws_entity_master_manager_tool.FwsEntityMasterManagerTool,
        is_new: bool,
    ) -> None:
        """
        Summary:
            ツールマスタの検証を行い、新規登録または更新を実行します。
        Args:
            fws_entity_master_manager_tool_obj: FwsEntityMasterManagerTool - 保存対象のツールエンティティ。
            is_new: bool - True の場合は新規登録、False の場合は既存更新。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 入力検証または主キー整合性チェックに失敗した場合。
        Example:
            fws_business_master_manager_obj.save_tool(
                fws_entity_master_manager_tool_obj, is_new=True
            )
            # -> None
        """
        self._validate_tool_fields(fws_entity_master_manager_tool_obj)

        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_tool(
                fws_entity_master_manager_tool_obj.tool_id,
                fws_entity_master_manager_tool_obj.start_date,
            )
        )
        self._validate_key_existence(
            exists,
            is_new,
            fws_const_master_manager.MSG_PARAM_TOOL,
        )

        # DB保存境界で Windows パス保護付きの改行エスケープを適用する
        escaped_fws_entity_master_manager_tool_obj: (
            fws_entity_master_manager_tool.FwsEntityMasterManagerTool
        ) = self._escape_tool_entity(fws_entity_master_manager_tool_obj)
        if is_new:
            self._fws_database_access_master_manager_common_obj.insert_tool(
                escaped_fws_entity_master_manager_tool_obj
            )
        else:
            self._fws_database_access_master_manager_common_obj.update_tool(
                escaped_fws_entity_master_manager_tool_obj
            )

    def retire_tool(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            指定ツールレコードの適用終了日を前日に更新して廃止します。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 対象レコードが存在しない場合。
        Example:
            fws_business_master_manager_obj.retire_tool("T0002", "2026-01-01")
            # -> None
        """
        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_tool(
                tool_id,
                start_date,
            )
        )
        self._require_existing(exists, fws_const_master_manager.MSG_PARAM_TOOL)
        self._fws_database_access_master_manager_common_obj.update_tool_end_date(
            tool_id,
            start_date,
            self._get_yesterday_iso(),
        )

    def delete_tool(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            指定ツールレコードを物理削除します。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 対象レコードが存在しない場合。
        Example:
            fws_business_master_manager_obj.delete_tool("T0002", "2026-01-01")
            # -> None
        """
        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_tool(
                tool_id,
                start_date,
            )
        )
        self._require_existing(exists, fws_const_master_manager.MSG_PARAM_TOOL)
        self._fws_database_access_master_manager_common_obj.delete_tool(
            tool_id,
            start_date,
        )

    def get_tool_choices(self) -> list[tuple[str, str]]:
        """
        Summary:
            ツール選択用の (tool_id, tool_name) ペア一覧を取得します。
        Args:
            なし
        Returns:
            list[tuple[str, str]] - ツールIDと最新世代ツール名のペア一覧。
        Example:
            fws_business_master_manager_obj.get_tool_choices()
            # -> [('T0000', '全アプリ共通'), ('T0001', 'FWS マスタ管理ツール')]
        """
        return (
            self._fws_database_access_master_manager_common_obj.select_distinct_tool_choices()
        )

    def get_next_tool_id(self) -> str:
        """
        Summary:
            既存のツールIDから次の連番ツールID（Txxxx形式）を採番して返却します。
        Args:
            なし
        Returns:
            str - 次回採番ツールID（例: "T0002"）。
        Example:
            fws_business_master_manager_obj.get_next_tool_id()
            # -> 'T0002'
        """
        tool_ids: list[str] = (
            self._fws_database_access_master_manager_common_obj.select_all_tool_ids()
        )
        max_number: int = -1
        for tool_id in tool_ids:
            if tool_id.startswith("T") and tool_id[1:].isdigit():
                number: int = int(tool_id[1:])
                if number > max_number:
                    max_number = number
        return f"T{max_number + 1:04d}"

    def get_messages(
        self,
        tool_id: str,
        active_only: bool,
    ) -> list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage]:
        """
        Summary:
            メッセージマスタの一覧を取得します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
            active_only: bool - True の場合は当日有効世代のみ、False の場合は全履歴を取得。
        Returns:
            list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage] - 改行復元済みのメッセージエンティティ一覧。
        Example:
            messages = fws_business_master_manager_obj.get_messages("T0000", active_only=True)
            # -> [FwsEntityMasterManagerMessage(...), ...]
        """
        active_date: str = date.today().isoformat() if active_only else ""
        entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = self._fws_database_access_master_manager_common_obj.select_messages(
            tool_id,
            active_date,
        )
        return [
            replace(
                fws_entity_master_manager_message_obj,
                message_text=fws_string.unescape_newlines(
                    fws_entity_master_manager_message_obj.message_text
                ),
                description=fws_string.unescape_newlines(
                    fws_entity_master_manager_message_obj.description
                ),
            )
            for fws_entity_master_manager_message_obj in entities
        ]

    def save_message(
        self,
        fws_entity_master_manager_message_obj: fws_entity_master_manager_message.FwsEntityMasterManagerMessage,
        is_new: bool,
    ) -> None:
        """
        Summary:
            メッセージマスタの検証を行い、新規登録または更新を実行します。
        Args:
            fws_entity_master_manager_message_obj: FwsEntityMasterManagerMessage - 保存対象のメッセージエンティティ。
            is_new: bool - True の場合は新規登録、False の場合は既存更新。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 入力検証または主キー整合性チェックに失敗した場合。
        Example:
            fws_business_master_manager_obj.save_message(
                fws_entity_master_manager_message_obj, is_new=True
            )
            # -> None
        """
        self._validate_message_fields(fws_entity_master_manager_message_obj)

        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_message(
                fws_entity_master_manager_message_obj.tool_id,
                fws_entity_master_manager_message_obj.message_id,
                fws_entity_master_manager_message_obj.start_date,
            )
        )
        self._validate_key_existence(
            exists,
            is_new,
            fws_const_master_manager.MSG_PARAM_MESSAGE,
        )

        # DB保存境界でメッセージ本文・説明の改行をエスケープする
        escaped_fws_entity_master_manager_message_obj: (
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ) = self._escape_message_entity(fws_entity_master_manager_message_obj)
        if is_new:
            self._fws_database_access_master_manager_common_obj.insert_message(
                escaped_fws_entity_master_manager_message_obj
            )
        else:
            self._fws_database_access_master_manager_common_obj.update_message(
                escaped_fws_entity_master_manager_message_obj
            )

    def retire_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定メッセージレコードの適用終了日を前日に更新して廃止します。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 対象レコードが存在しない場合。
        Example:
            fws_business_master_manager_obj.retire_message("T0000", "I001", "2026-01-01")
            # -> None
        """
        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_message(
                tool_id,
                message_id,
                start_date,
            )
        )
        self._require_existing(exists, fws_const_master_manager.MSG_PARAM_MESSAGE)
        self._fws_database_access_master_manager_common_obj.update_message_end_date(
            tool_id,
            message_id,
            start_date,
            self._get_yesterday_iso(),
        )

    def delete_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定メッセージレコードを物理削除します。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 対象レコードが存在しない場合。
        Example:
            fws_business_master_manager_obj.delete_message("T0000", "I999", "2026-01-01")
            # -> None
        """
        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_message(
                tool_id,
                message_id,
                start_date,
            )
        )
        self._require_existing(exists, fws_const_master_manager.MSG_PARAM_MESSAGE)
        self._fws_database_access_master_manager_common_obj.delete_message(
            tool_id,
            message_id,
            start_date,
        )

    def get_next_message_id(self, tool_id: str, prefix: str) -> str:
        """
        Summary:
            指定ツールID・プレフィックスの既存メッセージIDから次番IDを自動採番します。
        Description:
            「<prefix><数値>」形式の既存IDから最大番号を抽出し、
            最大番号＋1を既存最大桁数（最低3桁）でゼロ埋めして返却します。
            該当パターンが存在しない場合は「<prefix>001」を返却します。
        Args:
            tool_id: str - 対象ツールID。
            prefix: str - メッセージ種別プレフィックス（例: "I", "W"）。
        Returns:
            str - 次回採番メッセージID（例: "I103", "W001"）。
        Example:
            fws_business_master_manager_obj.get_next_message_id("T0001", "I")
            # -> 'I103'
        """
        norm_prefix: str = prefix.strip()
        message_ids: list[str] = (
            self._fws_database_access_master_manager_common_obj.select_message_ids_by_tool(
                tool_id.strip()
            )
        )
        pattern: re.Pattern[str] = re.compile(rf"{re.escape(norm_prefix)}(\d+)")
        max_number: int = 0
        max_digits: int = 0
        has_match: bool = False
        for message_id in message_ids:
            match: re.Match[str] | None = pattern.fullmatch(message_id)
            if match is None:
                continue
            digits_text: str = match.group(1)
            number: int = int(digits_text)
            if not has_match or number > max_number:
                max_number = number
            if len(digits_text) > max_digits:
                max_digits = len(digits_text)
            has_match = True
        if not has_match:
            return f"{norm_prefix}001"
        return f"{norm_prefix}{max_number + 1:0{max(3, max_digits)}d}"

    def get_code_values(
        self,
        tool_id: str,
        code_group_id: str,
        active_only: bool,
    ) -> list[fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue]:
        """
        Summary:
            固定値マスタの一覧を取得します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
            code_group_id: str - 絞り込み対象のコードグループID。空文字の場合は全グループ対象。
            active_only: bool - True の場合は当日有効世代のみ、False の場合は全履歴を取得。
        Returns:
            list[fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue] - 改行復元済みの固定値エンティティ一覧。
        Example:
            values = fws_business_master_manager_obj.get_code_values("T0000", "", active_only=True)
            # -> [FwsEntityMasterManagerCodeValue(...), ...]
        """
        active_date: str = date.today().isoformat() if active_only else ""
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = self._fws_database_access_master_manager_common_obj.select_code_values(
            tool_id,
            code_group_id,
            active_date,
        )
        result: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = []
        for fws_entity_master_manager_code_value_obj in entities:
            # value_text の改行復元は value_type が str のレコードのみを対象とし、数値/真偽値はそのまま保持する
            unescaped_value_text: str = (
                fws_string.unescape_newlines(
                    fws_entity_master_manager_code_value_obj.value_text
                )
                if fws_entity_master_manager_code_value_obj.value_type
                == fws_common_master.FwsMasterValueTypeEnum.STR
                else fws_entity_master_manager_code_value_obj.value_text
            )
            result.append(
                replace(
                    fws_entity_master_manager_code_value_obj,
                    value_text=unescaped_value_text,
                    value_display_text=fws_string.unescape_newlines(
                        fws_entity_master_manager_code_value_obj.value_display_text
                    ),
                    description=fws_string.unescape_newlines(
                        fws_entity_master_manager_code_value_obj.description
                    ),
                )
            )
        return result

    def save_code_value(
        self,
        fws_entity_master_manager_code_value_obj: fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue,
        is_new: bool,
    ) -> None:
        """
        Summary:
            固定値マスタの検証を行い、新規登録または更新を実行します。
        Args:
            fws_entity_master_manager_code_value_obj: FwsEntityMasterManagerCodeValue - 保存対象の固定値エンティティ。
            is_new: bool - True の場合は新規登録、False の場合は既存更新。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 入力検証・型変換検証・主キー整合性チェックに失敗した場合。
        Example:
            fws_business_master_manager_obj.save_code_value(
                fws_entity_master_manager_code_value_obj, is_new=True
            )
            # -> None
        """
        self._validate_code_value_fields(fws_entity_master_manager_code_value_obj)

        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_code_value(
                fws_entity_master_manager_code_value_obj.tool_id,
                fws_entity_master_manager_code_value_obj.code_group_id,
                fws_entity_master_manager_code_value_obj.code_id,
                fws_entity_master_manager_code_value_obj.start_date,
            )
        )
        self._validate_key_existence(
            exists,
            is_new,
            fws_const_master_manager.MSG_PARAM_CODE_VALUE,
        )

        # value_text の改行エスケープは value_type == "str" の場合のみ適用する
        escaped_fws_entity_master_manager_code_value_obj: (
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ) = self._escape_code_value_entity(fws_entity_master_manager_code_value_obj)
        if is_new:
            self._fws_database_access_master_manager_common_obj.insert_code_value(
                escaped_fws_entity_master_manager_code_value_obj
            )
        else:
            self._fws_database_access_master_manager_common_obj.update_code_value(
                escaped_fws_entity_master_manager_code_value_obj
            )

    def retire_code_value(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定固定値レコードの適用終了日を前日に更新して廃止します。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 対象レコードが存在しない場合。
        Example:
            fws_business_master_manager_obj.retire_code_value(
                "T0000", "APP_FONT", "FONT_SIZE", "2026-01-01"
            )
            # -> None
        """
        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_code_value(
                tool_id,
                code_group_id,
                code_id,
                start_date,
            )
        )
        self._require_existing(exists, fws_const_master_manager.MSG_PARAM_CODE_VALUE)
        self._fws_database_access_master_manager_common_obj.update_code_value_end_date(
            tool_id,
            code_group_id,
            code_id,
            start_date,
            self._get_yesterday_iso(),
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
            指定固定値レコードを物理削除します。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Raises:
            fws_exception.FwsValidationError: 対象レコードが存在しない場合。
        Example:
            fws_business_master_manager_obj.delete_code_value(
                "T0001", "VALUE_TYPES", "STR", "2026-01-01"
            )
            # -> None
        """
        exists: bool = (
            self._fws_database_access_master_manager_common_obj.exists_code_value(
                tool_id,
                code_group_id,
                code_id,
                start_date,
            )
        )
        self._require_existing(exists, fws_const_master_manager.MSG_PARAM_CODE_VALUE)
        self._fws_database_access_master_manager_common_obj.delete_code_value(
            tool_id,
            code_group_id,
            code_id,
            start_date,
        )

    def get_code_group_ids(self, tool_id: str = "") -> list[str]:
        """
        Summary:
            登録済みのコードグループID一覧を取得します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
        Returns:
            list[str] - コードグループIDのリスト。
        Example:
            fws_business_master_manager_obj.get_code_group_ids("T0000")
            # -> ['APP_FONT']
        """
        return (
            self._fws_database_access_master_manager_common_obj.select_distinct_code_group_ids(
                tool_id
            )
        )

    def get_next_code_value_defaults(
        self,
        tool_id: str,
        code_group_id: str,
    ) -> tuple[str, int]:
        """
        Summary:
            指定ツールID・コードグループIDから次番コードIDと次番表示順を算出します。
        Description:
            表示順は既存最大値＋1（0件時は1）とします。
            コードIDは末尾数字パターンに一致する既存IDをプレフィックス別に集計し、
            最頻プレフィックス（同数時は最大番号が大きい側）の最大番号＋1を
            元桁数維持で返却します。一致がない場合は既定初期値（C001）を返却します。
        Args:
            tool_id: str - 対象ツールID。
            code_group_id: str - 対象コードグループID。
        Returns:
            tuple[str, int] - (次回コードID候補, 次回表示順候補)。
        Example:
            fws_business_master_manager_obj.get_next_code_value_defaults("T0001", "SAMPLE")
            # -> ('C001', 1)
        """
        code_ids, max_order = (
            self._fws_database_access_master_manager_common_obj.select_code_ids_and_max_order(
                tool_id.strip(),
                code_group_id.strip(),
            )
        )
        next_order: int = max_order + 1

        # 末尾数字パターン (<プレフィックス><数値>) を抽出し、プレフィックスごとの出現件数と最大番号・桁数を集計する
        pattern: re.Pattern[str] = re.compile(r"(.*?)(\d+)")
        prefix_counts: Counter[str] = Counter()
        prefix_max_num: dict[str, int] = {}
        prefix_digits: dict[str, int] = {}
        for code_id in code_ids:
            match: re.Match[str] | None = pattern.fullmatch(code_id)
            if match is None:
                continue
            prefix_text: str = match.group(1)
            digits_text: str = match.group(2)
            number: int = int(digits_text)
            prefix_counts[prefix_text] += 1
            if (
                prefix_text not in prefix_max_num
                or number > prefix_max_num[prefix_text]
                or (
                    number == prefix_max_num[prefix_text]
                    and len(digits_text) > prefix_digits[prefix_text]
                )
            ):
                prefix_max_num[prefix_text] = number
                prefix_digits[prefix_text] = len(digits_text)

        if not prefix_counts:
            return (fws_const_master_manager.DEFAULT_CODE_ID_INITIAL, next_order)

        # 採番優先順位: ①出現件数が最多のプレフィックス ②同数時は最大番号が大きいプレフィックス
        best_prefix: str = ""
        best_rank: tuple[int, int] = (-1, -1)
        for prefix_text, count in prefix_counts.items():
            rank: tuple[int, int] = (count, prefix_max_num[prefix_text])
            if rank > best_rank:
                best_rank = rank
                best_prefix = prefix_text

        next_num: int = prefix_max_num[best_prefix] + 1
        best_digits: int = prefix_digits[best_prefix]
        return (f"{best_prefix}{next_num:0{best_digits}d}", next_order)

    def export_tools_tsv(
        self,
        tsv_path: Path,
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool],
    ) -> int:
        """
        Summary:
            ツールエンティティ一覧を TSV ファイルへ出力します。
        Description:
            指定されたエンティティ一覧を TSV_TOOL_FIELDS の列順で書き出します。
            0 件の場合はヘッダ行のみを出力します。
        Args:
            tsv_path: Path - 出力先の TSV ファイルパス。
            entities: list[FwsEntityMasterManagerTool] - 出力対象のツールエンティティ一覧。
        Returns:
            int - 出力したデータ件数。
        Example:
            count = fws_business_master_manager_obj.export_tools_tsv(Path("tools.tsv"), entities)
            # -> 2
        """
        rows: list[dict[str, str]] = [
            {
                "tool_id": fws_entity_master_manager_tool_obj.tool_id,
                "start_date": fws_entity_master_manager_tool_obj.start_date,
                "end_date": fws_entity_master_manager_tool_obj.end_date,
                "tool_code": fws_entity_master_manager_tool_obj.tool_code,
                "tool_name": fws_entity_master_manager_tool_obj.tool_name,
                "description": fws_entity_master_manager_tool_obj.description,
            }
            for fws_entity_master_manager_tool_obj in entities
        ]
        fws_csv.write_csv_dicts(
            tsv_path,
            rows,
            fieldnames=fws_const_master_manager.TSV_TOOL_FIELDS,
            delimiter=fws_const_master_manager.TSV_DELIMITER,
        )
        return len(entities)

    def export_messages_tsv(
        self,
        tsv_path: Path,
        entities: list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage],
    ) -> int:
        """
        Summary:
            メッセージエンティティ一覧を TSV ファイルへ出力します。
        Description:
            指定されたエンティティ一覧を TSV_MESSAGE_FIELDS の列順で書き出します。
            0 件の場合はヘッダ行のみを出力します。
        Args:
            tsv_path: Path - 出力先の TSV ファイルパス。
            entities: list[FwsEntityMasterManagerMessage] - 出力対象のメッセージエンティティ一覧。
        Returns:
            int - 出力したデータ件数。
        Example:
            count = fws_business_master_manager_obj.export_messages_tsv(Path("messages.tsv"), entities)
            # -> 10
        """
        rows: list[dict[str, str]] = [
            {
                "tool_id": fws_entity_master_manager_message_obj.tool_id,
                "message_id": fws_entity_master_manager_message_obj.message_id,
                "start_date": fws_entity_master_manager_message_obj.start_date,
                "end_date": fws_entity_master_manager_message_obj.end_date,
                "message_text": fws_entity_master_manager_message_obj.message_text,
                "description": fws_entity_master_manager_message_obj.description,
            }
            for fws_entity_master_manager_message_obj in entities
        ]
        fws_csv.write_csv_dicts(
            tsv_path,
            rows,
            fieldnames=fws_const_master_manager.TSV_MESSAGE_FIELDS,
            delimiter=fws_const_master_manager.TSV_DELIMITER,
        )
        return len(entities)

    def export_code_values_tsv(
        self,
        tsv_path: Path,
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ],
    ) -> int:
        """
        Summary:
            固定値エンティティ一覧を TSV ファイルへ出力します。
        Description:
            指定されたエンティティ一覧を TSV_CODE_VALUE_FIELDS の列順で書き出します。
            0 件の場合はヘッダ行のみを出力します。
        Args:
            tsv_path: Path - 出力先の TSV ファイルパス。
            entities: list[FwsEntityMasterManagerCodeValue] - 出力対象の固定値エンティティ一覧。
        Returns:
            int - 出力したデータ件数。
        Example:
            count = fws_business_master_manager_obj.export_code_values_tsv(Path("code_values.tsv"), entities)
            # -> 5
        """
        rows: list[dict[str, str | int]] = [
            {
                "tool_id": fws_entity_master_manager_code_value_obj.tool_id,
                "code_group_id": fws_entity_master_manager_code_value_obj.code_group_id,
                "code_id": fws_entity_master_manager_code_value_obj.code_id,
                "start_date": fws_entity_master_manager_code_value_obj.start_date,
                "end_date": fws_entity_master_manager_code_value_obj.end_date,
                "display_order": fws_entity_master_manager_code_value_obj.display_order,
                "value_type": fws_entity_master_manager_code_value_obj.value_type,
                "value_text": fws_entity_master_manager_code_value_obj.value_text,
                "value_display_text": fws_entity_master_manager_code_value_obj.value_display_text,
                "description": fws_entity_master_manager_code_value_obj.description,
            }
            for fws_entity_master_manager_code_value_obj in entities
        ]
        fws_csv.write_csv_dicts(
            tsv_path,
            rows,
            fieldnames=fws_const_master_manager.TSV_CODE_VALUE_FIELDS,
            delimiter=fws_const_master_manager.TSV_DELIMITER,
        )
        return len(entities)

    def preview_import_tools_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            ツールマスタ TSV を全行検証し、新規登録・上書き更新件数を試算します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録予定件数, 上書き更新予定件数)。
        Raises:
            fws_exception.FwsValidationError: TSV読込・ヘッダ・列数・主キー重複・行検証失敗時。
        Example:
            insert_count, update_count = fws_business_master_manager_obj.preview_import_tools_tsv(Path("tools.tsv"))
            # -> (1, 2)
        """
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] = (
            self._parse_and_validate_tools_tsv(tsv_path)
        )
        existing_pks: set[tuple[str, str]] = (
            self._fws_database_access_master_manager_common_obj.select_existing_tool_pks()
        )
        insert_count: int = sum(
            1
            for fws_entity_master_manager_tool_obj in entities
            if (
                fws_entity_master_manager_tool_obj.tool_id,
                fws_entity_master_manager_tool_obj.start_date,
            )
            not in existing_pks
        )
        return (insert_count, len(entities) - insert_count)

    def preview_import_messages_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            メッセージマスタ TSV を全行検証し、新規登録・上書き更新件数を試算します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録予定件数, 上書き更新予定件数)。
        Raises:
            fws_exception.FwsValidationError: TSV読込・ヘッダ・列数・主キー重複・行検証失敗時。
        Example:
            insert_count, update_count = fws_business_master_manager_obj.preview_import_messages_tsv(Path("messages.tsv"))
            # -> (3, 1)
        """
        entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = self._parse_and_validate_messages_tsv(tsv_path)
        existing_pks: set[tuple[str, str, str]] = (
            self._fws_database_access_master_manager_common_obj.select_existing_message_pks()
        )
        insert_count: int = sum(
            1
            for fws_entity_master_manager_message_obj in entities
            if (
                fws_entity_master_manager_message_obj.tool_id,
                fws_entity_master_manager_message_obj.message_id,
                fws_entity_master_manager_message_obj.start_date,
            )
            not in existing_pks
        )
        return (insert_count, len(entities) - insert_count)

    def preview_import_code_values_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            固定値マスタ TSV を全行検証し、新規登録・上書き更新件数を試算します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録予定件数, 上書き更新予定件数)。
        Raises:
            fws_exception.FwsValidationError: TSV読込・ヘッダ・列数・主キー重複・行検証失敗時。
        Example:
            insert_count, update_count = fws_business_master_manager_obj.preview_import_code_values_tsv(Path("code_values.tsv"))
            # -> (2, 4)
        """
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = self._parse_and_validate_code_values_tsv(tsv_path)
        existing_pks: set[tuple[str, str, str, str]] = (
            self._fws_database_access_master_manager_common_obj.select_existing_code_value_pks()
        )
        insert_count: int = sum(
            1
            for fws_entity_master_manager_code_value_obj in entities
            if (
                fws_entity_master_manager_code_value_obj.tool_id,
                fws_entity_master_manager_code_value_obj.code_group_id,
                fws_entity_master_manager_code_value_obj.code_id,
                fws_entity_master_manager_code_value_obj.start_date,
            )
            not in existing_pks
        )
        return (insert_count, len(entities) - insert_count)

    def import_tools_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            ツールマスタ TSV を検証・改行エスケープした上で単一トランザクションで一括取込します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数)。
        Raises:
            fws_exception.FwsValidationError: TSV読込・ヘッダ・列数・主キー重複・行検証失敗時。
        Example:
            inserted, updated = fws_business_master_manager_obj.import_tools_tsv(Path("tools.tsv"))
            # -> (1, 2)
        """
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] = (
            self._parse_and_validate_tools_tsv(tsv_path)
        )
        escaped_entities: list[
            fws_entity_master_manager_tool.FwsEntityMasterManagerTool
        ] = [
            self._escape_tool_entity(fws_entity_master_manager_tool_obj)
            for fws_entity_master_manager_tool_obj in entities
        ]
        return self._fws_database_access_master_manager_common_obj.upsert_tools_batch(
            escaped_entities
        )

    def import_messages_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            メッセージマスタ TSV を検証・改行エスケープした上で単一トランザクションで一括取込します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数)。
        Raises:
            fws_exception.FwsValidationError: TSV読込・ヘッダ・列数・主キー重複・行検証失敗時。
        Example:
            inserted, updated = fws_business_master_manager_obj.import_messages_tsv(Path("messages.tsv"))
            # -> (3, 1)
        """
        entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = self._parse_and_validate_messages_tsv(tsv_path)
        escaped_entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = [
            self._escape_message_entity(fws_entity_master_manager_message_obj)
            for fws_entity_master_manager_message_obj in entities
        ]
        return (
            self._fws_database_access_master_manager_common_obj.upsert_messages_batch(
                escaped_entities
            )
        )

    def import_code_values_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            固定値マスタ TSV を検証・改行エスケープした上で単一トランザクションで一括取込します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数)。
        Raises:
            fws_exception.FwsValidationError: TSV読込・ヘッダ・列数・主キー重複・行検証失敗時。
        Example:
            inserted, updated = fws_business_master_manager_obj.import_code_values_tsv(Path("code_values.tsv"))
            # -> (2, 4)
        """
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = self._parse_and_validate_code_values_tsv(tsv_path)
        escaped_entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = [
            self._escape_code_value_entity(fws_entity_master_manager_code_value_obj)
            for fws_entity_master_manager_code_value_obj in entities
        ]
        return self._fws_database_access_master_manager_common_obj.upsert_code_values_batch(
            escaped_entities
        )

    def reload_common_master(self) -> None:
        """
        Summary:
            対象DBから共通マスタキャッシュ（fws_common_master）を再読み込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_master_manager_obj.reload_common_master()
            # -> None
        """
        fws_common_master.initialize(
            self._db_path,
            fws_const_master_manager.APP_TOOL_ID,
        )
    #endregion

    #region Private Methods
    def _validate_tool_fields(
        self,
        fws_entity_master_manager_tool_obj: fws_entity_master_manager_tool.FwsEntityMasterManagerTool,
    ) -> None:
        """
        Summary:
            ツールマスタエンティティの必須項目および適用期間を検証します。
        Args:
            fws_entity_master_manager_tool_obj: FwsEntityMasterManagerTool - 検証対象のツールエンティティ。
        Returns:
            None - 戻り値なし。
        """
        self._validate_required(fws_entity_master_manager_tool_obj.tool_id, "ツールID")
        self._validate_required(
            fws_entity_master_manager_tool_obj.tool_code,
            "ツールコード",
        )
        self._validate_required(fws_entity_master_manager_tool_obj.tool_name, "ツール名")
        self._validate_date_range(
            fws_entity_master_manager_tool_obj.start_date,
            fws_entity_master_manager_tool_obj.end_date,
        )

    def _validate_message_fields(
        self,
        fws_entity_master_manager_message_obj: fws_entity_master_manager_message.FwsEntityMasterManagerMessage,
    ) -> None:
        """
        Summary:
            メッセージマスタエンティティの必須項目および適用期間を検証します。
        Args:
            fws_entity_master_manager_message_obj: FwsEntityMasterManagerMessage - 検証対象のメッセージエンティティ。
        Returns:
            None - 戻り値なし。
        """
        self._validate_required(
            fws_entity_master_manager_message_obj.tool_id,
            "ツールID",
        )
        self._validate_required(
            fws_entity_master_manager_message_obj.message_id,
            "メッセージID",
        )
        self._validate_required(
            fws_entity_master_manager_message_obj.message_text,
            "メッセージ本文",
        )
        self._validate_date_range(
            fws_entity_master_manager_message_obj.start_date,
            fws_entity_master_manager_message_obj.end_date,
        )

    def _validate_code_value_fields(
        self,
        fws_entity_master_manager_code_value_obj: fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue,
    ) -> None:
        """
        Summary:
            固定値マスタエンティティの必須項目・適用期間・値種別変換可能性を検証します。
        Args:
            fws_entity_master_manager_code_value_obj: FwsEntityMasterManagerCodeValue - 検証対象の固定値エンティティ。
        Returns:
            None - 戻り値なし。
        """
        self._validate_required(
            fws_entity_master_manager_code_value_obj.tool_id,
            "ツールID",
        )
        self._validate_required(
            fws_entity_master_manager_code_value_obj.code_group_id,
            "コードグループID",
        )
        self._validate_required(
            fws_entity_master_manager_code_value_obj.code_id,
            "コードID",
        )
        self._validate_required(
            fws_entity_master_manager_code_value_obj.value_type,
            "値種別",
        )
        self._validate_date_range(
            fws_entity_master_manager_code_value_obj.start_date,
            fws_entity_master_manager_code_value_obj.end_date,
        )
        self._validate_code_value_type(
            fws_entity_master_manager_code_value_obj.value_type,
            fws_entity_master_manager_code_value_obj.value_text,
        )

    def _escape_tool_entity(
        self,
        fws_entity_master_manager_tool_obj: fws_entity_master_manager_tool.FwsEntityMasterManagerTool,
    ) -> fws_entity_master_manager_tool.FwsEntityMasterManagerTool:
        """
        Summary:
            ツールマスタエンティティのDB保存用改行エスケープを適用します。
        Args:
            fws_entity_master_manager_tool_obj: FwsEntityMasterManagerTool - 変換対象のツールエンティティ。
        Returns:
            FwsEntityMasterManagerTool - 改行エスケープ済みのツールエンティティ。
        """
        return replace(
            fws_entity_master_manager_tool_obj,
            description=fws_string.escape_newlines(
                fws_entity_master_manager_tool_obj.description
            ),
        )

    def _escape_message_entity(
        self,
        fws_entity_master_manager_message_obj: fws_entity_master_manager_message.FwsEntityMasterManagerMessage,
    ) -> fws_entity_master_manager_message.FwsEntityMasterManagerMessage:
        """
        Summary:
            メッセージマスタエンティティのDB保存用改行エスケープを適用します。
        Args:
            fws_entity_master_manager_message_obj: FwsEntityMasterManagerMessage - 変換対象のメッセージエンティティ。
        Returns:
            FwsEntityMasterManagerMessage - 改行エスケープ済みのメッセージエンティティ。
        """
        return replace(
            fws_entity_master_manager_message_obj,
            message_text=fws_string.escape_newlines(
                fws_entity_master_manager_message_obj.message_text
            ),
            description=fws_string.escape_newlines(
                fws_entity_master_manager_message_obj.description
            ),
        )

    def _escape_code_value_entity(
        self,
        fws_entity_master_manager_code_value_obj: fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue,
    ) -> fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue:
        """
        Summary:
            固定値マスタエンティティのDB保存用改行エスケープを適用します。
        Description:
            value_text の改行エスケープは value_type が str のレコードのみを対象とします。
        Args:
            fws_entity_master_manager_code_value_obj: FwsEntityMasterManagerCodeValue - 変換対象の固定値エンティティ。
        Returns:
            FwsEntityMasterManagerCodeValue - 改行エスケープ済みの固定値エンティティ。
        """
        escaped_value_text: str = (
            fws_string.escape_newlines(
                fws_entity_master_manager_code_value_obj.value_text
            )
            if fws_entity_master_manager_code_value_obj.value_type
            == fws_common_master.FwsMasterValueTypeEnum.STR
            else fws_entity_master_manager_code_value_obj.value_text
        )
        return replace(
            fws_entity_master_manager_code_value_obj,
            value_text=escaped_value_text,
            value_display_text=fws_string.escape_newlines(
                fws_entity_master_manager_code_value_obj.value_display_text
            ),
            description=fws_string.escape_newlines(
                fws_entity_master_manager_code_value_obj.description
            ),
        )

    def _read_and_validate_tsv_rows(
        self,
        tsv_path: Path,
        expected_fields: tuple[str, ...],
        target_param_id: str,
    ) -> list[dict[str, str]]:
        """
        Summary:
            TSV ファイルを読み込み、データ存在・ヘッダ列名・各行の列数を検証します。
        Args:
            tsv_path: Path - 読み込み対象の TSV ファイルパス。
            expected_fields: tuple[str, ...] - 対象マスタに必須のヘッダ列名タプル。
            target_param_id: str - エラーメッセージ置換用の対象マスタ語句ID。
        Returns:
            list[dict[str, str]] - 検証済みの行辞書リスト。
        """
        try:
            # fws_csv.read_csv_dicts は dict(row) 変換時に重複ヘッダ名が消滅し、
            # 0行時のヘッダ検証もできないため csv.DictReader で reader.fieldnames を直接検証する
            with tsv_path.open(mode="r", encoding="utf-8-sig", newline="") as tsv_file:
                reader: csv.DictReader[str] = csv.DictReader(
                    tsv_file,
                    delimiter=fws_const_master_manager.TSV_DELIMITER,
                )
                fieldnames: list[str] = (
                    list(reader.fieldnames) if reader.fieldnames else []
                )
                raw_rows: list[dict[str, str]] = [dict(row) for row in reader]
        except (UnicodeDecodeError, csv.Error, OSError) as err:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_TSV_READ_FAILED
                )
            ) from err

        if not fieldnames:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_TSV_EMPTY
                )
            )

        if len(fieldnames) != len(expected_fields) or set(fieldnames) != set(
            expected_fields
        ):
            target_label: str = fws_common_master.get_message(target_param_id)
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_TSV_HEADER_MISMATCH,
                    [target_label, ", ".join(expected_fields)],
                )
            )

        if not raw_rows:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_TSV_EMPTY
                )
            )

        for row_num, row in enumerate(raw_rows, start=2):
            if None in row or any(row[field] is None for field in expected_fields):
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_COLUMN_COUNT,
                        [row_num],
                    )
                )
        return raw_rows

    def _parse_and_validate_tools_tsv(
        self,
        tsv_path: Path,
    ) -> list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool]:
        """
        Summary:
            ツールマスタ TSV をパース・全行検証し、エンティティリストを返却します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            list[FwsEntityMasterManagerTool] - 検証済みツールエンティティ一覧。
        """
        rows: list[dict[str, str]] = self._read_and_validate_tsv_rows(
            tsv_path,
            fws_const_master_manager.TSV_TOOL_FIELDS,
            fws_const_master_manager.MSG_PARAM_TOOL,
        )
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] = []
        seen_pks: set[tuple[str, str]] = set()
        for row_num, row in enumerate(rows, start=2):
            fws_entity_master_manager_tool_obj: (
                fws_entity_master_manager_tool.FwsEntityMasterManagerTool
            ) = fws_entity_master_manager_tool.FwsEntityMasterManagerTool(
                tool_id=row["tool_id"].strip(),
                start_date=row["start_date"].strip(),
                end_date=row["end_date"].strip(),
                tool_code=row["tool_code"].strip(),
                tool_name=row["tool_name"].strip(),
                description=row["description"],
            )
            try:
                self._validate_tool_fields(fws_entity_master_manager_tool_obj)
            except fws_exception.FwsValidationError as err:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_ROW_ERROR,
                        [row_num, str(err)],
                    )
                ) from err

            pk: tuple[str, str] = (
                fws_entity_master_manager_tool_obj.tool_id,
                fws_entity_master_manager_tool_obj.start_date,
            )
            if pk in seen_pks:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_DUPLICATE_PK,
                        [row_num, " / ".join(pk)],
                    )
                )
            seen_pks.add(pk)
            entities.append(fws_entity_master_manager_tool_obj)
        return entities

    def _parse_and_validate_messages_tsv(
        self,
        tsv_path: Path,
    ) -> list[fws_entity_master_manager_message.FwsEntityMasterManagerMessage]:
        """
        Summary:
            メッセージマスタ TSV をパース・全行検証し、エンティティリストを返却します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            list[FwsEntityMasterManagerMessage] - 検証済みメッセージエンティティ一覧。
        """
        rows: list[dict[str, str]] = self._read_and_validate_tsv_rows(
            tsv_path,
            fws_const_master_manager.TSV_MESSAGE_FIELDS,
            fws_const_master_manager.MSG_PARAM_MESSAGE,
        )
        entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = []
        seen_pks: set[tuple[str, str, str]] = set()
        for row_num, row in enumerate(rows, start=2):
            fws_entity_master_manager_message_obj: (
                fws_entity_master_manager_message.FwsEntityMasterManagerMessage
            ) = fws_entity_master_manager_message.FwsEntityMasterManagerMessage(
                tool_id=row["tool_id"].strip(),
                message_id=row["message_id"].strip(),
                start_date=row["start_date"].strip(),
                end_date=row["end_date"].strip(),
                message_text=row["message_text"],
                description=row["description"],
            )
            try:
                self._validate_message_fields(fws_entity_master_manager_message_obj)
            except fws_exception.FwsValidationError as err:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_ROW_ERROR,
                        [row_num, str(err)],
                    )
                ) from err

            pk: tuple[str, str, str] = (
                fws_entity_master_manager_message_obj.tool_id,
                fws_entity_master_manager_message_obj.message_id,
                fws_entity_master_manager_message_obj.start_date,
            )
            if pk in seen_pks:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_DUPLICATE_PK,
                        [row_num, " / ".join(pk)],
                    )
                )
            seen_pks.add(pk)
            entities.append(fws_entity_master_manager_message_obj)
        return entities

    def _parse_and_validate_code_values_tsv(
        self,
        tsv_path: Path,
    ) -> list[fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue]:
        """
        Summary:
            固定値マスタ TSV をパース・全行検証し、エンティティリストを返却します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            list[FwsEntityMasterManagerCodeValue] - 検証済み固定値エンティティ一覧。
        """
        rows: list[dict[str, str]] = self._read_and_validate_tsv_rows(
            tsv_path,
            fws_const_master_manager.TSV_CODE_VALUE_FIELDS,
            fws_const_master_manager.MSG_PARAM_CODE_VALUE,
        )
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = []
        seen_pks: set[tuple[str, str, str, str]] = set()
        for row_num, row in enumerate(rows, start=2):
            try:
                display_order: int = int(row["display_order"].strip())
            except ValueError as err:
                invalid_order_message: str = fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_INVALID_DISPLAY_ORDER
                )
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_ROW_ERROR,
                        [row_num, invalid_order_message],
                    )
                ) from err

            fws_entity_master_manager_code_value_obj: (
                fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
            ) = fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue(
                tool_id=row["tool_id"].strip(),
                code_group_id=row["code_group_id"].strip(),
                code_id=row["code_id"].strip(),
                start_date=row["start_date"].strip(),
                end_date=row["end_date"].strip(),
                display_order=display_order,
                value_type=row["value_type"].strip(),
                value_text=row["value_text"],
                value_display_text=row["value_display_text"],
                description=row["description"],
            )
            try:
                self._validate_code_value_fields(
                    fws_entity_master_manager_code_value_obj
                )
            except fws_exception.FwsValidationError as err:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_ROW_ERROR,
                        [row_num, str(err)],
                    )
                ) from err

            pk: tuple[str, str, str, str] = (
                fws_entity_master_manager_code_value_obj.tool_id,
                fws_entity_master_manager_code_value_obj.code_group_id,
                fws_entity_master_manager_code_value_obj.code_id,
                fws_entity_master_manager_code_value_obj.start_date,
            )
            if pk in seen_pks:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_TSV_DUPLICATE_PK,
                        [row_num, " / ".join(pk)],
                    )
                )
            seen_pks.add(pk)
            entities.append(fws_entity_master_manager_code_value_obj)
        return entities

    def _validate_required(self, value: str, field_label: str) -> None:
        """
        Summary:
            必須文字列の空文字・空白のみ入力を検証します。
        Args:
            value: str - 検証対象文字列。
            field_label: str - エラーメッセージに埋め込む項目表示名。
        Returns:
            None - 戻り値なし。
        """
        if fws_string.is_empty_or_whitespace(value):
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_REQUIRED,
                    [field_label],
                )
            )

    def _validate_iso_date(self, date_text: str, field_label: str) -> None:
        """
        Summary:
            日付文字列が YYYY-MM-DD 形式の有効な日付であるか検証します。
        Args:
            date_text: str - 検証対象の日付文字列。
            field_label: str - エラーメッセージに埋め込む項目表示名。
        Returns:
            None - 戻り値なし。
        """
        self._validate_required(date_text, field_label)
        # Python 3.11+ の date.fromisoformat は YYYYMMDD や YYYY-Www-D も受理するため YYYY-MM-DD の10文字形式を厳格検査する
        if len(date_text) != 10 or date_text[4] != "-" or date_text[7] != "-":
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_INVALID_DATE,
                    [field_label],
                )
            )
        try:
            date.fromisoformat(date_text)
        except ValueError as err:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_INVALID_DATE,
                    [field_label],
                )
            ) from err

    def _validate_date_range(self, start_date: str, end_date: str) -> None:
        """
        Summary:
            適用開始日・適用終了日の形式および前後関係を検証します。
        Args:
            start_date: str - 適用開始日。
            end_date: str - 適用終了日。
        Returns:
            None - 戻り値なし。
        """
        self._validate_iso_date(start_date, "適用開始日")
        self._validate_iso_date(end_date, "適用終了日")
        if start_date > end_date:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_DATE_ORDER
                )
            )

    def _validate_code_value_type(self, value_type: str, value_text: str) -> None:
        """
        Summary:
            固定値テキストが指定された値種別へ変換可能であるかを検証します。
        Args:
            value_type: str - 値種別（str / int / float / bool）。
            value_text: str - 変換検証対象の値テキスト。
        Returns:
            None - 戻り値なし。
        """
        if value_type == fws_common_master.FwsMasterValueTypeEnum.STR:
            return
        if value_type == fws_common_master.FwsMasterValueTypeEnum.INT:
            try:
                int(value_text)
                return
            except ValueError as err:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_INVALID_VALUE_TYPE,
                        [value_type, value_text],
                    )
                ) from err
        if value_type == fws_common_master.FwsMasterValueTypeEnum.FLOAT:
            try:
                float(value_text)
                return
            except ValueError as err:
                raise fws_exception.FwsValidationError(
                    fws_common_master.get_message(
                        fws_const_master_manager.MSG_WARN_INVALID_VALUE_TYPE,
                        [value_type, value_text],
                    )
                ) from err
        if value_type == fws_common_master.FwsMasterValueTypeEnum.BOOL:
            if value_text.strip().lower() in ("true", "1", "false", "0"):
                return
        raise fws_exception.FwsValidationError(
            fws_common_master.get_message(
                fws_const_master_manager.MSG_WARN_INVALID_VALUE_TYPE,
                [value_type, value_text],
            )
        )

    def _validate_key_existence(
        self,
        exists: bool,
        is_new: bool,
        target_param_id: str,
    ) -> None:
        """
        Summary:
            登録／更新区分に応じた主キーの存在整合性を検証します。
        Args:
            exists: bool - DB上の該当主キー存在有無。
            is_new: bool - True は新規登録、False は更新。
            target_param_id: str - エラーメッセージ置換用の対象種別語句ID。
        Returns:
            None - 戻り値なし。
        """
        if is_new and exists:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_DUPLICATE_KEY,
                    [target_param_id],
                )
            )
        if not is_new:
            self._require_existing(exists, target_param_id)

    def _require_existing(self, exists: bool, target_param_id: str) -> None:
        """
        Summary:
            更新・廃止・削除対象が存在することを検証します。
        Args:
            exists: bool - DB上の該当主キー存在有無。
            target_param_id: str - エラーメッセージ置換用の対象種別語句ID。
        Returns:
            None - 戻り値なし。
        """
        if not exists:
            raise fws_exception.FwsValidationError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_NOT_FOUND,
                    [target_param_id],
                )
            )

    def _get_yesterday_iso(self) -> str:
        """
        Summary:
            システム日付の前日を YYYY-MM-DD 形式で返却します。
        Args:
            なし
        Returns:
            str - 前日のISO形式日付文字列。
        """
        return (date.today() - timedelta(days=1)).isoformat()
    #endregion
#endregion
