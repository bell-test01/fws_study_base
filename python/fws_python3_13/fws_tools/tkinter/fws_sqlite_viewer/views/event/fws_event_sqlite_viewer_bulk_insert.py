"""
Summary:
    SQLite Viewer バルクインサートダイアログ用イベントモジュール。
Description:
    バルクインサート設定ダイアログのUIイベント制御、入力ソース切替、
    Business 層による入力検証、コールバック経由の一括挿入実行、
    およびウィンドウサイズ復元・保存を行います。
ScreenName:
    バルクインサートダイアログ
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
import csv
import sqlite3
import tkinter as tk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_sqlite_viewer.businesses.business import (
    fws_business_sqlite_viewer,
)
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.view import (
    fws_view_sqlite_viewer_bulk_insert,
)
#endregion


#region constants
_DEFAULT_WINDOW_WIDTH: int = 600
"""int - バルクインサートダイアログ既定幅（px）"""

_DEFAULT_WINDOW_HEIGHT: int = 400
"""int - バルクインサートダイアログ既定高さ（px）"""
#endregion


#region classes
class FwsEventSqliteViewerBulkInsert:
    """
    Summary:
        バルクインサート設定ダイアログのイベントハンドラクラス。
    Description:
        View および Business を初期化し、@on_event デコレータ経由で
        入力ソース切替、ファイル選択、検証・バルクインサート実行、セッション保存終了を制御します。
    Example:
        fws_event_sqlite_viewer_bulk_insert_obj = FwsEventSqliteViewerBulkInsert(
            root,
            "users",
            "main",
            on_execute_bulk_insert,
        )
        # -> <FwsEventSqliteViewerBulkInsert object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        table_name: str,
        alias: str,
        on_execute_bulk_insert: Callable[[str, str, str, bool, str, bool], int],
    ) -> None:
        """
        Summary:
            バルクインサートダイアログのイベントハンドラを初期化して画面を表示します。
        Description:
            View と Business を生成し、イベント登録、セッション保存サイズの復元と
            親画面中央配置、可視化、およびモーダル専有（grab_set）を順に実行します。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            table_name: str - 挿入先のテーブル名。
            alias: str - 対象データベースエイリアス名。
            on_execute_bulk_insert: Callable[[str, str, str, bool, str, bool], int] - バルクインサート実行コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_bulk_insert_obj = FwsEventSqliteViewerBulkInsert(
                root,
                "users",
                "main",
                on_execute_bulk_insert,
            )
            # -> <FwsEventSqliteViewerBulkInsert object>
        """
        self._table_name: str = table_name
        """str - 挿入先テーブル名"""
        self._alias: str = alias
        """str - 対象データベースエイリアス名"""
        self._on_execute_bulk_insert: Callable[[str, str, str, bool, str, bool], int] = (
            on_execute_bulk_insert
        )
        """Callable[[str, str, str, bool, str, bool], int] - バルクインサート実行コールバック"""
        self._fws_business_sqlite_viewer_obj: (
            fws_business_sqlite_viewer.FwsBusinessSqliteViewer
        ) = fws_business_sqlite_viewer.FwsBusinessSqliteViewer()
        """fws_business_sqlite_viewer.FwsBusinessSqliteViewer - 業務ロジックオブジェクト"""
        self._fws_view_sqlite_viewer_bulk_insert_obj: (
            fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert
        ) = fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert(
            parent,
            table_name,
        )
        """fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert - バルクインサートビューオブジェクト"""

        self._fws_view_sqlite_viewer_bulk_insert_obj.set_event_handler(self)
        self._show_window(parent)

    def _show_window(self, parent: tk.Misc) -> None:
        """
        Summary:
            セッション保存サイズを復元し、親画面中央へ配置した上でモーダル表示します。
        Description:
            Windows Tk では withdraw() 中の grab_set() が失敗するため、
            setup_child_window() 後に deiconify() してから grab_set() を実行します。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
        Returns:
            None - 戻り値なし。
        """
        session_data: dict[str, Any] = fws_json.load_json_section(
            fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
            fws_const_sqlite_viewer.SESSION_SECTION_BULK_INSERT,
        )
        raw_width: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH)
        raw_height: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT)
        geometry_str: str = (
            f"{raw_width}x{raw_height}"
            if raw_width is not None and raw_height is not None
            else f"{_DEFAULT_WINDOW_WIDTH}x{_DEFAULT_WINDOW_HEIGHT}"
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_bulk_insert_obj,
            parent,
            geometry_str,
            _DEFAULT_WINDOW_WIDTH,
            _DEFAULT_WINDOW_HEIGHT,
        )
        self._fws_view_sqlite_viewer_bulk_insert_obj.deiconify()
        self._fws_view_sqlite_viewer_bulk_insert_obj.grab_set()
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert.EVENT_RDO_SOURCE_SELECT
    )
    def rdo_source_select(self) -> None:
        """
        Summary:
            入力ソース選択ラジオボタン変更時の処理を行います。
        Description:
            選択されたモードに応じてファイル入力欄とテキスト入力欄の活性状態・配色を切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            FileまたはTextラジオボタンをクリック - 選択に応じて該当入力欄が活性化する。
        """
        input_values: dict[str, Any] = (
            self._fws_view_sqlite_viewer_bulk_insert_obj.get_input_values()
        )
        self._fws_view_sqlite_viewer_bulk_insert_obj.set_input_mode(
            bool(input_values["is_file"])
        )

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert.EVENT_BTN_BROWSE_CLICK
    )
    def btn_browse_click(self) -> None:
        """
        Summary:
            ファイル参照ボタン押下時の処理を行います。
        Description:
            CSV/TSV ファイル選択ダイアログを表示し、選択されたパスを入力欄へ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Browse...ボタンをクリック - ファイル選択ダイアログが開き、選択パスが入力欄に設定される。
        """
        file_path: str = fws_gui_util_dialog.ask_open_file(
            title="Select Import File",
            filetypes=(("CSV/TSV Files", "*.csv *.tsv"), ("All Files", "*.*")),
            parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
        )
        if file_path:
            self._fws_view_sqlite_viewer_bulk_insert_obj.set_file_path(file_path)

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert.EVENT_BTN_EXECUTE_CLICK
    )
    def btn_execute_click(self) -> None:
        """
        Summary:
            実行ボタン押下時の処理を行います。
        Description:
            入力値を検証し、コールバック経由でバルクインサートを実行します。
            成功時は挿入件数ダイアログを表示してサイズ保存後にダイアログを閉じ、
            想定例外発生時はエラーダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Executeボタンをクリック - バリデーション後にバルクインサートが実行され、結果が通知される。
        """
        input_values: dict[str, Any] = (
            self._fws_view_sqlite_viewer_bulk_insert_obj.get_input_values()
        )
        is_file: bool = bool(input_values["is_file"])
        data: str = str(input_values["data"])
        delimiter: str = str(input_values["delimiter"])
        has_header: bool = bool(input_values["has_header"])

        is_valid, warn_msg = (
            self._fws_business_sqlite_viewer_obj.validate_bulk_insert_input(data, is_file)
        )
        if not is_valid:
            fws_gui_util_dialog.show_warning(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                warn_msg,
                parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
            )
            return

        try:
            rowcount: int = self._on_execute_bulk_insert(
                self._table_name,
                self._alias,
                data,
                is_file,
                delimiter,
                has_header,
            )
            fws_gui_util_dialog.show_info(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_DONE),
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_RECORDS_INSERTED,
                    [rowcount],
                ),
                parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
            )
            self._save_session_and_close()
        except (sqlite3.Error, OSError, ValueError, RuntimeError, csv.Error) as exc:
            fws_gui_util_dialog.show_error(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_ERROR),
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_BULK_INSERT, str(exc)],
                ),
                parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
            )

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert.EVENT_BTN_CANCEL_CLICK
    )
    def btn_cancel_click(self) -> None:
        """
        Summary:
            キャンセルボタン押下時の処理を行います。
        Description:
            現在の通常表示サイズをセッションへ保存してダイアログを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Cancelボタンをクリック - サイズを保存してダイアログが閉じる。
        """
        self._save_session_and_close()

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert.EVENT_WIN_BULK_INSERT_CLOSE
    )
    def win_bulk_insert_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作時の処理を行います。
        Description:
            現在の通常表示サイズをセッションへ保存してダイアログを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            閉じるボタン（×）をクリック - サイズを保存してダイアログが閉じる。
        """
        self._save_session_and_close()
    #endregion

    #region Private Methods
    def _save_session_and_close(self) -> None:
        """
        Summary:
            通常表示時のウィンドウサイズをセッションへ保存してダイアログを破棄します。
        Description:
            get_normal_window_size() が None を返す状態では保存をスキップします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        window_size: tuple[int, int] | None = (
            self._fws_view_sqlite_viewer_bulk_insert_obj.get_normal_window_size()
        )
        if window_size is not None:
            width, height = window_size
            fws_json.save_json_section(
                fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
                fws_const_sqlite_viewer.SESSION_SECTION_BULK_INSERT,
                {
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH: width,
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT: height,
                },
            )
        self._fws_view_sqlite_viewer_bulk_insert_obj.destroy()
    #endregion
#endregion
