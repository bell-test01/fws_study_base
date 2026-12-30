"""
Summary:
    SQLite Viewer テーブル作成ダイアログ用イベントモジュール。
Description:
    新規テーブル作成ダイアログのイベント制御、ウィンドウサイズ復元・保存、
    および Business 層を通じた入力検証・SQL生成・コールバック実行制御を行います。
ScreenName:
    テーブル作成ダイアログ
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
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
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_types_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.view import (
    fws_view_sqlite_viewer_create_table,
)
#endregion


#region constants
_DEFAULT_WINDOW_WIDTH: int = 600
"""int - テーブル作成ダイアログ既定幅（px）"""

_DEFAULT_WINDOW_HEIGHT: int = 500
"""int - テーブル作成ダイアログ既定高さ（px）"""
#endregion


#region classes
class FwsEventSqliteViewerCreateTable:
    """
    Summary:
        テーブル作成ダイアログのイベントハンドラクラス。
    Description:
        View および Business を初期化し、@on_event デコレータ経由で
        カラム追加・SQL生成・実行コールバック通知・セッション保存終了を制御します。
    Example:
        fws_event_sqlite_viewer_create_table_obj = FwsEventSqliteViewerCreateTable(
            root,
            "main",
            on_execute_sql,
        )
        # -> <FwsEventSqliteViewerCreateTable object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        alias: str,
        on_execute_sql: Callable[[str], tuple[bool, str]],
    ) -> None:
        """
        Summary:
            テーブル作成ダイアログのイベントハンドラを初期化して画面を表示します。
        Description:
            View と Business を生成し、イベント登録、セッション保存サイズの復元と
            親画面中央配置、可視化、およびモーダル専有（grab_set）を順に実行します。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            alias: str - テーブル作成対象のデータベースエイリアス名。
            on_execute_sql: Callable[[str], tuple[bool, str]] - SQL実行コールバック（(成功フラグ, エラーメッセージ) を返却）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_create_table_obj = FwsEventSqliteViewerCreateTable(
                root,
                "main",
                on_execute_sql,
            )
            # -> <FwsEventSqliteViewerCreateTable object>
        """
        self._alias: str = alias
        """str - テーブル作成対象のデータベースエイリアス名"""
        self._on_execute_sql: Callable[[str], tuple[bool, str]] = on_execute_sql
        """Callable[[str], tuple[bool, str]] - SQL実行コールバック関数"""
        self._fws_business_sqlite_viewer_obj: (
            fws_business_sqlite_viewer.FwsBusinessSqliteViewer
        ) = fws_business_sqlite_viewer.FwsBusinessSqliteViewer()
        """fws_business_sqlite_viewer.FwsBusinessSqliteViewer - 業務ロジックオブジェクト"""
        self._fws_view_sqlite_viewer_create_table_obj: (
            fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable
        ) = fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable(
            parent,
            alias,
        )
        """fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable - テーブル作成ビューオブジェクト"""

        self._fws_view_sqlite_viewer_create_table_obj.set_event_handler(self)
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
            fws_const_sqlite_viewer.SESSION_SECTION_CREATE_TABLE,
        )
        raw_width: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH)
        raw_height: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT)
        geometry_str: str = (
            f"{raw_width}x{raw_height}"
            if raw_width is not None and raw_height is not None
            else f"{_DEFAULT_WINDOW_WIDTH}x{_DEFAULT_WINDOW_HEIGHT}"
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_create_table_obj,
            parent,
            geometry_str,
            _DEFAULT_WINDOW_WIDTH,
            _DEFAULT_WINDOW_HEIGHT,
        )
        self._fws_view_sqlite_viewer_create_table_obj.deiconify()
        self._fws_view_sqlite_viewer_create_table_obj.grab_set()
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable.EVENT_BTN_ADD_COLUMN_CLICK
    )
    def btn_add_column_click(self) -> None:
        """
        Summary:
            カラム追加ボタン押下時の処理を行います。
        Description:
            View の add_column_row() を呼び出し、新しいカラム定義行を1行追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Add Columnボタンをクリック - 新しいカラム定義行が一覧に追加される。
        """
        self._fws_view_sqlite_viewer_create_table_obj.add_column_row()

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable.EVENT_BTN_GENERATE_SQL_CLICK
    )
    def btn_generate_sql_click(self) -> None:
        """
        Summary:
            SQL生成ボタン押下時の処理を行います。
        Description:
            入力値を Business 層で検証し、不正なら警告ダイアログを表示します。
            有効であれば生成された CREATE TABLE 文をプレビュー欄へ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Generate SQLボタンをクリック - 入力検証後に CREATE TABLE 文がプレビュー欄へ生成される。
        """
        table_name: str = self._fws_view_sqlite_viewer_create_table_obj.get_table_name()
        columns_data: list[fws_types_sqlite_viewer.CreateTableColumnInput] = (
            self._fws_view_sqlite_viewer_create_table_obj.get_columns_data()
        )
        is_valid, sql_text, warn_msg = (
            self._fws_business_sqlite_viewer_obj.validate_and_build_create_table_sql(
                table_name=table_name,
                alias=self._alias,
                columns_data=columns_data,
            )
        )
        if not is_valid:
            fws_gui_util_dialog.show_warning(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                warn_msg,
                parent=self._fws_view_sqlite_viewer_create_table_obj,
            )
            return

        self._fws_view_sqlite_viewer_create_table_obj.set_preview_sql(sql_text)

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable.EVENT_BTN_EXECUTE_CLICK
    )
    def btn_execute_click(self) -> None:
        """
        Summary:
            実行ボタン押下時の処理を行います。
        Description:
            プレビュー欄のSQLが空の場合は警告を表示します。
            コールバック実行に失敗した場合はエラーダイアログを表示して留まり、
            成功した場合は完了ダイアログを表示してウィンドウサイズを保存しダイアログを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Executeボタンをクリック - プレビューのSQLが実行され、成功時に完了通知後にダイアログが閉じる。
        """
        # ユーザーがプレビュー欄で手動調整したSQLもそのまま実行できるよう直接取得する
        sql_text: str = self._fws_view_sqlite_viewer_create_table_obj.get_preview_sql()
        if not sql_text:
            fws_gui_util_dialog.show_warning(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_WARN_EMPTY_SQL_PREVIEW),
                parent=self._fws_view_sqlite_viewer_create_table_obj,
            )
            return

        is_success, error_message = self._on_execute_sql(sql_text)
        if not is_success:
            fws_gui_util_dialog.show_error(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_ERROR),
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_RUN_QUERY, error_message],
                ),
                parent=self._fws_view_sqlite_viewer_create_table_obj,
            )
            return

        fws_gui_util_dialog.show_info(
            fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_DONE),
            fws_common_master.get_message(fws_const_sqlite_viewer.MSG_INFO_TABLE_CREATED),
            parent=self._fws_view_sqlite_viewer_create_table_obj,
        )
        self._save_session_and_close()

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable.EVENT_BTN_CANCEL_CLICK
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
            Cancelボタンをクリック - サイズを保存してテーブル作成ダイアログが閉じる。
        """
        self._save_session_and_close()

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable.EVENT_WIN_CREATE_TABLE_CLOSE
    )
    def win_create_table_close(self) -> None:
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
            閉じるボタン（×）をクリック - サイズを保存してテーブル作成ダイアログが閉じる。
        """
        self._save_session_and_close()
    #endregion

    #region Private Methods
    def _save_session_and_close(self) -> None:
        """
        Summary:
            通常表示時のウィンドウサイズをセッションへ保存してダイアログを破棄します。
        Description:
            get_normal_window_size() が None を返す状態（最大化・最小化・未描画等）では保存をスキップします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        window_size: tuple[int, int] | None = (
            self._fws_view_sqlite_viewer_create_table_obj.get_normal_window_size()
        )
        if window_size is not None:
            width, height = window_size
            fws_json.save_json_section(
                fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
                fws_const_sqlite_viewer.SESSION_SECTION_CREATE_TABLE,
                {
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH: width,
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT: height,
                },
            )
        self._fws_view_sqlite_viewer_create_table_obj.destroy()
    #endregion
#endregion
