"""
Summary:
    SQLite Viewer レコード挿入ダイアログ用イベントモジュール。
Description:
    新規レコード挿入ダイアログのUIイベント制御、Business 層による挿入データ辞書構築、
    コールバック経由での挿入実行、およびウィンドウサイズ復元・保存を行います。
ScreenName:
    レコード挿入ダイアログ
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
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
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_types_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.view import (
    fws_view_sqlite_viewer_insert_row,
)
#endregion


#region constants
_DEFAULT_WINDOW_WIDTH: int = 400
"""int - レコード挿入ダイアログ既定幅（px）"""

_DEFAULT_WINDOW_HEIGHT: int = 300
"""int - レコード挿入ダイアログ既定高さ（px）"""
#endregion


#region classes
class FwsEventSqliteViewerInsertRow:
    """
    Summary:
        新規レコード挿入ダイアログのイベントハンドラクラス。
    Description:
        View および Business を初期化し、@on_event デコレータ経由で
        入力値収集・挿入実行・セッション保存終了を制御します。
    Example:
        fws_event_sqlite_viewer_insert_row_obj = FwsEventSqliteViewerInsertRow(
            root,
            "users",
            "main",
            schema_list,
            on_execute_insert,
        )
        # -> <FwsEventSqliteViewerInsertRow object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        table_name: str,
        alias: str,
        schema_list: list[fws_types_sqlite_viewer.TableSchemaRow],
        on_execute_insert: Callable[[str, str, dict[str, Any]], int],
    ) -> None:
        """
        Summary:
            レコード挿入ダイアログのイベントハンドラを初期化して画面を表示します。
        Description:
            View と Business を生成し、イベント登録、セッション保存サイズの復元と
            親画面中央配置、可視化、およびモーダル専有（grab_set）を順に実行します。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            table_name: str - 対象のテーブル名。
            alias: str - データベースエイリアス名。
            schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] - テーブルカラムのスキーマリスト。
            on_execute_insert: Callable[[str, str, dict[str, Any]], int] - 挿入実行コールバック関数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_insert_row_obj = FwsEventSqliteViewerInsertRow(
                root,
                "users",
                "main",
                schema_list,
                on_execute_insert,
            )
            # -> <FwsEventSqliteViewerInsertRow object>
        """
        self._table_name: str = table_name
        """str - 対象テーブル名"""
        self._alias: str = alias
        """str - 対象データベースエイリアス名"""
        self._schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] = schema_list
        """list[fws_types_sqlite_viewer.TableSchemaRow] - カラムスキーマ情報リスト"""
        self._on_execute_insert: Callable[[str, str, dict[str, Any]], int] = (
            on_execute_insert
        )
        """Callable[[str, str, dict[str, Any]], int] - レコード挿入実行コールバック"""
        self._fws_business_sqlite_viewer_obj: (
            fws_business_sqlite_viewer.FwsBusinessSqliteViewer
        ) = fws_business_sqlite_viewer.FwsBusinessSqliteViewer()
        """fws_business_sqlite_viewer.FwsBusinessSqliteViewer - 業務ロジックオブジェクト"""
        self._fws_view_sqlite_viewer_insert_row_obj: (
            fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow
        ) = fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow(
            parent,
            table_name,
            schema_list,
        )
        """fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow - レコード挿入ビューオブジェクト"""

        self._fws_view_sqlite_viewer_insert_row_obj.set_event_handler(self)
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
            fws_const_sqlite_viewer.SESSION_SECTION_INSERT_ROW,
        )
        raw_width: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH)
        raw_height: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT)
        geometry_str: str = (
            f"{raw_width}x{raw_height}"
            if raw_width is not None and raw_height is not None
            else f"{_DEFAULT_WINDOW_WIDTH}x{_DEFAULT_WINDOW_HEIGHT}"
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_insert_row_obj,
            parent,
            geometry_str,
            _DEFAULT_WINDOW_WIDTH,
            _DEFAULT_WINDOW_HEIGHT,
        )
        self._fws_view_sqlite_viewer_insert_row_obj.deiconify()
        self._fws_view_sqlite_viewer_insert_row_obj.grab_set()
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow.EVENT_BTN_INSERT_CLICK
    )
    def btn_insert_click(self) -> None:
        """
        Summary:
            挿入ボタン押下時の処理を行います。
        Description:
            View から生入力値を取得し、Business 層で構築した辞書をコールバックへ渡して挿入を実行します。
            1件以上挿入できた場合は完了通知後にサイズ保存・クローズ、0件時は警告、
            想定例外発生時はエラーダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Insertボタンをクリック - 入力値でレコードが挿入され、結果通知後にダイアログが閉じる。
        """
        raw_values_dict: dict[str, str] = (
            self._fws_view_sqlite_viewer_insert_row_obj.get_raw_values()
        )
        new_row_dict: dict[str, Any] = (
            self._fws_business_sqlite_viewer_obj.build_insert_row_dict(
                self._schema_list,
                raw_values_dict,
            )
        )

        try:
            inserted_count: int = self._on_execute_insert(
                self._table_name,
                self._alias,
                new_row_dict,
            )
            if inserted_count > 0:
                fws_gui_util_dialog.show_info(
                    fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_DONE),
                    fws_common_master.get_message(
                        fws_const_sqlite_viewer.MSG_INFO_RECORDS_INSERTED,
                        [inserted_count],
                    ),
                    parent=self._fws_view_sqlite_viewer_insert_row_obj,
                )
                self._save_session_and_close()
            else:
                fws_gui_util_dialog.show_warning(
                    fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                    fws_common_master.get_message(
                        fws_const_sqlite_viewer.MSG_WARN_NO_RECORDS_INSERTED
                    ),
                    parent=self._fws_view_sqlite_viewer_insert_row_obj,
                )
        except (sqlite3.Error, ValueError, RuntimeError) as exc:
            fws_gui_util_dialog.show_error(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_PARAM_ERROR),
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_INSERT_RECORD, str(exc)],
                ),
                parent=self._fws_view_sqlite_viewer_insert_row_obj,
            )

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow.EVENT_BTN_CANCEL_CLICK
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
        fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow.EVENT_WIN_INSERT_ROW_CLOSE
    )
    def win_insert_row_close(self) -> None:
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
            self._fws_view_sqlite_viewer_insert_row_obj.get_normal_window_size()
        )
        if window_size is not None:
            width, height = window_size
            fws_json.save_json_section(
                fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
                fws_const_sqlite_viewer.SESSION_SECTION_INSERT_ROW,
                {
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH: width,
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT: height,
                },
            )
        self._fws_view_sqlite_viewer_insert_row_obj.destroy()
    #endregion
#endregion
