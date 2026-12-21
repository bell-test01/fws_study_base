"""
Summary:
    FWS マスタ管理ツール メイン画面 Event モジュール。
Description:
    画面初期構築・セッション復元・テーマ切替・再読込・終了保存、および
    ツール管理・メッセージ管理・固定値管理の3タブにおける検索・選択・新規・保存・
    複製（新世代）・廃止・物理削除イベントを制御します。
ScreenName:
    FWS マスタ管理ツール画面
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    2.0.1.0
"""
#region imports
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from functools import partial
from pathlib import Path
from typing import Any

from fws_lib.general import fws_exception
from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.utils import fws_gui_util_event_exception

from fws_apps.tkinter.fws_master_manager.constant import fws_const_master_manager
from fws_apps.tkinter.fws_master_manager.views.logic import fws_logic_master_manager
from fws_apps.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_code_value,
)
from fws_apps.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_message,
)
from fws_apps.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_tool,
)
from fws_apps.tkinter.fws_master_manager.views.view import fws_view_master_manager
from fws_apps.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_code_value_tab,
)
from fws_apps.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_message_tab,
)
from fws_apps.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_tool_tab,
)
#endregion


#region classes
class FwsEventMasterManager:
    """
    Summary:
        FWS マスタ管理ツールのメイン画面 Event コントローラクラス。
    Description:
        View層（FwsViewMasterManager）のコールバックを受け取り、Logic層
        （FwsLogicMasterManager）へ処理を委譲して検索結果・入力フォーム・
        共通マスタキャッシュ・セッション状態の同期を統括します。
    Example:
        fws_event_master_manager_obj = FwsEventMasterManager()
        fws_event_master_manager_obj.start()
        # -> None (メインループを開始)
    """

    #region Constructor
    def __init__(
        self,
        db_path: Path = fws_const_master_manager.FWS_APP_PATHS.path_master_common_db,
    ) -> None:
        """
        Summary:
            ロガー・例外ハンドラ・Logic層・View層を初期化し、コールバックを結線します。
        Description:
            指定DBパスを用いて各層インスタンスを生成し、FwsEventException でラップした
            全操作イベントを FwsViewMasterManager へ登録して UI を構築します。
        Args:
            db_path: Path - 接続対象の共通マスタDBパス。既定値は FWS_APP_PATHS.path_master_common_db。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_master_manager_obj = FwsEventMasterManager()
        """
        self._db_path: Path = db_path
        """Path - 接続対象の共通マスタDBファイルパス"""
        self._fws_logger_obj: fws_log.FwsLogger = fws_log.FwsLogger(
            fws_const_master_manager.APP_NAME_EN,
            fws_const_master_manager.FWS_APP_PATHS.path_app_log_file,
        )
        """fws_log.FwsLogger - アプリケーションロガーインスタンス"""
        self._fws_event_exception_obj: fws_gui_util_event_exception.FwsEventException = (
            fws_gui_util_event_exception.FwsEventException(self._fws_logger_obj)
        )
        """fws_gui_util_event_exception.FwsEventException - イベント例外捕捉デコレータ管理"""
        self._fws_logic_master_manager_obj: (
            fws_logic_master_manager.FwsLogicMasterManager
        ) = fws_logic_master_manager.FwsLogicMasterManager(db_path)
        """fws_logic_master_manager.FwsLogicMasterManager - 画面ロジック層インスタンス"""
        self._fws_view_master_manager_obj: (
            fws_view_master_manager.FwsViewMasterManager
        ) = fws_view_master_manager.FwsViewMasterManager()
        """fws_view_master_manager.FwsViewMasterManager - メイン画面Viewインスタンス"""

        self._editing_tool_pk: tuple[str, str] | None = None
        """tuple[str, str] | None - ツールタブで編集中の主キー（新規モード時は None）"""
        self._editing_message_pk: tuple[str, str, str] | None = None
        """tuple[str, str, str] | None - メッセージタブで編集中の主キー（新規モード時は None）"""
        self._editing_code_value_pk: tuple[str, str, str, str] | None = None
        """tuple[str, str, str, str] | None - 固定値タブで編集中の主キー（新規モード時は None）"""

        self._tool_models_by_pk: dict[
            tuple[str, str], fws_model_master_manager_tool.FwsModelMasterManagerTool
        ] = {}
        """dict[tuple[str, str], FwsModelMasterManagerTool] - 現在表示中のツールModel辞書"""
        self._message_models_by_pk: dict[
            tuple[str, str, str],
            fws_model_master_manager_message.FwsModelMasterManagerMessage,
        ] = {}
        """dict[tuple[str, str, str], FwsModelMasterManagerMessage] - 現在表示中のメッセージModel辞書"""
        self._code_value_models_by_pk: dict[
            tuple[str, str, str, str],
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue,
        ] = {}
        """dict[tuple[str, str, str, str], FwsModelMasterManagerCodeValue] - 現在表示中の固定値Model辞書"""
        self._is_dark_mode: bool = False
        """bool - 現在のダークモード有効状態"""
        self._last_msg_auto_id_key: tuple[str, str] | None = None
        """tuple[str, str] | None - メッセージタブの直近自動採番キー (tool_id, prefix)"""
        self._last_code_auto_id_key: tuple[str, str] | None = None
        """tuple[str, str] | None - 固定値タブの直近自動採番キー (tool_id, code_group_id)"""

        self._bind_events()

    def _bind_events(self) -> None:
        """
        Summary:
            View層のコールバック群を例外捕捉ラッパー経由で登録し、UIを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        tool_callbacks: (
            fws_view_component_master_manager_tool_tab.FwsMasterManagerToolTabCallbacks
        ) = fws_view_component_master_manager_tool_tab.FwsMasterManagerToolTabCallbacks(
            on_filter_change=self._wrap_handler(self.ent_tool_filter_change),
            on_row_select=self._wrap_handler(self.trv_tool_select),
            on_new_click=self._wrap_handler(self.btn_tool_new_click),
            on_save_click=self._wrap_handler(self.btn_tool_save_click),
            on_copy_click=self._wrap_handler(self.btn_tool_copy_click),
            on_retire_click=self._wrap_handler(self.btn_tool_retire_click),
            on_delete_click=self._wrap_handler(self.btn_tool_delete_click),
            on_export_tsv_click=self._wrap_handler(self.btn_tool_export_tsv_click),
            on_import_tsv_click=self._wrap_handler(self.btn_tool_import_tsv_click),
        )
        message_callbacks: (
            fws_view_component_master_manager_message_tab.FwsMasterManagerMessageTabCallbacks
        ) = fws_view_component_master_manager_message_tab.FwsMasterManagerMessageTabCallbacks(
            on_filter_change=self._wrap_handler(self.ent_message_filter_change),
            on_row_select=self._wrap_handler(self.trv_message_select),
            on_new_click=self._wrap_handler(self.btn_message_new_click),
            on_save_click=self._wrap_handler(self.btn_message_save_click),
            on_copy_click=self._wrap_handler(self.btn_message_copy_click),
            on_retire_click=self._wrap_handler(self.btn_message_retire_click),
            on_delete_click=self._wrap_handler(self.btn_message_delete_click),
            on_export_tsv_click=self._wrap_handler(self.btn_message_export_tsv_click),
            on_import_tsv_click=self._wrap_handler(self.btn_message_import_tsv_click),
            on_auto_id_trigger=self._wrap_handler(self.cmb_message_auto_id_change),
        )
        code_value_callbacks: (
            fws_view_component_master_manager_code_value_tab.FwsMasterManagerCodeValueTabCallbacks
        ) = fws_view_component_master_manager_code_value_tab.FwsMasterManagerCodeValueTabCallbacks(
            on_filter_change=self._wrap_handler(self.ent_code_value_filter_change),
            on_row_select=self._wrap_handler(self.trv_code_value_select),
            on_new_click=self._wrap_handler(self.btn_code_value_new_click),
            on_save_click=self._wrap_handler(self.btn_code_value_save_click),
            on_copy_click=self._wrap_handler(self.btn_code_value_copy_click),
            on_retire_click=self._wrap_handler(self.btn_code_value_retire_click),
            on_delete_click=self._wrap_handler(self.btn_code_value_delete_click),
            on_export_tsv_click=self._wrap_handler(
                self.btn_code_value_export_tsv_click
            ),
            on_import_tsv_click=self._wrap_handler(
                self.btn_code_value_import_tsv_click
            ),
            on_auto_id_trigger=self._wrap_handler(self.cmb_code_value_auto_id_change),
        )
        view_callbacks: fws_view_master_manager.FwsMasterManagerViewCallbacks = (
            fws_view_master_manager.FwsMasterManagerViewCallbacks(
                on_reload_click=self._wrap_handler(self.btn_reload_click),
                on_dark_mode_toggle=self._wrap_handler(self.chk_dark_mode_click),
                on_window_close=self.win_main_close,
                tool_tab_callbacks=tool_callbacks,
                message_tab_callbacks=message_callbacks,
                code_value_tab_callbacks=code_value_callbacks,
            )
        )
        self._fws_view_master_manager_obj.set_callbacks(view_callbacks)
        self._fws_view_master_manager_obj.build_ui()
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            画面状態を初期化した上でメインイベントループを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_master_manager_obj.start()
            # -> None
        """
        self.initialize_screen()
        self._fws_view_master_manager_obj.mainloop()

    def initialize_screen(self) -> None:
        """
        Summary:
            セッション設定・テーマ・全タブ一覧および初期新規フォームを画面へ反映します。
        Description:
            共通マスタキャッシュの再読込後、保存済みウィンドウサイズ・ダークモードを復元し、
            全3タブの候補・一覧・新規入力フォームを初期化して待機中ステータスを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_master_manager_obj.initialize_screen()
            # -> None
        """
        self._fws_logic_master_manager_obj.reload_common_master()
        session_data: dict[str, Any] = self._fws_logic_master_manager_obj.load_session()
        self._is_dark_mode = bool(session_data["is_dark_mode"])

        self._fws_view_master_manager_obj.restore_window_size(
            int(session_data["window_width"]),
            int(session_data["window_height"]),
        )
        self._fws_view_master_manager_obj.set_db_path_text(str(self._db_path))
        self._apply_current_theme()

        self._sync_all_tabs()
        self._reset_tool_tab_form()
        self._reset_message_tab_form()
        self._reset_code_value_tab_form()
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_STANDBY
            )
        )

    def btn_reload_click(self) -> None:
        """
        Summary:
            共通マスタキャッシュおよび全タブの表示内容を最新状態へ再読み込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            再読込ボタンクリック - DBから全マスタとキャッシュを再取得して画面を同期する。
        """
        self._fws_logic_master_manager_obj.reload_common_master()
        self._apply_current_theme()
        self._sync_all_tabs()
        if self._editing_tool_pk is None:
            self._reset_tool_tab_form()
        if self._editing_message_pk is None:
            self._reset_message_tab_form()
        if self._editing_code_value_pk is None:
            self._reset_code_value_tab_form()
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_RELOADED
            )
        )

    def chk_dark_mode_click(self, is_dark: bool) -> None:
        """
        Summary:
            ライトモード／ダークモードを切り替えてステータス表示を更新します。
        Args:
            is_dark: bool - ダークモードを有効化する場合は True。
        Returns:
            None - 戻り値なし。
        UserAction:
            ダークモードチェッククリック - テーマ配色の切替と通知メッセージ表示を行う。
        """
        self._is_dark_mode = is_dark
        self._apply_current_theme()
        mode_param_id: str = (
            fws_const_master_manager.MSG_PARAM_DARK_MODE
            if is_dark
            else fws_const_master_manager.MSG_PARAM_LIGHT_MODE
        )
        mode_label: str = self._fws_logic_master_manager_obj.get_message(mode_param_id)
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_SWITCHED,
                ["カラーモード", mode_label],
            )
        )

    def win_main_close(self) -> None:
        """
        Summary:
            ウィンドウ終了時にセッション設定を保存し、ロガーを閉じてウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウ閉じるボタン押下 - ウィンドウサイズとテーマ設定を保存してアプリを終了する。
        """
        try:
            self._wrap_handler(self._save_session)()
        finally:
            # 保存失敗時でもロガー解放とウィンドウ破棄を確実に実行する
            try:
                self._fws_logger_obj.close()
            finally:
                self._fws_view_master_manager_obj.destroy()

    # --- ツール管理タブイベント ---
    def ent_tool_filter_change(self) -> None:
        """
        Summary:
            ツール管理タブの絞り込み条件変更に応じて一覧を再検索・再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール絞り込み操作 - 条件に一致するツール一覧を再描画する。
        """
        self._refresh_tool_rows()
        self._sync_tool_selection_after_refresh()

    def trv_tool_select(self, pk: tuple[str, str]) -> None:
        """
        Summary:
            ツール一覧で選択された行の内容を詳細フォームへ反映します。
        Args:
            pk: tuple[str, str] - 選択行の主キー (tool_id, start_date)。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール一覧行クリック - 選択行の内容をフォームへ表示し編集モードへ切り替える。
        """
        fws_model_master_manager_tool_obj: (
            fws_model_master_manager_tool.FwsModelMasterManagerTool | None
        ) = self._tool_models_by_pk.get(pk)
        if fws_model_master_manager_tool_obj is None:
            return
        self._editing_tool_pk = pk
        self._fws_view_master_manager_obj.set_tool_form_data(
            fws_model_master_manager_tool_obj, True
        )

    def btn_tool_new_click(self) -> None:
        """
        Summary:
            ツール管理タブを新規登録モードへ切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール新規ボタンクリック - 次回採番ツールIDを設定した新規入力フォームへ初期化する。
        """
        self._reset_tool_tab_form()
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_NEW_MODE
            )
        )

    def btn_tool_save_click(self) -> None:
        """
        Summary:
            ツールフォームの入力内容を保存し、全タブの一覧・候補を再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール保存ボタンクリック - 入力検証とDB保存を実行し、全タブの表示を更新する。
        """
        self._execute_validated_operation(self._save_tool_operation)

    def btn_tool_copy_click(self) -> None:
        """
        Summary:
            選択中のツール行を引き継いで新世代の新規登録モードへ遷移します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール複製ボタンクリック - 選択行の値を複製し主キー編集可能な新規モードへ切り替える。
        """
        if self._editing_tool_pk is None:
            self._show_select_target_warning()
            return
        source_fws_model_master_manager_tool_obj: (
            fws_model_master_manager_tool.FwsModelMasterManagerTool | None
        ) = self._tool_models_by_pk.get(self._editing_tool_pk)
        if source_fws_model_master_manager_tool_obj is None:
            self._show_select_target_warning()
            return

        cloned_start_date, cloned_end_date = self._build_clone_dates(
            source_fws_model_master_manager_tool_obj.end_date
        )
        cloned_fws_model_master_manager_tool_obj: (
            fws_model_master_manager_tool.FwsModelMasterManagerTool
        ) = replace(
            source_fws_model_master_manager_tool_obj,
            start_date=cloned_start_date,
            end_date=cloned_end_date,
        )
        self._editing_tool_pk = None
        self._fws_view_master_manager_obj.set_tool_form_data(
            cloned_fws_model_master_manager_tool_obj, False
        )
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_CLONE_MODE
            )
        )

    def btn_tool_retire_click(self) -> None:
        """
        Summary:
            選択中のツール行を確認ダイアログ後に廃止（終了日を前日更新）します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール廃止ボタンクリック - 確認後に終了日を前日へ更新し、一覧を再同期する。
        """
        self._execute_validated_operation(self._retire_tool_operation)

    def btn_tool_delete_click(self) -> None:
        """
        Summary:
            選択中のツール行を確認ダイアログ後に物理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール物理削除ボタンクリック - 確認後にDBから物理削除し、フォームを初期化する。
        """
        self._execute_validated_operation(self._delete_tool_operation)

    def btn_tool_export_tsv_click(self) -> None:
        """
        Summary:
            現在表示中のツール一覧を TSV ファイルへ出力します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツールTSV出力ボタンクリック - 保存先ダイアログ選択後、表示中一覧をTSV出力し完了通知する。
        """
        models: list[fws_model_master_manager_tool.FwsModelMasterManagerTool] = list(
            self._tool_models_by_pk.values()
        )
        export_func: Callable[[Path], int] = partial(
            self._fws_logic_master_manager_obj.export_tools_tsv,
            models=models,
        )
        self._execute_validated_operation(
            partial(
                self._export_tsv_operation,
                fws_const_master_manager.MSG_PARAM_TOOL,
                export_func,
            )
        )

    def btn_tool_import_tsv_click(self) -> None:
        """
        Summary:
            指定した TSV ファイルからツールマスタを一括取込します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツールTSV取込ボタンクリック - ファイル選択・検証・確認後に一括Upsertし、全タブを再同期する。
        """
        self._execute_validated_operation(
            partial(
                self._import_tsv_operation,
                fws_const_master_manager.MSG_PARAM_TOOL,
                self._fws_logic_master_manager_obj.preview_import_tools_tsv,
                self._fws_logic_master_manager_obj.import_tools_tsv,
            )
        )

    # --- メッセージ管理タブイベント ---
    def ent_message_filter_change(self) -> None:
        """
        Summary:
            メッセージ管理タブの絞り込み条件変更に応じて一覧を再検索・再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ絞り込み操作 - 条件に一致するメッセージ一覧を再描画する。
        """
        self._refresh_message_rows()
        self._sync_message_selection_after_refresh()

    def trv_message_select(self, pk: tuple[str, str, str]) -> None:
        """
        Summary:
            メッセージ一覧で選択された行の内容を詳細フォームへ反映します。
        Args:
            pk: tuple[str, str, str] - 選択行の主キー (tool_id, message_id, start_date)。
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ一覧行クリック - 選択行の内容をフォームへ表示し編集モードへ切り替える。
        """
        fws_model_master_manager_message_obj: (
            fws_model_master_manager_message.FwsModelMasterManagerMessage | None
        ) = self._message_models_by_pk.get(pk)
        if fws_model_master_manager_message_obj is None:
            return
        self._editing_message_pk = pk
        self._fws_view_master_manager_obj.set_message_form_data(
            fws_model_master_manager_message_obj, True
        )

    def btn_message_new_click(self) -> None:
        """
        Summary:
            メッセージ管理タブを新規登録モードへ切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ新規ボタンクリック - 入力フォームを新規登録用初期状態へリセットする。
        """
        self._reset_message_tab_form()
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_NEW_MODE
            )
        )

    def btn_message_save_click(self) -> None:
        """
        Summary:
            メッセージフォームの入力内容を保存し、一覧・キャッシュを再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ保存ボタンクリック - 入力検証とDB保存を実行し、一覧とキャッシュを更新する。
        """
        self._execute_validated_operation(self._save_message_operation)

    def btn_message_copy_click(self) -> None:
        """
        Summary:
            選択中のメッセージ行を引き継いで新世代の新規登録モードへ遷移します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ複製ボタンクリック - 選択行の値を複製し主キー編集可能な新規モードへ切り替える。
        """
        if self._editing_message_pk is None:
            self._show_select_target_warning()
            return
        source_fws_model_master_manager_message_obj: (
            fws_model_master_manager_message.FwsModelMasterManagerMessage | None
        ) = self._message_models_by_pk.get(self._editing_message_pk)
        if source_fws_model_master_manager_message_obj is None:
            self._show_select_target_warning()
            return

        cloned_start_date, cloned_end_date = self._build_clone_dates(
            source_fws_model_master_manager_message_obj.end_date
        )
        cloned_fws_model_master_manager_message_obj: (
            fws_model_master_manager_message.FwsModelMasterManagerMessage
        ) = replace(
            source_fws_model_master_manager_message_obj,
            start_date=cloned_start_date,
            end_date=cloned_end_date,
        )
        self._editing_message_pk = None
        # 複製直後の同値 FocusOut で複製元 message_id が上書きされるのを防ぐ
        current_prefix: str = (
            self._fws_view_master_manager_obj.get_selected_message_prefix()
        )
        self._last_msg_auto_id_key = (
            source_fws_model_master_manager_message_obj.tool_id,
            current_prefix,
        )
        self._fws_view_master_manager_obj.set_message_form_data(
            cloned_fws_model_master_manager_message_obj, False
        )
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_CLONE_MODE
            )
        )

    def btn_message_retire_click(self) -> None:
        """
        Summary:
            選択中のメッセージ行を確認ダイアログ後に廃止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ廃止ボタンクリック - 確認後に終了日を前日へ更新し、一覧を再同期する。
        """
        self._execute_validated_operation(self._retire_message_operation)

    def btn_message_delete_click(self) -> None:
        """
        Summary:
            選択中のメッセージ行を確認ダイアログ後に物理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ物理削除ボタンクリック - 確認後にDBから物理削除し、フォームを初期化する。
        """
        self._execute_validated_operation(self._delete_message_operation)

    def btn_message_export_tsv_click(self) -> None:
        """
        Summary:
            現在表示中のメッセージ一覧を TSV ファイルへ出力します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージTSV出力ボタンクリック - 保存先ダイアログ選択後、表示中一覧をTSV出力し完了通知する。
        """
        models: list[
            fws_model_master_manager_message.FwsModelMasterManagerMessage
        ] = list(self._message_models_by_pk.values())
        export_func: Callable[[Path], int] = partial(
            self._fws_logic_master_manager_obj.export_messages_tsv,
            models=models,
        )
        self._execute_validated_operation(
            partial(
                self._export_tsv_operation,
                fws_const_master_manager.MSG_PARAM_MESSAGE,
                export_func,
            )
        )

    def btn_message_import_tsv_click(self) -> None:
        """
        Summary:
            指定した TSV ファイルからメッセージマスタを一括取込します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージTSV取込ボタンクリック - ファイル選択・検証・確認後に一括Upsertし、全タブを再同期する。
        """
        self._execute_validated_operation(
            partial(
                self._import_tsv_operation,
                fws_const_master_manager.MSG_PARAM_MESSAGE,
                self._fws_logic_master_manager_obj.preview_import_messages_tsv,
                self._fws_logic_master_manager_obj.import_messages_tsv,
            )
        )

    def cmb_message_auto_id_change(self) -> None:
        """
        Summary:
            ツールIDまたは種別プレフィックス変更時にメッセージIDを自動採番します。
        Description:
            編集モード時および直近自動採番キーと同値（FocusOut等）の場合は
            手入力値を保護するため再採番・上書きを行いません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツールIDまたは種別プレフィックス変更 - 新規モードでキー変化時のみ次番メッセージIDを設定する。
        """
        if self._editing_message_pk is not None:
            return
        form_data: dict[str, str] = (
            self._fws_view_master_manager_obj.get_message_form_data()
        )
        prefix: str = self._fws_view_master_manager_obj.get_selected_message_prefix()
        current_key: tuple[str, str] = (form_data["tool_id"], prefix)
        # 同値 FocusOut による手入力の上書きを抑止する
        if current_key == self._last_msg_auto_id_key:
            return
        next_message_id: str = self._fws_logic_master_manager_obj.get_next_message_id(
            current_key[0], current_key[1]
        )
        self._fws_view_master_manager_obj.set_suggested_message_id(next_message_id)
        self._last_msg_auto_id_key = current_key

    # --- 固定値管理タブイベント ---
    def ent_code_value_filter_change(self) -> None:
        """
        Summary:
            固定値管理タブの絞り込み条件変更に応じてグループ候補と一覧を再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値絞り込み操作 - 選択ツールに応じたグループ候補と一致する固定値一覧を再描画する。
        """
        tool_id, _, _, _ = self._fws_view_master_manager_obj.get_code_value_filter_state()
        self._fws_view_master_manager_obj.set_code_value_group_choices(
            self._fws_logic_master_manager_obj.get_code_group_ids(tool_id)
        )
        self._refresh_code_value_rows()
        self._sync_code_value_selection_after_refresh()

    def trv_code_value_select(self, pk: tuple[str, str, str, str]) -> None:
        """
        Summary:
            固定値一覧で選択された行の内容を詳細フォームへ反映します。
        Args:
            pk: tuple[str, str, str, str] - 選択行の主キー (tool_id, code_group_id, code_id, start_date)。
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値一覧行クリック - 選択行の内容をフォームへ表示し編集モードへ切り替える。
        """
        fws_model_master_manager_code_value_obj: (
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue | None
        ) = self._code_value_models_by_pk.get(pk)
        if fws_model_master_manager_code_value_obj is None:
            return
        self._editing_code_value_pk = pk
        self._fws_view_master_manager_obj.set_code_value_form_data(
            fws_model_master_manager_code_value_obj, True
        )

    def btn_code_value_new_click(self) -> None:
        """
        Summary:
            固定値管理タブを新規登録モードへ切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値新規ボタンクリック - 入力フォームを新規登録用初期状態へリセットする。
        """
        self._reset_code_value_tab_form()
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_NEW_MODE
            )
        )

    def btn_code_value_save_click(self) -> None:
        """
        Summary:
            固定値フォームの入力内容を保存し、一覧・候補・テーマを再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値保存ボタンクリック - 入力検証とDB保存を実行し、全タブ表示とキャッシュを更新する。
        """
        self._execute_validated_operation(self._save_code_value_operation)

    def btn_code_value_copy_click(self) -> None:
        """
        Summary:
            選択中の固定値行を引き継いで新世代の新規登録モードへ遷移します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値複製ボタンクリック - 選択行の値を複製し主キー編集可能な新規モードへ切り替える。
        """
        if self._editing_code_value_pk is None:
            self._show_select_target_warning()
            return
        source_fws_model_master_manager_code_value_obj: (
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue | None
        ) = self._code_value_models_by_pk.get(self._editing_code_value_pk)
        if source_fws_model_master_manager_code_value_obj is None:
            self._show_select_target_warning()
            return

        cloned_start_date, cloned_end_date = self._build_clone_dates(
            source_fws_model_master_manager_code_value_obj.end_date
        )
        cloned_fws_model_master_manager_code_value_obj: (
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue
        ) = replace(
            source_fws_model_master_manager_code_value_obj,
            start_date=cloned_start_date,
            end_date=cloned_end_date,
        )
        self._editing_code_value_pk = None
        # 複製直後の同値 FocusOut で複製元 code_id / display_order が上書きされるのを防ぐ
        self._last_code_auto_id_key = (
            source_fws_model_master_manager_code_value_obj.tool_id,
            source_fws_model_master_manager_code_value_obj.code_group_id,
        )
        self._fws_view_master_manager_obj.set_code_value_form_data(
            cloned_fws_model_master_manager_code_value_obj, False
        )
        self._fws_view_master_manager_obj.set_status_message(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_INFO_CLONE_MODE
            )
        )

    def btn_code_value_retire_click(self) -> None:
        """
        Summary:
            選択中の固定値行を確認ダイアログ後に廃止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値廃止ボタンクリック - 確認後に終了日を前日へ更新し、一覧を再同期する。
        """
        self._execute_validated_operation(self._retire_code_value_operation)

    def btn_code_value_delete_click(self) -> None:
        """
        Summary:
            選択中の固定値行を確認ダイアログ後に物理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値物理削除ボタンクリック - 確認後にDBから物理削除し、フォームを初期化する。
        """
        self._execute_validated_operation(self._delete_code_value_operation)

    def btn_code_value_export_tsv_click(self) -> None:
        """
        Summary:
            現在表示中の固定値一覧を TSV ファイルへ出力します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値TSV出力ボタンクリック - 保存先ダイアログ選択後、表示中一覧をTSV出力し完了通知する。
        """
        models: list[
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue
        ] = list(self._code_value_models_by_pk.values())
        export_func: Callable[[Path], int] = partial(
            self._fws_logic_master_manager_obj.export_code_values_tsv,
            models=models,
        )
        self._execute_validated_operation(
            partial(
                self._export_tsv_operation,
                fws_const_master_manager.MSG_PARAM_CODE_VALUE,
                export_func,
            )
        )

    def btn_code_value_import_tsv_click(self) -> None:
        """
        Summary:
            指定した TSV ファイルから固定値マスタを一括取込します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            固定値TSV取込ボタンクリック - ファイル選択・検証・確認後に一括Upsertし、全タブを再同期する。
        """
        self._execute_validated_operation(
            partial(
                self._import_tsv_operation,
                fws_const_master_manager.MSG_PARAM_CODE_VALUE,
                self._fws_logic_master_manager_obj.preview_import_code_values_tsv,
                self._fws_logic_master_manager_obj.import_code_values_tsv,
            )
        )

    def cmb_code_value_auto_id_change(self) -> None:
        """
        Summary:
            ツールIDまたはコードグループID変更時にコードIDと表示順を自動採番します。
        Description:
            編集モード時および直近自動採番キーと同値（FocusOut等）の場合は
            手入力値を保護するため再採番・上書きを行いません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ツールIDまたはグループID変更 - 新規モードでキー変化時のみ次番コードID・表示順を設定する。
        """
        if self._editing_code_value_pk is not None:
            return
        form_data: dict[str, str] = (
            self._fws_view_master_manager_obj.get_code_value_form_data()
        )
        current_key: tuple[str, str] = (
            form_data["tool_id"],
            form_data["code_group_id"],
        )
        # 同値 FocusOut による手入力の上書きを抑止する
        if current_key == self._last_code_auto_id_key:
            return
        next_code_id, next_display_order = (
            self._fws_logic_master_manager_obj.get_next_code_value_defaults(
                current_key[0], current_key[1]
            )
        )
        self._fws_view_master_manager_obj.set_suggested_code_value_defaults(
            next_code_id, next_display_order
        )
        self._last_code_auto_id_key = current_key
    #endregion

    #region Private Methods
    def _wrap_handler(self, handler: Callable[..., Any]) -> Callable[..., Any]:
        """
        Summary:
            イベントハンドラを FwsEventException.catch_exception でラップします。
        Args:
            handler: Callable[..., Any] - ラップ対象のイベントハンドラ。
        Returns:
            Callable[..., Any] - 例外捕捉付きハンドラ。
        """
        return self._fws_event_exception_obj.catch_exception(handler)

    def _save_session(self) -> None:
        """
        Summary:
            ウィンドウサイズおよびテーマ設定をセッションファイルへ保存します。
        Description:
            通常状態時は現在サイズを使用し、最大化・最小化・未描画状態時は
            既存セッションに保存されている幅・高さを維持したままダークモード設定のみ更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        window_size: tuple[int, int] | None = (
            self._fws_view_master_manager_obj.get_window_size()
        )
        window_width: int
        window_height: int
        if window_size is not None:
            window_width, window_height = window_size
        else:
            # 最大化・最小化時は既存セッションのサイズを維持する
            current_session: dict[str, Any] = (
                self._fws_logic_master_manager_obj.load_session()
            )
            window_width = int(current_session["window_width"])
            window_height = int(current_session["window_height"])
        self._fws_logic_master_manager_obj.save_session(
            window_width,
            window_height,
            self._is_dark_mode,
        )

    def _apply_current_theme(self) -> None:
        """
        Summary:
            現在のダークモード状態と共通マスタフォントを画面全体へ適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        app_font: tuple[str, int] = self._fws_logic_master_manager_obj.get_app_font()
        self._fws_view_master_manager_obj.apply_theme(self._is_dark_mode, app_font)

    def _sync_all_tabs(self) -> None:
        """
        Summary:
            ツール候補・グループ候補・値種別マップおよび全3タブの一覧表示を再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        tool_choices: list[tuple[str, str]] = (
            self._fws_logic_master_manager_obj.get_tool_choices()
        )
        self._fws_view_master_manager_obj.set_message_tool_choices(tool_choices)
        self._fws_view_master_manager_obj.set_message_prefix_map(
            self._fws_logic_master_manager_obj.get_message_prefix_map()
        )
        self._fws_view_master_manager_obj.set_code_value_tool_choices(tool_choices)
        self._fws_view_master_manager_obj.set_code_value_type_map(
            self._fws_logic_master_manager_obj.get_value_type_map()
        )

        cv_tool_id, _, _, _ = (
            self._fws_view_master_manager_obj.get_code_value_filter_state()
        )
        self._fws_view_master_manager_obj.set_code_value_group_choices(
            self._fws_logic_master_manager_obj.get_code_group_ids(cv_tool_id)
        )

        self._refresh_tool_rows()
        self._refresh_message_rows()
        self._refresh_code_value_rows()
        if self._editing_tool_pk is not None:
            self._sync_tool_selection_after_refresh()
        if self._editing_message_pk is not None:
            self._sync_message_selection_after_refresh()
        if self._editing_code_value_pk is not None:
            self._sync_code_value_selection_after_refresh()

    def _refresh_tool_rows(self) -> None:
        """
        Summary:
            ツール管理タブの絞り込み条件で再検索し、一覧とModel辞書を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        active_only, keyword = self._fws_view_master_manager_obj.get_tool_filter_state()
        models: list[fws_model_master_manager_tool.FwsModelMasterManagerTool] = (
            self._fws_logic_master_manager_obj.search_tools(active_only, keyword)
        )
        self._tool_models_by_pk = {
            (
                fws_model_master_manager_tool_obj.tool_id,
                fws_model_master_manager_tool_obj.start_date,
            ): fws_model_master_manager_tool_obj
            for fws_model_master_manager_tool_obj in models
        }
        self._fws_view_master_manager_obj.set_tool_rows(models)

    def _refresh_message_rows(self) -> None:
        """
        Summary:
            メッセージ管理タブの絞り込み条件で再検索し、一覧とModel辞書を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        tool_id, active_only, keyword = (
            self._fws_view_master_manager_obj.get_message_filter_state()
        )
        models: list[
            fws_model_master_manager_message.FwsModelMasterManagerMessage
        ] = self._fws_logic_master_manager_obj.search_messages(
            tool_id, active_only, keyword
        )
        self._message_models_by_pk = {
            (
                fws_model_master_manager_message_obj.tool_id,
                fws_model_master_manager_message_obj.message_id,
                fws_model_master_manager_message_obj.start_date,
            ): fws_model_master_manager_message_obj
            for fws_model_master_manager_message_obj in models
        }
        self._fws_view_master_manager_obj.set_message_rows(models)

    def _refresh_code_value_rows(self) -> None:
        """
        Summary:
            固定値管理タブの絞り込み条件で再検索し、一覧とModel辞書を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        tool_id, code_group_id, active_only, keyword = (
            self._fws_view_master_manager_obj.get_code_value_filter_state()
        )
        models: list[
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue
        ] = self._fws_logic_master_manager_obj.search_code_values(
            tool_id, code_group_id, active_only, keyword
        )
        self._code_value_models_by_pk = {
            (
                fws_model_master_manager_code_value_obj.tool_id,
                fws_model_master_manager_code_value_obj.code_group_id,
                fws_model_master_manager_code_value_obj.code_id,
                fws_model_master_manager_code_value_obj.start_date,
            ): fws_model_master_manager_code_value_obj
            for fws_model_master_manager_code_value_obj in models
        }
        self._fws_view_master_manager_obj.set_code_value_rows(models)

    def _sync_tool_selection_after_refresh(self) -> None:
        """
        Summary:
            ツール一覧再構築後の編集中主キー有無に応じてフォームと選択状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if (
            self._editing_tool_pk is not None
            and self._editing_tool_pk in self._tool_models_by_pk
        ):
            self._fws_view_master_manager_obj.set_tool_form_data(
                self._tool_models_by_pk[self._editing_tool_pk], True
            )
            self._fws_view_master_manager_obj.select_tool_row_by_pk(
                *self._editing_tool_pk
            )
            return
        self._reset_tool_tab_form()

    def _sync_message_selection_after_refresh(self) -> None:
        """
        Summary:
            メッセージ一覧再構築後の編集中主キー有無に応じてフォームと選択状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if (
            self._editing_message_pk is not None
            and self._editing_message_pk in self._message_models_by_pk
        ):
            self._fws_view_master_manager_obj.set_message_form_data(
                self._message_models_by_pk[self._editing_message_pk], True
            )
            self._fws_view_master_manager_obj.select_message_row_by_pk(
                *self._editing_message_pk
            )
            return
        self._reset_message_tab_form()

    def _sync_code_value_selection_after_refresh(self) -> None:
        """
        Summary:
            固定値一覧再構築後の編集中主キー有無に応じてフォームと選択状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if (
            self._editing_code_value_pk is not None
            and self._editing_code_value_pk in self._code_value_models_by_pk
        ):
            self._fws_view_master_manager_obj.set_code_value_form_data(
                self._code_value_models_by_pk[self._editing_code_value_pk], True
            )
            self._fws_view_master_manager_obj.select_code_value_row_by_pk(
                *self._editing_code_value_pk
            )
            return
        self._reset_code_value_tab_form()

    def _build_clone_dates(self, source_end_date: str) -> tuple[str, str]:
        """
        Summary:
            複製（新世代）モード移行時の適用開始日と適用終了日を算出します。
        Args:
            source_end_date: str - 複製元レコードの適用終了日。
        Returns:
            tuple[str, str] - (複製後の適用開始日, 複製後の適用終了日)。
        """
        today_str: str = date.today().isoformat()
        cloned_end_date: str = (
            fws_const_master_manager.DEFAULT_END_DATE
            if source_end_date < today_str
            else source_end_date
        )
        return (today_str, cloned_end_date)

    def _reset_tool_tab_form(self) -> None:
        """
        Summary:
            ツール管理タブのフォームを新規登録状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._editing_tool_pk = None
        self._fws_view_master_manager_obj.reset_tool_form(
            self._fws_logic_master_manager_obj.get_next_tool_id(),
            date.today().isoformat(),
            fws_const_master_manager.DEFAULT_END_DATE,
        )

    def _reset_message_tab_form(self) -> None:
        """
        Summary:
            メッセージ管理タブのフォームを新規登録状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._editing_message_pk = None
        filter_tool_id, _, _ = (
            self._fws_view_master_manager_obj.get_message_filter_state()
        )
        default_tool_id: str = (
            filter_tool_id
            if filter_tool_id
            else fws_const_master_manager.COMMON_TOOL_ID
        )
        self._fws_view_master_manager_obj.reset_message_form(
            default_tool_id,
            date.today().isoformat(),
            fws_const_master_manager.DEFAULT_END_DATE,
        )
        prefix: str = self._fws_view_master_manager_obj.get_selected_message_prefix()
        next_message_id: str = self._fws_logic_master_manager_obj.get_next_message_id(
            default_tool_id, prefix
        )
        self._fws_view_master_manager_obj.set_suggested_message_id(next_message_id)
        self._last_msg_auto_id_key = (default_tool_id, prefix)

    def _reset_code_value_tab_form(self) -> None:
        """
        Summary:
            固定値管理タブのフォームを新規登録状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._editing_code_value_pk = None
        filter_tool_id, filter_group_id, _, _ = (
            self._fws_view_master_manager_obj.get_code_value_filter_state()
        )
        default_tool_id: str = (
            filter_tool_id
            if filter_tool_id
            else fws_const_master_manager.COMMON_TOOL_ID
        )
        self._fws_view_master_manager_obj.reset_code_value_form(
            default_tool_id,
            filter_group_id,
            date.today().isoformat(),
            fws_const_master_manager.DEFAULT_END_DATE,
        )
        next_code_id, next_display_order = (
            self._fws_logic_master_manager_obj.get_next_code_value_defaults(
                default_tool_id, filter_group_id
            )
        )
        self._fws_view_master_manager_obj.set_suggested_code_value_defaults(
            next_code_id, next_display_order
        )
        self._last_code_auto_id_key = (default_tool_id, filter_group_id)

    def _execute_validated_operation(self, operation: Callable[[], str]) -> None:
        """
        Summary:
            業務検証例外を捕捉して警告ダイアログ表示へ変換しつつ更新処理を実行します。
        Args:
            operation: Callable[[], str] - 完了時ステータス文言を返す実行処理。
        Returns:
            None - 戻り値なし。
        """
        try:
            status_message: str = operation()
        except fws_exception.FwsValidationError as err:
            fws_gui_util_dialog.show_warning(
                self._fws_logic_master_manager_obj.get_message(
                    fws_const_master_manager.MSG_PARAM_CONFIRM
                ),
                str(err),
                parent=self._fws_view_master_manager_obj,
            )
            return
        if status_message:
            self._fws_view_master_manager_obj.set_status_message(status_message)

    def _save_tool_operation(self) -> str:
        """
        Summary:
            ツールマスタの登録・更新および画面状態同期を実行します。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言。
        """
        is_new: bool = self._editing_tool_pk is None
        data: dict[str, str] = self._fws_view_master_manager_obj.get_tool_form_data()
        self._fws_logic_master_manager_obj.save_tool(
            tool_id=data["tool_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            tool_code=data["tool_code"],
            tool_name=data["tool_name"],
            description=data["description"],
            is_new=is_new,
        )
        self._editing_tool_pk = (data["tool_id"], data["start_date"])
        self._sync_all_tabs()

        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_TOOL
        )
        msg_id: str = (
            fws_const_master_manager.MSG_INFO_REGISTERED
            if is_new
            else fws_const_master_manager.MSG_INFO_UPDATED
        )
        return self._fws_logic_master_manager_obj.get_message(msg_id, [target_label])

    def _retire_tool_operation(self) -> str:
        """
        Summary:
            ツールマスタの廃止確認および実行と画面状態同期を行います。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        if self._editing_tool_pk is None:
            self._show_select_target_warning()
            return ""
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_TOOL
        )
        if not self._confirm_retire(target_label):
            return ""

        self._fws_logic_master_manager_obj.retire_tool(*self._editing_tool_pk)
        self._sync_all_tabs()
        return self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_RETIRED, [target_label]
        )

    def _delete_tool_operation(self) -> str:
        """
        Summary:
            ツールマスタの物理削除確認および実行と画面状態同期を行います。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        if self._editing_tool_pk is None:
            self._show_select_target_warning()
            return ""
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_TOOL
        )
        if not self._confirm_delete(target_label):
            return ""

        self._fws_logic_master_manager_obj.delete_tool(*self._editing_tool_pk)
        self._editing_tool_pk = None
        self._sync_all_tabs()
        self._reset_tool_tab_form()
        return self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_DELETED, [target_label]
        )

    def _save_message_operation(self) -> str:
        """
        Summary:
            メッセージマスタの登録・更新および画面状態同期を実行します。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言。
        """
        is_new: bool = self._editing_message_pk is None
        data: dict[str, str] = self._fws_view_master_manager_obj.get_message_form_data()
        self._fws_logic_master_manager_obj.save_message(
            tool_id=data["tool_id"],
            message_id=data["message_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            message_text=data["message_text"],
            description=data["description"],
            is_new=is_new,
        )
        self._editing_message_pk = (
            data["tool_id"],
            data["message_id"],
            data["start_date"],
        )
        self._sync_all_tabs()

        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_MESSAGE
        )
        msg_id: str = (
            fws_const_master_manager.MSG_INFO_REGISTERED
            if is_new
            else fws_const_master_manager.MSG_INFO_UPDATED
        )
        return self._fws_logic_master_manager_obj.get_message(msg_id, [target_label])

    def _retire_message_operation(self) -> str:
        """
        Summary:
            メッセージマスタの廃止確認および実行と画面状態同期を行います。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        if self._editing_message_pk is None:
            self._show_select_target_warning()
            return ""
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_MESSAGE
        )
        if not self._confirm_retire(target_label):
            return ""

        self._fws_logic_master_manager_obj.retire_message(*self._editing_message_pk)
        self._sync_all_tabs()
        return self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_RETIRED, [target_label]
        )

    def _delete_message_operation(self) -> str:
        """
        Summary:
            メッセージマスタの物理削除確認および実行と画面状態同期を行います。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        if self._editing_message_pk is None:
            self._show_select_target_warning()
            return ""
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_MESSAGE
        )
        if not self._confirm_delete(target_label):
            return ""

        self._fws_logic_master_manager_obj.delete_message(*self._editing_message_pk)
        self._editing_message_pk = None
        self._sync_all_tabs()
        self._reset_message_tab_form()
        return self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_DELETED, [target_label]
        )

    def _save_code_value_operation(self) -> str:
        """
        Summary:
            固定値マスタの登録・更新および画面状態同期を実行します。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言。
        """
        is_new: bool = self._editing_code_value_pk is None
        data: dict[str, str] = (
            self._fws_view_master_manager_obj.get_code_value_form_data()
        )
        self._fws_logic_master_manager_obj.save_code_value(
            tool_id=data["tool_id"],
            code_group_id=data["code_group_id"],
            code_id=data["code_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            display_order_text=data["display_order_text"],
            value_type=data["value_type"],
            value_text=data["value_text"],
            value_display_text=data["value_display_text"],
            description=data["description"],
            is_new=is_new,
        )
        self._editing_code_value_pk = (
            data["tool_id"],
            data["code_group_id"],
            data["code_id"],
            data["start_date"],
        )
        self._apply_current_theme()
        self._sync_all_tabs()

        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_CODE_VALUE
        )
        msg_id: str = (
            fws_const_master_manager.MSG_INFO_REGISTERED
            if is_new
            else fws_const_master_manager.MSG_INFO_UPDATED
        )
        return self._fws_logic_master_manager_obj.get_message(msg_id, [target_label])

    def _retire_code_value_operation(self) -> str:
        """
        Summary:
            固定値マスタの廃止確認および実行と画面状態同期を行います。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        if self._editing_code_value_pk is None:
            self._show_select_target_warning()
            return ""
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_CODE_VALUE
        )
        if not self._confirm_retire(target_label):
            return ""

        self._fws_logic_master_manager_obj.retire_code_value(
            *self._editing_code_value_pk
        )
        self._sync_all_tabs()
        return self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_RETIRED, [target_label]
        )

    def _delete_code_value_operation(self) -> str:
        """
        Summary:
            固定値マスタの物理削除確認および実行と画面状態同期を行います。
        Args:
            なし
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        if self._editing_code_value_pk is None:
            self._show_select_target_warning()
            return ""
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_PARAM_CODE_VALUE
        )
        if not self._confirm_delete(target_label):
            return ""

        self._fws_logic_master_manager_obj.delete_code_value(
            *self._editing_code_value_pk
        )
        self._editing_code_value_pk = None
        self._sync_all_tabs()
        self._reset_code_value_tab_form()
        return self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_DELETED, [target_label]
        )

    def _export_tsv_operation(
        self,
        target_param_id: str,
        export_func: Callable[[Path], int],
    ) -> str:
        """
        Summary:
            保存先ダイアログで選択されたパスへ対象マスタを TSV 出力し完了通知を行います。
        Args:
            target_param_id: str - 対象マスタ種別の埋め込み語句ID。
            export_func: Callable[[Path], int] - 出力先パスを受け取り出力件数を返す処理。
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            target_param_id
        )
        save_path: str = fws_gui_util_dialog.ask_save_as_file(
            title=f"{target_label}のTSV出力",
            filetypes=fws_const_master_manager.TSV_FILE_TYPES,
            defaultextension=fws_const_master_manager.TSV_DEFAULT_EXTENSION,
            parent=self._fws_view_master_manager_obj,
        )
        if not save_path:
            return ""
        exported_count: int = export_func(Path(save_path))
        message_text: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_TSV_EXPORTED,
            [target_label, exported_count],
        )
        fws_gui_util_dialog.show_info(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_PARAM_CONFIRM
            ),
            message_text,
            parent=self._fws_view_master_manager_obj,
        )
        return message_text

    def _import_tsv_operation(
        self,
        target_param_id: str,
        preview_func: Callable[[Path], tuple[int, int]],
        import_func: Callable[[Path], tuple[int, int]],
    ) -> str:
        """
        Summary:
            取込元 TSV を選択・事前検証・確認した上で一括 Upsert と画面再同期を行います。
        Args:
            target_param_id: str - 対象マスタ種別の埋め込み語句ID。
            preview_func: Callable[[Path], tuple[int, int]] - 検証と新規／更新予定件数算出処理。
            import_func: Callable[[Path], tuple[int, int]] - 一括Upsertとキャッシュ再同期処理。
        Returns:
            str - ステータスバー表示文言（キャンセル時は空文字）。
        """
        target_label: str = self._fws_logic_master_manager_obj.get_message(
            target_param_id
        )
        open_path: str = fws_gui_util_dialog.ask_open_file(
            title=f"{target_label}のTSV取込",
            filetypes=fws_const_master_manager.TSV_FILE_TYPES,
            parent=self._fws_view_master_manager_obj,
        )
        if not open_path:
            return ""

        tsv_path: Path = Path(open_path)
        insert_count, update_count = preview_func(tsv_path)
        is_confirmed: bool = fws_gui_util_dialog.ask_yes_no(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_PARAM_CONFIRM
            ),
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_QUESTION_TSV_IMPORT,
                [target_label, insert_count, update_count],
            ),
            parent=self._fws_view_master_manager_obj,
        )
        if not is_confirmed:
            return ""

        inserted_count, updated_count = import_func(tsv_path)
        self._apply_current_theme()
        self._sync_all_tabs()

        message_text: str = self._fws_logic_master_manager_obj.get_message(
            fws_const_master_manager.MSG_INFO_TSV_IMPORTED,
            [target_label, inserted_count, updated_count],
        )
        fws_gui_util_dialog.show_info(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_PARAM_CONFIRM
            ),
            message_text,
            parent=self._fws_view_master_manager_obj,
        )
        return message_text

    def _confirm_retire(self, target_label: str) -> bool:
        """
        Summary:
            廃止確認ダイアログを表示し、ユーザーの承認結果を取得します。
        Args:
            target_label: str - 確認対象のマスタ名称（ツール / メッセージ / 固定値）。
        Returns:
            bool - 承認された場合は True。
        """
        yesterday_str: str = (date.today() - timedelta(days=1)).isoformat()
        return fws_gui_util_dialog.ask_yes_no(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_PARAM_CONFIRM
            ),
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_QUESTION_RETIRE,
                [target_label, yesterday_str],
            ),
            parent=self._fws_view_master_manager_obj,
        )

    def _confirm_delete(self, target_label: str) -> bool:
        """
        Summary:
            物理削除確認ダイアログを表示し、ユーザーの承認結果を取得します。
        Args:
            target_label: str - 確認対象のマスタ名称（ツール / メッセージ / 固定値）。
        Returns:
            bool - 承認された場合は True。
        """
        return fws_gui_util_dialog.ask_yes_no(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_PARAM_CONFIRM
            ),
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_QUESTION_DELETE,
                [target_label],
            ),
            parent=self._fws_view_master_manager_obj,
        )

    def _show_select_target_warning(self) -> None:
        """
        Summary:
            対象行未選択時の警告ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_dialog.show_warning(
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_PARAM_CONFIRM
            ),
            self._fws_logic_master_manager_obj.get_message(
                fws_const_master_manager.MSG_WARN_SELECT_TARGET
            ),
            parent=self._fws_view_master_manager_obj,
        )
    #endregion
#endregion
