"""
Summary:
    SQLite Viewer 実行履歴ダイアログ用イベントモジュール。
Description:
    実行履歴ダイアログのUIイベント制御、履歴クエリの1行化表示、
    およびウィンドウサイズ復元・保存を行います。
ScreenName:
    実行履歴ダイアログ
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from typing import Any

from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.view import (
    fws_view_sqlite_viewer_history,
)
#endregion


#region constants
_DEFAULT_WINDOW_WIDTH: int = 600
"""int - 実行履歴ダイアログ既定幅（px）"""

_DEFAULT_WINDOW_HEIGHT: int = 400
"""int - 実行履歴ダイアログ既定高さ（px）"""
#endregion


#region classes
class FwsEventSqliteViewerHistory:
    """
    Summary:
        実行履歴ダイアログのイベントハンドラクラス。
    Description:
        View を初期化して履歴データを1行化して表示し、
        @on_event デコレータ経由で閉じる操作およびセッション保存を制御します。
        親 Event からの多重起動防止用に winfo_exists() と destroy() を公開します。
    Example:
        fws_event_sqlite_viewer_history_obj = FwsEventSqliteViewerHistory(
            root,
            [("SELECT * FROM users", 5)],
        )
        # -> <FwsEventSqliteViewerHistory object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        history: list[tuple[str, int]],
    ) -> None:
        """
        Summary:
            実行履歴ダイアログのイベントハンドラを初期化して履歴を表示します。
        Description:
            View を生成し、イベント登録、履歴データの1行化設定、
            セッション保存サイズの復元と親画面中央配置、可視化、および grab_set() を順に実行します。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            history: list[tuple[str, int]] - (クエリ文字列, 処理件数) のタプルリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_history_obj = FwsEventSqliteViewerHistory(
                root,
                [("SELECT * FROM users", 5)],
            )
            # -> <FwsEventSqliteViewerHistory object>
        """
        self._fws_view_sqlite_viewer_history_obj: (
            fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory
        ) = fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory(parent)
        """fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory - 実行履歴ビューオブジェクト"""

        self._fws_view_sqlite_viewer_history_obj.set_event_handler(self)
        formatted_rows: list[tuple[str, int]] = [
            (query.replace("\n", " ").replace("\r", ""), rows)
            for query, rows in history
        ]
        self._fws_view_sqlite_viewer_history_obj.set_history_rows(formatted_rows)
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
            fws_const_sqlite_viewer.SESSION_SECTION_HISTORY,
        )
        raw_width: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH)
        raw_height: Any = session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT)
        geometry_str: str = (
            f"{raw_width}x{raw_height}"
            if raw_width is not None and raw_height is not None
            else f"{_DEFAULT_WINDOW_WIDTH}x{_DEFAULT_WINDOW_HEIGHT}"
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_history_obj,
            parent,
            geometry_str,
            _DEFAULT_WINDOW_WIDTH,
            _DEFAULT_WINDOW_HEIGHT,
        )
        self._fws_view_sqlite_viewer_history_obj.deiconify()
        self._fws_view_sqlite_viewer_history_obj.grab_set()
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory.EVENT_BTN_CLOSE_CLICK
    )
    def btn_close_click(self) -> None:
        """
        Summary:
            OKボタン押下時の処理を行います。
        Description:
            ウィンドウサイズをセッションへ保存してダイアログを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            OKボタンをクリック - サイズを保存して実行履歴ダイアログが閉じる。
        """
        self.destroy()

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory.EVENT_WIN_HISTORY_CLOSE
    )
    def win_history_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作時の処理を行います。
        Description:
            ウィンドウサイズをセッションへ保存してダイアログを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            閉じるボタン（×）をクリック - サイズを保存して実行履歴ダイアログが閉じる。
        """
        self.destroy()

    def winfo_exists(self) -> bool:
        """
        Summary:
            ダイアログウィンドウが存在するかを返却します。
        Description:
            View の winfo_exists() 結果を真偽値として返却します。
        Args:
            なし
        Returns:
            bool - 存在する場合は True、破棄済みの場合は False。
        Example:
            exists = fws_event_sqlite_viewer_history_obj.winfo_exists()
            # -> True
        """
        return bool(self._fws_view_sqlite_viewer_history_obj.winfo_exists())

    def destroy(self) -> None:
        """
        Summary:
            通常表示サイズをセッションへ保存し、ダイアログウィンドウを破棄します。
        Description:
            ウィンドウが存在する場合のみ get_normal_window_size() によるサイズ保存と
            destroy() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_history_obj.destroy()
            # -> None
        """
        if not self._fws_view_sqlite_viewer_history_obj.winfo_exists():
            return
        window_size: tuple[int, int] | None = (
            self._fws_view_sqlite_viewer_history_obj.get_normal_window_size()
        )
        if window_size is not None:
            width, height = window_size
            fws_json.save_json_section(
                fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
                fws_const_sqlite_viewer.SESSION_SECTION_HISTORY,
                {
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH: width,
                    fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT: height,
                },
            )
        self._fws_view_sqlite_viewer_history_obj.destroy()
    #endregion
#endregion
