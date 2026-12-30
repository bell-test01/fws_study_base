"""
Summary:
    FWS テンプレートジェネレータ メイン画面のイベント制御モジュール。
Description:
    ビジネスロジックおよびメイン画面ビューを統括し、セッション復元・保存、
    マスタ・画面リフレッシュ、ルートディレクトリ変更、ツリー選択連動、
    初期ディレクトリ作成、同期・展開、およびログクリアの全14イベントを制御します。
ScreenName:
    FWS テンプレートジェネレータ メイン画面
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_directory_explorer
from fws_lib.gui.widgets import fws_gui_wgt_directory_viewer
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_template_generator.businesses.business import (
    fws_business_template_generator,
)
from fws_tools.tkinter.fws_template_generator.constant import fws_const_template_generator
from fws_tools.tkinter.fws_template_generator.constant import fws_types_template_generator
from fws_tools.tkinter.fws_template_generator.views.view import fws_view_template_generator
from fws_tools.tkinter.fws_template_generator.views.view.component import (
    fws_view_component_template_generator_log_pane,
)
from fws_tools.tkinter.fws_template_generator.views.view.component import (
    fws_view_component_template_generator_target_pane,
)
#endregion


#region classes
class FwsEventTemplateGenerator:
    """
    Summary:
        FWS テンプレートジェネレータ メイン画面のイベントハンドラクラス。
    Description:
        Business 層と View 層を内部で生成・保持し、@on_event デコレータで全ユーザー操作を
        受信して業務処理および UI 更新を実行します。
    Example:
        fws_event_template_generator_obj = FwsEventTemplateGenerator()
        # -> <FwsEventTemplateGenerator object>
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
            fws_event_template_generator_obj = FwsEventTemplateGenerator()
            # -> <FwsEventTemplateGenerator object>
        """
        self._fws_business_template_generator_obj: (
            fws_business_template_generator.FwsBusinessTemplateGenerator
        ) = fws_business_template_generator.FwsBusinessTemplateGenerator()
        """fws_business_template_generator.FwsBusinessTemplateGenerator - 業務ロジックインスタンス"""
        self._fws_view_template_generator_obj: (
            fws_view_template_generator.FwsViewTemplateGenerator
        ) = fws_view_template_generator.FwsViewTemplateGenerator()
        """fws_view_template_generator.FwsViewTemplateGenerator - メイン画面ビューインスタンス"""
        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - セッション JSON の main セクション保持辞書"""

        self._fws_view_template_generator_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッションを復元し、対象状態を初期検査した上でイベントループを開始します。
        Description:
            セッション JSON から画面状態とルートディレクトリを復元し、
            対象設定の初期検査を反映した後にメインループを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_template_generator_obj.start()
            # -> セッション復元および初期検査後にメインウィンドウが表示される
        """
        self._load_session()
        self._inspect_and_update_target()
        self._fws_view_template_generator_obj.mainloop()

    @fws_gui_wgt_window.on_event(
        fws_view_template_generator.FwsViewTemplateGenerator.EVENT_WIN_MAIN_CLOSE
    )
    def win_main_close(self) -> None:
        """
        Summary:
            セッション保存およびロガー解放を行った上でメイン画面を破棄して終了します。
        Description:
            通常ウィンドウサイズ・制御バー状態・ルートディレクトリ・正数のサッシュ位置を保存し、
            保存失敗時はエラーログ出力とエラーダイアログ通知を完了させてから、
            ロガー解放および destroy() を確実に実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メインウィンドウの閉じるボタン押下 - 現在状態が保存され、ロガー解放後に画面が破棄されアプリが終了する。
        """
        try:
            self._save_session()
        except Exception as err:
            error_message: str = f"セッション保存に失敗しました: {err}"
            fws_const_template_generator.APP_LOGGER.output_error(error_message)
            fws_gui_util_dialog.show_error(
                fws_const_template_generator.WINDOW_TITLE,
                error_message,
                parent=self._fws_view_template_generator_obj,
            )
        finally:
            try:
                fws_const_template_generator.APP_LOGGER.close()
            finally:
                self._fws_view_template_generator_obj.destroy()

    @fws_gui_wgt_window.on_event(
        fws_view_template_generator.FwsViewTemplateGenerator.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に共通マスタ・テーマ・ツリー・対象状態を再読み込みします。
        Description:
            共通の最新化ヘルパー（_refresh_all）を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 キー押下 - 共通マスタ・フォント・テーマ・ディレクトリツリー・対象状態が再読み込みされる。
        """
        self._refresh_all()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_explorer.FwsDirectoryExplorer.EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE
    )
    def ent_directory_explorer_root_change(
        self,
        root_dir: str,
        is_valid: bool,
    ) -> None:
        """
        Summary:
            ルートディレクトリ変更確定時に無効パスの警告通知と対象状態再検査を行います。
        Description:
            FwsDirectoryExplorer 側でツリー更新（無効時は一覧空化）を完了した後に呼び出され、
            無効なパスの場合のみ警告通知を行い、常に対象検査状態を最新化します。
        Args:
            root_dir: str - 確定または選択されたルートディレクトリパス文字列。
            is_valid: bool - 実在するディレクトリの場合は True、不存在または空文字の場合は False。
        Returns:
            None - 戻り値なし。
        UserAction:
            ルートディレクトリ入力確定（Enter / フォーカスアウト）または参照選択 - 無効パスなら警告通知され、常に対象検査状態が更新される。
        """
        if not is_valid:
            self._notify_warning(
                fws_const_template_generator.MSG_WARN_ROOT_DIR_INVALID,
                [root_dir],
            )
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_SELECT
    )
    def trv_directory_viewer_select(self, selected_path: str) -> None:
        """
        Summary:
            ディレクトリツリー選択パスから対象種別・アプリ名を自動判定して反映します。
        Description:
            選択パスが fws_lib または {fws_apps,fws_tools}/{tkinter,console}/<app> 配下の場合のみ
            対象設定欄を上書きし、対象状態を検査します。
        Args:
            selected_path: str - ツリーで選択されたファイルまたはディレクトリパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツリーノード選択 - 対象配下のノード選択時に対象種別・アプリ名・状態欄が自動更新される。
        """
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer = (
            self._fws_view_template_generator_obj.fws_directory_explorer_obj
        )
        root_dir: str = (
            fws_directory_explorer_obj.fws_directory_viewer_obj.get_root_dir()
        )
        selection: fws_types_template_generator.FwsTargetSelection = (
            self._fws_business_template_generator_obj.detect_target_from_path(
                root_dir,
                selected_path,
            )
        )
        if not selection["is_matched"]:
            return
        self._fws_view_template_generator_obj.fws_view_component_template_generator_target_pane_obj.set_target_inputs(
            selection["target_type"],
            selection["app_name"],
        )
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_FILE_DOUBLE_CLICK
    )
    def trv_directory_viewer_file_double_click(self, file_path: str) -> None:
        """
        Summary:
            ツリー上のファイルダブルクリック時に OS 標準アプリケーションで開きます。
        Description:
            起動失敗時は警告ログ・ステータスバー警告で通知します。
        Args:
            file_path: str - ダブルクリックされたファイルパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            ファイルノードをダブルクリック - 対象ファイルが OS 既定アプリケーションで開く。
        """
        try:
            fws_process.open_by_os(file_path)
        except Exception as err:
            self._notify_warning(
                fws_const_template_generator.MSG_WARN_OPEN_FAILED,
                [f"{file_path} ({err})"],
            )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_MNU_DIRECTORY_VIEWER_OPEN_EXPLORER_CLICK
    )
    def mnu_directory_viewer_open_explorer_click(self, target_path: str) -> None:
        """
        Summary:
            右クリックメニュー選択時に Windows エクスプローラで対象パスを開きます。
        Description:
            起動失敗時は警告ログ・ステータスバー警告で通知します。
        Args:
            target_path: str - 右クリックで選択されたファイルまたはディレクトリパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            右クリックメニュー「エクスプローラで開く」クリック - 対象パスがエクスプローラで表示される。
        """
        try:
            fws_process.open_in_explorer(target_path)
        except Exception as err:
            self._notify_warning(
                fws_const_template_generator.MSG_WARN_OPEN_FAILED,
                [f"{target_path} ({err})"],
            )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_CREATE
    )
    def trv_directory_viewer_create(self, _created_path: str) -> None:
        """
        Summary:
            ディレクトリツリー上でのファイル・フォルダ作成完了時に対象検査状態を同期します。
        Description:
            作成操作後に現在の対象設定を再検査し、右ペインの存在状態・ボタン活性状態を更新します。
        Args:
            _created_path: str - 作成されたファイルまたはフォルダのパス（最新状態は対象検査で取得）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツリー上での新規ファイル・フォルダ作成確定 - 右ペインの対象検査状態が最新状態へ自動同期される。
        """
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_RENAME
    )
    def trv_directory_viewer_rename(self, _old_path: str, _new_path: str) -> None:
        """
        Summary:
            ディレクトリツリー上での名前変更完了時に対象検査状態を同期します。
        Description:
            リネーム操作後に現在の対象設定を再検査し、右ペインの存在状態・ボタン活性状態を更新します。
        Args:
            _old_path: str - 変更前のファイルまたはフォルダのパス（最新状態は対象検査で取得）。
            _new_path: str - 変更後のファイルまたはフォルダのパス（最新状態は対象検査で取得）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツリー上でのファイル・フォルダ名変更確定 - 右ペインの対象検査状態が最新状態へ自動同期される。
        """
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_DELETE
    )
    def trv_directory_viewer_delete(self, _deleted_path: str) -> None:
        """
        Summary:
            ディレクトリツリー上での削除完了時に対象検査状態を同期します。
        Description:
            削除操作後に現在の対象設定を再検査し、右ペインの存在状態・ボタン活性状態を更新します。
        Args:
            _deleted_path: str - 削除されたファイルまたはフォルダのパス（最新状態は対象検査で取得）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツリー上でのファイル・フォルダ削除確定 - 右ペインの対象検査状態が最新状態へ自動同期される。
        """
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane.EVENT_RDO_TARGET_TYPE_SELECT
    )
    def rdo_target_type_select(self, _target_type: str) -> None:
        """
        Summary:
            対象種別ラジオボタン変更時に対象状態を再検査して表示を更新します。
        Description:
            fws_lib 選択時のアプリ名欄非活性切替および状態・ボタン活性状態を更新します。
        Args:
            _target_type: str - 選択された対象種別識別子（最新状態はペインから取得）。
        Returns:
            None - 戻り値なし。
        UserAction:
            対象種別ラジオボタン選択 - アプリ名欄活性状態・存在状態・実行ボタン活性状態が更新される。
        """
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane.EVENT_ENT_APP_NAME_CHANGE
    )
    def ent_app_name_change(self, _app_name: str) -> None:
        """
        Summary:
            アプリ名入力変更（デバウンス後）時に対象状態を再検査して表示を更新します。
        Description:
            バリデーションエラー文言、モードバッジ、存在状態、ボタン活性状態を即時更新します。
        Args:
            _app_name: str - 変更後のアプリ名文字列（最新状態はペインから取得）。
        Returns:
            None - 戻り値なし。
        UserAction:
            アプリ名入力欄へ文字入力 - デバウンス後に入力検証結果と対象状態表示が更新される。
        """
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane.EVENT_BTN_INIT_WORKSPACE_CLICK
    )
    def btn_init_workspace_click(self) -> None:
        """
        Summary:
            対象アプリの初期ディレクトリおよび空バンドルファイルを非上書き作成します。
        Description:
            事前検査で有効な対象であることを確認した上で初期作成を実行し、
            各作成結果・完了サマリーをログおよびステータスバーへ出力してツリーを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            初期ディレクトリ作成ボタンクリック - 未存在の初期ディレクトリ・空ファイルが作成され、ログとツリーが更新される。
        """
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer = (
            self._fws_view_template_generator_obj.fws_directory_explorer_obj
        )
        fws_view_component_template_generator_target_pane_obj: (
            fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane
        ) = self._fws_view_template_generator_obj.fws_view_component_template_generator_target_pane_obj
        root_dir: str = fws_directory_explorer_obj.get_root_dir()
        target_type: str = fws_view_component_template_generator_target_pane_obj.get_target_type()
        app_name: str = fws_view_component_template_generator_target_pane_obj.get_app_name()

        inspection: fws_types_template_generator.FwsTargetInspection = (
            self._fws_business_template_generator_obj.inspect_target(
                root_dir,
                target_type,
                app_name,
            )
        )
        fws_view_component_template_generator_target_pane_obj.set_inspection(inspection)
        if not inspection["is_valid"]:
            self._notify_warning(
                fws_const_template_generator.MSG_WARN_APP_NAME_INVALID,
                [inspection["validation_error"]],
            )
            return

        try:
            summary: fws_types_template_generator.FwsInitWorkspaceSummary = (
                self._fws_business_template_generator_obj.init_app_workspace(
                    root_dir,
                    target_type,
                    app_name,
                )
            )
        except Exception as err:
            self._notify_error(
                fws_const_template_generator.MSG_ERR_INIT_FAILED,
                [str(err)],
            )
            return

        fws_view_component_template_generator_log_pane_obj: (
            fws_view_component_template_generator_log_pane.FwsViewComponentTemplateGeneratorLogPane
        ) = self._fws_view_template_generator_obj.fws_view_component_template_generator_log_pane_obj
        for item in summary["items"]:
            fws_view_component_template_generator_log_pane_obj.append_log(
                f"[{item['status']}] {item['path']}",
                level="INFO",
            )

        self._notify_info(
            fws_const_template_generator.MSG_INFO_INIT_COMPLETED,
            [summary["created_count"], summary["skipped_count"]],
        )
        fws_directory_explorer_obj.fws_directory_viewer_obj.refresh(
            preserve_state=True
        )
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane.EVENT_BTN_SYNC_WORKSPACE_CLICK
    )
    def btn_sync_workspace_click(self) -> None:
        """
        Summary:
            確認ダイアログ承認後に git_source 同期・展開を実行します。
        Description:
            前提条件（対象フォルダ・git_structure.txt・git_source/）充足を確認し、
            対象パスとバックアップ先を提示した確認ダイアログで承認を得た場合のみ同期を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            アプリファイル同期・展開ボタンクリック - 確認ダイアログで承認すると同期・展開が実行され、結果ログとツリーが更新される。
        """
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer = (
            self._fws_view_template_generator_obj.fws_directory_explorer_obj
        )
        fws_view_component_template_generator_target_pane_obj: (
            fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane
        ) = self._fws_view_template_generator_obj.fws_view_component_template_generator_target_pane_obj
        root_dir: str = fws_directory_explorer_obj.get_root_dir()
        target_type: str = fws_view_component_template_generator_target_pane_obj.get_target_type()
        app_name: str = fws_view_component_template_generator_target_pane_obj.get_app_name()

        inspection: fws_types_template_generator.FwsTargetInspection = (
            self._fws_business_template_generator_obj.inspect_target(
                root_dir,
                target_type,
                app_name,
            )
        )
        fws_view_component_template_generator_target_pane_obj.set_inspection(inspection)
        if not inspection["is_valid"]:
            self._notify_warning(
                fws_const_template_generator.MSG_WARN_APP_NAME_INVALID,
                [inspection["validation_error"]],
            )
            return
        if not inspection["can_sync"] or inspection["target_dir"] is None:
            self._notify_warning(
                fws_const_template_generator.MSG_WARN_SYNC_PREREQUISITE
            )
            return

        confirm_message: str = fws_const_template_generator.get_message(
            fws_const_template_generator.MSG_CONFIRM_SYNC,
            [
                str(inspection["target_dir"]),
                str(fws_const_template_generator.FWS_APP_PATHS.dir_app_tmp),
            ],
        )
        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_template_generator.WINDOW_TITLE,
            confirm_message,
            parent=self._fws_view_template_generator_obj,
        ):
            self._notify_warning(fws_const_template_generator.MSG_WARN_SYNC_CANCELED)
            return

        try:
            summary: fws_types_template_generator.FwsSyncWorkspaceSummary = (
                self._fws_business_template_generator_obj.sync_app_from_git_source(
                    root_dir,
                    target_type,
                    app_name,
                )
            )
        except Exception as err:
            self._notify_error(
                fws_const_template_generator.MSG_ERR_SYNC_FAILED,
                [str(err)],
            )
            return

        self._notify_info(
            fws_const_template_generator.MSG_INFO_SYNC_COMPLETED,
            [
                summary["result"]["deleted_files"],
                summary["result"]["deleted_dirs"],
                summary["result"]["created"],
                summary["result"]["updated"],
                summary["result"]["skipped"],
            ],
        )
        fws_directory_explorer_obj.fws_directory_viewer_obj.refresh(
            preserve_state=True
        )
        self._inspect_and_update_target()

    @fws_gui_wgt_window.on_event(
        fws_view_component_template_generator_log_pane.FwsViewComponentTemplateGeneratorLogPane.EVENT_BTN_CLEAR_LOG_CLICK
    )
    def btn_clear_log_click(self) -> None:
        """
        Summary:
            実行ログ表示領域を全消去してステータスバーへ通知します。
        Description:
            ログペインのテキストを全消去し、クリア完了メッセージをステータスバーへ INFO 表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ログクリアボタンクリック - 実行ログが消去され、ステータスバーにクリア完了が表示される。
        """
        self._fws_view_template_generator_obj.fws_view_component_template_generator_log_pane_obj.clear_log()
        message: str = fws_const_template_generator.get_message(
            fws_const_template_generator.MSG_INFO_LOG_CLEARED
        )
        self._fws_view_template_generator_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )
    #endregion

    #region Private Methods
    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON から画面サイズ・制御バー状態・分割比率・ルートディレクトリを復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = self._fws_business_template_generator_obj.load_session()
        self._fws_view_template_generator_obj.set_window_size(
            self._session_data.get(fws_const_template_generator.SESSION_KEY_WINDOW_WIDTH),
            self._session_data.get(
                fws_const_template_generator.SESSION_KEY_WINDOW_HEIGHT
            ),
        )
        self._fws_view_template_generator_obj.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(
                fws_const_template_generator.SESSION_KEY_DARK_MODE
            ),
            topmost=self._session_data.get(
                fws_const_template_generator.SESSION_KEY_TOPMOST
            ),
            alpha=self._session_data.get(fws_const_template_generator.SESSION_KEY_ALPHA),
            font_size=self._session_data.get(
                fws_const_template_generator.SESSION_KEY_FONT_SIZE
            ),
        )
        self._fws_view_template_generator_obj.fws_paned_window_main_obj.set_sash_positions(
            self._session_data.get(
                fws_const_template_generator.SESSION_KEY_MAIN_SASH_POSITIONS
            )
        )
        self._fws_view_template_generator_obj.fws_paned_window_right_obj.set_sash_positions(
            self._session_data.get(
                fws_const_template_generator.SESSION_KEY_RIGHT_SASH_POSITIONS
            )
        )

        saved_root: Any = self._session_data.get(
            fws_const_template_generator.SESSION_KEY_ROOT_DIR
        )
        if (
            isinstance(saved_root, str)
            and saved_root
            and Path(saved_root).is_dir()
        ):
            initial_root_dir: str = str(Path(saved_root).resolve())
        else:
            initial_root_dir = str(
                fws_const_template_generator.FWS_APP_PATHS.dir_project
            )
        self._fws_view_template_generator_obj.fws_directory_explorer_obj.set_root_dir(
            initial_root_dir
        )

    def _save_session(self) -> None:
        """
        Summary:
            通常ウィンドウサイズ・制御バー状態・ルートディレクトリ・正数のサッシュ位置を保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = (
            self._fws_view_template_generator_obj.get_normal_window_size()
        )
        if normal_size is not None:
            (
                self._session_data[
                    fws_const_template_generator.SESSION_KEY_WINDOW_WIDTH
                ],
                self._session_data[
                    fws_const_template_generator.SESSION_KEY_WINDOW_HEIGHT
                ],
            ) = normal_size

        control_state: dict[str, Any] = (
            self._fws_view_template_generator_obj.fws_window_control_bar_obj.get_state()
        )
        self._session_data[fws_const_template_generator.SESSION_KEY_TOPMOST] = (
            control_state["topmost"]
        )
        self._session_data[fws_const_template_generator.SESSION_KEY_ALPHA] = (
            control_state["alpha"]
        )
        self._session_data[fws_const_template_generator.SESSION_KEY_DARK_MODE] = (
            control_state["dark_mode"]
        )
        self._session_data[fws_const_template_generator.SESSION_KEY_FONT_SIZE] = (
            control_state["font_size"]
        )
        self._session_data[fws_const_template_generator.SESSION_KEY_ROOT_DIR] = (
            self._fws_view_template_generator_obj.fws_directory_explorer_obj.get_root_dir()
        )

        # 未描画時の 0 や負値で前回有効なサッシュ位置を上書きしないよう正数のみ保存
        main_sash_positions: list[int] = (
            self._fws_view_template_generator_obj.fws_paned_window_main_obj.get_sash_positions()
        )
        if main_sash_positions and all(pos > 0 for pos in main_sash_positions):
            self._session_data[
                fws_const_template_generator.SESSION_KEY_MAIN_SASH_POSITIONS
            ] = main_sash_positions

        right_sash_positions: list[int] = (
            self._fws_view_template_generator_obj.fws_paned_window_right_obj.get_sash_positions()
        )
        if right_sash_positions and all(pos > 0 for pos in right_sash_positions):
            self._session_data[
                fws_const_template_generator.SESSION_KEY_RIGHT_SASH_POSITIONS
            ] = right_sash_positions

        self._fws_business_template_generator_obj.save_session(self._session_data)

    def _refresh_all(self) -> None:
        """
        Summary:
            共通マスタ・フォント・テーマ・ディレクトリツリー・対象状態を一括再読み込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        try:
            fws_common_master.initialize(
                fws_const_template_generator.FWS_APP_PATHS.path_master_common_db,
                fws_const_template_generator.APP_TOOL_ID,
            )
            fws_const_template_generator.reload_master_values()
            self._fws_view_template_generator_obj.refresh_font_and_theme()

            fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer = (
                self._fws_view_template_generator_obj.fws_directory_explorer_obj
            )
            is_refreshed: bool = fws_directory_explorer_obj.refresh(preserve_state=True)
            self._inspect_and_update_target()
            if not is_refreshed:
                self._notify_warning(
                    fws_const_template_generator.MSG_WARN_ROOT_DIR_INVALID,
                    [fws_directory_explorer_obj.get_root_dir()],
                )
                return
            self._notify_info(fws_const_template_generator.MSG_INFO_REFRESHED)
        except Exception as err:
            self._notify_error(
                fws_const_template_generator.MSG_ERR_REFRESH_FAILED,
                [str(err)],
            )

    def _inspect_and_update_target(self) -> None:
        """
        Summary:
            現在の入力値から対象状態を検査し、対象設定ペインの表示を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        root_dir: str = (
            self._fws_view_template_generator_obj.fws_directory_explorer_obj.get_root_dir()
        )
        fws_view_component_template_generator_target_pane_obj: (
            fws_view_component_template_generator_target_pane.FwsViewComponentTemplateGeneratorTargetPane
        ) = self._fws_view_template_generator_obj.fws_view_component_template_generator_target_pane_obj
        inspection: fws_types_template_generator.FwsTargetInspection = (
            self._fws_business_template_generator_obj.inspect_target(
                root_dir,
                fws_view_component_template_generator_target_pane_obj.get_target_type(),
                fws_view_component_template_generator_target_pane_obj.get_app_name(),
            )
        )
        fws_view_component_template_generator_target_pane_obj.set_inspection(inspection)

    def _notify_info(
        self,
        message_id: str,
        params: list[Any] | tuple[Any, ...] | None = None,
    ) -> None:
        """
        Summary:
            INFO レベルのメッセージをログファイル・ログペイン・ステータスバーへ出力します。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[Any] | tuple[Any, ...] | None - 置換パラメータ列。既定値は None。
        Returns:
            None - 戻り値なし。
        """
        message: str = fws_const_template_generator.get_message(message_id, params)
        fws_const_template_generator.APP_LOGGER.output_info(message)
        self._fws_view_template_generator_obj.fws_view_component_template_generator_log_pane_obj.append_log(
            message,
            level="INFO",
        )
        self._fws_view_template_generator_obj.fws_status_bar_obj.set_message(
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
            WARNING レベルのメッセージをログファイル・ログペイン・ステータスバーへ出力します。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[Any] | tuple[Any, ...] | None - 置換パラメータ列。既定値は None。
        Returns:
            None - 戻り値なし。
        """
        message: str = fws_const_template_generator.get_message(message_id, params)
        fws_const_template_generator.APP_LOGGER.output_warning(message)
        self._fws_view_template_generator_obj.fws_view_component_template_generator_log_pane_obj.append_log(
            message,
            level="WARNING",
        )
        self._fws_view_template_generator_obj.fws_status_bar_obj.set_message(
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
        message: str = fws_const_template_generator.get_message(message_id, params)
        fws_const_template_generator.APP_LOGGER.output_error(message)
        self._fws_view_template_generator_obj.fws_view_component_template_generator_log_pane_obj.append_log(
            message,
            level="ERROR",
        )
        self._fws_view_template_generator_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
        )
        fws_gui_util_dialog.show_error(
            fws_const_template_generator.WINDOW_TITLE,
            message,
            parent=self._fws_view_template_generator_obj,
        )
    #endregion
#endregion
