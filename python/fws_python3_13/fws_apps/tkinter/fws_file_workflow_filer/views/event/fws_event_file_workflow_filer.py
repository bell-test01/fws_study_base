"""
Summary:
    FWS 3ペインファイルワークフロー メイン画面のイベント制御モジュール。
Description:
    ビジネスロジックおよびメイン画面ビューを統括し、セッション復元・保存、
    ワークフロープリセットの選択・保存・削除、Ctrl+Alt+F5 全体リフレッシュ、
    3ペイン各ルート変更監視・参照元同一ルート時のファイル操作自動制御、
    参照元の一時コピー閲覧起動、段階コピー（左→中央／中央→右）、中央→右の移動、およびバッチ実行・非同期終了監視を制御します。
ScreenName:
    FWS 3ペインファイルワークフロー メイン画面
Attachment:
    なし
Version:
    1.6.0.0
"""

#region imports
from collections.abc import Sequence
from pathlib import Path
import tkinter as tk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_directory_explorer
from fws_lib.gui.widgets import fws_gui_wgt_directory_viewer
from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_file_workflow_filer.businesses.business import (
    fws_business_file_workflow_filer,
)
from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_const_file_workflow_filer
from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_types_file_workflow_filer
from fws_apps.tkinter.fws_file_workflow_filer.views.view import (
    fws_view_file_workflow_filer,
)
from fws_apps.tkinter.fws_file_workflow_filer.views.view.component import (
    fws_view_component_file_workflow_filer_preset_bar,
)
from fws_apps.tkinter.fws_file_workflow_filer.views.view.component import (
    fws_view_component_file_workflow_filer_source_pane,
)
from fws_apps.tkinter.fws_file_workflow_filer.views.view.component import (
    fws_view_component_file_workflow_filer_work_pane,
)
#endregion


#region classes
class FwsEventFileWorkflowFiler:
    """
    Summary:
        FWS 3ペインファイルワークフロー メイン画面のイベントハンドラクラス。
    Description:
        Business 層と View 層を内部で生成・保持し、@on_event デコレータで全ユーザー操作を
        受信して業務処理・非同期バッチ監視・UI 更新を実行します。
    Example:
        fws_event_file_workflow_filer_obj = FwsEventFileWorkflowFiler()
        # -> <FwsEventFileWorkflowFiler object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジックおよびメイン画面ビューを生成し、イベントハンドラを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_file_workflow_filer_obj = FwsEventFileWorkflowFiler()
            # -> <FwsEventFileWorkflowFiler object>
        """
        self._fws_business_file_workflow_filer_obj: (
            fws_business_file_workflow_filer.FwsBusinessFileWorkflowFiler
        ) = fws_business_file_workflow_filer.FwsBusinessFileWorkflowFiler()
        """fws_business_file_workflow_filer.FwsBusinessFileWorkflowFiler - 業務ロジックインスタンス"""
        self._fws_view_file_workflow_filer_obj: (
            fws_view_file_workflow_filer.FwsViewFileWorkflowFiler
        ) = fws_view_file_workflow_filer.FwsViewFileWorkflowFiler()
        """fws_view_file_workflow_filer.FwsViewFileWorkflowFiler - メイン画面ビューインスタンス"""
        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - セッション JSON の main セクション保持辞書"""
        self._running_batches: list[dict[str, Any]] = []
        """list[dict[str, Any]] - 終了監視中の非同期バッチプロセス情報リスト"""
        self._batch_poll_after_id: str | None = None
        """str | None - 非同期バッチ終了監視の after タイマーID"""

        self._fws_view_file_workflow_filer_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッションを復元してメインイベントループを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_file_workflow_filer_obj.start()
            # -> セッション復元後にメインウィンドウが表示される
        """
        self._load_session()
        self._fws_view_file_workflow_filer_obj.mainloop()

    @fws_gui_wgt_window.on_event(
        fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.EVENT_WIN_MAIN_CLOSE
    )
    def win_main_close(self) -> None:
        """
        Summary:
            監視タイマー停止・セッション保存・ロガー解放を行った上で画面を破棄して終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メインウィンドウの閉じるボタン押下 - バッチ監視タイマーを停止し、現在状態を保存して終了する。
        """
        self._cancel_batch_poll()
        try:
            self._save_session()
        except Exception as err:
            error_message: str = f"セッション保存に失敗しました: {err}"
            fws_const_file_workflow_filer.APP_LOGGER.output_error(error_message)
            fws_gui_util_dialog.show_error(
                fws_const_file_workflow_filer.WINDOW_TITLE,
                error_message,
                parent=self._fws_view_file_workflow_filer_obj,
            )
        finally:
            try:
                fws_const_file_workflow_filer.APP_LOGGER.close()
            finally:
                self._fws_view_file_workflow_filer_obj.destroy()

    @fws_gui_wgt_window.on_event(
        fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に共通マスタ・フォント・テーマ・全3ペインツリーを再読み込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 キー押下 - 共通マスタ・テーマ・有効な全3ペインのツリーが再読み込みされる。
        """
        try:
            fws_common_master.initialize(
                fws_const_file_workflow_filer.FWS_APP_PATHS.path_master_common_db,
                fws_const_file_workflow_filer.APP_TOOL_ID,
            )
            fws_const_file_workflow_filer.reload_master_values()
            preview_limit: int = (
                fws_const_file_workflow_filer.CONFIRM_DIALOG_MAX_PREVIEW_ITEMS
            )
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.set_confirm_preview_limit_all(
                preview_limit
            )
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj.fws_directory_viewer_obj.set_confirm_preview_limit(
                preview_limit
            )
            self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj.fws_directory_viewer_obj.set_confirm_preview_limit(
                preview_limit
            )
            self._fws_view_file_workflow_filer_obj.refresh_font_and_theme()
            self._reload_preset_names()

            invalid_root_dirs: list[str] = (
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.refresh_all_dirtrees(
                    preserve_state=True
                )
            )
            fws_directory_explorers: tuple[
                fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
                ...,
            ] = (
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj,
                self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj,
            )
            for fws_directory_explorer_obj in fws_directory_explorers:
                current_root: str = fws_directory_explorer_obj.get_root_dir()
                if current_root and not fws_directory_explorer_obj.refresh(
                    preserve_state=True
                ):
                    invalid_root_dirs.append(current_root)
            if invalid_root_dirs:
                self._sync_protected_file_operations()
                self._notify_warning(
                    fws_const_file_workflow_filer.MSG_WARN_ROOT_DIR_INVALID,
                    [invalid_root_dirs[0]],
                )
                return
            self._notify_info(fws_const_file_workflow_filer.MSG_INFO_REFRESHED)
            # 新規に同一ルートが検出されたときのみ完了通知を警告で上書きする
            self._sync_protected_file_operations()
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_REFRESH_FAILED,
                [str(err)],
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar.EVENT_CMB_PRESET_SELECT
    )
    def cmb_preset_select(self) -> None:
        """
        Summary:
            フローコンボボックス項目選択時にプリセットを読み込んで3ペインとバッチパスへ反映します。
        Description:
            選択名のプリセットを DB から取得し、3ペイン各ルートとバッチパスへ設定します。
            保存済みルートに不存在ディレクトリが含まれる場合は警告し、通知後に保護状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            フローコンボボックスから項目を選択 - 3ペインおよびバッチパスがプリセット内容へ切り替わる。
        """
        fws_view_component_file_workflow_filer_preset_bar_obj: (
            fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_preset_bar_obj
        preset_name: str = (
            fws_view_component_file_workflow_filer_preset_bar_obj.get_preset_name()
        )
        try:
            preset: fws_types_file_workflow_filer.FwsWorkflowPreset | None = (
                self._fws_business_file_workflow_filer_obj.get_preset(preset_name)
            )
            if preset is None:
                self._reload_preset_names()
                self._notify_warning(
                    fws_const_file_workflow_filer.MSG_WARN_PRESET_NOT_FOUND,
                    [preset_name],
                )
                return

            fws_view_component_file_workflow_filer_source_pane_obj: (
                fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane
            ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj
            fws_directory_explorer_work_obj: (
                fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
            ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj
            fws_directory_explorer_dest_obj: (
                fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
            ) = self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj

            fws_view_component_file_workflow_filer_source_pane_obj.set_source_blocks_data(
                preset["source_blocks"]
            )
            self._apply_explorer_view_state(
                fws_directory_explorer_work_obj,
                preset["work_root_dir"],
                preset["work_sort_column"],
                preset["work_sort_descending"],
                preset["work_search_query"],
                preset["work_search_target"],
            )
            self._apply_explorer_view_state(
                fws_directory_explorer_dest_obj,
                preset["dest_root_dir"],
                preset["dest_sort_column"],
                preset["dest_sort_descending"],
                preset["dest_search_query"],
                preset["dest_search_target"],
            )
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.set_batch_file_path(
                preset["batch_file_path"]
            )

            dirtree_type: str = (
                fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.DIRTREE.value
            )
            candidate_dirs: list[str] = [
                block["target_value"]
                for block in preset["source_blocks"]
                if block["block_type"] == dirtree_type
            ]
            candidate_dirs.extend(
                (preset["work_root_dir"], preset["dest_root_dir"])
            )
            invalid_dirs: list[str] = [
                path_str
                for path_str in candidate_dirs
                if path_str and not Path(path_str).is_dir()
            ]
            if invalid_dirs:
                self._notify_warning(
                    fws_const_file_workflow_filer.MSG_WARN_PRESET_LOADED_WITH_INVALID_DIRS,
                    [preset_name, ", ".join(invalid_dirs)],
                )
            else:
                self._notify_info(
                    fws_const_file_workflow_filer.MSG_INFO_PRESET_LOADED,
                    [preset_name],
                )
            # 同一ルート検出時の自動無効化警告を完了通知で上書きしないよう通知後に同期する
            self._sync_protected_file_operations()
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_PRESET_OPERATION_FAILED,
                [str(err)],
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar.EVENT_BTN_PRESET_SAVE_CLICK
    )
    def btn_preset_save_click(self) -> None:
        """
        Summary:
            フロー保存ボタン押下時に現在の3ペインルートとバッチパスをDBへ保存します。
        Description:
            未入力時は警告し、同名プリセット既存時は上書き確認ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            フロー保存ボタンクリック - 現在の画面状態がプリセットとして保存され候補一覧が更新される。
        """
        fws_view_component_file_workflow_filer_preset_bar_obj: (
            fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_preset_bar_obj
        preset_name: str = (
            fws_view_component_file_workflow_filer_preset_bar_obj.get_preset_name()
        )
        if not preset_name:
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_PRESET_NAME_EMPTY
            )
            return

        try:
            if (
                self._fws_business_file_workflow_filer_obj.get_preset(preset_name)
                is not None
            ):
                confirm_message: str = fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_CONFIRM_PRESET_OVERWRITE,
                    [preset_name],
                )
                if not fws_gui_util_dialog.ask_yes_no(
                    fws_const_file_workflow_filer.WINDOW_TITLE,
                    confirm_message,
                    parent=self._fws_view_file_workflow_filer_obj,
                ):
                    return

            (
                work_sort_column,
                work_sort_descending,
                work_search_query,
                work_search_target,
            ) = self._get_explorer_view_state(
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj
            )
            (
                dest_sort_column,
                dest_sort_descending,
                dest_search_query,
                dest_search_target,
            ) = self._get_explorer_view_state(
                self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj
            )
            saved_name: str = self._fws_business_file_workflow_filer_obj.save_preset(
                preset_name,
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_source_blocks_data(),
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj.get_root_dir(),
                self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj.get_root_dir(),
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.get_batch_file_path(),
                work_sort_column,
                work_sort_descending,
                work_search_query,
                work_search_target,
                dest_sort_column,
                dest_sort_descending,
                dest_search_query,
                dest_search_target,
            )
            self._reload_preset_names()
            fws_view_component_file_workflow_filer_preset_bar_obj.set_preset_name(
                saved_name
            )
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_PRESET_SAVED,
                [saved_name],
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_PRESET_OPERATION_FAILED,
                [str(err)],
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar.EVENT_BTN_PRESET_DELETE_CLICK
    )
    def btn_preset_delete_click(self) -> None:
        """
        Summary:
            フロー削除ボタン押下時に確認の上で指定プリセットをDBから削除します。
        Description:
            削除成功時はコンボボックス候補を再読込し選択欄のみクリアします（3ペイン表示は維持）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            フロー削除ボタンクリック - 確認後に該当プリセットが削除され候補一覧が更新される。
        """
        fws_view_component_file_workflow_filer_preset_bar_obj: (
            fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_preset_bar_obj
        preset_name: str = (
            fws_view_component_file_workflow_filer_preset_bar_obj.get_preset_name()
        )
        if not preset_name:
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_PRESET_NAME_EMPTY
            )
            return

        try:
            if (
                self._fws_business_file_workflow_filer_obj.get_preset(preset_name)
                is None
            ):
                self._notify_warning(
                    fws_const_file_workflow_filer.MSG_WARN_PRESET_NOT_FOUND,
                    [preset_name],
                )
                return

            confirm_message: str = fws_const_file_workflow_filer.get_message(
                fws_const_file_workflow_filer.MSG_CONFIRM_PRESET_DELETE,
                [preset_name],
            )
            if not fws_gui_util_dialog.ask_yes_no(
                fws_const_file_workflow_filer.WINDOW_TITLE,
                confirm_message,
                parent=self._fws_view_file_workflow_filer_obj,
            ):
                return

            self._fws_business_file_workflow_filer_obj.delete_preset(preset_name)
            self._reload_preset_names()
            fws_view_component_file_workflow_filer_preset_bar_obj.set_preset_name("")
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_PRESET_DELETED,
                [preset_name],
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_PRESET_OPERATION_FAILED,
                [str(err)],
            )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_explorer.FwsDirectoryExplorer.EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE,
        scope=fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.SCOPE_SOURCE,
    )
    def ent_source_directory_explorer_root_change(
        self,
        root_dir: str,
        is_valid: bool,
    ) -> None:
        """
        Summary:
            参照元（左ペイン）ルートディレクトリ変更確定時の検証結果を受け取ります。
        Args:
            root_dir: str - 通知されたルートディレクトリパス文字列。
            is_valid: bool - 実在フォルダとして検証成功した場合は True。
        Returns:
            None - 戻り値なし。
        UserAction:
            参照元ルート入力確定・フォーカス喪失・参照選択 - 無効なら警告し、参照元との同一ルート判定に応じて操作可否を同期する。
        """
        self._handle_pane_root_change(
            None,
            root_dir,
            is_valid,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane.EVENT_SOURCE_BLOCKS_CHANGE
    )
    def source_blocks_change(self) -> None:
        """
        Summary:
            参照元ブロック構成変更時に保護対象のファイル操作可否を再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            参照元ブロックの追加・削除・並び替え - 保護ルート判定が最新状態へ再同期される。
        """
        self._sync_protected_file_operations()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_hyperlink.FwsHyperlink.EVENT_TXT_HYPERLINK_CLICK,
        scope=fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.SCOPE_SOURCE,
    )
    def txt_source_hyperlink_click(self, url: str) -> None:
        """
        Summary:
            参照元ハイパーリンククリック時に OS 既定アプリ／ブラウザで URL またはパスを開きます。
        Args:
            url: str - クリックされた遷移先 URL またはパス文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            参照元ハイパーリンクをクリック - 指定 URL またはパスが既定アプリで開かれる。
        """
        try:
            fws_process.open_url(url)
        except Exception as err:
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_OPEN_FAILED,
                [f"{url} ({err})"],
            )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_FILE_DOUBLE_CLICK,
        scope=fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.SCOPE_SOURCE,
    )
    def trv_source_file_double_click(self, file_path: str) -> None:
        """
        Summary:
            参照元（左ペイン）のファイルダブルクリック時に一時コピーを作成して OS 起動します。
        Description:
            原本の変更・ロック競合を避けるため、dir_app_tmp 配下へタイムスタンプ付き一時コピーを
            作成してから OS 既定アプリケーションで閲覧起動します。
        Args:
            file_path: str - ダブルクリックされた参照元ファイルパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            左ペインのファイルをダブルクリック - 一時コピーが作成され、OS 既定アプリで開かれる。
        """
        try:
            preview_path: Path = (
                self._fws_business_file_workflow_filer_obj.create_readonly_preview_copy(
                    file_path,
                    fws_const_file_workflow_filer.FWS_APP_PATHS.dir_app_tmp,
                )
            )
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_PREVIEW_COPY_FAILED,
                [str(err)],
            )
            return

        try:
            fws_process.open_by_os(preview_path)
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_PREVIEW_OPENED,
                [str(preview_path)],
            )
        except Exception as err:
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_OPEN_FAILED,
                [f"{preview_path} ({err})"],
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane.EVENT_BTN_COPY_TO_WORK_CLICK
    )
    def btn_copy_to_work_click(self, source_selected_paths: list[str]) -> None:
        """
        Summary:
            参照元（左ペイン）ブロックの選択項目を作業領域（中央ペイン）へコピーします。
        Args:
            source_selected_paths: list[str] - コピー元ツリーブロックで選択中のパスリスト。
        Returns:
            None - 戻り値なし。
        UserAction:
            「中央へコピー →」ボタンクリック - 安全検証および確認ダイアログ承認後に中央ペインへコピーされる。
        """
        fws_directory_explorer_work_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj
        protected_source_roots: list[str] = (
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_all_dirtree_root_dirs()
        )
        self._execute_copy_between_panes(
            source_selected_paths,
            fws_directory_explorer_work_obj,
            protected_source_roots,
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_explorer.FwsDirectoryExplorer.EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE,
        scope=fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.SCOPE_WORK,
    )
    def ent_work_directory_explorer_root_change(
        self,
        root_dir: str,
        is_valid: bool,
    ) -> None:
        """
        Summary:
            作業領域（中央ペイン）ルートディレクトリ変更確定時の検証結果を受け取ります。
        Args:
            root_dir: str - 通知されたルートディレクトリパス文字列。
            is_valid: bool - 実在フォルダとして検証成功した場合は True。
        Returns:
            None - 戻り値なし。
        UserAction:
            作業領域ルート入力確定・フォーカス喪失・参照選択 - 無効なら警告し、参照元との同一ルート判定に応じて操作可否を同期する。
        """
        self._handle_pane_root_change(
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj,
            root_dir,
            is_valid,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane.EVENT_BTN_BROWSE_BATCH_CLICK
    )
    def btn_browse_batch_click(self) -> None:
        """
        Summary:
            バッチ参照ボタン押下時に実行対象ファイル（共通マスタ GC0002 / GC0003、既定 .bat / .cmd / .vbs / .vbe）の選択ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            バッチ参照ボタンクリック - 選択したバッチ／VBSファイルパスが入力欄へ反映される。
        """
        fws_view_component_file_workflow_filer_work_pane_obj: (
            fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj
        current_batch: str = (
            fws_view_component_file_workflow_filer_work_pane_obj.get_batch_file_path()
        )
        work_root: str = (
            fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj.fws_directory_viewer_obj.get_root_dir()
        )
        initial_dir: str | None = None
        if current_batch and Path(current_batch).parent.is_dir():
            initial_dir = str(Path(current_batch).parent)
        elif work_root and Path(work_root).is_dir():
            initial_dir = work_root

        filetypes_list: list[tuple[str, str]] = []
        if fws_const_file_workflow_filer.SUPPORTED_BATCH_EXTENSIONS:
            filetypes_list.append(
                (
                    "実行対象ファイル",
                    " ".join(
                        f"*{ext}"
                        for ext in fws_const_file_workflow_filer.SUPPORTED_BATCH_EXTENSIONS
                    ),
                )
            )
        if fws_const_file_workflow_filer.CMD_BATCH_EXTENSIONS:
            filetypes_list.append(
                (
                    "CMD バッチ",
                    " ".join(
                        f"*{ext}"
                        for ext in fws_const_file_workflow_filer.CMD_BATCH_EXTENSIONS
                    ),
                )
            )
        if fws_const_file_workflow_filer.WSCRIPT_BATCH_EXTENSIONS:
            filetypes_list.append(
                (
                    "WScript",
                    " ".join(
                        f"*{ext}"
                        for ext in fws_const_file_workflow_filer.WSCRIPT_BATCH_EXTENSIONS
                    ),
                )
            )
        filetypes_list.append(("すべてのファイル", "*.*"))

        selected_file: str = fws_gui_util_dialog.ask_open_file(
            "実行バッチファイル選択",
            filetypes=tuple(filetypes_list),
            initialdir=initial_dir,
            parent=self._fws_view_file_workflow_filer_obj,
        )
        if not selected_file:
            return
        fws_view_component_file_workflow_filer_work_pane_obj.set_batch_file_path(
            str(Path(selected_file).resolve())
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane.EVENT_BTN_RUN_BATCH_CLICK
    )
    def btn_run_batch_click(self) -> None:
        """
        Summary:
            バッチ実行ボタン押下時に安全検証を行い、GC0003（既定 .vbs / .vbe）は同期実行、GC0002（既定 .bat / .cmd）は非同期起動・終了監視します。
        Description:
            起動計画の wait_for_exit に応じて実行方式を切り替えます。
            GC0003（既定 .vbs / .vbe）の同期実行では開始通知の即時描画後に run_batch_sync() で完了まで待機し、
            終了後に中央ペインを更新して結果を通知します。
            GC0002（既定 .bat / .cmd）の非同期実行では専用コンソールで起動し、after() ポーリングで終了を検知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            バッチ実行ボタンクリック - GC0003（既定 .vbs / .vbe）は完了まで待機し、GC0002（既定 .bat / .cmd）は専用コンソールで起動して終了検知時に中央ペインが自動更新される。
        """
        fws_view_component_file_workflow_filer_work_pane_obj: (
            fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj
        fws_directory_viewer_work_obj: (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        ) = fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj.fws_directory_viewer_obj
        protected_source_roots: list[str] = (
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_all_dirtree_root_dirs()
        )

        try:
            plan: fws_types_file_workflow_filer.FwsBatchLaunchPlan = (
                self._fws_business_file_workflow_filer_obj.build_batch_launch_plan(
                    fws_view_component_file_workflow_filer_work_pane_obj.get_batch_file_path(),
                    fws_directory_viewer_work_obj.get_selected_path(),
                    fws_directory_viewer_work_obj.get_root_dir(),
                    protected_source_roots,
                )
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return

        if plan["wait_for_exit"]:
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_BATCH_STARTED,
                [Path(plan["batch_path"]).name, plan["cwd"]],
            )
            # 同期待機に入る前に開始通知のステータスバー表示を確定反映する
            self._fws_view_file_workflow_filer_obj.update_idletasks()
            try:
                returncode: int = (
                    self._fws_business_file_workflow_filer_obj.run_batch_sync(plan)
                )
            except Exception as err:
                self._notify_error(
                    fws_const_file_workflow_filer.MSG_ERR_BATCH_LAUNCH_FAILED,
                    [str(err)],
                )
                return

            work_root: str = fws_directory_viewer_work_obj.get_root_dir()
            if work_root and Path(work_root).is_dir():
                fws_directory_viewer_work_obj.refresh(preserve_state=True)
            self._notify_batch_result(plan["batch_path"], returncode)
            return

        try:
            process_obj = self._fws_business_file_workflow_filer_obj.launch_batch(plan)
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_BATCH_LAUNCH_FAILED,
                [str(err)],
            )
            return

        self._running_batches.append(
            {
                "process": process_obj,
                "batch_path": plan["batch_path"],
            }
        )
        self._notify_info(
            fws_const_file_workflow_filer.MSG_INFO_BATCH_STARTED,
            [Path(plan["batch_path"]).name, plan["cwd"]],
        )
        self._schedule_batch_poll()

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane.EVENT_BTN_COPY_TO_DEST_CLICK
    )
    def btn_copy_to_dest_click(self) -> None:
        """
        Summary:
            作業領域（中央ペイン）の選択項目を出力先（右ペイン）へコピーします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            「右へコピー →」ボタンクリック - 安全検証および確認ダイアログ承認後に右ペインへコピーされる。
        """
        fws_directory_explorer_work_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj
        fws_directory_explorer_dest_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        ) = self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj
        protected_source_roots: list[str] = (
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_all_dirtree_root_dirs()
        )
        self._execute_copy_between_panes(
            fws_directory_explorer_work_obj.fws_directory_viewer_obj.get_selected_paths(),
            fws_directory_explorer_dest_obj,
            protected_source_roots,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane.EVENT_BTN_MOVE_TO_DEST_CLICK
    )
    def btn_move_to_dest_click(self) -> None:
        """
        Summary:
            作業領域（中央ペイン）の選択項目を出力先（右ペイン）へ移動します（コピー完了後に移動元を削除）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            「右へ移動 →」ボタンクリック - 安全検証および確認ダイアログ承認後に右ペインへコピーし、完了後に移動元を削除する。
        """
        fws_directory_viewer_work_obj: (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj.fws_directory_viewer_obj
        fws_directory_viewer_dest_obj: (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        ) = self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj.fws_directory_viewer_obj
        work_root: str = fws_directory_viewer_work_obj.get_root_dir()
        dest_root: str = fws_directory_viewer_dest_obj.get_root_dir()
        protected_source_roots: list[str] = (
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_all_dirtree_root_dirs()
        )

        try:
            plans: list[fws_types_file_workflow_filer.FwsCopyPlan] = (
                self._fws_business_file_workflow_filer_obj.build_move_plans(
                    fws_directory_viewer_work_obj.get_selected_paths(),
                    work_root,
                    fws_directory_viewer_dest_obj.get_primary_selected_path(),
                    dest_root,
                    protected_source_roots,
                )
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return

        confirm_message: str = self._build_transfer_confirm_message(
            plans,
            fws_const_file_workflow_filer.MSG_CONFIRM_MOVE,
            fws_const_file_workflow_filer.MSG_CONFIRM_MOVE_OVERWRITE,
            fws_const_file_workflow_filer.MSG_CONFIRM_MOVE_MULTI,
            fws_const_file_workflow_filer.MSG_CONFIRM_MOVE_MULTI_OVERWRITE,
        )
        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_file_workflow_filer.WINDOW_TITLE,
            confirm_message,
            parent=self._fws_view_file_workflow_filer_obj,
        ):
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_MOVE_CANCELED
            )
            return

        # ステップ1: コピー完了まで移動元を保持するため先にコピーを実行する
        try:
            results: list[fws_types_file_workflow_filer.FwsCopyResult] = (
                self._fws_business_file_workflow_filer_obj.execute_copy_plans(
                    plans,
                    protected_source_roots,
                    dest_root,
                )
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_MOVE_FAILED,
                [str(err)],
            )
            return

        # ステップ2: コピー成功後に移動元を削除する（失敗時は両ペイン更新の上で部分完了エラーを通知）
        try:
            self._fws_business_file_workflow_filer_obj.delete_moved_sources(
                plans,
                work_root,
                protected_source_roots,
            )
        except Exception as err:
            fws_directory_viewer_dest_obj.refresh(preserve_state=True)
            fws_directory_viewer_work_obj.refresh(preserve_state=True)
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_MOVE_DELETE_FAILED,
                [str(err)],
            )
            return

        # ステップ3: 右ペイン・中央ペインを更新して完了通知を表示する
        fws_directory_viewer_dest_obj.refresh(preserve_state=True)
        fws_directory_viewer_work_obj.refresh(preserve_state=True)
        if len(results) == 1:
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_MOVE_COMPLETED,
                [results[0]["source_path"], results[0]["dest_path"]],
            )
        else:
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_MOVE_MULTI_COMPLETED,
                [len(results), plans[0]["dest_dir"]],
            )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_explorer.FwsDirectoryExplorer.EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE,
        scope=fws_view_file_workflow_filer.FwsViewFileWorkflowFiler.SCOPE_DEST,
    )
    def ent_dest_directory_explorer_root_change(
        self,
        root_dir: str,
        is_valid: bool,
    ) -> None:
        """
        Summary:
            出力先（右ペイン）ルートディレクトリ変更確定時の検証結果を受け取ります。
        Args:
            root_dir: str - 通知されたルートディレクトリパス文字列。
            is_valid: bool - 実在フォルダとして検証成功した場合は True。
        Returns:
            None - 戻り値なし。
        UserAction:
            出力先ルート入力確定・フォーカス喪失・参照選択 - 無効なら警告し、参照元との同一ルート判定に応じて操作可否を同期する。
        """
        self._handle_pane_root_change(
            self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj,
            root_dir,
            is_valid,
        )
    #endregion

    #region Private Methods
    def _reload_preset_names(self) -> list[str]:
        """
        Summary:
            DB からプリセット名一覧を取得し、フローコンボボックスの候補一覧を更新します。
        Args:
            なし
        Returns:
            list[str] - 取得したプリセット名一覧。
        """
        preset_names: list[str] = (
            self._fws_business_file_workflow_filer_obj.list_preset_names()
        )
        self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_preset_bar_obj.set_preset_names(
            preset_names
        )
        return preset_names

    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON から画面状態・選択中フロー名・3ペインルート・バッチファイルパスを復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = self._fws_business_file_workflow_filer_obj.load_session()
        preset_names: list[str] = self._reload_preset_names()
        saved_preset_name: Any = self._session_data.get(
            fws_const_file_workflow_filer.SESSION_KEY_SELECTED_PRESET_NAME
        )
        # DB に実在するプリセット名のみコンボボックスの表示値として復元する
        if isinstance(saved_preset_name, str) and saved_preset_name in preset_names:
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_preset_bar_obj.set_preset_name(
                saved_preset_name
            )
        self._fws_view_file_workflow_filer_obj.set_window_size(
            self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_WINDOW_WIDTH
            ),
            self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_WINDOW_HEIGHT
            ),
        )
        self._fws_view_file_workflow_filer_obj.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_DARK_MODE
            ),
            topmost=self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_TOPMOST
            ),
            alpha=self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_ALPHA
            ),
            font_size=self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_FONT_SIZE
            ),
        )
        self._fws_view_file_workflow_filer_obj.fws_paned_window_main_obj.set_sash_positions(
            self._session_data.get(
                fws_const_file_workflow_filer.SESSION_KEY_MAIN_SASH_POSITIONS
            )
        )

        fws_view_component_file_workflow_filer_source_pane_obj: (
            fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj
        if (
            fws_const_file_workflow_filer.SESSION_KEY_SOURCE_BLOCKS
            in self._session_data
        ):
            saved_blocks: list[fws_types_file_workflow_filer.FwsSourceBlock] = (
                self._fws_business_file_workflow_filer_obj.normalize_source_blocks(
                    self._session_data[
                        fws_const_file_workflow_filer.SESSION_KEY_SOURCE_BLOCKS
                    ]
                )
            )
            fws_view_component_file_workflow_filer_source_pane_obj.set_source_blocks_data(
                saved_blocks
            )
        else:
            # 初回起動時（キー未存在）のみ空のツリーブロックを1件用意する
            fws_view_component_file_workflow_filer_source_pane_obj.add_dirtree_block()

        # 保存済みルートが実在ディレクトリの場合のみ反映し、未設定・未存在時は空欄のまま表示状態を復元する
        pane_session_specs: tuple[
            tuple[
                fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
                str,
                str,
                str,
                str,
                str,
            ],
            ...,
        ] = (
            (
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj,
                fws_const_file_workflow_filer.SESSION_KEY_WORK_ROOT_DIR,
                fws_const_file_workflow_filer.SESSION_KEY_WORK_SORT_COLUMN,
                fws_const_file_workflow_filer.SESSION_KEY_WORK_SORT_DESCENDING,
                fws_const_file_workflow_filer.SESSION_KEY_WORK_SEARCH_QUERY,
                fws_const_file_workflow_filer.SESSION_KEY_WORK_SEARCH_TARGET,
            ),
            (
                self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj,
                fws_const_file_workflow_filer.SESSION_KEY_DEST_ROOT_DIR,
                fws_const_file_workflow_filer.SESSION_KEY_DEST_SORT_COLUMN,
                fws_const_file_workflow_filer.SESSION_KEY_DEST_SORT_DESCENDING,
                fws_const_file_workflow_filer.SESSION_KEY_DEST_SEARCH_QUERY,
                fws_const_file_workflow_filer.SESSION_KEY_DEST_SEARCH_TARGET,
            ),
        )
        for (
            fws_directory_explorer_obj,
            root_key,
            sort_col_key,
            sort_desc_key,
            search_query_key,
            search_target_key,
        ) in pane_session_specs:
            saved_dir: Any = self._session_data.get(root_key)
            valid_root_dir: str = (
                saved_dir
                if isinstance(saved_dir, str)
                and saved_dir
                and Path(saved_dir).is_dir()
                else ""
            )
            self._apply_explorer_view_state(
                fws_directory_explorer_obj,
                valid_root_dir,
                self._session_data.get(sort_col_key, "NAME"),
                self._session_data.get(sort_desc_key, False),
                self._session_data.get(search_query_key, ""),
                self._session_data.get(search_target_key, "BOTH"),
            )

        saved_batch: Any = self._session_data.get(
            fws_const_file_workflow_filer.SESSION_KEY_BATCH_FILE_PATH
        )
        if isinstance(saved_batch, str) and saved_batch.strip():
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.set_batch_file_path(
                saved_batch.strip()
            )
        self._sync_protected_file_operations()

    def _save_session(self) -> None:
        """
        Summary:
            通常ウィンドウサイズ・制御バー状態・正数サッシュ位置・各ペインパスを保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = (
            self._fws_view_file_workflow_filer_obj.get_normal_window_size()
        )
        if normal_size is not None:
            (
                self._session_data[
                    fws_const_file_workflow_filer.SESSION_KEY_WINDOW_WIDTH
                ],
                self._session_data[
                    fws_const_file_workflow_filer.SESSION_KEY_WINDOW_HEIGHT
                ],
            ) = normal_size

        control_state: dict[str, Any] = (
            self._fws_view_file_workflow_filer_obj.fws_window_control_bar_obj.get_state()
        )
        self._session_data[fws_const_file_workflow_filer.SESSION_KEY_TOPMOST] = (
            control_state["topmost"]
        )
        self._session_data[fws_const_file_workflow_filer.SESSION_KEY_ALPHA] = (
            control_state["alpha"]
        )
        self._session_data[fws_const_file_workflow_filer.SESSION_KEY_DARK_MODE] = (
            control_state["dark_mode"]
        )
        self._session_data[fws_const_file_workflow_filer.SESSION_KEY_FONT_SIZE] = (
            control_state["font_size"]
        )

        # 未描画時の 0 や負値で前回有効なサッシュ位置を上書きしないよう全正数時のみ保存する
        main_sash_positions: list[int] = (
            self._fws_view_file_workflow_filer_obj.fws_paned_window_main_obj.get_sash_positions()
        )
        if main_sash_positions and all(pos > 0 for pos in main_sash_positions):
            self._session_data[
                fws_const_file_workflow_filer.SESSION_KEY_MAIN_SASH_POSITIONS
            ] = main_sash_positions

        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_SOURCE_BLOCKS
        ] = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_source_blocks_data()
        fws_directory_explorer_work_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj
        fws_directory_explorer_dest_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        ) = self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj
        (
            work_sort_column,
            work_sort_descending,
            work_search_query,
            work_search_target,
        ) = self._get_explorer_view_state(fws_directory_explorer_work_obj)
        (
            dest_sort_column,
            dest_sort_descending,
            dest_search_query,
            dest_search_target,
        ) = self._get_explorer_view_state(fws_directory_explorer_dest_obj)

        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_WORK_ROOT_DIR
        ] = fws_directory_explorer_work_obj.get_root_dir()
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_WORK_SORT_COLUMN
        ] = work_sort_column
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_WORK_SORT_DESCENDING
        ] = work_sort_descending
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_WORK_SEARCH_QUERY
        ] = work_search_query
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_WORK_SEARCH_TARGET
        ] = work_search_target

        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_DEST_ROOT_DIR
        ] = fws_directory_explorer_dest_obj.get_root_dir()
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_DEST_SORT_COLUMN
        ] = dest_sort_column
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_DEST_SORT_DESCENDING
        ] = dest_sort_descending
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_DEST_SEARCH_QUERY
        ] = dest_search_query
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_DEST_SEARCH_TARGET
        ] = dest_search_target
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_BATCH_FILE_PATH
        ] = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.get_batch_file_path()
        self._session_data[
            fws_const_file_workflow_filer.SESSION_KEY_SELECTED_PRESET_NAME
        ] = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_preset_bar_obj.get_preset_name()

        self._fws_business_file_workflow_filer_obj.save_session(self._session_data)

    def _handle_pane_root_change(
        self,
        fws_directory_explorer_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer | None
        ),
        root_dir: str,
        is_valid: bool,
    ) -> None:
        """
        Summary:
            いずれかのペインのルート変更通知を受け、参照元同一ルート保護の同期と無効パス警告を行います。
        Args:
            fws_directory_explorer_obj: FwsDirectoryExplorer | None - ルート変更が発生した対象エクスプローラ（参照元ブロック時は None）。
            root_dir: str - 通知されたルートディレクトリパス文字列。
            is_valid: bool - 実在フォルダとして検証成功した場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not is_valid:
            # 無効パス設定で参照元がクリアされた場合も先に保護状態を最新化する
            self._sync_protected_file_operations()
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_ROOT_DIR_INVALID,
                [root_dir],
            )
            return
        self._sync_protected_file_operations(
            changed_explorer_obj=fws_directory_explorer_obj
        )

    def _sync_protected_file_operations(
        self,
        changed_explorer_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer | None
        ) = None,
    ) -> None:
        """
        Summary:
            参照元（左ペイン）ルートと同一ディレクトリの作業領域・出力先のファイル操作を自動無効化します。
        Description:
            親子包含関係は許可し、完全一致の場合のみファイル操作を無効化します。
            同一状態が解消された場合はファイル操作を自動で有効へ復帰させます。
            既に無効化済みのペインへの再警告は、そのペイン自身が変更された場合を除き抑止します。
        Args:
            changed_explorer_obj: FwsDirectoryExplorer | None - 直前に有効ルートへ変更されたエクスプローラ。既定値は None。
        Returns:
            None - 戻り値なし。
        """
        source_roots: list[str] = (
            self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_source_pane_obj.get_all_dirtree_root_dirs()
        )
        writable_panes: tuple[
            tuple[str, fws_gui_wgt_directory_explorer.FwsDirectoryExplorer],
            ...,
        ] = (
            (
                "作業領域",
                self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj,
            ),
            (
                "出力先",
                self._fws_view_file_workflow_filer_obj.fws_directory_explorer_dest_obj,
            ),
        )
        for pane_label, fws_directory_explorer_obj in writable_panes:
            pane_root: str = (
                fws_directory_explorer_obj.fws_directory_viewer_obj.get_root_dir()
            )
            is_same_dir: bool = (
                self._fws_business_file_workflow_filer_obj.is_same_protected_dir(
                    pane_root,
                    source_roots,
                )
            )
            desired_enabled: bool = not is_same_dir
            was_enabled: bool = (
                fws_directory_explorer_obj.fws_directory_viewer_obj.get_file_operations()
            )
            # 状態変化時のみツールバー・コンテキストメニューを再構築する
            if was_enabled != desired_enabled:
                fws_directory_explorer_obj.fws_directory_viewer_obj.set_file_operations(
                    desired_enabled
                )
            # 新規に無効化された瞬間、または同一ルート状態のペイン自身が操作された時のみ警告し、他ペイン操作時の再警告を抑止する
            if is_same_dir and (
                was_enabled or changed_explorer_obj is fws_directory_explorer_obj
            ):
                self._notify_warning(
                    fws_const_file_workflow_filer.MSG_WARN_FILE_OPS_DISABLED_PROTECTED,
                    [pane_label, pane_root],
                )

    def _apply_explorer_view_state(
        self,
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
        root_dir: str,
        sort_column: Any,
        sort_descending: Any,
        search_query: Any,
        search_target: Any,
    ) -> None:
        """
        Summary:
            エクスプローラのソート状態・ルートディレクトリ・検索対象・検索クエリを規定順で復元します。
        Args:
            fws_directory_explorer_obj: FwsDirectoryExplorer - 復元対象エクスプローラ。
            root_dir: str - 復元するルートディレクトリパス。
            sort_column: Any - ソート列識別子。
            sort_descending: Any - 降順ソートフラグ。
            search_query: Any - 検索クエリ文字列。
            search_target: Any - 検索対象区分。
        Returns:
            None - 戻り値なし。
        """
        fws_directory_viewer_obj: (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        ) = fws_directory_explorer_obj.fws_directory_viewer_obj
        normalized_sort_col: str = (
            self._fws_business_file_workflow_filer_obj.normalize_sort_column(
                sort_column
            )
        )
        normalized_search_target: str = (
            self._fws_business_file_workflow_filer_obj.normalize_search_target(
                search_target
            )
        )
        normalized_query: str = search_query if isinstance(search_query, str) else ""

        # set_root_dir() が検索欄をクリアするため「ソート → ルート → 検索対象 → 検索クエリ」の順序を厳守する
        fws_directory_viewer_obj.set_sort_state(
            fws_gui_wgt_directory_viewer.FwsDirectorySortColumnEnum(
                normalized_sort_col
            ),
            bool(sort_descending),
        )
        fws_directory_explorer_obj.set_root_dir(root_dir)
        fws_directory_viewer_obj.set_search_target(
            fws_gui_wgt_directory_viewer.FwsDirectorySearchTargetEnum(
                normalized_search_target
            )
        )
        if normalized_query:
            fws_directory_viewer_obj.set_search_query(normalized_query)

    def _get_explorer_view_state(
        self,
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    ) -> tuple[str, bool, str, str]:
        """
        Summary:
            エクスプローラの現在のソート状態・検索クエリ・検索対象区分をタプルで取得します。
        Args:
            fws_directory_explorer_obj: FwsDirectoryExplorer - 取得対象エクスプローラ。
        Returns:
            tuple[str, bool, str, str] - (sort_column, sort_descending, search_query, search_target)。
        """
        fws_directory_viewer_obj: (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        ) = fws_directory_explorer_obj.fws_directory_viewer_obj
        sort_column, sort_descending = fws_directory_viewer_obj.get_sort_state()
        search_target = fws_directory_viewer_obj.get_search_target()
        return (
            sort_column.value,
            sort_descending,
            fws_directory_viewer_obj.get_search_query(),
            search_target.value,
        )

    def _execute_copy_between_panes(
        self,
        source_selected_paths: list[str],
        fws_directory_explorer_to_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
        protected_source_roots: list[str],
    ) -> None:
        """
        Summary:
            指定ペイン間の複数選択コピー計画検証・常時確認・実行・コピー先ツリー更新を共通実行します。
        Args:
            source_selected_paths: list[str] - コピー元で選択中のファイルまたはディレクトリパス列。
            fws_directory_explorer_to_obj: FwsDirectoryExplorer - コピー先エクスプローラ。
            protected_source_roots: list[str] - 保護対象の参照元ルートディレクトリ一覧。
        Returns:
            None - 戻り値なし。
        """
        fws_directory_viewer_to_obj: (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        ) = fws_directory_explorer_to_obj.fws_directory_viewer_obj

        try:
            plans: list[fws_types_file_workflow_filer.FwsCopyPlan] = (
                self._fws_business_file_workflow_filer_obj.build_copy_plans(
                    source_selected_paths,
                    fws_directory_viewer_to_obj.get_primary_selected_path(),
                    fws_directory_viewer_to_obj.get_root_dir(),
                    protected_source_roots,
                )
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return

        confirm_message: str = self._build_transfer_confirm_message(
            plans,
            fws_const_file_workflow_filer.MSG_CONFIRM_COPY,
            fws_const_file_workflow_filer.MSG_CONFIRM_COPY_OVERWRITE,
            fws_const_file_workflow_filer.MSG_CONFIRM_COPY_MULTI,
            fws_const_file_workflow_filer.MSG_CONFIRM_COPY_MULTI_OVERWRITE,
        )
        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_file_workflow_filer.WINDOW_TITLE,
            confirm_message,
            parent=self._fws_view_file_workflow_filer_obj,
        ):
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_COPY_CANCELED
            )
            return

        try:
            results: list[fws_types_file_workflow_filer.FwsCopyResult] = (
                self._fws_business_file_workflow_filer_obj.execute_copy_plans(
                    plans,
                    protected_source_roots,
                    fws_directory_viewer_to_obj.get_root_dir(),
                )
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return
        except Exception as err:
            self._notify_error(
                fws_const_file_workflow_filer.MSG_ERR_COPY_FAILED,
                [str(err)],
            )
            return

        fws_directory_viewer_to_obj.refresh(preserve_state=True)
        if len(results) == 1:
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_COPY_COMPLETED,
                [results[0]["source_path"], results[0]["dest_path"]],
            )
        else:
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_COPY_MULTI_COMPLETED,
                [len(results), plans[0]["dest_dir"]],
            )

    def _build_transfer_confirm_message(
        self,
        plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan],
        single_msg_id: str,
        single_overwrite_msg_id: str,
        multi_msg_id: str,
        multi_overwrite_msg_id: str,
    ) -> str:
        """
        Summary:
            コピー／移動計画の件数および上書き有無に応じた常時確認ダイアログ本文を構築します。
        Args:
            plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan] - 検証済みの転送計画列（1件以上）。
            single_msg_id: str - 単一・新規転送時の確認メッセージID。
            single_overwrite_msg_id: str - 単一・上書き転送時の確認メッセージID。
            multi_msg_id: str - 複数・新規転送時の確認メッセージID。
            multi_overwrite_msg_id: str - 複数・上書き含む転送時の確認メッセージID。
        Returns:
            str - 解決済みの確認ダイアログ本文文字列。
        """
        if len(plans) == 1:
            plan: fws_types_file_workflow_filer.FwsCopyPlan = plans[0]
            entry_label: str = "フォルダ" if plan["is_dir"] else "ファイル"
            msg_id: str = single_overwrite_msg_id if plan["exists"] else single_msg_id
            return fws_const_file_workflow_filer.get_message(
                msg_id,
                [entry_label, plan["source_path"], plan["dest_path"]],
            )

        overwrite_count: int = sum(1 for plan in plans if plan["exists"])
        if overwrite_count > 0:
            return fws_const_file_workflow_filer.get_message(
                multi_overwrite_msg_id,
                [
                    overwrite_count,
                    plans[0]["dest_dir"],
                    self._format_plan_preview_lines(plans, mark_overwrite=True),
                ],
            )
        return fws_const_file_workflow_filer.get_message(
            multi_msg_id,
            [
                len(plans),
                plans[0]["dest_dir"],
                self._format_plan_preview_lines(plans),
            ],
        )

    def _format_plan_preview_lines(
        self,
        plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan],
        mark_overwrite: bool = False,
    ) -> str:
        """
        Summary:
            複数件確認ダイアログ向けの一覧プレビュー文字列を生成します。
        Args:
            plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan] - 確認対象の計画列。
            mark_overwrite: bool - 上書き対象行の先頭に "[上書き] " を付与する場合は True。既定値は False。
        Returns:
            str - 上限件数まで整形したプレビュー文字列。
        """
        preview_limit: int = (
            fws_const_file_workflow_filer.CONFIRM_DIALOG_MAX_PREVIEW_ITEMS
        )
        preview_lines: list[str] = [
            (
                f"[上書き] {plan['source_path']} -> {plan['dest_path']}"
                if mark_overwrite and plan["exists"]
                else f"{plan['source_path']} -> {plan['dest_path']}"
            )
            for plan in plans[:preview_limit]
        ]
        remaining_count: int = len(plans) - len(preview_lines)
        if remaining_count > 0:
            preview_lines.append(f"...ほか {remaining_count} 件")
        return "\n".join(preview_lines)

    def _schedule_batch_poll(self) -> None:
        """
        Summary:
            未予約時のみ非同期バッチ終了監視の after タイマーを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._batch_poll_after_id is not None:
            return
        self._batch_poll_after_id = self._fws_view_file_workflow_filer_obj.after(
            fws_const_file_workflow_filer.BATCH_POLL_INTERVAL_MS,
            self._poll_running_batches,
        )

    def _cancel_batch_poll(self) -> None:
        """
        Summary:
            予約済みの非同期バッチ終了監視タイマーを安全に解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._batch_poll_after_id is None:
            return
        try:
            self._fws_view_file_workflow_filer_obj.after_cancel(
                self._batch_poll_after_id
            )
        except tk.TclError:
            pass
        self._batch_poll_after_id = None

    def _poll_running_batches(self) -> None:
        """
        Summary:
            起動中バッチの終了をポーリング検知し、中央ペイン更新と結果通知を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 再スケジュールと競合しないようコールバック冒頭でタイマーIDをクリアする
        self._batch_poll_after_id = None
        still_running: list[dict[str, Any]] = []
        finished_items: list[tuple[str, int]] = []

        for entry in self._running_batches:
            returncode: int | None = entry["process"].poll()
            if returncode is None:
                still_running.append(entry)
            else:
                finished_items.append((entry["batch_path"], returncode))

        self._running_batches = still_running

        if finished_items:
            fws_directory_viewer_work_obj: (
                fws_gui_wgt_directory_viewer.FwsDirectoryViewer
            ) = self._fws_view_file_workflow_filer_obj.fws_view_component_file_workflow_filer_work_pane_obj.fws_directory_explorer_obj.fws_directory_viewer_obj
            work_root: str = fws_directory_viewer_work_obj.get_root_dir()
            if work_root and Path(work_root).is_dir():
                fws_directory_viewer_work_obj.refresh(preserve_state=True)

            for batch_path, returncode in finished_items:
                self._notify_batch_result(batch_path, returncode)

        if self._running_batches:
            self._schedule_batch_poll()

    def _notify_batch_result(self, batch_path: str, returncode: int) -> None:
        """
        Summary:
            バッチ／VBS実行の終了コードに応じて完了または異常終了通知を行います。
        Args:
            batch_path: str - 実行したバッチまたは VBS ファイルパス。
            returncode: int - プロセスの終了コード。
        Returns:
            None - 戻り値なし。
        """
        batch_name: str = Path(batch_path).name
        if returncode == 0:
            self._notify_info(
                fws_const_file_workflow_filer.MSG_INFO_BATCH_FINISHED,
                [batch_name],
            )
        else:
            self._notify_warning(
                fws_const_file_workflow_filer.MSG_WARN_BATCH_FAILED_EXIT,
                [batch_name, returncode],
            )

    def _notify_info(
        self,
        message_id: str,
        params: list[Any] | tuple[Any, ...] | None = None,
    ) -> None:
        """
        Summary:
            INFO レベルのメッセージをログファイルおよびステータスバーへ出力します。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[Any] | tuple[Any, ...] | None - 置換パラメータ列。既定値は None。
        Returns:
            None - 戻り値なし。
        """
        message: str = fws_const_file_workflow_filer.get_message(message_id, params)
        fws_const_file_workflow_filer.APP_LOGGER.output_info(message)
        self._fws_view_file_workflow_filer_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _notify_warning(
        self,
        message_id: str,
        params: list[Any] | tuple[Any, ...] | None = None,
    ) -> None:
        """
        Summary:
            WARNING レベルのメッセージを解決し、ログファイルおよびステータスバーへ出力します。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[Any] | tuple[Any, ...] | None - 置換パラメータ列。既定値は None。
        Returns:
            None - 戻り値なし。
        """
        self._notify_warning_text(
            fws_const_file_workflow_filer.get_message(message_id, params)
        )

    def _notify_warning_text(self, message: str) -> None:
        """
        Summary:
            解決済み WARNING メッセージをログファイルおよびステータスバーへ出力します。
        Args:
            message: str - 出力する警告メッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_const_file_workflow_filer.APP_LOGGER.output_warning(message)
        self._fws_view_file_workflow_filer_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
        )

    def _notify_error(
        self,
        message_id: str,
        params: list[Any] | tuple[Any, ...] | None = None,
    ) -> None:
        """
        Summary:
            ERROR レベルのメッセージをログ出力・ステータスバー更新・エラーダイアログ表示します。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[Any] | tuple[Any, ...] | None - 置換パラメータ列。既定値は None。
        Returns:
            None - 戻り値なし。
        """
        message: str = fws_const_file_workflow_filer.get_message(message_id, params)
        fws_const_file_workflow_filer.APP_LOGGER.output_error(message)
        self._fws_view_file_workflow_filer_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
        )
        fws_gui_util_dialog.show_error(
            fws_const_file_workflow_filer.WINDOW_TITLE,
            message,
            parent=self._fws_view_file_workflow_filer_obj,
        )
    #endregion
#endregion
