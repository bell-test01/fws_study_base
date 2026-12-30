"""
Summary:
    FWS マスタ管理ツール 画面ロジック（Presenter / Logic）モジュール。
Description:
    Business層とView/Event層を仲介し、Entityから画面表示用Modelへの変換、
    キーワード絞り込み、表示順整数パース、更新後の共通マスタキャッシュ再読込を行います。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.1.0.0
"""
#region imports
from datetime import date
from pathlib import Path
from typing import Any

from fws_lib.general import fws_common_master

from fws_tools.tkinter.fws_master_manager.businesses.business import (
    fws_business_master_manager,
)
from fws_tools.tkinter.fws_master_manager.businesses.business import (
    fws_business_master_manager_session,
)
from fws_tools.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_code_value,
)
from fws_tools.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_message,
)
from fws_tools.tkinter.fws_master_manager.businesses.entity import (
    fws_entity_master_manager_tool,
)
from fws_tools.tkinter.fws_master_manager.constant import fws_const_master_manager
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_code_value,
)
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_message,
)
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_tool,
)
#endregion


#region classes
class FwsLogicMasterManager:
    """
    Summary:
        マスタ管理画面のUIデータ変換および操作調停を行うロジッククラス。
    Description:
        Business層から取得したEntityをUI向けのModel（状態文言・プレビュー付与）へ変換し、
        各種保存・廃止・削除操作の完了後に共通マスタキャッシュを即時再読込します。
    Example:
        fws_logic_master_manager_obj = FwsLogicMasterManager()
        # -> <FwsLogicMasterManager object>
    """

    #region Constructor
    def __init__(
        self,
        db_path: Path = fws_const_master_manager.FWS_APP_PATHS.path_master_common_db,
    ) -> None:
        """
        Summary:
            業務ロジックおよびセッション管理インスタンスを初期化します。
        Args:
            db_path: Path - 共通マスタDBファイルパス。既定値は FWS_APP_PATHS.path_master_common_db。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj = FwsLogicMasterManager()
        """
        self._fws_business_master_manager_obj: (
            fws_business_master_manager.FwsBusinessMasterManager
        ) = fws_business_master_manager.FwsBusinessMasterManager(db_path)
        """FwsBusinessMasterManager - 共通マスタ業務ロジックインスタンス"""
        self._fws_business_master_manager_session_obj: (
            fws_business_master_manager_session.FwsBusinessMasterManagerSession
        ) = fws_business_master_manager_session.FwsBusinessMasterManagerSession()
        """FwsBusinessMasterManagerSession - セッション設定管理インスタンス"""
    #endregion

    #region Public Methods
    def search_tools(
        self,
        active_only: bool,
        keyword: str = "",
    ) -> list[fws_model_master_manager_tool.FwsModelMasterManagerTool]:
        """
        Summary:
            ツールマスタを検索し、画面表示用Model一覧として返却します。
        Args:
            active_only: bool - True の場合は当日有効レコードのみ対象。
            keyword: str - 大文字小文字非区別の部分一致キーワード。
        Returns:
            list[fws_model_master_manager_tool.FwsModelMasterManagerTool] - ツールModel一覧。
        Example:
            models = fws_logic_master_manager_obj.search_tools(active_only=True, keyword="T0001")
            # -> [FwsModelMasterManagerTool(tool_id='T0001', ...)]
        """
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] = (
            self._fws_business_master_manager_obj.get_tools(active_only)
        )
        kw_lower: str = keyword.strip().lower()
        today_str: str = date.today().isoformat()
        models: list[fws_model_master_manager_tool.FwsModelMasterManagerTool] = []
        for fws_entity_master_manager_tool_obj in entities:
            if not (
                kw_lower in fws_entity_master_manager_tool_obj.tool_id.lower()
                or kw_lower in fws_entity_master_manager_tool_obj.tool_code.lower()
                or kw_lower in fws_entity_master_manager_tool_obj.tool_name.lower()
                or kw_lower in fws_entity_master_manager_tool_obj.description.lower()
            ):
                continue
            models.append(
                fws_model_master_manager_tool.FwsModelMasterManagerTool(
                    tool_id=fws_entity_master_manager_tool_obj.tool_id,
                    start_date=fws_entity_master_manager_tool_obj.start_date,
                    end_date=fws_entity_master_manager_tool_obj.end_date,
                    status=self._resolve_status(
                        fws_entity_master_manager_tool_obj.start_date,
                        fws_entity_master_manager_tool_obj.end_date,
                        today_str,
                    ),
                    tool_code=fws_entity_master_manager_tool_obj.tool_code,
                    tool_name=fws_entity_master_manager_tool_obj.tool_name,
                    description=fws_entity_master_manager_tool_obj.description,
                    description_preview=self._format_preview(
                        fws_entity_master_manager_tool_obj.description
                    ),
                    created_at=fws_entity_master_manager_tool_obj.created_at,
                    updated_at=fws_entity_master_manager_tool_obj.updated_at,
                )
            )
        return models

    def search_messages(
        self,
        tool_id: str,
        active_only: bool,
        keyword: str = "",
    ) -> list[fws_model_master_manager_message.FwsModelMasterManagerMessage]:
        """
        Summary:
            メッセージマスタを検索し、画面表示用Model一覧として返却します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
            active_only: bool - True の場合は当日有効レコードのみ対象。
            keyword: str - 大文字小文字非区別の部分一致キーワード。
        Returns:
            list[fws_model_master_manager_message.FwsModelMasterManagerMessage] - メッセージModel一覧。
        Example:
            models = fws_logic_master_manager_obj.search_messages("T0000", True, "待機")
            # -> [FwsModelMasterManagerMessage(message_id='I001', ...)]
        """
        entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = self._fws_business_master_manager_obj.get_messages(tool_id, active_only)
        kw_lower: str = keyword.strip().lower()
        today_str: str = date.today().isoformat()
        models: list[
            fws_model_master_manager_message.FwsModelMasterManagerMessage
        ] = []
        for fws_entity_master_manager_message_obj in entities:
            if not (
                kw_lower in fws_entity_master_manager_message_obj.tool_id.lower()
                or kw_lower in fws_entity_master_manager_message_obj.message_id.lower()
                or kw_lower in fws_entity_master_manager_message_obj.message_text.lower()
                or kw_lower in fws_entity_master_manager_message_obj.description.lower()
            ):
                continue
            models.append(
                fws_model_master_manager_message.FwsModelMasterManagerMessage(
                    tool_id=fws_entity_master_manager_message_obj.tool_id,
                    message_id=fws_entity_master_manager_message_obj.message_id,
                    start_date=fws_entity_master_manager_message_obj.start_date,
                    end_date=fws_entity_master_manager_message_obj.end_date,
                    status=self._resolve_status(
                        fws_entity_master_manager_message_obj.start_date,
                        fws_entity_master_manager_message_obj.end_date,
                        today_str,
                    ),
                    message_text=fws_entity_master_manager_message_obj.message_text,
                    message_preview=self._format_preview(
                        fws_entity_master_manager_message_obj.message_text
                    ),
                    description=fws_entity_master_manager_message_obj.description,
                    description_preview=self._format_preview(
                        fws_entity_master_manager_message_obj.description
                    ),
                    created_at=fws_entity_master_manager_message_obj.created_at,
                    updated_at=fws_entity_master_manager_message_obj.updated_at,
                )
            )
        return models

    def search_code_values(
        self,
        tool_id: str,
        code_group_id: str,
        active_only: bool,
        keyword: str = "",
    ) -> list[fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue]:
        """
        Summary:
            固定値マスタを検索し、画面表示用Model一覧として返却します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
            code_group_id: str - 絞り込み対象のコードグループID。空文字の場合は全グループ対象。
            active_only: bool - True の場合は当日有効レコードのみ対象。
            keyword: str - 大文字小文字非区別の部分一致キーワード。
        Returns:
            list[fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue] - 固定値Model一覧。
        Example:
            models = fws_logic_master_manager_obj.search_code_values("T0000", "APP_FONT", True)
            # -> [FwsModelMasterManagerCodeValue(...)]
        """
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = self._fws_business_master_manager_obj.get_code_values(
            tool_id,
            code_group_id,
            active_only,
        )
        kw_lower: str = keyword.strip().lower()
        today_str: str = date.today().isoformat()
        models: list[
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue
        ] = []
        for fws_entity_master_manager_code_value_obj in entities:
            if not (
                kw_lower in fws_entity_master_manager_code_value_obj.tool_id.lower()
                or kw_lower in fws_entity_master_manager_code_value_obj.code_group_id.lower()
                or kw_lower in fws_entity_master_manager_code_value_obj.code_id.lower()
                or kw_lower in fws_entity_master_manager_code_value_obj.value_text.lower()
                or kw_lower in fws_entity_master_manager_code_value_obj.value_display_text.lower()
                or kw_lower in fws_entity_master_manager_code_value_obj.description.lower()
            ):
                continue
            models.append(
                fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue(
                    tool_id=fws_entity_master_manager_code_value_obj.tool_id,
                    code_group_id=fws_entity_master_manager_code_value_obj.code_group_id,
                    code_id=fws_entity_master_manager_code_value_obj.code_id,
                    start_date=fws_entity_master_manager_code_value_obj.start_date,
                    end_date=fws_entity_master_manager_code_value_obj.end_date,
                    status=self._resolve_status(
                        fws_entity_master_manager_code_value_obj.start_date,
                        fws_entity_master_manager_code_value_obj.end_date,
                        today_str,
                    ),
                    display_order=fws_entity_master_manager_code_value_obj.display_order,
                    value_type=fws_entity_master_manager_code_value_obj.value_type,
                    value_text=fws_entity_master_manager_code_value_obj.value_text,
                    value_preview=self._format_preview(
                        fws_entity_master_manager_code_value_obj.value_text
                    ),
                    value_display_text=fws_entity_master_manager_code_value_obj.value_display_text,
                    value_display_text_preview=self._format_preview(
                        fws_entity_master_manager_code_value_obj.value_display_text
                    ),
                    description=fws_entity_master_manager_code_value_obj.description,
                    description_preview=self._format_preview(
                        fws_entity_master_manager_code_value_obj.description
                    ),
                    created_at=fws_entity_master_manager_code_value_obj.created_at,
                    updated_at=fws_entity_master_manager_code_value_obj.updated_at,
                )
            )
        return models

    def save_tool(
        self,
        tool_id: str,
        start_date: str,
        end_date: str,
        tool_code: str,
        tool_name: str,
        description: str,
        is_new: bool,
    ) -> None:
        """
        Summary:
            ツールマスタを保存し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
            end_date: str - 適用終了日。
            tool_code: str - ツールコード。
            tool_name: str - ツール名。
            description: str - 説明（複数行テキスト非トリム）。
            is_new: bool - True の場合は新規登録、False の場合は更新。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.save_tool(
                "T0002", "2026-04-01", "9999-12-31", "sample_app", "サンプル", "説明", True
            )
            # -> None
        """
        fws_entity_master_manager_tool_obj: (
            fws_entity_master_manager_tool.FwsEntityMasterManagerTool
        ) = fws_entity_master_manager_tool.FwsEntityMasterManagerTool(
            tool_id=tool_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            tool_code=tool_code.strip(),
            tool_name=tool_name.strip(),
            description=description,
        )
        self._fws_business_master_manager_obj.save_tool(
            fws_entity_master_manager_tool_obj,
            is_new,
        )
        self.reload_common_master()

    def retire_tool(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            指定ツールレコードを廃止（終了日を前日更新）し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.retire_tool("T0002", "2026-04-01")
            # -> None
        """
        self._fws_business_master_manager_obj.retire_tool(
            tool_id.strip(),
            start_date.strip(),
        )
        self.reload_common_master()

    def delete_tool(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            指定ツールレコードを物理削除し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.delete_tool("T0002", "2026-04-01")
            # -> None
        """
        self._fws_business_master_manager_obj.delete_tool(
            tool_id.strip(),
            start_date.strip(),
        )
        self.reload_common_master()

    def get_next_tool_id(self) -> str:
        """
        Summary:
            新規登録用の次回ツールIDを取得します。
        Args:
            なし
        Returns:
            str - 次回採番ツールID（例: "T0002"）。
        Example:
            fws_logic_master_manager_obj.get_next_tool_id()
            # -> 'T0002'
        """
        return self._fws_business_master_manager_obj.get_next_tool_id()

    def get_tool_choices(self) -> list[tuple[str, str]]:
        """
        Summary:
            コンボボックス表示用の (tool_id, tool_name) ペア一覧を取得します。
        Args:
            なし
        Returns:
            list[tuple[str, str]] - ツールIDとツール名のタプルリスト。
        Example:
            fws_logic_master_manager_obj.get_tool_choices()
            # -> [('T0000', '全アプリ共通'), ('T0001', 'FWS マスタ管理ツール')]
        """
        return self._fws_business_master_manager_obj.get_tool_choices()

    def save_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
        end_date: str,
        message_text: str,
        description: str,
        is_new: bool,
    ) -> None:
        """
        Summary:
            メッセージマスタを保存し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
            end_date: str - 適用終了日。
            message_text: str - メッセージ本文（複数行テキスト非トリム）。
            description: str - 説明（複数行テキスト非トリム）。
            is_new: bool - True の場合は新規登録、False の場合は更新。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.save_message(
                "T0001", "I900", "2026-04-01", "9999-12-31", "テスト", "説明", True
            )
            # -> None
        """
        fws_entity_master_manager_message_obj: (
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ) = fws_entity_master_manager_message.FwsEntityMasterManagerMessage(
            tool_id=tool_id.strip(),
            message_id=message_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            message_text=message_text,
            description=description,
        )
        self._fws_business_master_manager_obj.save_message(
            fws_entity_master_manager_message_obj,
            is_new,
        )
        self.reload_common_master()

    def retire_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定メッセージレコードを廃止し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.retire_message("T0001", "I900", "2026-04-01")
            # -> None
        """
        self._fws_business_master_manager_obj.retire_message(
            tool_id.strip(),
            message_id.strip(),
            start_date.strip(),
        )
        self.reload_common_master()

    def delete_message(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定メッセージレコードを物理削除し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.delete_message("T0001", "I900", "2026-04-01")
            # -> None
        """
        self._fws_business_master_manager_obj.delete_message(
            tool_id.strip(),
            message_id.strip(),
            start_date.strip(),
        )
        self.reload_common_master()

    def get_next_message_id(self, tool_id: str, prefix: str) -> str:
        """
        Summary:
            指定ツールID・プレフィックスの次回採番メッセージIDを取得します。
        Args:
            tool_id: str - 対象ツールID。
            prefix: str - メッセージ種別プレフィックス。
        Returns:
            str - 次回採番メッセージID（例: "I103"）。
        Example:
            fws_logic_master_manager_obj.get_next_message_id("T0001", "I")
            # -> 'I103'
        """
        return self._fws_business_master_manager_obj.get_next_message_id(
            tool_id, prefix
        )

    def save_code_value(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
        end_date: str,
        display_order_text: str,
        value_type: str,
        value_text: str,
        value_display_text: str,
        description: str,
        is_new: bool,
    ) -> None:
        """
        Summary:
            表示順文字列を整数変換した上で固定値マスタを保存し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
            end_date: str - 適用終了日。
            display_order_text: str - 表示順の入力文字列。
            value_type: str - 値種別（str / int / float / bool）。
            value_text: str - 値テキスト（複数行テキスト非トリム）。
            value_display_text: str - 表示用テキスト（複数行テキスト非トリム）。
            description: str - 説明（複数行テキスト非トリム）。
            is_new: bool - True の場合は新規登録、False の場合は更新。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: 表示順が整数に変換できない場合、または業務検証失敗時。
        Example:
            fws_logic_master_manager_obj.save_code_value(
                "T0001", "GRP", "KEY", "2026-04-01", "9999-12-31", "1", "str", "val", "表示", "説明", True
            )
            # -> None
        """
        try:
            display_order: int = int(display_order_text.strip())
        except ValueError as err:
            raise ValueError(
                fws_common_master.get_message(
                    fws_const_master_manager.MSG_WARN_INVALID_DISPLAY_ORDER
                )
            ) from err

        fws_entity_master_manager_code_value_obj: (
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ) = fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue(
            tool_id=tool_id.strip(),
            code_group_id=code_group_id.strip(),
            code_id=code_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            display_order=display_order,
            value_type=value_type.strip(),
            value_text=value_text,
            value_display_text=value_display_text,
            description=description,
        )
        self._fws_business_master_manager_obj.save_code_value(
            fws_entity_master_manager_code_value_obj,
            is_new,
        )
        self.reload_common_master()

    def retire_code_value(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定固定値レコードを廃止し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.retire_code_value("T0001", "GRP", "KEY", "2026-04-01")
            # -> None
        """
        self._fws_business_master_manager_obj.retire_code_value(
            tool_id.strip(),
            code_group_id.strip(),
            code_id.strip(),
            start_date.strip(),
        )
        self.reload_common_master()

    def delete_code_value(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定固定値レコードを物理削除し、共通マスタキャッシュを再読み込みします。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.delete_code_value("T0001", "GRP", "KEY", "2026-04-01")
            # -> None
        """
        self._fws_business_master_manager_obj.delete_code_value(
            tool_id.strip(),
            code_group_id.strip(),
            code_id.strip(),
            start_date.strip(),
        )
        self.reload_common_master()

    def get_code_group_ids(self, tool_id: str = "") -> list[str]:
        """
        Summary:
            絞り込み用のコードグループID一覧を取得します。
        Args:
            tool_id: str - 絞り込み対象のツールID。空文字の場合は全ツール対象。
        Returns:
            list[str] - コードグループIDのリスト。
        Example:
            fws_logic_master_manager_obj.get_code_group_ids("T0000")
            # -> ['APP_FONT']
        """
        return self._fws_business_master_manager_obj.get_code_group_ids(tool_id)

    def get_next_code_value_defaults(
        self,
        tool_id: str,
        code_group_id: str,
    ) -> tuple[str, int]:
        """
        Summary:
            指定ツールID・コードグループIDの次回コードIDおよび次回表示順を取得します。
        Args:
            tool_id: str - 対象ツールID。
            code_group_id: str - 対象コードグループID。
        Returns:
            tuple[str, int] - (次回コードID候補, 次回表示順候補)。
        Example:
            fws_logic_master_manager_obj.get_next_code_value_defaults("T0001", "SAMPLE")
            # -> ('C001', 1)
        """
        return self._fws_business_master_manager_obj.get_next_code_value_defaults(
            tool_id, code_group_id
        )

    def export_tools_tsv(
        self,
        tsv_path: Path,
        models: list[fws_model_master_manager_tool.FwsModelMasterManagerTool],
    ) -> int:
        """
        Summary:
            ツールModel一覧をEntityへ変換し、TSV ファイルへ出力します。
        Args:
            tsv_path: Path - 出力先の TSV ファイルパス。
            models: list[FwsModelMasterManagerTool] - 出力対象のツールModel一覧。
        Returns:
            int - 出力したデータ件数。
        Example:
            count = fws_logic_master_manager_obj.export_tools_tsv(Path("tools.tsv"), models)
            # -> 2
        """
        entities: list[fws_entity_master_manager_tool.FwsEntityMasterManagerTool] = [
            fws_entity_master_manager_tool.FwsEntityMasterManagerTool(
                tool_id=fws_model_master_manager_tool_obj.tool_id,
                start_date=fws_model_master_manager_tool_obj.start_date,
                end_date=fws_model_master_manager_tool_obj.end_date,
                tool_code=fws_model_master_manager_tool_obj.tool_code,
                tool_name=fws_model_master_manager_tool_obj.tool_name,
                description=fws_model_master_manager_tool_obj.description,
            )
            for fws_model_master_manager_tool_obj in models
        ]
        return self._fws_business_master_manager_obj.export_tools_tsv(
            tsv_path, entities
        )

    def export_messages_tsv(
        self,
        tsv_path: Path,
        models: list[fws_model_master_manager_message.FwsModelMasterManagerMessage],
    ) -> int:
        """
        Summary:
            メッセージModel一覧をEntityへ変換し、TSV ファイルへ出力します。
        Args:
            tsv_path: Path - 出力先の TSV ファイルパス。
            models: list[FwsModelMasterManagerMessage] - 出力対象のメッセージModel一覧。
        Returns:
            int - 出力したデータ件数。
        Example:
            count = fws_logic_master_manager_obj.export_messages_tsv(Path("messages.tsv"), models)
            # -> 10
        """
        entities: list[
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage
        ] = [
            fws_entity_master_manager_message.FwsEntityMasterManagerMessage(
                tool_id=fws_model_master_manager_message_obj.tool_id,
                message_id=fws_model_master_manager_message_obj.message_id,
                start_date=fws_model_master_manager_message_obj.start_date,
                end_date=fws_model_master_manager_message_obj.end_date,
                message_text=fws_model_master_manager_message_obj.message_text,
                description=fws_model_master_manager_message_obj.description,
            )
            for fws_model_master_manager_message_obj in models
        ]
        return self._fws_business_master_manager_obj.export_messages_tsv(
            tsv_path, entities
        )

    def export_code_values_tsv(
        self,
        tsv_path: Path,
        models: list[
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue
        ],
    ) -> int:
        """
        Summary:
            固定値Model一覧をEntityへ変換し、TSV ファイルへ出力します。
        Args:
            tsv_path: Path - 出力先の TSV ファイルパス。
            models: list[FwsModelMasterManagerCodeValue] - 出力対象の固定値Model一覧。
        Returns:
            int - 出力したデータ件数。
        Example:
            count = fws_logic_master_manager_obj.export_code_values_tsv(Path("code_values.tsv"), models)
            # -> 5
        """
        entities: list[
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue
        ] = [
            fws_entity_master_manager_code_value.FwsEntityMasterManagerCodeValue(
                tool_id=fws_model_master_manager_code_value_obj.tool_id,
                code_group_id=fws_model_master_manager_code_value_obj.code_group_id,
                code_id=fws_model_master_manager_code_value_obj.code_id,
                start_date=fws_model_master_manager_code_value_obj.start_date,
                end_date=fws_model_master_manager_code_value_obj.end_date,
                display_order=fws_model_master_manager_code_value_obj.display_order,
                value_type=fws_model_master_manager_code_value_obj.value_type,
                value_text=fws_model_master_manager_code_value_obj.value_text,
                value_display_text=fws_model_master_manager_code_value_obj.value_display_text,
                description=fws_model_master_manager_code_value_obj.description,
            )
            for fws_model_master_manager_code_value_obj in models
        ]
        return self._fws_business_master_manager_obj.export_code_values_tsv(
            tsv_path, entities
        )

    def preview_import_tools_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            ツールマスタ TSV の取込内容を事前検証し、新規・更新件数を返却します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録予定件数, 上書き更新予定件数)。
        Example:
            insert_count, update_count = fws_logic_master_manager_obj.preview_import_tools_tsv(Path("tools.tsv"))
            # -> (1, 2)
        """
        return self._fws_business_master_manager_obj.preview_import_tools_tsv(tsv_path)

    def import_tools_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            ツールマスタ TSV を一括取込し、共通マスタキャッシュを再読み込みします。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数)。
        Example:
            inserted, updated = fws_logic_master_manager_obj.import_tools_tsv(Path("tools.tsv"))
            # -> (1, 2)
        """
        result: tuple[int, int] = (
            self._fws_business_master_manager_obj.import_tools_tsv(tsv_path)
        )
        self.reload_common_master()
        return result

    def preview_import_messages_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            メッセージマスタ TSV の取込内容を事前検証し、新規・更新件数を返却します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録予定件数, 上書き更新予定件数)。
        Example:
            insert_count, update_count = fws_logic_master_manager_obj.preview_import_messages_tsv(Path("messages.tsv"))
            # -> (3, 1)
        """
        return self._fws_business_master_manager_obj.preview_import_messages_tsv(
            tsv_path
        )

    def import_messages_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            メッセージマスタ TSV を一括取込し、共通マスタキャッシュを再読み込みします。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数)。
        Example:
            inserted, updated = fws_logic_master_manager_obj.import_messages_tsv(Path("messages.tsv"))
            # -> (3, 1)
        """
        result: tuple[int, int] = (
            self._fws_business_master_manager_obj.import_messages_tsv(tsv_path)
        )
        self.reload_common_master()
        return result

    def preview_import_code_values_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            固定値マスタ TSV の取込内容を事前検証し、新規・更新件数を返却します。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録予定件数, 上書き更新予定件数)。
        Example:
            insert_count, update_count = fws_logic_master_manager_obj.preview_import_code_values_tsv(Path("code_values.tsv"))
            # -> (2, 4)
        """
        return self._fws_business_master_manager_obj.preview_import_code_values_tsv(
            tsv_path
        )

    def import_code_values_tsv(self, tsv_path: Path) -> tuple[int, int]:
        """
        Summary:
            固定値マスタ TSV を一括取込し、共通マスタキャッシュを再読み込みします。
        Args:
            tsv_path: Path - 取込対象の TSV ファイルパス。
        Returns:
            tuple[int, int] - (新規登録件数, 上書き更新件数)。
        Example:
            inserted, updated = fws_logic_master_manager_obj.import_code_values_tsv(Path("code_values.tsv"))
            # -> (2, 4)
        """
        result: tuple[int, int] = (
            self._fws_business_master_manager_obj.import_code_values_tsv(tsv_path)
        )
        self.reload_common_master()
        return result

    def load_session(self) -> dict[str, Any]:
        """
        Summary:
            セッション設定（ウィンドウサイズ・表示設定4項目）を読み込みます。
        Args:
            なし
        Returns:
            dict[str, Any] - セッション設定辞書。
        Example:
            fws_logic_master_manager_obj.load_session()
            # -> {'window_width': 1180, 'window_height': 760, 'topmost': False, 'alpha': 1.0, 'dark_mode': False, 'font_size': 9}
        """
        return self._fws_business_master_manager_session_obj.load_session()

    def save_session(
        self,
        window_width: int,
        window_height: int,
        topmost: bool,
        alpha: float,
        dark_mode: bool,
        font_size: int,
    ) -> None:
        """
        Summary:
            現在のウィンドウサイズおよび表示設定4項目を保存します。
        Args:
            window_width: int - ウィンドウ幅。
            window_height: int - ウィンドウ高さ。
            topmost: bool - 最前面固定有効フラグ。
            alpha: float - ウィンドウ透過度。
            dark_mode: bool - ダークモード有効フラグ。
            font_size: int - 文字サイズ（pt）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.save_session(1180, 760, False, 1.0, False, 9)
            # -> None
        """
        self._fws_business_master_manager_session_obj.save_session(
            window_width,
            window_height,
            topmost,
            alpha,
            dark_mode,
            font_size,
        )

    def get_value_type_map(self) -> dict[str, str]:
        """
        Summary:
            固定値種別の選択用辞書（{内部値: 表示名}）を取得します。
        Args:
            なし
        Returns:
            dict[str, str] - 固定値種別辞書。
        Example:
            fws_logic_master_manager_obj.get_value_type_map()
            # -> {'str': 'str (文字列)', 'int': 'int (整数)', ...}
        """
        return fws_common_master.get_code_value(
            fws_const_master_manager.CODE_GROUP_VALUE_TYPES
        )

    def get_message_prefix_map(self) -> dict[str, str]:
        """
        Summary:
            メッセージ種別プレフィックスの選択用辞書（{内部値: 表示名}）を取得します。
        Args:
            なし
        Returns:
            dict[str, str] - メッセージ種別プレフィックス辞書。
        Example:
            fws_logic_master_manager_obj.get_message_prefix_map()
            # -> {'I': 'I (情報)', 'W': 'W (警告)', ...}
        """
        return fws_common_master.get_code_value(
            fws_const_master_manager.CODE_GROUP_MESSAGE_PREFIXES
        )

    def get_app_font(self) -> tuple[str, int]:
        """
        Summary:
            共通マスタから標準フォント名およびフォントサイズを取得します。
        Args:
            なし
        Returns:
            tuple[str, int] - (フォント名, フォントサイズ) のタプル。
        Example:
            fws_logic_master_manager_obj.get_app_font()
            # -> ('Meiryo UI', 9)
        """
        font_name: str = str(
            fws_common_master.get_code_value(
                fws_const_master_manager.CODE_GROUP_APP_FONT,
                fws_const_master_manager.CODE_ID_FONT_NAME,
            )
        )
        font_size: int = int(
            fws_common_master.get_code_value(
                fws_const_master_manager.CODE_GROUP_APP_FONT,
                fws_const_master_manager.CODE_ID_FONT_SIZE,
            )
        )
        return (font_name, font_size)

    def get_message(
        self,
        message_id: str,
        params: list[Any] | tuple[Any, ...] | None = None,
    ) -> str:
        """
        Summary:
            共通マスタからメッセージ文字列を解決して取得します。
        Args:
            message_id: str - メッセージID。
            params: list[Any] | tuple[Any, ...] | None - 置換パラメータ列。
        Returns:
            str - 解決済みのメッセージ文字列。
        Example:
            fws_logic_master_manager_obj.get_message("I001")
            # -> '待機中'
        """
        return fws_common_master.get_message(message_id, params)

    def reload_common_master(self) -> None:
        """
        Summary:
            共通マスタキャッシュ（fws_common_master）を再読み込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_master_manager_obj.reload_common_master()
            # -> None
        """
        self._fws_business_master_manager_obj.reload_common_master()
    #endregion

    #region Private Methods
    def _resolve_status(
        self,
        start_date: str,
        end_date: str,
        today_str: str,
    ) -> str:
        """
        Summary:
            適用開始日・終了日と基準日から状態表示文言を判定します。
        Args:
            start_date: str - 適用開始日。
            end_date: str - 適用終了日。
            today_str: str - 判定基準日（YYYY-MM-DD）。
        Returns:
            str - 有効 / 適用前 / 期限切れ のいずれか。
        """
        if today_str < start_date:
            return fws_const_master_manager.STATUS_BEFORE
        if end_date < today_str:
            return fws_const_master_manager.STATUS_EXPIRED
        return fws_const_master_manager.STATUS_ACTIVE

    def _format_preview(self, text: str) -> str:
        """
        Summary:
            複数行テキストを一覧セル表示用の単一行文字列へ整形します。
        Args:
            text: str - 元のテキスト文字列。
        Returns:
            str - 改行文字を半角スペースへ置換した単一行文字列。
        """
        return text.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    #endregion
#endregion
